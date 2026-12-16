/* mic_gate.c: the L2 emulator gate of laz-1114, a small driver over libazhost (run from the repo root; needs our core and
 * build/testapp.3dsx). Usage: mic_gate APP CORE WORKDIR SCENARIO [FEED.raw]. It writes the test app's control file
 * (mic=1), applies the default and lazpy profiles plus citra_input_type=frontend, and prints one "key value" line per fact
 * for tests/python/test_p12_mic_host.py. Scenarios: ramp (300 frames), nofeed (100 frames, no azh_mic_feed),
 * loads (save at 150, file load, raw-state load, reset).
 * The app's mic buffer is found by its ramp (0,1,2,4,5,7,...) in the app heap, then read with azh_read each frame. */
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>

#include "azh_pure.h"

#define BUF_BYTES 0x30000u
#define RING_LIMIT 96000        /* samples: below the (BUF_BYTES - 4) / 2 = 98302 the written count tops out at */
#define HEAP_LO 0x08000000u
#define HEAP_HI 0x0c000000u

static int cb_opt(const char *key, const char *value, void *ud)
{
    (void)ud;
    return azh_set_option(key, value);
}

static int die(const char *what, int rc)
{
    fprintf(stderr, "mic_gate: %s failed (%d): %s\n", what, rc, azh_error());
    return 1;
}

static int write_control(const char *work)
{
    char dir[1024];
    FILE *f;

    /* the caller (tests/python/test_p12_mic_host.py) makes WORKDIR/sys/Azahar/sdmc/testapp: no shell, so it runs on Windows */
    (void)snprintf(dir, sizeof dir, "%s/sys/Azahar/sdmc/testapp/control.txt", work);
    f = fopen(dir, "w");
    if (f == NULL) {
        return -1;
    }
    (void)fputs("mic=1\n", f);
    return fclose(f);
}

static int open_boot(const char *app, const char *core, const char *work, const char *feed, int do_feed)
{
    char sys[1024];
    char log[1024];
    char map[1024];
    char err[160];
    int line = 0;
    int rc;

    (void)snprintf(sys, sizeof sys, "%s/sys", work);
    (void)snprintf(log, sizeof log, "%s/host.log", work);
    (void)snprintf(map, sizeof map, "%s/host.map", work);
    /* a gate built against an older header passes a short azh_batch and the host's assert fires (p13 fx: build/mic-gate from
     * ABI 9 under an ABI 10 library): refuse by name instead */
    {
        azh_layout lay;

        if (azh_abi_layout(&lay) != AZH_OK || lay.size_batch != sizeof(azh_batch) || lay.size_result != sizeof(azh_result)) {
            fprintf(stderr, "mic_gate: built against another ABI than libazhost (batch %zu vs %u): run make build/mic-gate\n",
                    sizeof(azh_batch), (unsigned)lay.size_batch);
            return 1;
        }
    }
    rc = azh_open(core, sys, log, map);
    if (rc != AZH_OK) {
        return die("azh_open", rc);
    }
    rc = azh__profile_parse("core/options-lazpy.txt", cb_opt, NULL, &line, err, sizeof err);
    if (rc == AZH_OK) {
        rc = azh__profile_parse("host/options-default.txt", cb_opt, NULL, &line, err, sizeof err);
    }
    if (rc == AZH_OK) {
        rc = azh_set_option("citra_input_type", "frontend");
    }
    if (rc != AZH_OK) {
        return die("options", rc);
    }
    if (do_feed != 0 && (rc = azh_mic_feed(feed)) != AZH_OK) {
        return die("azh_mic_feed", rc);
    }
    rc = azh_boot(app, NULL);
    return rc != AZH_OK ? die("azh_boot", rc) : 0;
}

static int run_frames(int32_t n)
{
    azh_batch b;
    azh_result r;
    int rc;

    memset(&b, 0, sizeof b);
    b.frames = n;
    rc = azh_run(NULL, 0, &b, &r);
    return rc != AZH_OK ? die("azh_run", rc) : 0;
}

/* the mic buffer's guest address: the 4096-aligned page whose first samples are the ramp 0,1,2,4,5,7,8,10 (0 when not yet there) */
static uint32_t find_buf(void)
{
    static const int16_t head[8] = { 0, 1, 2, 4, 5, 7, 8, 10 };
    static uint8_t page[4096];
    uint32_t a;

    for (a = HEAP_LO; a < HEAP_HI; a += 4096u) {
        const int16_t *s = (const int16_t *)(const void *)page;

        if (azh_read(a, 4096u, page) != AZH_OK) {
            continue;
        }
        if (memcmp(s, head, sizeof head) == 0) {
            return a;
        }
    }
    return 0;
}

static uint8_t g_buf[BUF_BYTES];

/* samples written so far (the last non-zero sample's index + 1; the first ramp sample is 0, one off at most) */
static int64_t written(uint32_t base)
{
    const int16_t *s = (const int16_t *)(const void *)g_buf;
    int64_t i;

    if (azh_read(base, BUF_BYTES - 4u, g_buf) != AZH_OK) {
        return -1;
    }
    for (i = (BUF_BYTES - 4u) / 2 - 1; i >= 0; i--) {
        if (s[i] != 0) {
            return i + 1;
        }
    }
    return 0;
}

static void info(const char *tag)
{
    int64_t d = 0;
    int64_t due = 0;
    int64_t bytes = 0;
    int32_t st = 0;

    (void)azh_mic_info(&d, &due, &st, &bytes);
    printf("%s delivered=%lld due=%lld state=%d bytes=%lld\n", tag, (long long)d, (long long)due, (int)st, (long long)bytes);
}

/* per-frame written counts and the in-chunk step statistics of the written ramp */
static int scenario_ramp(void)
{
    uint32_t base;
    int64_t prev = 0;
    int64_t w;
    int f;
    int64_t sum = 0;
    int64_t counted = 0;
    int64_t at170 = 0;
    int64_t steps = 0;
    int64_t step_sum = 0;
    int64_t wraps = 0;
    int64_t i;
    const int16_t *s = (const int16_t *)(const void *)g_buf;
    unsigned long h = 5381ul;

    if (run_frames(25) != 0 || (base = find_buf()) == 0u) {
        return die("find the mic buffer", -1);
    }
    printf("buf 0x%x\n", (unsigned)base);
    prev = written(base);
    for (f = 26; f <= 300; f++) {
        if (run_frames(1) != 0 || (w = written(base)) < 0) {
            return 1;
        }
        printf("frame %d written %lld\n", f, (long long)w);
        /* the rate is the slope over frames 61 to 170, as USING 12c states it: a core that feeds 546 samples a frame wraps
         * the 98302 sample buffer by about frame 205, and a wrapped offset is no count (p13 fx); lazpy.3's 87 never nears it */
        if (f > 60 && f <= 170 && w < RING_LIMIT) {
            sum += w - prev;
            counted++;
        }
        prev = w;
        if (f == 170) {     /* the ramp as it stood before the ring wrapped: g_buf still holds frame 170's read */
            at170 = w;
            for (i = 1; i < at170; i++) {
                int d = (int)s[i] - (int)s[i - 1];

                if (d < 0) {
                    d += 32768;
                }
                if (d >= 0 && d < 10) {
                    steps++;
                    step_sum += d;
                } else {
                    wraps++;
                }
                h = h * 33ul + (unsigned long)(uint16_t)s[i];
            }
            printf("steps %lld mean_step_x1000 %lld jumps %lld hash %lu\n", (long long)steps, (long long)(step_sum * 1000 / (steps > 0 ? steps : 1)),
                   (long long)wraps, h);
        }
    }
    printf("mean_per_frame_x1000 %lld\n", (long long)(sum * 1000 / (counted > 0 ? counted : 1)));
    info("final");
    return 0;
}

/* after a load, new samples start at the saved write offset: they must restart at ramp sample 0 */
static int check_restart(const char *tag, uint32_t base, uint32_t off_bytes)
{
    static uint8_t b[BUF_BYTES];
    const int16_t *s = (const int16_t *)(const void *)b;
    int64_t at = off_bytes / 2;
    int f;
    int ok = 0;

    for (f = 0; f < 40 && ok == 0; f++) {
        if (run_frames(1) != 0 || azh_read(base, BUF_BYTES - 4u, b) != AZH_OK) {
            return 1;
        }
        if (at + 8 < (int64_t)(BUF_BYTES - 4u) / 2 && s[at + 1] == 1 && s[at + 2] == 2 && s[at + 3] == 4) {
            ok = 1;
        }
    }
    printf("%s restarted_at_zero %d after_frames %d\n", tag, ok, f);
    return 0;
}

static uint32_t guest_off(uint32_t base)
{
    uint32_t off = 0;

    (void)azh_read(base + BUF_BYTES - 4u, 4u, &off);
    return off;
}

static int scenario_loads(const char *work)
{
    uint32_t base;
    char path[1024];
    void *raw = NULL;
    size_t raw_len = 0;
    int32_t k = 0;
    int rc;

    if (run_frames(150) != 0 || (base = find_buf()) == 0u) {
        return die("find the mic buffer", -1);
    }
    info("before_save");
    (void)snprintf(path, sizeof path, "%s/f.state", work);
    rc = azh_save_state(path, &k);
    rc = rc == AZH_OK ? azh_state_mem_save(&raw, &raw_len, &k) : rc;
    if (rc != AZH_OK) {
        return die("save", rc);
    }
    if (run_frames(40) != 0) {
        return 1;
    }
    info("before_file_load");
    if ((rc = azh_load_state(path)) != AZH_OK) {
        return die("azh_load_state", rc);
    }
    info("after_file_load");
    if (check_restart("file_load", base, guest_off(base)) != 0) {
        return 1;
    }
    if (run_frames(40) != 0 || (rc = azh_state_mem_load(raw, raw_len)) != AZH_OK) {
        return rc != AZH_OK ? die("azh_state_mem_load", rc) : 1;
    }
    info("after_raw_load");
    if (check_restart("raw_load", base, guest_off(base)) != 0) {
        return 1;
    }
    azh_state_mem_free(raw);
    return 0;
}

int main(int argc, char **argv)
{
    int rc;
    int fed;

    if (argc < 5) {
        fprintf(stderr, "usage: mic_gate APP CORE WORKDIR ramp|nofeed|loads [FEED.raw]\n");
        return 2;
    }
    if (write_control(argv[3]) != 0) {
        return die("control file", -1);
    }
    fed = strcmp(argv[4], "nofeed") != 0;
    if (open_boot(argv[1], argv[2], argv[3], argc > 5 ? argv[5] : NULL, fed) != 0) {
        return 1;
    }
    if (strcmp(argv[4], "ramp") == 0) {
        rc = scenario_ramp();
    } else if (strcmp(argv[4], "loads") == 0) {
        rc = scenario_loads(argv[3]);
    } else {
        rc = run_frames(100);
        info("nofeed");
        printf("nofeed_written %lld\n", (long long)(find_buf() == 0u ? 0 : 1));
    }
    (void)azh_close();
    return rc;
}
