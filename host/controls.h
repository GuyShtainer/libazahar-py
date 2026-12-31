/* controls.h (ABI 12, core lazpy.6): the host's side of the system controls. The pure parts (controlsev.c: range checks,
 * row decoding, the app's code range, the texts) need nothing but this header; controls.c binds the core's exports,
 * keeps what the caller set and sends it again. Public calls are declared in azhost.h. */
#ifndef AZH_CONTROLS_H
#define AZH_CONTROLS_H

#include <stddef.h>
#include <stdint.h>

#define AZH_VOICES 24
#define AZH_VOICE_ROW_WORDS 40
#define AZH_TEX_ROW_WORDS 16
#define AZH_CHEATS_KEPT 4096            /* cheat switches the host can send again: indexes 0..4095 */
#define AZH_APP_HEADER_BYTES 0x21C      /* enough of an app file to find its code range */
#define AZH_CODE_BASE 0x00100000u       /* where an application's code is loaded */
#define AZH_CODE_END 0x04000000u        /* the end of the region it can be in: the range when the file does not say */

/* one row of lazpy_voice_table, decoded (word 33 is the last buffer id, 34..39 are spare; none of them is kept) */
typedef struct {
    uint32_t enabled, sync_count, format, stereo, looping;
    float gains[3][4];                  /* words 5..16: 3 mixes of 4 */
    float rate;
    uint32_t interpolation, sample, buffer_addr, buffer_len, buffer_id, queue_len;
    int16_t adpcm[16];                  /* words 24..31, two per word, the first in the low half */
    int16_t yn1, yn2;
} azh__voice;

/* one row of lazpy_tex_list, decoded (words 12..15 are zero and not kept) */
typedef struct {
    uint32_t kind, face, addr, width, height, format, levels, stride, uses, flipped;
    uint32_t left, bottom, vp_width, vp_height;
} azh__tex;

/* ---- pure (controlsev.c): the range checks return 1 for a good value ---- */
int azh__switch_ok(int32_t v);                          /* 0 or 1 */
int azh__battery_ok(int32_t level, int32_t charging, int32_t adapter);     /* -1 = leave; level 0..5, others 0 or 1 */
int azh__slider_ok(int32_t percent);                    /* -1 = the option's value; 0..100 */
int azh__mask_ok(uint32_t muted);                       /* 24 voices */
int azh__steps_ok(int32_t total, int32_t per_hour);     /* -1 = the core's own */
int azh__rows_ok(const void *out, uint32_t row_words, uint32_t rows);
void azh__voice_decode(const uint32_t words[AZH_VOICE_ROW_WORDS], azh__voice *out);
void azh__tex_decode(const uint32_t words[AZH_TEX_ROW_WORDS], azh__tex *out);
/* a core code as a host code and its sentence; power != 0 for lazpy_power_press, whose -1 and -3 say other things */
int azh__controls_code(int core_rc, int power, const char **text);
/* [start, end) of the app's code from the first bytes of its file: .3dsx, .cxi, .elf, else the whole code region */
void azh__code_range(const uint8_t *head, size_t len, uint32_t *start, uint32_t *end);
int azh__range_hit(uint32_t addr, uint32_t len, uint32_t start, uint32_t end);
/* the core's boot message, or our sentence when it says the file is encrypted; out holds our sentence */
const char *azh__boot_text(const char *core_msg, const char *app, char *out, size_t cap);

/* ---- controls.c ---- */
/* 0; -1 when the core has only some exports of a part (*bad names that part's exports). A part with none is left unbound. */
int azh__controls_bind(void *core_handle, const char **bad);
void azh__controls_reapply(void);       /* send what the caller has set again: after a load or a reset */
void azh__controls_forget(void);        /* azh_close: nothing is kept */
/* 0: the core has no lazpy_drain. 1: it was called and *core_rc is what it returned (0 drained, -5 stopped, -2 not in 5 s). */
int azh__controls_drain(int *core_rc);
void azh__controls_app(const char *app);        /* at boot: keep the code range of the app file */
/* after a good guest write: when it touches the app's code, drop the core's translated code */
void azh__controls_code_written(uint32_t addr, uint32_t len);

/* ---- the call log and the draw list (ABI 13): the core's side of calls.c and draws.c ---- */
/* gate, the export, keep the arguments for azh__controls_reapply, hook retro_run. memory stays the caller's and must
 * outlive the watch; mode AZH_CALLS_OFF takes (NULL, 0). */
int azh__calls_core_watch(const char *who, void *memory, size_t bytes, int mode);
void azh__calls_close(void);    /* azh_close, before the core goes: the log off */
void azh__calls_drop(void);     /* azh_close, after the core went: the ring unmapped */
int azh__draws_core_watch(const char *who, int on);
int azh__draws_core_list(const char *who, uint32_t *out, uint32_t row_words, uint32_t rows, uint32_t *dropped);
int azh__draws_core_load(const char *who, uint32_t *out, uint32_t words);

#endif
