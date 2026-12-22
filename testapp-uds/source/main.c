// SPDX-License-Identifier: GPL-3.0-or-later
// libazahar-py UDS local wireless test app (laz-1620). Nothing of the wireless service is touched before a press:
//   A (closed)  read sdmc:/uds/role.txt now, udsInit, start the role ("host" or "join", then quit_after=N eject_at=N
//               flood=1 bad=1 id=N seats=N spec=1 to=N to_at=N big=1); unknown word, no file: rc_init = 0xFFFFFFFF, stays closed
//   B (open)    leave cleanly (destroy or disconnect, unbind, udsExit); A works again afterwards
//   START       leave as with B, then end
// Once two nodes are linked each side sends a 32-byte counter packet every 6 loop turns by broadcast and pulls until
// the queue is empty. Every byte is a function of (counter, node id), so a test can work each one out. The global
// g_uds is found by its ELF symbol; its layout is frozen (docs/briefs/p16-w1.md).
#include <3ds.h>
#include <assert.h>
#include <malloc.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>

enum {
    WLANCOMM_ID = 0x4C5A5544,          // "LZUD"
    DATA_CHANNEL = 1,
    SCAN_BUF = 0x4000,
    PKT_SIZE = 32,
    PKT_MAGIC = 0x4C5A5550,
    PULL_CAP = 64,                     // bound of the receive loop per turn
    SEND_EVERY = 6,
    FLOOD_PACKETS = 600,
    OPT_DELAY = 60,                    // turns after linking for flood and bad
    ROLE_NONE = 0,
    ROLE_HOST = 1,
    ROLE_JOIN = 2,
    MAX_NODES = 3,
    LOG_EVERY = 60,
    STATE_MAGIC = 0x4C5A5531,
    STATUS_LOST = 3,
};

typedef struct { uint32_t first, last, count, missing, crc; } uds_peer;   /* crc: CRC-32 (zlib's) over all 32-byte packets, in order */
typedef struct {
    uint32_t magic;                    /* 0x4C5A5531 */
    uint32_t size, frame, opened_at, role /* 0 none, 1 host, 2 join */, stage /* 0 closed, 1 open, 2 network made or found, 3 linked, 4 data */;
    uint32_t status, reason, node_id, nodes, node_mask, joins, sent, bad, pull_max;
    uint32_t f_linked, f_first_data, f_lost, lost_status, lost_reason, rc_init, rc_last;
    uint32_t opt_quit, opt_eject, opt_flood, opt_bad;
    uds_peer peer[3];                  /* index = node id - 1 */
} uds_state;

_Static_assert(sizeof(uds_state) == 41 * 4, "uds_state layout is frozen");

uds_state g_uds;                       // global on purpose: found by symbol

typedef struct {
    uint32_t magic;
    uint32_t node_id;
    uint32_t counter;
    uint8_t body[20];
} uds_packet;

_Static_assert(sizeof(uds_packet) == PKT_SIZE, "packet size");

static const char k_pass[] = "lazpytest";

static udsBindContext g_bind;
static udsBindContext g_bind2;
static void *g_scan_buf;
static FILE *g_log;
static bool g_inited, g_bound, g_net_up, g_seen_up, g_quit_done, g_eject_done, g_flood_done, g_bad_done;
static uint32_t g_prev_mask;
static uint32_t g_opt_id, g_opt_seats;  // role.txt id= and seats=, not in g_uds: its layout is frozen
static uint32_t g_opt_spec, g_opt_to, g_opt_to_at, g_opt_big;   // spec=, to=, to_at= and big=, the same
static uint32_t g_to_done;              // how many of the two to= sends are out

static void set_rc(Result rc) { g_uds.rc_last = (uint32_t)rc; }

static uint32_t crc32_update(uint32_t crc, const uint8_t *p, size_t n)
{
    uint32_t c = ~crc;
    for (size_t i = 0; i < n; i++) {
        c ^= p[i];
        for (int k = 0; k < 8; k++) {
            c = (c >> 1) ^ (0xEDB88320u & (0u - (c & 1u)));
        }
    }
    return ~c;
}

static uint8_t body_byte(uint32_t counter, uint32_t node_id, uint32_t i)
{
    return (uint8_t)((counter * 7u + node_id * 31u + i) & 0xFFu);
}

static void clear_peer(uint32_t index)
{
    memset(&g_uds.peer[index], 0, sizeof g_uds.peer[index]);
}

/* ---- settings ---- */

static bool parse_opt(const char *tok)
{
    unsigned long v;
    char *end;
    struct { const char *key; uint32_t *dst; } opts[] = {
        {"quit_after=", &g_uds.opt_quit}, {"eject_at=", &g_uds.opt_eject},
        {"flood=", &g_uds.opt_flood},     {"bad=", &g_uds.opt_bad},
        {"id=", &g_opt_id},               {"seats=", &g_opt_seats},
        {"spec=", &g_opt_spec},           {"to=", &g_opt_to},
        {"to_at=", &g_opt_to_at},         {"big=", &g_opt_big},
    };
    for (size_t i = 0; i < sizeof opts / sizeof opts[0]; i++) {
        size_t kl = strlen(opts[i].key);
        if (strncmp(tok, opts[i].key, kl) == 0) {
            v = strtoul(tok + kl, &end, 10);
            if (end == tok + kl || *end != '\0') {
                return false;
            }
            *opts[i].dst = (uint32_t)v;
            return true;
        }
    }
    return false;
}

/* Reads role.txt now. Returns the role, or ROLE_NONE with the options cleared when the file is missing or wrong. */
static uint32_t read_role(void)
{
    char text[160] = {0};
    g_uds.opt_quit = g_uds.opt_eject = g_uds.opt_flood = g_uds.opt_bad = 0;
    g_opt_id = g_opt_spec = g_opt_to = g_opt_to_at = g_opt_big = 0;
    g_opt_seats = MAX_NODES;
    FILE *f = fopen("sdmc:/uds/role.txt", "r");
    if (f == NULL) {
        return ROLE_NONE;
    }
    size_t n = fread(text, 1, sizeof text - 1, f);
    (void)fclose(f);
    assert(n < sizeof text);
    uint32_t role = ROLE_NONE;
    bool first = true;
    for (char *tok = strtok(text, " \t\r\n"); tok != NULL; tok = strtok(NULL, " \t\r\n")) {
        if (first) {
            first = false;
            if (strcmp(tok, "host") == 0) {
                role = ROLE_HOST;
            } else if (strcmp(tok, "join") == 0) {
                role = ROLE_JOIN;
            } else {
                return ROLE_NONE;
            }
        } else if (!parse_opt(tok)) {
            return ROLE_NONE;
        }
    }
    if (g_opt_id > UINT8_MAX || g_opt_seats < 2 || g_opt_seats > MAX_NODES || g_opt_to > MAX_NODES ||
        g_opt_spec > (role == ROLE_JOIN ? 1u : 0u)) {
        return ROLE_NONE;
    }
    return role;
}

/* ---- log ---- */

static void log_line(const char *why)
{
    if (g_log == NULL) {
        return;
    }
    (void)fprintf(g_log, "%s f=%lu role=%lu stage=%lu st=%lu rs=%lu id=%lu nodes=%lu mask=%lX tx=%lu bad=%lu joins=%lu rc=%08lX\n",
                  why, (unsigned long)g_uds.frame, (unsigned long)g_uds.role, (unsigned long)g_uds.stage,
                  (unsigned long)g_uds.status, (unsigned long)g_uds.reason, (unsigned long)g_uds.node_id,
                  (unsigned long)g_uds.nodes, (unsigned long)g_uds.node_mask, (unsigned long)g_uds.sent,
                  (unsigned long)g_uds.bad, (unsigned long)g_uds.joins, (unsigned long)g_uds.rc_last);
    (void)fflush(g_log);
}

/* ---- wireless ---- */

static void unbind_all(void)
{
    if (g_bound) {
        set_rc(udsUnbind(&g_bind));
        g_bound = false;
    }
}

static void leave(void)
{
    if (g_uds.stage == 0) {
        return;
    }
    if (g_uds.role == ROLE_HOST && g_net_up) {
        set_rc(udsDestroyNetwork());
    } else if (g_uds.role == ROLE_JOIN && g_bound) {
        set_rc(udsDisconnectNetwork());
    }
    unbind_all();
    g_net_up = false;
    if (g_inited) {
        udsExit();
        g_inited = false;
    }
    g_uds.stage = 0;
    g_uds.role = ROLE_NONE;
    g_uds.status = g_uds.reason = g_uds.node_id = g_uds.nodes = g_uds.node_mask = 0;
    log_line("leave");
}

static void open_role(void)
{
    uint32_t role = read_role();
    g_uds.rc_init = 0xFFFFFFFFu;
    if (role == ROLE_NONE) {
        return;
    }
    Result rc = udsInit(0x3000, NULL);
    g_uds.rc_init = (uint32_t)rc;
    if (R_FAILED(rc)) {
        return;
    }
    g_inited = true;
    g_uds.role = role;
    g_uds.stage = 1;
    g_uds.opened_at = g_uds.frame;
    g_uds.f_linked = g_uds.f_first_data = g_uds.f_lost = 0;
    g_uds.lost_status = g_uds.lost_reason = 0;
    g_uds.status = g_uds.reason = g_uds.node_id = g_uds.nodes = g_uds.node_mask = 0;
    g_prev_mask = 0;
    g_seen_up = g_net_up = g_bound = false;
    g_quit_done = g_eject_done = g_flood_done = g_bad_done = false;
    g_to_done = 0;
    for (uint32_t i = 0; i < MAX_NODES; i++) {
        clear_peer(i);
    }
    log_line("open");
}

static void refresh_status(void)
{
    udsConnectionStatus cs;
    memset(&cs, 0, sizeof cs);
    Result rc = udsGetConnectionStatus(&cs);
    if (R_FAILED(rc)) {
        set_rc(rc);
        return;
    }
    g_uds.status = cs.status;
    g_uds.reason = cs.unk_x4;
    g_uds.node_id = cs.cur_NetworkNodeID;
    g_uds.nodes = cs.total_nodes;
    g_uds.node_mask = cs.node_bitmask;
}

static Result send_to(uint32_t node)
{
    assert(node != 0);
    uds_packet p;
    memset(&p, 0, sizeof p);
    p.magic = PKT_MAGIC;
    p.node_id = g_uds.node_id;
    p.counter = g_uds.sent;
    for (uint32_t i = 0; i < sizeof p.body; i++) {
        p.body[i] = body_byte(p.counter, p.node_id, i);
    }
    return udsSendTo((u16)node, DATA_CHANNEL, UDS_SENDFLAG_Default, &p, sizeof p);
}

static void send_one(void)
{
    Result rc = send_to(UDS_BROADCAST_NETWORKNODEID);
    if (R_FAILED(rc) && UDS_CHECK_SENDTO_FATALERROR(rc)) {
        set_rc(rc);
    }
    g_uds.sent++;
}

/* to=N: one packet to node N alone, a turn later one to the host. Only a send that worked uses up its counter, so a
   packet that was accepted and then lost shows as missing at the others. */
static void send_alone(void)
{
    uint32_t node = g_to_done == 0 ? g_opt_to : 1;
    Result rc = send_to(node);
    set_rc(rc);
    if (g_log != NULL) {
        (void)fprintf(g_log, "to node=%lu counter=%lu rc=%08lX\n", (unsigned long)node, (unsigned long)g_uds.sent,
                      (unsigned long)rc);
        (void)fflush(g_log);
    }
    if (R_SUCCEEDED(rc)) {
        g_uds.sent++;
    }
    g_to_done++;
}

static void take_packet(const uds_packet *in)
{
    uint32_t id = in->node_id;
    if (in->magic != PKT_MAGIC || id < 1 || id > MAX_NODES || id == g_uds.node_id) {
        g_uds.bad++;
        return;
    }
    for (uint32_t i = 0; i < sizeof in->body; i++) {
        if (in->body[i] != body_byte(in->counter, id, i)) {
            g_uds.bad++;
            return;
        }
    }
    uds_peer *pe = &g_uds.peer[id - 1];
    if (pe->count == 0) {
        pe->first = pe->last = in->counter;
    } else if (in->counter > pe->last) {
        pe->missing += in->counter - pe->last - 1;
        pe->last = in->counter;
    } else {
        g_uds.bad++;                   // repeated or out of order: not counted
        return;
    }
    pe->count++;
    pe->crc = crc32_update(pe->crc, (const uint8_t *)in, sizeof *in);
    if (g_uds.stage < 4) {
        g_uds.stage = 4;
        g_uds.f_first_data = g_uds.frame;
    }
}

static void pull_all(void)
{
    static uint8_t buf[(UDS_DATAFRAME_MAXSIZE + 3) & ~3];   // the service fills whole words
    size_t room = g_opt_big != 0 ? sizeof buf : 256;    // a packet with more data than this stays at the front for good
    uint32_t got = 0;
    for (uint32_t i = 0; i < PULL_CAP; i++) {   // no wait on the data event: it fires once for several packets
        size_t actual = 0;
        u16 src = 0;
        Result rc = udsPullPacket(&g_bind, buf, room, &actual, &src);
        if (R_FAILED(rc)) {
            set_rc(rc);
            break;
        }
        if (actual == 0) {
            break;
        }
        got++;
        if (actual != PKT_SIZE) {
            g_uds.bad++;
            continue;
        }
        uds_packet in;
        memcpy(&in, buf, sizeof in);
        take_packet(&in);
    }
    if (got > g_uds.pull_max) {
        g_uds.pull_max = got;
    }
}

/* nodes >= 2: options, sending, pulling. linked_at is the turn the first other node came. */
static void run_link(void)
{
    uint32_t since = g_uds.frame - g_uds.f_linked;
    if (g_opt_spec != 0) {
        return;                        // a spectator only listens
    }
    if (g_opt_to != 0 && g_to_done < 2 && since >= g_opt_to_at) {
        send_alone();
    }
    if (g_uds.role == ROLE_HOST && g_uds.opt_eject != 0 && !g_eject_done && since >= g_uds.opt_eject) {
        g_eject_done = true;
        set_rc(udsEjectClient(2));
    }
    if (g_uds.opt_bad != 0 && !g_bad_done && since >= OPT_DELAY) {
        g_bad_done = true;
        set_rc(udsBind(&g_bind2, UDS_BROADCAST_NETWORKNODEID, false, DATA_CHANNEL, UDS_DEFAULT_RECVBUFSIZE));
    }
    if (g_uds.opt_flood != 0 && !g_flood_done && since >= OPT_DELAY) {
        g_flood_done = true;
        for (uint32_t i = 0; i < FLOOD_PACKETS; i++) {
            send_one();
        }
    } else if (g_uds.frame % SEND_EVERY == 0) {
        send_one();
    }
}

static void host_step(void)
{
    if (!g_net_up && !g_quit_done) {
        udsNetworkStruct net;
        udsGenerateDefaultNetworkStruct(&net, WLANCOMM_ID, (u8)g_opt_id, (u8)g_opt_seats);
        Result rc = udsCreateNetwork(&net, k_pass, sizeof k_pass, &g_bind, DATA_CHANNEL, UDS_DEFAULT_RECVBUFSIZE);
        set_rc(rc);
        if (R_FAILED(rc)) {
            return;
        }
        g_net_up = g_bound = true;
        g_uds.stage = 2;
    }
    if (!g_net_up) {
        return;
    }
    refresh_status();
    uint32_t fresh = g_uds.node_mask & ~g_prev_mask & ~(1u << (g_uds.node_id > 0 ? g_uds.node_id - 1 : 0));
    for (uint32_t i = 0; i < MAX_NODES; i++) {
        if ((fresh >> i) & 1u) {
            clear_peer(i);
            g_uds.joins++;
            if (g_uds.stage < 3) {
                g_uds.stage = 3;
                g_uds.f_linked = g_uds.frame;
            }
        }
    }
    g_prev_mask = g_uds.node_mask;
    if (g_uds.nodes >= 2) {
        if (g_uds.opt_quit != 0 && !g_quit_done && g_uds.frame - g_uds.f_linked >= g_uds.opt_quit) {
            g_quit_done = true;
            set_rc(udsDestroyNetwork());
            g_net_up = false;
            unbind_all();
            g_uds.stage = 1;
            return;
        }
        run_link();
    }
    pull_all();
}

/* The network to join: the first one found, or with id=N the first one with that id. NULL when there is none. */
static const udsNetworkStruct *pick_network(const udsNetworkScanInfo *nets, size_t total)
{
    if (nets == NULL) {
        return NULL;
    }
    for (size_t i = 0; i < total; i++) {
        if (g_opt_id == 0 || nets[i].network.id8 == g_opt_id) {
            return &nets[i].network;
        }
    }
    return NULL;
}

static void join_step(void)
{
    if (g_uds.stage <= 2) {
        size_t total = 0;
        udsNetworkScanInfo *nets = NULL;
        Result rc = udsScanBeacons(g_scan_buf, SCAN_BUF, &nets, &total, WLANCOMM_ID, 0, NULL, false);
        set_rc(rc);
        const udsNetworkStruct *net = R_FAILED(rc) ? NULL : pick_network(nets, total);
        if (net == NULL) {
            return;
        }
        g_uds.stage = 2;
        rc = udsConnectNetwork(net, k_pass, sizeof k_pass, &g_bind, UDS_BROADCAST_NETWORKNODEID,
                               g_opt_spec != 0 ? UDSCONTYPE_Spectator : UDSCONTYPE_Client, DATA_CHANNEL, UDS_DEFAULT_RECVBUFSIZE);
        set_rc(rc);
        if (R_FAILED(rc)) {
            g_uds.stage = 1;
            return;
        }
        g_bound = true;
        g_seen_up = false;
        g_uds.stage = 3;
        g_uds.f_linked = g_uds.frame;
        g_uds.f_first_data = 0;
        g_uds.joins++;
        for (uint32_t i = 0; i < MAX_NODES; i++) {
            clear_peer(i);
        }
        return;
    }
    refresh_status();
    if (g_uds.status != STATUS_LOST) {
        g_seen_up = g_seen_up || g_uds.status != 0;
    } else if (g_seen_up) {
        g_uds.f_lost = g_uds.frame;
        g_uds.lost_status = g_uds.status;
        g_uds.lost_reason = g_uds.reason;
        unbind_all();
        g_uds.stage = 1;
        log_line("lost");
        return;
    }
    if (g_uds.nodes >= 2) {
        run_link();
    }
    pull_all();
}

static void do_turn(void)
{
    if (g_uds.stage == 0) {
        return;
    }
    if (g_uds.role == ROLE_HOST) {
        host_step();
    } else if (g_uds.role == ROLE_JOIN) {
        join_step();
    }
}

int main(void)
{
    gfxInitDefault();
    consoleInit(GFX_TOP, NULL);
    (void)mkdir("sdmc:/uds", 0777);
    g_uds.magic = STATE_MAGIC;
    g_uds.size = sizeof g_uds;
    g_log = fopen("sdmc:/uds/log.txt", "w");
    if (g_log != NULL) {
        (void)fprintf(g_log, "start state=0x%08lX size=%lu\n", (unsigned long)(uintptr_t)&g_uds,
                      (unsigned long)sizeof g_uds);
        (void)fflush(g_log);
    }
    g_scan_buf = memalign(0x1000, SCAN_BUF);
    assert(g_scan_buf != NULL);
    uint32_t last_stage = 0, last_status = 0, last_nodes = 0;
    while (aptMainLoop()) {
        gspWaitForVBlank();
        g_uds.frame++;
        hidScanInput();
        u32 down = hidKeysDown();
        if ((down & KEY_START) != 0) {
            break;
        }
        if ((down & KEY_A) != 0 && g_uds.stage == 0) {
            open_role();
        } else if ((down & KEY_B) != 0 && g_uds.stage != 0) {
            leave();
        }
        do_turn();
        if (g_uds.stage != last_stage || g_uds.status != last_status || g_uds.nodes != last_nodes ||
            g_uds.frame % LOG_EVERY == 0) {
            last_stage = g_uds.stage;
            last_status = g_uds.status;
            last_nodes = g_uds.nodes;
            log_line("turn");
        }
        if (g_uds.frame % SEND_EVERY == 0) {
            printf("\x1b[1;1HA open  B leave  START end\x1b[K\n"
                   "f=%lu role=%lu stage=%lu nodes=%lu tx=%lu bad=%lu\x1b[K\n",
                   (unsigned long)g_uds.frame, (unsigned long)g_uds.role, (unsigned long)g_uds.stage,
                   (unsigned long)g_uds.nodes, (unsigned long)g_uds.sent, (unsigned long)g_uds.bad);
        }
        gfxSwapBuffers();
    }
    leave();
    if (g_log != NULL) {
        (void)fclose(g_log);
    }
    gfxExit();
    return 0;
}
