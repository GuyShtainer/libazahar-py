// SPDX-License-Identifier: GPL-3.0-or-later
// Camera and NFC test app of libazahar-py (written from libctru's headers only; no tag data, no game ids).
// Settings: sdmc:/camnfc/control.txt, "key=value" per line, read once:
//   mode=camera|nfc|both   (both = nfcInit, then the camera loop)
//   cam=0|1|2  size=ctr|ds|qqvga  fmt=rgb565|yuv  ctx=a|b  flip=default|none  exit_at=N  write=0|1  again=0|1
// Log: sdmc:/camnfc/log.txt, opened once and kept open. State for readers: the global g_camnfc (by ELF symbol).
#include <3ds.h>
#include <assert.h>
#include <stdio.h>
#include <string.h>
#include <sys/stat.h>

enum {
    CAMNFC_MAGIC = 0x434E464Du,        // "MFNC"
    CAMNFC_VERSION = 1,
    CTRL_CAP = 512,
    WAIT_NS = 1000000000,              // one capture may take 1 s
    BUF_BYTES = 400 * 240 * 2,
    APP_ID = 0x4C5A0001u,              // our own id: "LZ" 0001
    APP_BYTES = 0xD8,
    NFC_LOOP_CAP = 2000000,
    N_RES = 24,
};

enum { MODE_CAMERA = 0, MODE_NFC = 1, MODE_BOTH = 2 };

typedef struct {
    uint32_t magic, version;
    uint32_t cam_init_rc, nfc_init_rc;
    uint32_t mode, waiting;             // waiting = 1 while the app sits in the capture wait
    uint32_t count, last_bytes, last_crc;
    uint32_t corner[4];
    uint32_t wait_rc;                   // result of the last wait
    uint32_t nfc_state, nfc_writes, nfc_scans;
    uint32_t res[N_RES];                // results of the setup calls and NFC steps, in call order
    uint32_t nres;
} camnfc_state;

camnfc_state g_camnfc;                 // global on purpose: the host finds it by this symbol

typedef struct {
    uint32_t mode, cam, size, yuv, ctx_b, flip_none, exit_at, write, again;
    uint32_t bad;                       // lines not accepted
} settings;

static FILE *g_log;
static uint16_t g_buf[BUF_BYTES / 2] __attribute__((aligned(64)));

static void logf_line(const char *text, uint32_t a, uint32_t b)
{
    assert(text != NULL);
    if (g_log != NULL) {
        (void)fprintf(g_log, "%s %lu %08lX\n", text, (unsigned long)a, (unsigned long)b);
        (void)fflush(g_log);
    }
}

static void note(const char *what, Result rc)
{
    assert(what != NULL);
    if (g_camnfc.nres < N_RES) {
        g_camnfc.res[g_camnfc.nres] = (uint32_t)rc;
    }
    g_camnfc.nres++;
    logf_line(what, g_camnfc.nres, (uint32_t)rc);
}

static uint32_t crc32_of(const void *data, uint32_t len)
{
    assert(data != NULL);
    const uint8_t *p = data;
    uint32_t crc = 0xFFFFFFFFu;
    for (uint32_t i = 0; i < len; i++) {
        crc ^= p[i];
        for (uint32_t k = 0; k < 8u; k++) {
            crc = (crc >> 1) ^ (0xEDB88320u & (0u - (crc & 1u)));
        }
    }
    return ~crc;
}

static int word_is(const char *v, uint32_t n, const char *word)
{
    return strlen(word) == n && strncmp(v, word, n) == 0;
}

static void set_pick(const char *key, const char *v, uint32_t n, settings *s)
{
    assert(key != NULL && v != NULL && s != NULL);
    if (strcmp(key, "mode") == 0) {
        s->mode = word_is(v, n, "nfc") ? MODE_NFC : word_is(v, n, "both") ? MODE_BOTH : MODE_CAMERA;
    } else if (strcmp(key, "cam") == 0) {
        s->cam = (n == 1u && v[0] >= '0' && v[0] <= '2') ? (uint32_t)(v[0] - '0') : 0u;
    } else if (strcmp(key, "size") == 0) {
        s->size = word_is(v, n, "ds") ? 1u : word_is(v, n, "qqvga") ? 2u : 0u;
    } else if (strcmp(key, "fmt") == 0) {
        s->yuv = word_is(v, n, "yuv") ? 1u : 0u;
    } else if (strcmp(key, "ctx") == 0) {
        s->ctx_b = word_is(v, n, "b") ? 1u : 0u;
    } else if (strcmp(key, "flip") == 0) {
        s->flip_none = word_is(v, n, "none") ? 1u : 0u;
    } else if (strcmp(key, "write") == 0) {
        s->write = (n == 1u && v[0] == '1') ? 1u : 0u;
    } else if (strcmp(key, "again") == 0) {
        s->again = (n == 1u && v[0] == '1') ? 1u : 0u;
    } else if (strcmp(key, "exit_at") == 0) {
        uint32_t x = 0;
        for (uint32_t i = 0; i < n && v[i] >= '0' && v[i] <= '9' && x < 100000000u; i++) {
            x = x * 10u + (uint32_t)(v[i] - '0');
        }
        s->exit_at = x;
    } else {
        s->bad++;
    }
}

static void parse_line(char *line, settings *s)
{
    assert(line != NULL && s != NULL);
    char *eq = strchr(line, '=');
    if (eq == NULL || line[0] == '#') {
        if (line[0] != '#' && line[0] != '\0') {
            s->bad++;
        }
        return;
    }
    *eq = '\0';
    set_pick(line, eq + 1, (uint32_t)strlen(eq + 1), s);
}

static void read_settings(settings *s)
{
    char text[CTRL_CAP];
    assert(s != NULL);
    memset(s, 0, sizeof *s);
    FILE *f = fopen("sdmc:/camnfc/control.txt", "r");
    if (f == NULL) {
        return;
    }
    size_t n = fread(text, 1, sizeof text - 1u, f);
    (void)fclose(f);
    text[n] = '\0';
    char *line = text;
    for (uint32_t guard = 0; guard < 64u && *line != '\0'; guard++) {
        char *end = strchr(line, '\n');
        if (end != NULL) {
            *end = '\0';
        }
        size_t len = strlen(line);
        if (len > 0 && line[len - 1u] == '\r') {
            line[len - 1u] = '\0';
        }
        parse_line(line, s);
        if (end == NULL) {
            break;
        }
        line = end + 1;
    }
}

// ---- camera ----

typedef struct {
    uint32_t select, port, w, h, bytes_img, max_bytes;
} cam_geo;

static Result cam_setup(const settings *s, cam_geo *g)
{
    static const s16 k_w[3] = {400, 256, 160};
    static const s16 k_h[3] = {240, 192, 120};
    static const CAMU_Size k_size[3] = {SIZE_CTR_TOP_LCD, SIZE_DS_LCD, SIZE_QQVGA};
    assert(s != NULL && g != NULL && s->size < 3u && s->cam < 3u);
    g->select = (s->cam == 0u) ? SELECT_OUT1 : (s->cam == 1u) ? SELECT_IN1 : SELECT_OUT2;
    g->port = (s->cam == 2u) ? PORT_CAM2 : PORT_CAM1;
    g->w = (uint32_t)k_w[s->size];
    g->h = (uint32_t)k_h[s->size];
    g->bytes_img = g->w * g->h * 2u;
    const CAMU_OutputFormat fmt = s->yuv ? OUTPUT_YUV_422 : OUTPUT_RGB_565;
    const CAMU_Context ctx = s->ctx_b ? CONTEXT_B : CONTEXT_A;
    if (s->ctx_b) {
        note("size_a", CAMU_SetSize(g->select, SIZE_QQVGA, CONTEXT_A));    // A is another size, B is the one we ask for
        note("fmt_a", CAMU_SetOutputFormat(g->select, fmt, CONTEXT_A));
    }
    note("size", CAMU_SetSize(g->select, k_size[s->size], ctx));
    note("fmt", CAMU_SetOutputFormat(g->select, fmt, ctx));
    if (s->flip_none) {
        note("flip", CAMU_FlipImage(g->select, FLIP_NONE, ctx));
    }
    if (s->ctx_b) {
        note("switch", CAMU_SwitchContext(g->select, CONTEXT_B));
    }
    note("trim", CAMU_SetTrimming(g->port, false));
    u32 maxb = 0;
    note("maxbytes", CAMU_GetMaxBytes(&maxb, (s16)g->w, (s16)g->h));
    g->max_bytes = maxb;
    note("xferbytes", CAMU_SetTransferBytes(g->port, maxb, (s16)g->w, (s16)g->h));
    note("activate", CAMU_Activate(g->select));
    note("clear", CAMU_ClearBuffer(g->port));
    return CAMU_StartCapture(g->port);
}

static void draw_top(const cam_geo *g, const settings *s)
{
    assert(g != NULL && s != NULL);
    if (s->yuv || g->w > 400u || g->h > 240u) {
        return;
    }
    uint16_t *fb = (uint16_t *)gfxGetFramebuffer(GFX_TOP, GFX_LEFT, NULL, NULL);
    for (uint32_t y = 0; y < g->h; y++) {
        for (uint32_t x = 0; x < g->w; x++) {
            fb[x * 240u + (239u - y)] = g_buf[y * g->w + x];
        }
    }
}

static void cam_one(const cam_geo *g, const settings *s)
{
    Handle ev = 0;
    assert(g != NULL && s != NULL);
    Result rc = CAMU_SetReceiving(&ev, g_buf, g->port, g->bytes_img, (s16)g->max_bytes);
    g_camnfc.wait_rc = (uint32_t)rc;
    if (R_FAILED(rc)) {
        note("recv", rc);
        svcSleepThread(16000000);
        return;
    }
    g_camnfc.waiting = 1;
    rc = svcWaitSynchronization(ev, WAIT_NS);
    g_camnfc.waiting = 0;
    g_camnfc.wait_rc = (uint32_t)rc;
    (void)svcCloseHandle(ev);
    if (R_FAILED(rc)) {
        note("wait", rc);
        return;
    }
    g_camnfc.count++;
    g_camnfc.last_bytes = g->bytes_img;
    g_camnfc.last_crc = crc32_of(g_buf, g->bytes_img);
    g_camnfc.corner[0] = g_buf[0];
    g_camnfc.corner[1] = g_buf[g->w - 1u];
    g_camnfc.corner[2] = g_buf[(g->h - 1u) * g->w];
    g_camnfc.corner[3] = g_buf[g->h * g->w - 1u];
    if (g_log != NULL) {
        (void)fprintf(g_log, "cap %lu bytes %lu crc %08lX c %04lX %04lX %04lX %04lX\n", (unsigned long)g_camnfc.count,
                      (unsigned long)g->bytes_img, (unsigned long)g_camnfc.last_crc, (unsigned long)g_camnfc.corner[0],
                      (unsigned long)g_camnfc.corner[1], (unsigned long)g_camnfc.corner[2],
                      (unsigned long)g_camnfc.corner[3]);
        (void)fflush(g_log);
    }
    draw_top(g, s);
    gfxFlushBuffers();
    gfxSwapBuffers();
}

static void camera_loop(const settings *s)
{
    cam_geo g;
    assert(s != NULL);
    note("start", cam_setup(s, &g));
    while (aptMainLoop()) {
        if (s->exit_at != 0u && g_camnfc.count >= s->exit_at) {
            break;
        }
        cam_one(&g, s);
    }
    (void)CAMU_StopCapture(g.port);
    (void)CAMU_Activate(SELECT_NONE);
}

// ---- NFC ----

static void nfc_tag_step(const settings *s)
{
    NFC_TagInfo info;
    NFC_AmiiboSettings sets;
    NFC_AmiiboConfig conf;
    uint8_t app[APP_BYTES];
    assert(s != NULL);
    note("load", nfcLoadAmiiboData());
    note("taginfo", nfcGetTagInfo(&info));
    note("settings", nfcGetAmiiboSettings(&sets));
    note("config", nfcGetAmiiboConfig(&conf));
    logf_line("serial", info.id_offset_size, ((uint32_t)info.id[0] << 24) | ((uint32_t)info.id[1] << 16) | ((uint32_t)info.id[2] << 8) | info.id[3]);
    logf_line("flags", sets.flags, conf.write_counter);
    if (R_FAILED(nfcOpenAppData(APP_ID))) {
        memset(app, 0xD8, sizeof app);
        note("initapp", nfcInitializeWriteAppData(APP_ID, app, sizeof app));
        note("openapp", nfcOpenAppData(APP_ID));
    }
    if (s->write) {
        memset(app, 0xD8, sizeof app);
        note("readapp", nfcReadAppData(app, sizeof app));
        note("writeapp", nfcWriteAppData(app, sizeof app, &info));
        note("update", nfcUpdateStoredAmiiboData());
        g_camnfc.nfc_writes++;
    } else {
        note("readapp", nfcReadAppData(app, sizeof app));
    }
    logf_line("appcrc", crc32_of(app, sizeof app), 0);
}

static void nfc_loop(const settings *s)
{
    assert(s != NULL);
    note("scan", nfcStartScanning(NFC_STARTSCAN_DEFAULTINPUT));
    g_camnfc.nfc_scans = 1;
    uint32_t last = 99;
    for (uint32_t i = 0; i < NFC_LOOP_CAP && aptMainLoop(); i++) {
        NFC_TagState st = NFC_TagState_Uninitialized;
        gspWaitForVBlank();
        Result rc = nfcGetTagState(&st);
        g_camnfc.nfc_state = (uint32_t)st;
        if (R_FAILED(rc) || (uint32_t)st == last) {
            continue;
        }
        last = (uint32_t)st;
        logf_line("state", (uint32_t)st, i);
        if (st == NFC_TagState_InRange) {
            nfc_tag_step(s);
            if (s->exit_at != 0u) {
                break;
            }
        } else if (st == NFC_TagState_OutOfRange && s->again) {
            note("reset", nfcResetTagScanState());
            g_camnfc.nfc_scans++;
            last = 99;
        }
    }
}

int main(void)
{
    settings s;
    gfxInitDefault();
    gfxSetScreenFormat(GFX_TOP, GSP_RGB565_OES);
    (void)mkdir("sdmc:/camnfc", 0777);
    g_camnfc.magic = CAMNFC_MAGIC;
    g_camnfc.version = CAMNFC_VERSION;
    read_settings(&s);
    g_log = fopen("sdmc:/camnfc/log.txt", "w");      // opened once and kept open (a new file may not open after a restore)
    g_camnfc.mode = s.mode;
    logf_line("start", s.mode, s.bad);
    if (s.mode != MODE_CAMERA) {
        g_camnfc.nfc_init_rc = (uint32_t)nfcInit(NFC_OpType_NFCTag);
        logf_line("nfcInit", 0, g_camnfc.nfc_init_rc);
    }
    if (s.mode != MODE_NFC) {
        g_camnfc.cam_init_rc = (uint32_t)camInit();
        logf_line("camInit", 0, g_camnfc.cam_init_rc);
    }
    if (s.mode == MODE_NFC) {
        nfc_loop(&s);
    } else if (R_SUCCEEDED((Result)g_camnfc.cam_init_rc)) {
        camera_loop(&s);
    }
    logf_line("end", g_camnfc.count, 0);
    if (s.mode != MODE_CAMERA) {
        nfcExit();
    }
    if (s.mode != MODE_NFC) {
        camExit();
    }
    if (g_log != NULL) {
        (void)fclose(g_log);
    }
    gfxExit();
    return 0;
}
