// SPDX-License-Identifier: GPL-3.0-or-later
// Tone test app: a stereo sine through libctru ndsp, started at frame 60: 440 Hz at amplitude 12000 on the left,
// 660 Hz at amplitude 6000 on the right, so a swapped or duplicated channel is visible. Logs once a second to
// sdmc:/tone/log.txt. Never exits on its own: the host stops it by frame count.
// With "voices=2" in sdmc:/tone/control.txt: channel 1 also plays 880 Hz from the same frame, and channel 0's volume
// goes to half at frame 150. Without the file nothing changes.
#include <3ds.h>
#include <math.h>
#include <stdio.h>
#include <string.h>
#include <sys/stat.h>

enum {
    START_FRAME = 60,
    RATE = 32728,
    BUF_SAMPLES = 4096,      // stereo frames per wave buffer (~125 ms)
    NBUF = 4,
    VOL_FRAME = 150,         // voices=2: channel 0's volume changes here, once
    CONTROL_BUF = 64,
};

static ndspWaveBuf g_wb[NBUF];
static s16 *g_pcm;
static double g_phase_l;
static double g_phase_r;
static unsigned g_queued;
static unsigned g_done;
static ndspWaveBuf g_wb2[NBUF];  // voices=2: channel 1
static s16 *g_pcm2;              // NULL unless voices=2
static double g_phase_2;

static void fill(int i)
{
    s16 *p = g_pcm + (size_t)i * BUF_SAMPLES * 2;
    const double step_l = 2.0 * M_PI * 440.0 / (double)RATE;
    const double step_r = 2.0 * M_PI * 660.0 / (double)RATE;
    for (int n = 0; n < BUF_SAMPLES; n++) {
        p[2 * n] = (s16)(sin(g_phase_l) * 12000.0);
        p[2 * n + 1] = (s16)(sin(g_phase_r) * 6000.0);
        g_phase_l += step_l;
        g_phase_r += step_r;
        if (g_phase_l > 2.0 * M_PI) {
            g_phase_l -= 2.0 * M_PI;
        }
        if (g_phase_r > 2.0 * M_PI) {
            g_phase_r -= 2.0 * M_PI;
        }
    }
    DSP_FlushDataCache(p, BUF_SAMPLES * 2 * sizeof(s16));
}

static void queue(int i)
{
    fill(i);
    g_wb[i].data_vaddr = g_pcm + (size_t)i * BUF_SAMPLES * 2;
    g_wb[i].nsamples = BUF_SAMPLES;
    g_wb[i].looping = false;
    g_wb[i].status = NDSP_WBUF_FREE;
    ndspChnWaveBufAdd(0, &g_wb[i]);
    g_queued++;
}

// voices=2: channel 1's buffer i, 880 Hz at amplitude 4000 on both sides.
static void queue2(int i)
{
    s16 *p = g_pcm2 + (size_t)i * BUF_SAMPLES * 2;
    const double step = 2.0 * M_PI * 880.0 / (double)RATE;
    for (int n = 0; n < BUF_SAMPLES; n++) {
        const s16 v = (s16)(sin(g_phase_2) * 4000.0);
        p[2 * n] = v;
        p[2 * n + 1] = v;
        g_phase_2 += step;
        if (g_phase_2 > 2.0 * M_PI) {
            g_phase_2 -= 2.0 * M_PI;
        }
    }
    DSP_FlushDataCache(p, BUF_SAMPLES * 2 * sizeof(s16));
    g_wb2[i].data_vaddr = p;
    g_wb2[i].nsamples = BUF_SAMPLES;
    g_wb2[i].looping = false;
    g_wb2[i].status = NDSP_WBUF_FREE;
    ndspChnWaveBufAdd(1, &g_wb2[i]);
}

// Set channel `id` up as stereo PCM16 at RATE with both sides at `volume`.
static void channel_init(int id, float volume)
{
    float mix[12];
    memset(mix, 0, sizeof mix);
    mix[0] = volume;
    mix[1] = volume;
    ndspChnReset(id);
    ndspChnSetInterp(id, NDSP_INTERP_LINEAR);
    ndspChnSetRate(id, (float)RATE);
    ndspChnSetFormat(id, NDSP_FORMAT_STEREO_PCM16);
    ndspChnSetMix(id, mix);
}

// Returns 1 when sdmc:/tone/control.txt has a line "voices=2".
static int wants_two_voices(void)
{
    char line[CONTROL_BUF];
    int two = 0;
    FILE *f = fopen("sdmc:/tone/control.txt", "r");
    if (f == NULL) {
        return 0;
    }
    for (int i = 0; i < CONTROL_BUF && !two && fgets(line, sizeof line, f) != NULL; i++) {
        line[strcspn(line, "\r\n")] = '\0';
        two = strcmp(line, "voices=2") == 0;
    }
    (void)fclose(f);  // read-only; nothing depends on the result
    return two;
}

static void log_volume(unsigned frame)
{
    FILE *f = fopen("sdmc:/tone/log.txt", "a");
    if (f == NULL) {
        return;
    }
    fprintf(f, "frame=%u voices=2 volume=0.5\n", frame);
    fclose(f);
}

static void logline(unsigned frame, int inited, Result rc)
{
    FILE *f = fopen("sdmc:/tone/log.txt", "a");
    if (f == NULL) {
        return;
    }
    fprintf(f, "frame=%u ndsp_started=%d ndspInit_rc=0x%08lX ok=%d queued=%u done=%u\n", frame, inited,
            (unsigned long)rc, rc == 0, g_queued, g_done);
    fclose(f);
}

int main(void)
{
    unsigned frame = 0;
    int inited = 0;
    Result rc = 0xFFFFFFFFu;     // not tried yet

    gfxInitDefault();
    mkdir("sdmc:/tone", 0777);
    g_pcm = linearAlloc((size_t)NBUF * BUF_SAMPLES * 2 * sizeof(s16));
    if (wants_two_voices()) {
        g_pcm2 = linearAlloc((size_t)NBUF * BUF_SAMPLES * 2 * sizeof(s16));
    }

    while (aptMainLoop()) {
        if (frame == START_FRAME) {
            rc = ndspInit();
            if (R_SUCCEEDED(rc) && g_pcm != NULL) {
                ndspSetOutputMode(NDSP_OUTPUT_STEREO);
                channel_init(0, 1.0f);
                memset(g_wb, 0, sizeof g_wb);
                for (int i = 0; i < NBUF; i++) {
                    queue(i);
                }
                if (g_pcm2 != NULL) {
                    channel_init(1, 1.0f);
                    memset(g_wb2, 0, sizeof g_wb2);
                    for (int i = 0; i < NBUF; i++) {
                        queue2(i);
                    }
                }
                inited = 1;
            }
        }
        if (inited) {
            for (int i = 0; i < NBUF; i++) {
                if (g_wb[i].status == NDSP_WBUF_DONE) {
                    g_done++;
                    queue(i);
                }
                if (g_pcm2 != NULL && g_wb2[i].status == NDSP_WBUF_DONE) {
                    queue2(i);
                }
            }
            if (g_pcm2 != NULL && frame == VOL_FRAME) {
                float mix[12];
                memset(mix, 0, sizeof mix);
                mix[0] = 0.5f;
                mix[1] = 0.5f;
                ndspChnSetMix(0, mix);
                log_volume(frame);
            }
        }
        if (frame % 60 == 0) {
            logline(frame, inited, rc);
        }
        frame++;
        gspWaitForVBlank();
        gfxSwapBuffers();
    }
    return 0;
}
