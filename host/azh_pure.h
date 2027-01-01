/* azh_pure.h: prototypes of the pure modules (version.c, crop.c, png.c, input.c, match.c, msg.c, rawcopy.c,
 * memtype.c, statemeta.c, rawstate.c, watch.c, profile.c). They include only this header, azhost.h and <stdint.h>/<string.h>/zlib, never libretro or Vulkan,
 * so the unit tests can link them alone. */
#ifndef AZH_PURE_H
#define AZH_PURE_H

#include <stddef.h>
#include <stdio.h>
#include <stdint.h>

#include "azhost.h"
#include "plat/azh_plat.h"

/* version.c: 1 when v is the pinned stock version, the stock version plus one of AZH_LAZPY_SUFFIXES exactly, or any_core. */
int azh_version_ok(const char *v, int any_core);

/* memtype.c: the readback buffer's memory type. flags[i] are type i's VkMemoryPropertyFlags, bits the buffer's
 * memoryTypeBits. The first allowed type that is host-visible, coherent and cached (the CPU reads every byte of a
 * picture, and uncached memory is slow to read); else the first host-visible coherent one. Coherent either way, so no
 * invalidate call is needed. Returns 0 and *out, or -1 when no allowed type is host-visible and coherent. */
#define AZH_MEM_HOST_VISIBLE  0x2u      /* the Vulkan values; vk.c asserts they match */
#define AZH_MEM_HOST_COHERENT 0x4u
#define AZH_MEM_HOST_CACHED   0x8u
int azh_pick_memory_type(const uint32_t *flags, uint32_t count, uint32_t bits, uint32_t *out);

/* crop.c: where the screens sit in a core frame. AZH_CROP_DEFAULT: the frame is 400f x 480f, top at (0,0) 400f x 240f,
 * bottom at (40f,240f) 320f x 240f (resolution factor f). AZH_CROP_SBS_FULL (citra_render_3d=side-by-side-full at factor 2,
 * measured): the frame is 800x960, left eye (0,240,400,240), bottom (40,480,320,240), right eye (400,240,400,240).
 * azh_crop_rects returns 0, or -1 for any other size or mode; right may be NULL and is zeroed in the default mode. */
typedef struct { uint32_t x, y, w, h; } azh_rect;
enum { AZH_CROP_DEFAULT = 0, AZH_CROP_SBS_FULL = 1 };
int azh_crop_rects(uint32_t fw, uint32_t fh, int mode, azh_rect *top, azh_rect *bottom, azh_rect *right);
/* The allow-list for citra_render_3d: NULL or "off" gives AZH_CROP_DEFAULT, "side-by-side-full" AZH_CROP_SBS_FULL; any
 * other value returns -1 (the core's other modes keep the frame size and change only its pixels). */
int azh_crop_mode_parse(const char *render_3d, int *mode);

/* png.c: 8-bit RGBA PNG, filter 0, zlib level from azh_png_level() (default 1). azh_png_init() builds the CRC table once and must come first.
 * px points at the first pixel, stride is the byte distance between rows. Returns 0, -1 (bad argument), -2 (I/O). */
void azh_png_init(void);
int azh_png_write(const char *path, const uint8_t *px, uint32_t w, uint32_t h, size_t stride);
/* The zlib level: LAZ_PNG_LEVEL (0-9) read once on the first call; default 1; a bad text gives 1. */
int azh_png_level(void);
/* NULL when LAZ_PNG_LEVEL was fine or unset, else the bad text (cut at 31 bytes) for the caller's log line. */
const char *azh_png_level_bad(void);

/* picdiff.c (ABI 20): is a screen's picture new, and the counts of azh_pictures. A base is a picture with nothing
 * before it: it is not a comparison. A still picture is counted in frames, its first one included; of two equal
 * longest ones the first is kept. */
typedef struct {
    int64_t compared, new_top, new_bottom;
    int64_t still_top, still_top_at, still_bottom, still_bottom_at;  /* the longest: frames, its first frame */
    int64_t run_top, run_top_at, run_bottom, run_bottom_at;         /* the one that stands now */
    int32_t cuts;
} azh_picstate;
/* 1 when any pixel of r differs in one of its first three bytes (byte 3 is alpha, which is not a colour here).
 * a and b are whole frames of four bytes a pixel, stride bytes from row to row. */
int azh_pic_rect_new(const uint8_t *a, const uint8_t *b, size_t stride, const azh_rect *r);
void azh_pic_clear(azh_picstate *s);
void azh_pic_base(azh_picstate *s, int64_t frame);
void azh_pic_next(azh_picstate *s, int64_t frame, int new_top, int new_bottom);
void azh_pic_cut(azh_picstate *s);                      /* cuts + 1; the next picture is a base again */

/* watch.c (step G): guest memory and watch-list checks */
int azh__mem_check(uint32_t addr, uint32_t len, char *err, size_t cap);      /* 0, or AZH_E_ARG with a reason */
int azh__probe_check(uint32_t addr, uint32_t pages, char *err, size_t cap);   /* 0, or AZH_E_ARG with a reason */
int azh__mem_code(int core_rc);              /* the core's 0/-1/-2/-3 to 0/AZH_E_ORDER/AZH_E_UNMAPPED/AZH_E_ARG/AZH_E_CORE */
int azh__watch_plan(const azh_watch_t *w, int32_t n, int32_t frames, int32_t every,
                    uint32_t *row_bytes, uint32_t *total_words, uint32_t *rows_max, char *err, size_t cap);

/* watch.c (ABI 6): the batch's exact_inputs / stop_on_fault flags, and the fault record the run loop keeps.
 * azh__core_flags_check: 0, AZH_E_ARG (a flag not 0 or 1) or AZH_E_NEEDS_LAZPY_CORE, err set. has_exact and has_fault
 * say whether the core exports lazpy_exact_inputs and lazpy_fault (core lazpy.3); is_lazpy is 0 for the stock core. */
int azh__core_flags_check(const azh_batch *b, int is_lazpy, int has_exact, int has_fault, char *err, size_t cap);
/* one fault accumulator per batch: the first fault's record and frame are kept, the counts add up */
typedef struct { int64_t frame; int32_t count; uint32_t addr, pc; int32_t kind, size; } azh_fault_acc;
void azh__fault_add(azh_fault_acc *a, int64_t frame, uint32_t addr, uint32_t pc, uint32_t kind, uint32_t size,
                    uint32_t count);          /* count 0: nothing happened */
/* one frame's poll result (n < 0: the hook reports none): adds it to the accumulator, returns 1 when a fault was seen.
 * The caller polls after every frame, also one whose run failed, so that frame's fault is not dropped (laz-909 N9). */
int azh__fault_note(azh_fault_acc *a, int64_t frame, int n, uint32_t addr, uint32_t pc, uint32_t kind, uint32_t size);

/* watch.c (ABI 10, core lazpy.4): the debug calls' pure parts. The core's stop record is nine words (lazpy_stop out[9]):
 * reason addr value size pc pc_exact core tid frame_done. */
#define AZH_DBG_REC_WORDS 9u
typedef struct { uint32_t reason, addr, value, size, pc, pc_exact, core, tid, frame_done; } azh_dbg_rec;
/* 0 and *r filled, or AZH_E_CORE (err says why) for a reason that is not 8, 9, 10 or 14 or a frame_done above 1 */
int azh__dbg_rec_decode(const uint32_t words[AZH_DBG_REC_WORDS], azh_dbg_rec *r, char *err, size_t cap);
/* the core's reason (8, 9, 10, 14) as the AZH_STOP_* code, else -1 */
int azh__dbg_stop_reason(uint32_t core_reason);
/* 1 when the frame the record stopped in was submitted (it counts as a completed frame); a record of 0 or NULL is no stop: 1 */
int azh__dbg_frame_done(const azh_dbg_rec *r);
/* a call that needs core lazpy.4: 0, or AZH_E_NEEDS_LAZPY_CORE with err (stock core, or no such export) */
int azh__dbg_check(const char *who, int is_lazpy, int has_export, char *err, size_t cap);
/* call arguments: 0 or AZH_E_ARG with err */
int azh__dbg_step_args(uint32_t n, char *err, size_t cap);
int azh__dbg_watch_args(int32_t op, uint32_t addr, uint32_t len, int32_t kind, char *err, size_t cap);
/* the core's return codes as AZH_E_*: break/watch (count or -1 full, -3 bad op, -4 interpreter), step (steps or -2, -3, -5),
 * regs and set_reg (0, -2 no such thread, -3 bad index). A non-negative break/watch/step code is AZH_OK. */
int azh__dbg_break_code(int core_rc);
int azh__dbg_step_code(int core_rc);
int azh__dbg_regs_code(int core_rc);
/* a record into the result's stop_* fields (the other fields stay) */
void azh__dbg_result_fill(const azh_dbg_rec *r, azh_result *out);
/* input.c */
typedef struct { uint32_t buttons; int32_t touch_x, touch_y, touch_down, circle_x, circle_y, cstick_x, cstick_y;
                 int32_t accel_x, accel_y, accel_z, gyro_x, gyro_y, gyro_z;     /* ABI 8: milli-g, milli-deg/s */
                 uint16_t retro_mask; int16_t ptr_x, ptr_y; } azh_held;
int azh__input_validate(const int32_t *rec, int32_t n, int32_t frames, char *err, size_t errcap);
void azh__held_from_record(azh_held *h, const int32_t rec[AZH_INPUT_INTS]);
void azh__input_set_stereo(int on);                          /* ABI 10: citra_render_3d=side-by-side-full: touch maps into the 800x960 frame, left eye, bottom screen at (40,480) */
void azh__input_set_home(int on);                            /* citra_lazpy_home=on or hold: button bit 12 is HOME, libretro id 14 (lazpy.4 core) */
void azh__held_neutral(azh_held *h);                         /* nothing held, accel (0, 0, -1000), gyro 0 */
/* the libretro sensor query (ABI 8): ids 0-2 accel in g, 3-5 gyro in radians per second (the core converts back to
 * degrees), anything else 0.0. */
float azh__held_sensor(const azh_held *h, unsigned id);
/* a script line of k fields is a record only for 7, 9 or 15 fields */
int azh__script_count_ok(int k);
int16_t azh__held_query(const azh_held *h, unsigned port, unsigned device, unsigned index, unsigned id);
void azh__touch_pointer(int32_t x, int32_t y, int16_t *px, int16_t *py);
void azh__model_frame_pixel(int16_t px, int16_t py, int32_t *fx, int32_t *fy);
void azh__model_guest_touch(int32_t fx, int32_t fy, uint16_t *gx, uint16_t *gy);
int16_t azh__model_guest_circle(int32_t c);
/* match.c */
typedef struct { char text[256]; size_t len; char carry[255]; size_t carry_len; int64_t offset; } azh_matcher;
int azh__match_init(azh_matcher *m, const char *text, int64_t start_offset);
int azh__match_feed(azh_matcher *m, const char *buf, size_t n);      /* 1 found, 0 not */
void azh__match_restart(azh_matcher *m);
int64_t azh__file_size_fresh(const char *path, int64_t from_stat);   /* the size now; see match.c */
int azh__match_poll_file(azh_matcher *m, const char *path);          /* 1 found, 0 not, <0 AZH_E_IO */
/* msg.c */
enum { AZH_MSG_OTHER = -1 };
enum { AZH_ACT_NONE = 0, AZH_ACT_BREAK, AZH_ACT_ERROR, AZH_ACT_EXITED, AZH_ACT_EXIT_EXITED, AZH_ACT_EXIT_ERROR };
/* err_*: the crash details of the kept message, read from its full text: the exception's name ("" none), PC, LR (0
 * unknown) and the guest thread's id (-1 unknown) */
typedef struct { int32_t brk, err, exited, err_count; char first[AZH_MSG_MAX]; char err_type[32]; uint32_t err_pc, err_lr;
                 int32_t err_tid; } azh_msgstate;
int azh__msg_status(const char *text);
int azh__msg_is_break(const char *text);
/* msg.c: a summary line's msg= text: backslash as two, a quote as backslash-quote, a newline as backslash-n, CR dropped */
void azh__print_escaped(FILE *f, const char *m);
void azh__msg_begin_run(azh_msgstate *st);
int azh__msg_on_message(azh_msgstate *st, const char *text, int is_lazpy);
/* profile.c: the option-profile format (USING section 14). A line is at most AZH_PROFILE_LINE_MAX bytes, a file at
 * most AZH_PROFILE_LINES_MAX lines; going over either is an error, never a silent cut. */
enum { AZH_PROFILE_LINE_MAX = 511, AZH_PROFILE_LINES_MAX = 4096 };
int azh__utf8_ok(const unsigned char *s, size_t len);    /* 1: strict UTF-8 */
/* One line (len bytes, no newline). Returns 0 and key/value (value points into line, verbatim), 1 for a blank or
 * comment line, or AZH_E_ARG with the reason in err. Used for --opt too, where a 1 is the caller's error. */
int azh__profile_pair(const char *line, size_t len, char *key, size_t keycap, const char **value,
                      char *err, size_t cap);
/* Every pair of the file in order through cb (a nonzero return stops the parse and is returned as is).
 * Lines are read in file order and the first error wins; a 4097th line is the error "more than 4096 lines" at line
 * 4097. Returns 0; AZH_E_IO (err says so, *err_line 0); AZH_E_ARG with err set (a format error; *err_line is its
 * 1-based line); or cb's code with err empty and *err_line the line cb refused. */
int azh__profile_parse(const char *path, int (*cb)(const char *key, const char *value, void *ud), void *ud,
                       int *err_line, char *err, size_t cap);
/* input.c: one line of an --inputs script, '#' comment already cut. up to AZH_INPUT_INTS (15) int32 fields separated by spaces, tabs or
 * commas, each decimal (optional '-') or 0x hex; a leading 0 is decimal. Returns the count parsed (0 for a blank
 * line) or -1 for a bad token, a range error or trailing junk. Fields not given are neutral: C-stick 0, accel (0, 0, -1000), gyro 0. */
int azh__script_line(const char *line, int32_t rec[AZH_INPUT_INTS]);
/* rawcopy.c: one screen's rectangle (as azh_crop_rects returns it) from the RGBA readback into the map */
void azh__raw_copy(const uint8_t *src, int32_t src_stride, int32_t x, int32_t y, int32_t w, int32_t h,
                   uint8_t *dst);                                     /* dst rows are w * 4 bytes; alpha 255 */
/* statemeta.c: step D owns it; C1 creates the stub */
typedef struct { int32_t abi, k; int64_t frame_total, vblanks_total, created; char core_version[128];
                 char app[AZH_PATH_MAX]; char app_sha256[65]; } azh_state_meta;
int azh__meta_format(const azh_state_meta *m, char *buf, size_t cap);    /* bytes written, or AZH_E_ARG */
int azh__meta_parse(const char *text, size_t len, azh_state_meta *m);    /* 0 or AZH_E_SAVESTATE */
int azh__meta_write(const char *path, const azh_state_meta *m);          /* <path>.tmp then rename */
int azh__meta_read(const char *path, azh_state_meta *m);
/* rawstate.c (pure): the header of an in-memory state (laz-1104). Layout, little endian: "AZRS", version u32, k u32,
 * 0 u32, frame_total u64, vblanks_total u64, app_sha256 (64 hex digits), payload length u64; then the core's buffer.
 * The header holds no ABI number: the host's ABI changing must not refuse an old raw state. */
#define AZH_RAW_STATE_VERSION 1
#define AZH_RAW_HDR_BYTES 104u
typedef struct { int32_t k; int64_t frame_total, vblanks_total; char app_sha256[65]; uint64_t payload; } azh_raw_hdr;
/* out gets AZH_RAW_HDR_BYTES bytes (cap checked); AZH_OK or AZH_E_ARG (negative counters, bad sha, cap too small) */
int azh__raw_encode(const azh_raw_hdr *h, uint8_t *out, size_t cap);
/* buf of n bytes: AZH_OK, or AZH_E_SAVESTATE (short, wrong magic or version, bad sha, empty payload, a payload length
 * that is not exactly the rest of the buffer). The payload starts at AZH_RAW_HDR_BYTES. */
int azh__raw_decode(const uint8_t *buf, size_t n, azh_raw_hdr *h);
/* AZH_OK when the header's app sha equals hex (64 lowercase digits, the booted app's), else AZH_E_SAVESTATE */
int azh__raw_app_ok(const azh_raw_hdr *h, const char *hex);
/* ABI 14: which console made the core's state in buf (the first AZH_STATE_PEEK bytes are enough): 1 New 3DS, 0 Old
 * 3DS, -1 the bytes do not say. The same rule as python/libazahar/_model.py. */
#define AZH_STATE_PEEK (256u + 18u)
int azh__state_console(const uint8_t *buf, size_t n);

/* mic.c (ABI 9, laz-1114): the microphone feed and its pacing, pure (no libretro). The feed is raw 48000 Hz mono s16le
 * (AZH_MIC_RATE). Frames are counted by the host (azh__mic_tick once per retro_run while sampling), never by a clock:
 * due(n) = floor(n * 13443408000 / 16756991) = n * 48000 * 4481136 / 268111856 reduced, the samples the guest has
 * heard after n frames of 268111856 / 4481136 ticks each. `live` counts the bytes allocated and not yet freed. */
#define AZH_MIC_RATE 48000
typedef struct { uint8_t *buf; size_t len; int64_t live; int64_t delivered; int64_t frames; int sampling; } azh_mic;
int64_t azh__mic_due(int64_t frames);                              /* exact for any frames >= 0 (quotient split, no overflow) */
int azh__mic_set(azh_mic *m, const void *data, size_t bytes);      /* copy the feed in, cursor to 0; AZH_E_ARG (odd, over AZH_MIC_MAX_BYTES, NULL data) or AZH_E_NOMEM keeps the old feed */
int azh__mic_set_file(azh_mic *m, const char *path_or_null);       /* the file's bytes; NULL or "" is silence; AZH_E_IO */
void azh__mic_free(azh_mic *m);                                    /* the feed and the cursor; live is 0 after */
void azh__mic_state(azh_mic *m, int on);                           /* on: cursor and frame count to 0, sampling on; off: sampling off */
void azh__mic_rewind(azh_mic *m);                                  /* cursor and frame count to 0, sampling unchanged */
void azh__mic_tick(azh_mic *m);                                    /* one retro_run: frames + 1 while sampling */
int azh__mic_read(azh_mic *m, int16_t *out, size_t num);           /* min(num, due - delivered) samples of the feed, zeros past its end; -1 when not sampling */
void azh__mic_info(const azh_mic *m, int64_t *delivered, int64_t *due, int32_t *state, int64_t *bytes);

/* guestev.c (ABI 11, core lazpy.5): the camera / NFC event list's checks and the core's return codes */
#define AZH_EVENTS_MSG "camera / nfc needs core lazpy.5"
#define AZH_FRAME_OPEN_MSG "a frame is open: run on first"
/* 0, or AZH_E_ARG with err naming the problem: cam 0..2; rgb NULL clears (w, h ignored), else w and h 1..AZH_CAMERA_MAX_SIDE */
int azh__camera_args(int32_t cam, int has_rgb, int32_t w, int32_t h, char *err, size_t cap);
/* the whole list against a batch of `frames` frames: 0, or AZH_E_ARG with err "event I: ..." (the first bad one) */
int azh__events_check(const azh_event *ev, int32_t n, int32_t frames, char *err, size_t cap);
/* 1 when `total` bytes are within AZH_EVENTS_MAX_BYTES (64 MiB exactly is fine) */
int azh__events_bytes_ok(uint64_t total);
/* the core's return code of a camera / NFC export to the host code (0 for 0) and, through *text, the frozen text (NULL for 0) */
int azh__guest_code(int core_rc, const char **text);


/* netframe.c (ABI 11, core lazpy.5): local wireless packets. A packet is little-endian: u32 size (the data bytes that follow),
 * u8 type 0..5, u8 channel, u8 src[6], u8 dst[6], u16 zero (20 bytes), then `size` data bytes. The batch buffer holds, for each packet,
 * an i32 frame (the batch frame it was sent in) and then the packet. */
#define AZH_NET_HDR 20
#define AZH_NET_MAX_DATA 4096
#define AZH_NET_MAX_TYPE 5
#define AZH_NET_BATCH_BYTES (8 * 1024 * 1024)
#define AZH_NET_FRAME_BYTES (1024 * 1024)
#define AZH_NET_MSG "local wireless needs core lazpy.5"
#define AZH_NET_OFF_MSG "wireless is off"
#define AZH_NET_SAVE_MSG "wireless: switched on for this copy, and a state cannot hold the link: switch it off first"
/* a buffer of packets: 0 with *count the packets (an empty buffer is good, 0). A bad buffer: AZH_E_ARG, *count the index of the first
 * bad packet and err says why (cut short, size over 4096, type over 5, the zero field not 0). */
int azh__net_check(const uint8_t *buf, int32_t len, int32_t *count, char *err, size_t cap);
/* append core packets (src, already behind no frame) to dst behind an i32 frame each; *dst_len grows. Returns 0, AZH_E_ARG for a bad
 * src, or AZH_E_IO when it does not fit in dst_cap: then nothing is written. */
int azh__net_append(uint8_t *dst, int32_t dst_cap, int32_t *dst_len, int32_t frame, const uint8_t *src, int32_t src_len);

#endif
