// SPDX-License-Identifier: GPL-3.0-or-later
// Tone test app: a stereo sine through libctru ndsp, started at frame 60: 440 Hz at amplitude 12000 on the left,
// 660 Hz at amplitude 6000 on the right, so a swapped or duplicated channel is visible. Logs once a second to
// sdmc:/tone/log.txt. Never exits on its own: the host stops it by frame count.
// With "voices=2" in sdmc:/tone/control.txt: channel 1 also plays 880 Hz from the same frame, and channel 0's volume
// goes to half at frame 150. Without the file nothing changes.
// More lines of the same file make the app use memory or make faults in its sound; README.md lists every one.
#include <3ds.h>
#include <ctype.h>
#include <malloc.h>
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>

enum {
    START_FRAME = 60,
    RATE = 32728,
    BUF_SAMPLES = 4096,      // stereo frames per wave buffer (~125 ms)
    NBUF = 4,
    VOL_FRAME = 150,         // voices=2: channel 0's volume changes here, once
    CONTROL_BUF = 64,        // a line of at most 63 characters; longer lines are ignored
    SND_BUF_SAMPLES = 547,   // a sound key: stereo frames per wave buffer, about one video frame
    SND_NBUF = 3,            // a sound key: how many of them (at most NBUF; two left gaps in the clean chord)
    SND_NOTE = 1964,         // sound=short: 60 ms of note ...
    SND_PERIOD = 1964 + 6546,  // ... and 200 ms of rest
    MEM_FIRST_FRAME = 120,   // leak= and cache= begin here, so a state saved at frame 100 lies before them
    MEM_EVERY = 60,
    PIECE_BYTES = 32,        // pieces=: the size of one small block
    PIECES_MAX = 100000,
    LATE_MS_MAX = 60000,
};

// What control.txt asks for. A zeroed struct is the app without the file.
struct options {
    int two_voices;
    int memory;              // any memory key: g_mem is filled
    u32 leak_heap, leak_linear, cache_bytes, cache_count, pieces, hold_linear, hold_vram;
    int sound;               // any sound key: short buffers, volume 2.0, samples written at half
    int short_notes;
    int has_silent, has_loud, has_late;
    u32 silent_from, silent_to, loud_from, loud_to, late_at, late_ms;
};

// The app's own figures, read by a test through the symbol. Written only when a memory key is set.
struct mem_figures {
    u32 frame;
    u32 arena, uordblks, fordblks;  // mallinfo(): the heap taken from the system, used and free inside it
    u32 linear_free, vram_free;
};
volatile struct mem_figures g_mem;

static void *volatile g_keep;  // every block that is never freed passes through here, so that it is really made

// A span of faulty buffers of one kind, logged once when it ends.
struct span {
    const char *name;
    int on;
    u32 start, length;       // in samples, counted from the first buffer queued
};

static struct options g_opt;
static int g_nbuf = NBUF;
static int g_buf_samples = BUF_SAMPLES;
static struct span g_silent = {"silent", 0, 0, 0};
static struct span g_loud = {"loud", 0, 0, 0};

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

static void log_fault(const char *name, u32 sample, u32 length)
{
    FILE *f = fopen("sdmc:/tone/log.txt", "a");
    if (f == NULL) {
        return;
    }
    fprintf(f, "fault=%s sample=%lu length=%lu\n", name, (unsigned long)sample, (unsigned long)length);
    fclose(f);
}

// Count the buffer that begins at `sample` into the span, or close and log the span it ends.
static void span_track(struct span *s, int on, u32 sample)
{
    if (on) {
        if (!s->on) {
            s->on = 1;
            s->start = sample;
            s->length = 0;
        }
        s->length += SND_BUF_SAMPLES;
    } else if (s->on) {
        s->on = 0;
        log_fault(s->name, s->start, s->length);
    }
}

// One side of the sound at sample `n`, at its full loudness: three sines, or a square note with a rest after it.
static double voice_at(u32 n, int right)
{
    static const double chord[2][3] = {{440.0, 554.37, 659.26}, {329.63, 392.0, 493.88}};
    const double t = (double)n / (double)RATE;
    if (g_opt.short_notes) {
        if (n % SND_PERIOD >= SND_NOTE) {
            return 0.0;
        }
        const double hz = right ? 660.0 : 440.0;
        return ((u32)(t * hz * 2.0) & 1u) ? -10000.0 : 10000.0;
    }
    double v = 0.0;
    for (int i = 0; i < 3; i++) {
        v += 5000.0 * sin(2.0 * M_PI * fmod(chord[right][i] * t, 1.0));
    }
    return v;
}

// A sound key: buffer i, whose first sample is `first`, on app frame `frame`.
static void fill_sound(int i, u32 first, u32 frame)
{
    s16 *p = g_pcm + (size_t)i * SND_BUF_SAMPLES * 2;
    const int silent = g_opt.has_silent && frame >= g_opt.silent_from && frame < g_opt.silent_to;
    const int loud = g_opt.has_loud && frame >= g_opt.loud_from && frame < g_opt.loud_to;
    // written at half, played at volume 2.0; loud is four times as high, so the emulator does the cutting
    const double gain = silent ? 0.0 : (loud ? 2.0 : 0.5);
    for (int n = 0; n < SND_BUF_SAMPLES; n++) {
        p[2 * n] = (s16)(voice_at(first + (u32)n, 0) * gain);
        p[2 * n + 1] = (s16)(voice_at(first + (u32)n, 1) * gain);
    }
    span_track(&g_silent, silent, first);
    span_track(&g_loud, loud, first);
    DSP_FlushDataCache(p, SND_BUF_SAMPLES * 2 * sizeof(s16));
}

static void queue(int i, u32 frame)
{
    if (g_opt.sound) {
        fill_sound(i, g_queued * SND_BUF_SAMPLES, frame);
    } else {
        fill(i);
    }
    g_wb[i].data_vaddr = g_pcm + (size_t)i * (size_t)g_buf_samples * 2;
    g_wb[i].nsamples = g_buf_samples;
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

// A decimal number at *text, moved past it. Returns 0 when there is no digit there.
static int read_number(const char **text, u32 *out)
{
    char *end = NULL;
    if (!isdigit((unsigned char)**text)) {
        return 0;
    }
    *out = (u32)strtoul(*text, &end, 10);
    *text = end;
    return 1;
}

// "PREFIX" then one number (b == NULL) or "A,B", and nothing after. Returns 1 and sets a and b when the line is so.
static int read_key(const char *line, const char *prefix, u32 *a, u32 *b)
{
    const size_t len = strlen(prefix);
    u32 first = 0;
    u32 second = 0;
    if (strncmp(line, prefix, len) != 0) {
        return 0;
    }
    const char *p = line + len;
    if (!read_number(&p, &first)) {
        return 0;
    }
    if (b != NULL && (*p++ != ',' || !read_number(&p, &second))) {
        return 0;
    }
    if (*p != '\0') {
        return 0;
    }
    *a = first;
    if (b != NULL) {
        *b = second;
    }
    return 1;
}

static void memory_key(const char *line, struct options *o)
{
    if (read_key(line, "leak=heap,", &o->leak_heap, NULL) || read_key(line, "leak=linear,", &o->leak_linear, NULL)
        || read_key(line, "cache=", &o->cache_bytes, &o->cache_count) || read_key(line, "pieces=", &o->pieces, NULL)
        || read_key(line, "hold=linear,", &o->hold_linear, NULL)
        || read_key(line, "hold=vram,", &o->hold_vram, NULL)) {
        o->memory = 1;
    }
}

static void sound_key(const char *line, struct options *o)
{
    if (strcmp(line, "sound=chord") == 0 || strcmp(line, "sound=short") == 0) {
        o->short_notes = strcmp(line, "sound=short") == 0;
    } else if (read_key(line, "silent=", &o->silent_from, &o->silent_to)) {
        o->has_silent = 1;
    } else if (read_key(line, "loud=", &o->loud_from, &o->loud_to)) {
        o->has_loud = 1;
    } else if (read_key(line, "late=", &o->late_at, &o->late_ms) && o->late_ms <= LATE_MS_MAX) {
        o->has_late = 1;
    } else {
        return;
    }
    o->sound = 1;
}

// Read sdmc:/tone/control.txt. Unknown and wrong lines are ignored, and a missing file leaves every option off.
static void read_control(struct options *o)
{
    char line[CONTROL_BUF];
    FILE *f = fopen("sdmc:/tone/control.txt", "r");
    if (f == NULL) {
        return;
    }
    for (int i = 0; i < CONTROL_BUF && fgets(line, sizeof line, f) != NULL; i++) {
        int c = strchr(line, '\n') != NULL ? '\n' : fgetc(f);
        const int too_long = c != EOF && c != '\n' && c != '\r';
        while (c != EOF && c != '\n') {
            c = fgetc(f);
        }
        if (too_long) {
            continue;
        }
        line[strcspn(line, "\r\n")] = '\0';
        o->two_voices |= strcmp(line, "voices=2") == 0;
        memory_key(line, o);
        sound_key(line, o);
    }
    (void)fclose(f);  // read-only; nothing depends on the result
}

// pieces= and hold=, once, before the first frame. The small blocks that will be freed are chained through
// themselves, so that no list of them takes heap of its own; the blocks between them stay.
static void memory_start(const struct options *o)
{
    void *chain = NULL;
    const u32 pieces = o->pieces < PIECES_MAX ? o->pieces : PIECES_MAX;
    for (u32 i = 0; i < pieces; i++) {
        void **hole = malloc(PIECE_BYTES);
        g_keep = malloc(PIECE_BYTES);
        if (hole == NULL) {
            break;
        }
        *hole = chain;
        chain = hole;
    }
    for (u32 i = 0; i < pieces && chain != NULL; i++) {
        void *next = *(void **)chain;
        free(chain);
        chain = next;
    }
    if (o->hold_linear > 0) {
        g_keep = linearAlloc(o->hold_linear);
    }
    if (o->hold_vram > 0) {
        g_keep = vramAlloc(o->hold_vram);
    }
}

// leak= and cache=: once a second from app frame 120, and nothing is ever given back.
static void memory_tick(const struct options *o, u32 frame)
{
    static u32 cached = 0;
    if (frame < MEM_FIRST_FRAME || frame % MEM_EVERY != 0) {
        return;
    }
    if (o->leak_heap > 0) {
        g_keep = malloc(o->leak_heap);
    }
    if (o->leak_linear > 0) {
        g_keep = linearAlloc(o->leak_linear);
    }
    if (o->cache_bytes > 0 && cached < o->cache_count) {
        g_keep = malloc(o->cache_bytes);
        cached++;
    }
}

static void memory_store(u32 frame)
{
    const struct mallinfo m = mallinfo();
    g_mem.frame = frame;
    g_mem.arena = (u32)m.arena;
    g_mem.uordblks = (u32)m.uordblks;
    g_mem.fordblks = (u32)m.fordblks;
    g_mem.linear_free = linearSpaceFree();
    g_mem.vram_free = vramSpaceFree();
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

// Start the sound: the channels, and every buffer of each.
static void sound_start(u32 frame)
{
    ndspSetOutputMode(NDSP_OUTPUT_STEREO);
    channel_init(0, g_opt.sound ? 2.0f : 1.0f);
    memset(g_wb, 0, sizeof g_wb);
    for (int i = 0; i < g_nbuf; i++) {
        queue(i, frame);
    }
    if (g_pcm2 != NULL) {
        channel_init(1, 1.0f);
        memset(g_wb2, 0, sizeof g_wb2);
        for (int i = 0; i < NBUF; i++) {
            queue2(i);
        }
    }
}

// late=: from app frame A nothing is queued for MS milliseconds. Returns 1 while that lasts.
static int held_back(u32 frame)
{
    static u64 until = 0;
    static int begun = 0;
    if (!g_opt.has_late || frame < g_opt.late_at) {
        return 0;
    }
    if (!begun) {
        begun = 1;
        until = svcGetSystemTick() + (u64)((double)g_opt.late_ms * CPU_TICKS_PER_MSEC);
        // the silence begins where the queued buffers end; its length here is the whole pause
        log_fault("late", g_queued * SND_BUF_SAMPLES, (u32)((u64)g_opt.late_ms * RATE / 1000));
    }
    return svcGetSystemTick() < until;
}

// Refill what has been played; with voices=2 also the one volume change.
static void sound_tick(u32 frame)
{
    if (!held_back(frame)) {
        for (int i = 0; i < g_nbuf; i++) {
            if (g_wb[i].status == NDSP_WBUF_DONE) {
                g_done++;
                queue(i, frame);
            }
            if (g_pcm2 != NULL && g_wb2[i].status == NDSP_WBUF_DONE) {
                queue2(i);
            }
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

int main(void)
{
    unsigned frame = 0;
    int inited = 0;
    Result rc = 0xFFFFFFFFu;     // not tried yet

    gfxInitDefault();
    mkdir("sdmc:/tone", 0777);
    read_control(&g_opt);
    if (g_opt.sound) {
        g_nbuf = SND_NBUF;
        g_buf_samples = SND_BUF_SAMPLES;
        g_opt.two_voices = 0;  // the sound keys are about one channel
    }
    g_pcm = linearAlloc((size_t)g_nbuf * (size_t)g_buf_samples * 2 * sizeof(s16));
    if (g_opt.two_voices) {
        g_pcm2 = linearAlloc((size_t)NBUF * BUF_SAMPLES * 2 * sizeof(s16));
    }
    memory_start(&g_opt);

    while (aptMainLoop()) {
        if (g_opt.memory) {
            memory_tick(&g_opt, frame);
        }
        if (frame == START_FRAME) {
            rc = ndspInit();
            if (R_SUCCEEDED(rc) && g_pcm != NULL) {
                sound_start(frame);
                inited = 1;
            }
        }
        if (inited) {
            sound_tick(frame);
        }
        if (frame % 60 == 0) {
            logline(frame, inited, rc);
        }
        if (g_opt.memory) {
            memory_store(frame);  // last: the log above uses the heap too
        }
        frame++;
        gspWaitForVBlank();
        gfxSwapBuffers();
    }
    return 0;
}
