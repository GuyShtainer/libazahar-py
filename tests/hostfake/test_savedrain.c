/* test_savedrain.c: host/state.c against a fake core (laz-1104, review F13): a raw-state save and a raw-state load each
 * drain exactly once, i.e. call retro_serialize_size once. The fake core counts the calls; the frame counters and the
 * log are stubbed. Built by `make test-host` as build/test-savedrain. */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

#include "azh_internal.h"
#include "azh_pure.h"
#include "controls.h"
#include "fake_compat.h"

azh_state azh_g;

static int failed, checks;
static int size_calls, ser_calls, unser_calls;
static int64_t frames, vblanks;

static void check(int ok, const char *what)
{
    checks++;
    if (ok == 0) {
        printf("FAIL %s\n", what);
        failed++;
    }
}

/* the fake core: serialize_size is the drain, and moves the vblank counter like the real one's drain would */
static size_t fake_size(void)
{
    size_calls++;
    vblanks += 2;
    return 16u;
}

static bool fake_serialize(void *buf, size_t len)
{
    ser_calls++;
    memset(buf, 0x5a, len);
    return true;
}

static bool fake_unserialize(const void *buf, size_t len)
{
    (void)buf;
    (void)len;
    unser_calls++;
    return true;
}

int azh_fail(int code, const char *fmt, ...)
{
    (void)fmt;
    return code;
}

void azh_log(int level, const char *fmt, ...)
{
    (void)level;
    (void)fmt;
}

void azh__events_drop(void)             /* ABI 11: the loads drop the camera / NFC event list */
{
}

int azh__net_on(void) { return 0; }                 /* ABI 11: wireless is never on in this test */
void azh__net_batch_begin(void) {}
int azh_net_enable(const uint8_t *mac) { (void)mac; return AZH_OK; }

int64_t azh__vblanks_total(void)
{
    return vblanks;
}

void azh__counters_get(int64_t *frame_total, int64_t *vblanks_total)
{
    *frame_total = frames;
    *vblanks_total = vblanks;
}

void azh__counters_set(int64_t frame_total, int64_t vblanks_total)
{
    frames = frame_total;
    vblanks = vblanks_total;
}

/* the file route and the frame loop are never reached by the raw calls */
int azh__clear_tree(const char *dir) { (void)dir; return AZH_E_IO; }
int azh__copy_tree(const char *src, const char *dst) { (void)src; (void)dst; return AZH_E_IO; }
int azh__run_one_frame(int64_t *run_ns) { (void)run_ns; return AZH_E_IO; }
int azh__sd_root(char *buf, size_t cap) { (void)buf; (void)cap; return AZH_E_IO; }
int azh__dbg_stopped(void) { return 0; }
void azh__pic_cut(void) {}                         /* ABI 20: a load cuts the picture count */
int azh__controls_drain(int *core_rc) { (void)core_rc; return 0; }    /* ABI 12: a core with no lazpy_drain */

int main(void)
{
    char app[FAKE_TMP_CAP];
    int fd;
    void *buf = NULL;
    size_t len = 0;
    int32_t k = -1;

    fake_tmp(app, sizeof app, "laz-savedrain-XXXXXX");
    fd = mkstemp(app);
    if (fd < 0 || write(fd, "app", 3) != 3) {
        printf("FAIL cannot make a temp app file\n");
        return 1;
    }
    close(fd);
    azh_g.phase = AZH_PH_BOOTED;
    azh_g.core.serialize_size = fake_size;
    azh_g.core.serialize = fake_serialize;
    azh_g.core.unserialize = fake_unserialize;
    azh__state_note_app(app);

    frames = 100;
    check(azh__state_mem_save(&buf, &len, &k) == AZH_OK, "the save succeeds on the fake core");
    check(size_calls == 1, "a raw save drains once (retro_serialize_size called exactly once)");
    check(ser_calls == 1, "a raw save serializes once");
    check(k == 2 && frames == 102, "k is the vblanks the one drain moved, and the frame counter follows it");

    size_calls = 0;
    check(azh__state_mem_load(buf, len) == AZH_OK, "the load succeeds on the fake core");
    check(size_calls == 1, "a raw load drains once");
    check(unser_calls == 1, "a raw load unserializes once");
    azh__state_mem_free(buf);
    (void)unlink(app);
    printf("test-savedrain: %d checks, %d failed\n", checks, failed);
    return failed == 0 ? 0 : 1;
}
