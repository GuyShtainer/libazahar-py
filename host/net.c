/* net.c (ABI 11, core lazpy.5): the four local-wireless calls and the batch's packet buffer. Four exports of the core
 * (lazpy_net_enable, lazpy_net_take, lazpy_net_put, lazpy_net_state). The core keeps the packets an app sends in an outbox; after
 * every finished frame the host empties it into the batch buffer behind an i32 frame, and azh_net_take hands the lot over. The pure
 * parts (the packet check, the append) are in netframe.c. Everything runs on the thread that calls retro_run, between frames.
 * Order of checks: booted, the exports, (enable and put only) no open frame, then the call's own state and arguments, then the
 * core. Plan: docs/plans/phase-16-b.md 4.2. */
#include <assert.h>
#ifdef _WIN32
#include "plat/win_compat.h"
#else
#include <dlfcn.h>
#endif
#include <stdint.h>
#include <stdlib.h>
#include <string.h>

#include "azh_internal.h"
#include "azh_pure.h"

/* function-pointer exception (4): the core's exports have the patch's C signatures */
typedef int (*net_enable_fn)(const uint8_t *mac);
typedef int (*net_take_fn)(uint8_t *buf, uint32_t cap, uint32_t *len);
typedef int (*net_put_fn)(const uint8_t *buf, uint32_t len);
typedef int (*net_state_fn)(uint32_t out[4]);

static net_enable_fn core_enable;
static net_take_fn core_take;
static net_put_fn core_put;
static net_state_fn core_state;
static int bound;                               /* all four exports are there */

static int enabled;                             /* azh_net_enable switched wireless on for this copy */
static uint8_t *batch_buf;                      /* AZH_NET_BATCH_BYTES: [i32 frame][packet] ... for the last batch */
static int32_t batch_len;
static uint8_t *scratch;                        /* AZH_NET_FRAME_BYTES + one packet: one frame's take from the core */

static void *sym(void *handle, const char *name)
{
    assert(handle != NULL && name != NULL);
    return dlsym(handle, name);
}

static void release(void)
{
    free(batch_buf);
    free(scratch);
    batch_buf = NULL;
    scratch = NULL;
    batch_len = 0;
    enabled = 0;
}

int azh__net_bind(void *core_handle)
{
    void *a;
    void *b;
    void *c;
    void *d;
    int have;

    assert(core_handle != NULL);
    a = sym(core_handle, "lazpy_net_enable");
    b = sym(core_handle, "lazpy_net_take");
    c = sym(core_handle, "lazpy_net_put");
    d = sym(core_handle, "lazpy_net_state");
    core_enable = NULL;
    core_take = NULL;
    core_put = NULL;
    core_state = NULL;
    bound = 0;
    release();
    have = (a != NULL) + (b != NULL) + (c != NULL) + (d != NULL);
    if (have == 0) {
        return 0;
    }
    if (have != 4) {
        return -1;
    }
    memcpy(&core_enable, &a, sizeof a);         /* dlsym gives void *; the cast of a data pointer to a function pointer */
    memcpy(&core_take, &b, sizeof b);
    memcpy(&core_put, &c, sizeof c);
    memcpy(&core_state, &d, sizeof d);
    bound = 1;
    return 1;
}

/* booted, then the exports, then (when asked) no open frame */
static int gate(const char *who, int refuse_open_frame)
{
    assert(who != NULL);
    if (azh_g.phase != AZH_PH_BOOTED) {
        return azh_fail(AZH_E_ORDER, "%s: needs a successful azh_boot", who);
    }
    if (bound == 0) {
        azh_log(AZH_LOG_WARN, "%s: core %s %s lacks the local wireless exports", who, azh_g.core_name, azh_g.core_version);
        return azh_fail(AZH_E_NEEDS_LAZPY_CORE, "%s", AZH_NET_MSG);
    }
    if (refuse_open_frame != 0 && azh__dbg_midframe() != 0) {
        return azh_fail(AZH_E_ORDER, "%s", AZH_FRAME_OPEN_MSG);
    }
    return AZH_OK;
}

static int enable_on(const uint8_t *mac)
{
    int crc;

    assert(mac != NULL);
    crc = core_enable(mac);
    if (crc == -2) {
        return azh_fail(AZH_E_ORDER, "the app already has local wireless open: join before the app opens it");
    }
    if (crc != 0) {
        return azh_fail(AZH_E_ORDER, "azh_net_enable: the core is not running (code %d)", crc);
    }
    if (batch_buf == NULL) {
        batch_buf = (uint8_t *)malloc((size_t)AZH_NET_BATCH_BYTES);
    }
    if (scratch == NULL) {
        scratch = (uint8_t *)malloc((size_t)AZH_NET_FRAME_BYTES + (size_t)AZH_NET_HDR + (size_t)AZH_NET_MAX_DATA);
    }
    if (batch_buf == NULL || scratch == NULL) {
        (void)core_enable(NULL);
        release();
        return azh_fail(AZH_E_NOMEM, "azh_net_enable: no memory for the wireless buffers");
    }
    batch_len = 0;
    enabled = 1;
    return AZH_OK;
}

int azh_net_enable(const uint8_t *mac)
{
    int rc = gate("azh_net_enable", mac != NULL ? 1 : 0);

    if (rc != AZH_OK) {
        return rc;
    }
    if (mac == NULL) {
        (void)core_enable(NULL);                /* off is always accepted: the answer says only whether it was open */
        release();
        return AZH_OK;
    }
    return enable_on(mac);
}

int azh_net_put(const uint8_t *buf, int32_t len)
{
    char err[160];
    int32_t n = 0;
    int32_t at = 0;
    int32_t i;
    int rc = gate("azh_net_put", 1);

    if (rc != AZH_OK) {
        return rc;
    }
    if (enabled == 0) {
        return azh_fail(AZH_E_ORDER, "%s", AZH_NET_OFF_MSG);
    }
    if (azh__net_check(buf, len, &n, err, sizeof err) != 0) {
        return azh_fail(AZH_E_ARG, "azh_net_put: %s", err);
    }
    for (i = 0; i < n; i++) {                   /* n packets, each one core call; the buffer was checked whole above */
        uint32_t total = (uint32_t)AZH_NET_HDR + ((uint32_t)buf[at] | ((uint32_t)buf[at + 1] << 8) |
                                                  ((uint32_t)buf[at + 2] << 16) | ((uint32_t)buf[at + 3] << 24));
        int crc = core_put(buf + at, total);

        if (crc != 0 && crc != 1) {
            return azh_fail(AZH_E_CORE, "azh_net_put: the core refused packet %d (code %d)", (int)i, crc);
        }
        at += (int32_t)total;                   /* core 1: nobody listening, the packet is dropped, still OK */
    }
    return AZH_OK;
}

int azh_net_take(uint8_t *buf, int32_t cap, int32_t *len)
{
    int rc = gate("azh_net_take", 0);

    if (rc != AZH_OK) {
        return rc;
    }
    if (len == NULL || cap < 0 || (buf == NULL && cap > 0)) {
        return azh_fail(AZH_E_ARG, "azh_net_take: len is required, cap is not negative and buf is required for cap above 0");
    }
    if (enabled == 0 || batch_len == 0) {
        *len = 0;
        return AZH_OK;
    }
    *len = batch_len;
    if (cap < batch_len) {
        return azh_fail(AZH_E_ARG, "azh_net_take: %d bytes are waiting and cap is %d; nothing was taken", (int)batch_len, (int)cap);
    }
    assert(buf != NULL && batch_buf != NULL);   /* cap >= batch_len > 0 */
    memcpy(buf, batch_buf, (size_t)batch_len);
    batch_len = 0;
    return AZH_OK;
}

int azh_net_state(int32_t out[4])
{
    uint32_t st[4] = { 0u, 0u, 0u, 0u };
    int crc;
    int rc = gate("azh_net_state", 0);
    int i;

    if (rc != AZH_OK) {
        return rc;
    }
    if (out == NULL) {
        return azh_fail(AZH_E_ARG, "azh_net_state: out is required");
    }
    crc = core_state(st);
    if (crc != 0) {
        return azh_fail(AZH_E_ORDER, "azh_net_state: the core is not running (code %d)", crc);
    }
    for (i = 0; i < 4; i++) {
        out[i] = (int32_t)st[i];
    }
    return AZH_OK;
}

int azh__net_on(void)
{
    return enabled;
}

void azh__net_batch_begin(void)
{
    batch_len = 0;
}

int azh__net_after_frame(int32_t i)
{
    const uint32_t cap = (uint32_t)AZH_NET_FRAME_BYTES + (uint32_t)AZH_NET_HDR + (uint32_t)AZH_NET_MAX_DATA;
    uint32_t got = 0u;
    int crc;
    int rc;

    if (enabled == 0) {
        return AZH_OK;
    }
    assert(scratch != NULL && batch_buf != NULL);
    crc = core_take(scratch, cap, &got);
    if (crc == -4) {
        return azh_fail(AZH_E_IO, "wireless: sent more than 512 packets or 1 MiB in frame %d", (int)i);
    }
    if (crc != 0) {
        return azh_fail(AZH_E_CORE, "wireless: the core's outbox could not be read in frame %d (code %d)", (int)i, crc);
    }
    if (got > cap) {                            /* the count is the core's word: never read past scratch on it */
        return azh_fail(AZH_E_CORE, "wireless: the core reported %u bytes in frame %d, the buffer holds %u", (unsigned)got,
                        (int)i, (unsigned)cap);
    }
    if (got == 0u) {
        return AZH_OK;
    }
    rc = azh__net_append(batch_buf, AZH_NET_BATCH_BYTES, &batch_len, i, scratch, (int32_t)got);
    if (rc == AZH_E_IO) {
        return azh_fail(AZH_E_IO, "wireless: more than 8 MiB in one batch by frame %d", (int)i);
    }
    if (rc != AZH_OK) {
        return azh_fail(AZH_E_CORE, "wireless: the core gave a bad packet in frame %d", (int)i);
    }
    return AZH_OK;
}

void azh__net_drop(void)
{
    release();
}
