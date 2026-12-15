/* test_mic.c: the microphone feed and its pacing (ABI 9, laz-1114), with the frame count injected: no clock, no core.
 * due(n) is exact, a read returns min(num, due - delivered), the cursor restarts on every sampling start, a feed
 * replace frees the old block (live bytes), and the 8 MiB cap is enforced. */
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

#include "azh_pure.h"
#include "test_main.h"

static void ramp(uint8_t *b, size_t samples)
{
    size_t i;

    for (i = 0; i < samples; i++) {
        b[2u * i] = (uint8_t)(i & 0xffu);               /* little endian: sample i is i mod 65536 */
        b[2u * i + 1u] = (uint8_t)((i >> 8) & 0xffu);
    }
}

static void tick_n(azh_mic *m, int64_t n)
{
    int64_t i;

    for (i = 0; i < n; i++) {
        azh__mic_tick(m);
    }
}

static void test_due(void)
{
    check(azh__mic_due(0) == 0, "due(0) is 0");
    check(azh__mic_due(1) == 802, "due(1) is 802 (802.257 per frame)");
    check(azh__mic_due(16756991) == 13443408000LL, "due over one reduced period is exactly 13443408000");
    check(azh__mic_due(60) == 48135 && azh__mic_due(600) == 481354, "due(60) and due(600) from the exact ratio");
    check(azh__mic_due(100000000LL) == 80225668200LL, "due(1e8) is exact (no int64 overflow of n * 48000 * 4481136)");
    check(azh__mic_due(100000001LL) - azh__mic_due(100000000LL) == 802, "due keeps growing past 1e8");
    check(azh__mic_due(1000000000000LL) == 802256682002156LL, "due(1e12) is exact too");
}

static void test_read(void)
{
    azh_mic m;
    uint8_t *feed = (uint8_t *)malloc(2u * 4000u);
    int16_t out[4000];
    int n;
    int64_t delivered;
    int64_t due;
    int32_t state;
    int64_t bytes;

    memset(&m, 0, sizeof m);
    check(feed != NULL, "alloc");
    if (feed == NULL) {
        return;
    }
    ramp(feed, 4000u);
    check(azh__mic_set(&m, feed, 8000u) == AZH_OK, "a 4000-sample feed loads");
    check(azh__mic_read(&m, out, 10) == -1, "read before sampling is -1");
    azh__mic_state(&m, 1);
    check(azh__mic_read(&m, out, 10) == 0, "no frame yet: nothing due, 0 samples");
    tick_n(&m, 1);
    n = azh__mic_read(&m, out, 2000);
    check(n == 802, "read(2000) after 1 frame is due(1) - 0 = 802, got %d", n);
    check(out[0] == 0 && out[1] == 1 && out[801] == 801, "samples arrive in order from sample 0");
    n = azh__mic_read(&m, out, 2000);
    check(n == 0, "a second read in the same frame is 0, got %d", n);
    tick_n(&m, 1);
    n = azh__mic_read(&m, out, 5);
    check(n == 5 && out[0] == 802 && out[4] == 806, "a short read takes 5 of the 803 due, in order");
    azh__mic_info(&m, &delivered, &due, &state, &bytes);
    check(delivered == 807 && due == 1604 && state == 1 && bytes == 8000, "info: delivered 807, due 1604, state 1, bytes 8000");
    tick_n(&m, 5);
    n = azh__mic_read(&m, out, 4000);
    check(n == 4000 && azh__mic_due(7) == 5615, "read(4000) after 7 frames: due 5615 - 807 = 4808 is above the request, got %d", n);
    n = azh__mic_read(&m, out, 4000);
    check(n == 5615 - 807 - 4000, "the next read takes the rest, due(7) - delivered = 808, got %d", n);
    check(azh__mic_read(&m, out, 4000) == 0, "and then nothing is due");
    azh__mic_state(&m, 0);
    azh__mic_tick(&m);
    check(m.frames == 7, "a tick while not sampling does not count");
    azh__mic_free(&m);
    free(feed);
}

static void test_end_of_feed(void)
{
    azh_mic m;
    uint8_t feed[40];
    int16_t out[2000];
    int n;

    memset(&m, 0, sizeof m);
    ramp(feed, 20u);
    check(azh__mic_set(&m, feed, 40u) == AZH_OK, "a 20-sample feed loads");
    azh__mic_state(&m, 1);
    tick_n(&m, 1);
    n = azh__mic_read(&m, out, 2000);
    check(n == 802, "the read is still due-limited past the end of the feed, got %d", n);
    check(out[19] == 19 && out[20] == 0 && out[801] == 0, "zeros after the feed's last sample");
    azh__mic_free(&m);
    check(azh__mic_set(&m, NULL, 0u) == AZH_OK, "an empty feed (silence) loads");
    azh__mic_state(&m, 1);
    tick_n(&m, 1);
    check(azh__mic_read(&m, out, 100) == 100 && out[0] == 0 && out[99] == 0, "silence reads zeros");
    azh__mic_free(&m);
}

static void test_cursor(void)
{
    azh_mic m;
    uint8_t feed[2000];
    int16_t out[100];

    memset(&m, 0, sizeof m);
    ramp(feed, 1000u);
    check(azh__mic_set(&m, feed, 2000u) == AZH_OK, "feed");
    azh__mic_state(&m, 1);
    tick_n(&m, 1);
    check(azh__mic_read(&m, out, 100) == 100 && out[99] == 99, "first 100 samples");
    azh__mic_state(&m, 0);
    azh__mic_state(&m, 1);
    check(m.delivered == 0 && m.frames == 0, "set_mic_state(true) zeroes the cursor and the due count");
    tick_n(&m, 1);
    check(azh__mic_read(&m, out, 100) == 100 && out[0] == 0 && out[99] == 99, "the feed restarts at sample 0");
    azh__mic_state(&m, 1);
    check(m.delivered == 0 && m.frames == 0, "a second state true while on also restarts (a reopen)");
    tick_n(&m, 2);
    azh__mic_rewind(&m);
    check(m.delivered == 0 && m.frames == 0 && m.sampling == 1, "rewind: cursor 0, sampling unchanged");
    tick_n(&m, 1);
    check(azh__mic_set(&m, feed, 2000u) == AZH_OK && m.frames == 0 && m.delivered == 0, "a feed swap zeroes the cursor");
    azh__mic_free(&m);
}

static void test_no_clock(void)
{
    azh_mic m;
    uint8_t feed[2000];
    int16_t out[2000];
    struct timespec ts = { 0, 5000000L };      /* 5 ms: a pacer on a clock would have moved */
    int n;

    memset(&m, 0, sizeof m);
    ramp(feed, 1000u);
    check(azh__mic_set(&m, feed, 2000u) == AZH_OK, "feed");
    azh__mic_state(&m, 1);
    tick_n(&m, 3);
    (void)nanosleep(&ts, NULL);
    n = azh__mic_read(&m, out, 2000);
    check(n == 2000 && azh__mic_due(3) == 2406, "3 frames: due(3) is 2406, the 2000-sample request is the limit, got %d", n);
    n = azh__mic_read(&m, out, 2000);
    check(n == 406, "the rest of the 2406 due: 406 more, got %d", n);
    azh__mic_free(&m);
    memset(&m, 0, sizeof m);
    azh__mic_state(&m, 1);
    check(azh__mic_read(&m, out, 10) == 0, "frames not advanced and time passed: still nothing due");
    (void)nanosleep(&ts, NULL);
    check(azh__mic_read(&m, out, 10) == 0, "a wall-clock pacer would have returned samples here");
}

static void test_leak_and_cap(void)
{
    azh_mic m;
    uint8_t *big;
    int i;

    memset(&m, 0, sizeof m);
    big = (uint8_t *)calloc(1u, (size_t)AZH_MIC_MAX_BYTES + 4u);
    check(big != NULL, "alloc");
    if (big == NULL) {
        return;
    }
    for (i = 0; i < 100; i++) {
        check(azh__mic_set(&m, big, 1000u + 2u * (size_t)i) == AZH_OK, "replace %d", i);
        if (m.live != (int64_t)(1000 + 2 * i)) {
            check(0, "live bytes %lld after replace %d, expected %d", (long long)m.live, i, 1000 + 2 * i);
            break;
        }
    }
    azh__mic_free(&m);
    check(m.live == 0 && m.buf == NULL && m.len == 0, "live bytes are 0 after 100 feed/replace cycles and a close");
    check(azh__mic_set(&m, big, AZH_MIC_MAX_BYTES) == AZH_OK && m.live == (int64_t)AZH_MIC_MAX_BYTES, "exactly 8 MiB is accepted");
    check(azh__mic_set(&m, big, AZH_MIC_MAX_BYTES + 2u) == AZH_E_ARG, "8 MiB + 2 is refused");
    check(azh__mic_set(&m, big, AZH_MIC_MAX_BYTES + 1u) == AZH_E_ARG, "8 MiB + 1 is refused");
    check(m.live == (int64_t)AZH_MIC_MAX_BYTES, "a refused feed keeps the old one (live unchanged)");
    check(azh__mic_set(&m, big, 3u) == AZH_E_ARG, "an odd size is refused");
    check(azh__mic_set(&m, NULL, 4u) == AZH_E_ARG, "NULL data with a size is refused");
    azh__mic_free(&m);
    check(m.live == 0, "all freed");
    free(big);
}

void test_mic(void)
{
    test_due();
    test_read();
    test_end_of_feed();
    test_cursor();
    test_no_clock();
    test_leak_and_cap();
}
