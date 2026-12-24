/* azhost.h: the public API of libazhost (docs/PLAN.md 2.2, docs/plans/phase-a.md section 3).
 * Every function returns 0 or a negative AZH_E_*; azh_error() gives the last error text. No libretro or Vulkan
 * types here, and fixed-size arrays only in the structs, so ctypes needs no allocation. */
#ifndef AZHOST_H
#define AZHOST_H

#include <stddef.h>
#include <stdint.h>

#define AZH_ABI_VERSION 12                      /* 12: the system controls (core lazpy.6): azh_lid_*, azh_battery_*, azh_power_press, azh_voice_*, azh_tex_*, azh_read_phys, azh_slider, azh_steps, azh_cycles, azh_cheat_*; 11: azh_camera, azh_nfc_place, azh_nfc_remove, azh_nfc_state, azh_nfc_read, azh_events (core lazpy.5), azh_result.frame_open, AZH_MAX_FIELDS 256; 10: azh_regs, azh_set_reg, azh_step, azh_break, azh_watch, stops 8-10, the stop_* result fields, completed-frame counting, stereo touch in left-eye coordinates (core lazpy.4); 9: azh_mic_feed, azh_mic_info, the right eye (AZH_SCREEN_RIGHT/ALL, the crop mode from citra_render_3d); 8: the input record grows to 15 ints (accel, gyro), the sensor interface; 7: azh_reset, azh_mem_probe; 6: exact inputs, C-stick, fault stop (core lazpy.3); 5: audio capture;
                                                   4: azh_threads (core lazpy.2) */
#define AZH_STATE_META_ABI 3                    /* the abi= of a state's meta file: states did not change in 4 or 5 */

enum { AZH_OK = 0, AZH_E_ARG = -1, AZH_E_ORDER = -2 /* call order */, AZH_E_CORE = -3, AZH_E_BOOT = -4,
       AZH_E_VULKAN = -5, AZH_E_IO = -6, AZH_E_NOMEM = -7, AZH_E_UNSUPPORTED = -8, AZH_E_NEEDS_LAZPY_CORE = -9,
       AZH_E_SAVESTATE = -10 /* a state could not be loaded or saved */,
       AZH_E_UNMAPPED = -11 /* a guest page in the range is unmapped */ };
enum { AZH_EXIT_OK = 0, AZH_EXIT_USAGE = 2, AZH_EXIT_BOOT = 3, AZH_EXIT_CORE = 4, AZH_EXIT_VULKAN = 5,
       AZH_EXIT_IO = 6, AZH_EXIT_NEEDS_LAZPY = 7 /* azhost: a debug-text stop asked of the stock core */,
       AZH_EXIT_UNSUPPORTED = 8 /* azhost: an entry point returns AZH_E_UNSUPPORTED */,
       AZH_EXIT_STATE = 9 /* azhost: a --state load or --save failed (AZH_E_SAVESTATE) */,
       AZH_EXIT_GUEST_EXITED = 10, AZH_EXIT_GUEST_ERROR = 11 };     /* azhost and worker exits */
enum { AZH_SCREEN_TOP = 1, AZH_SCREEN_BOTTOM = 2, AZH_SCREEN_BOTH = 3,
       AZH_SCREEN_RIGHT = 4 /* ABI 9: the right eye, only with citra_render_3d=side-by-side-full */, AZH_SCREEN_ALL = 7 };
enum { AZH_FMT_PNG = 0, AZH_FMT_RAW = 1 };    /* RAW = RGBA8 into the map's pixel area (the top rect must be 400x240: factor 1, or stereo) */
enum { AZH_STOP_FRAMES = 0, AZH_STOP_SD_TEXT = 1, AZH_STOP_DEBUG_TEXT = 2, AZH_STOP_GUEST_BREAK = 3,
       AZH_STOP_GUEST_EXITED = 4, AZH_STOP_GUEST_ERROR = 5, AZH_STOP_WALL_LIMIT = 6, AZH_STOP_FAULT = 7 /* ABI 6: stop_on_fault */,
       AZH_STOP_BREAKPOINT = 8 /* ABI 10: a listed breakpoint hit (core lazpy.4); the batch ends there, the frame may be open */,
       AZH_STOP_WATCHPOINT = 9 /* ABI 10: a watchpoint hit (core with lazpy_watch) */,
       AZH_STOP_THREAD_SWITCH = 10 /* ABI 10: a step ended because the stepped thread blocked or exited */ };
enum { AZH_DBG_ADD = 1, AZH_DBG_DEL = 2, AZH_DBG_CLEAR = 3 };    /* ABI 10: the op of azh_break and azh_watch */
enum { AZH_WATCH_READ = 1, AZH_WATCH_WRITE = 2, AZH_WATCH_RW = 3 };   /* ABI 10: the kind of azh_watch (a bit mask) */
#define AZH_REGS_N 84                          /* ABI 10: r0-r15, cpsr, 64 VFP words, fpscr, fpexc, then word 83 = the tid the core read (0xFFFFFFFF from an older core) */
#define AZH_TID_STOPPED 0xFFFFFFFFu            /* ABI 10: the tid of azh_regs / azh_set_reg that means the stopped thread */
#define AZH_STEP_MAX 10000u                    /* ABI 10: the most instructions one azh_step takes (the core's cap) */
#define AZH_BREAK_MAX 64                       /* ABI 10: the core's breakpoint list size */
enum { AZH_FAULT_LOAD = 1, AZH_FAULT_STORE = 2 };      /* azh_result.fault_kind (the core's lazpy_fault kind) */

#define AZH_MAX_SHOTS 64
#define AZH_PATH_MAX 1024
#define AZH_INPUT_INTS 15                      /* one input record = 15 int32 from ABI 8 (9 from ABI 6, 7 before; PLAN 2.3) */
#define AZH_SCRIPT_INTS 7                      /* an --inputs script line has 7, 9 or 15 fields; the missing ones read as neutral */
#define AZH_SCRIPT_INTS_CSTICK 9               /* 7 fields + the C-stick */
#define AZH_SCRIPT_INTS_MOTION 15              /* 9 fields + accel and gyro (ABI 8) */
#define AZH_IN_FRAME 0                         /* field indices inside one AZH_INPUT_INTS record */
#define AZH_IN_BUTTONS 1
#define AZH_IN_TOUCH_X 2
#define AZH_IN_TOUCH_Y 3
#define AZH_IN_TOUCH_DOWN 4
#define AZH_IN_CIRCLE_X 5
#define AZH_IN_CIRCLE_Y 6
#define AZH_IN_CSTICK_X 7                      /* ABI 6: -32767..32767, right positive */
#define AZH_IN_CSTICK_Y 8                      /* up positive, as the circle pad */
#define AZH_IN_ACCEL_X 9                       /* ABI 8: milli-g (1000 = 1 g), 3DS axes; neutral (0, 0, -1000) */
#define AZH_IN_ACCEL_Y 10
#define AZH_IN_ACCEL_Z 11
#define AZH_IN_GYRO_X 12                       /* ABI 8: milli-degrees per second; neutral 0 */
#define AZH_IN_GYRO_Y 13
#define AZH_IN_GYRO_Z 14
#define AZH_ACCEL_NEUTRAL_Z (-1000)            /* the held record before any input: the 3DS lying flat */
#define AZH_ACCEL_MAX 16000                    /* |accel| limit in milli-g (16 g) */
#define AZH_GYRO_MAX 1000000                   /* |gyro| limit in milli-degrees per second (1000 deg/s) */
#define AZH_MAX_INPUTS 1000000                 /* records per batch */
#define AZH_BUTTONS_MASK 0x0000CFFFu           /* libctru KEY_* bits the host accepts */
#define AZH_CIRCLE_MAX 32767
#define AZH_SD_EVERY_DEFAULT 30
#define AZH_MSG_MAX 256
#define AZH_MAX_FIELDS 256
#define AZH_MEM_MAX_LEN 0x4000000u             /* the core's cap on one guest read or write (patch 0001) */
#define AZH_MIC_MAX_BYTES (8u * 1024u * 1024u)  /* ABI 9: the largest mic feed, 87 s of 48 kHz mono s16 */
#define AZH_PAGE 4096u                         /* the guest page size azh_mem_probe steps by */
#define AZH_PROBE_MAX_PAGES 0x100000u          /* the whole 4 GiB space */
#define AZH_MAX_WATCH 32                       /* watch entries per batch (ABI 3) */
#define AZH_WATCH_MAX_WORDS 256                /* u32 words per entry */
#define AZH_WATCH_EVERY_MAX 100000
#define AZH_WATCH_AREA_OFF 696320              /* page-aligned, right after the map's pixels */
#define AZH_WATCH_AREA_BYTES 4194304           /* header + rows (fixed 4 MiB) */
#define AZH_WATCH_HDR_BYTES 64
#define AZH_WATCH_ROW_HDR 16
struct azh_watch { uint32_t addr, words; };             /* guest virtual address, u32 words to read there (ABI 10: the function azh_watch and a type azh_watch
                                                           cannot share one C name, so the struct is "struct azh_watch" plus azh_watch_t, as azh_stats) */
typedef struct azh_watch azh_watch_t;
typedef struct { char name[32]; int32_t offset, size; } azh_field;
#define AZH_THREAD_CURRENT 1u                  /* azh_thread.flags: the current thread of its core (live CPU) */
#define AZH_THREAD_NO_PID 0xFFFFFFFFu          /* azh_thread.pid of a thread with no owner process */
/* one guest thread (ABI 4, core patch 0009's lazpy_thread, the same 40 bytes): status is Azahar's ThreadStatus */
typedef struct { uint32_t tid, pid, status, core, priority, flags, pc, lr, sp, cpsr; } azh_thread;

typedef struct { int32_t frame, screens, format; } azh_shot_req;      /* frame: 1-based within the batch */

typedef struct {
    int32_t frames;                        /* retro_run calls in this batch, 1 to 100,000,000 */
    int32_t n_shots; azh_shot_req shots[AZH_MAX_SHOTS];
    char shot_dir[AZH_PATH_MAX];           /* PNGs: <shot_dir>/shot_<absolute frame, %06lld>_<top|bottom>.png */
    char sd_file[AZH_PATH_MAX]; char sd_text[256]; int32_t sd_every;  /* stop on sd_text in sd_file, every sd_every frames */
    char debug_text[256];                  /* our core: stop when the guest's debug output holds this text; empty: off */
    int32_t wall_limit_ms;                 /* stop after this many wall-clock milliseconds; 0: no limit */
    int32_t sd_from_end;                   /* 1: the SD matcher starts at the file's size when the batch starts */
    int32_t n_watch;                       /* ABI 3: watch entries (0: no rows); our core only */
    int32_t watch_every;                   /* one row every this many batch frames (0 means 1) */
    azh_watch_t watch[AZH_MAX_WATCH];
    int32_t exact_inputs;                  /* ABI 6: 1: every guest read between VBlank N and N+1 sees record N; core lazpy.3 */
    int32_t stop_on_fault;                 /* ABI 6: 1: stop at the end of the frame of the first unmapped CPU load/store */
} azh_batch;

typedef struct { int64_t frames_run, first_frame, last_frame; int32_t stop_reason, shots_done; double wall_s;
                 int64_t vblanks;                  /* guest VBlanks in this batch (input_poll_cb calls) */
                 char message[AZH_MSG_MAX];        /* the message that caused a guest stop; empty otherwise */
                 int32_t watch_rows;               /* ABI 3: watch rows written in this batch */
                 int32_t watch_status;             /* 0, or the first non-zero row status */
                 int64_t fault_frame;              /* ABI 6: absolute frame of the first fault; 0 when none */
                 int32_t fault_count;              /* faults seen in the batch up to the stop (0: none, or stop_on_fault off) */
                 uint32_t fault_addr, fault_pc;    /* the first fault's address and the JIT block's PC (approximate) */
                 int32_t fault_kind, fault_size;   /* AZH_FAULT_LOAD or _STORE; width in bytes */
                 uint32_t stop_addr, stop_value, stop_size;   /* ABI 10: a watchpoint's address, value and width (0 for a breakpoint or a step) */
                 uint32_t stop_pc, stop_pc_exact;  /* ABI 10: where the stop landed; pc_exact 1 when it is the instruction itself */
                 uint32_t stop_tid;                /* ABI 10: the stopped thread (after a thread switch, the thread now running); 0 with no stop */
                 int32_t frame_open;               /* ABI 11: 1 when the batch or step ended inside a frame (a debug stop); 0 at a frame boundary */
               } azh_result;

/* ABI 11: one change the host makes inside a batch, at the start of batch frame `frame` (see azh_events) */
enum { AZH_EV_CAMERA = 1, AZH_EV_NFC_PLACE = 2, AZH_EV_NFC_REMOVE = 3 };
#define AZH_CAMERA_COUNT 3                     /* ABI 11: camera ids 0..2 */
#define AZH_CAMERA_MAX_SIDE 2048               /* ABI 11: the longest side of a camera picture */
#define AZH_NFC_TAG_BYTES 540                  /* ABI 11: a plain tag file */
#define AZH_EVENTS_MAX 10000                   /* ABI 11: events in one list */
#define AZH_EVENTS_MAX_BYTES (64u * 1024u * 1024u)   /* ABI 11: all the lists' picture and tag bytes together */
typedef struct { int32_t frame, kind, cam, w, h, len; const uint8_t *data; } azh_event;

/* the function azh_stats and a type azh_stats cannot share one C name, so the struct is "struct azh_stats" (plus the
 * typedef azh_stats_t); its layout is the plan's */
struct azh_stats { int64_t frames; double wall_s, user_s, sys_s; int64_t peak_rss; char core_name[64], core_version[128];
                   int32_t is_lazpy_core; };
typedef struct azh_stats azh_stats_t;

typedef struct { uint32_t abi, size_batch, size_result, size_stats, size_layout, map_size, map_px_off, map_px_size;
                 uint32_t off_heartbeat, off_stop, off_msg, off_px_frame;
                 int32_t n_fields; azh_field fields[AZH_MAX_FIELDS]; } azh_layout;

int azh_open(const char *core, const char *sysdir, const char *log, const char *mapfile);
int azh_close(void);
int azh_set_option(const char *key, const char *value);
        /* after open, before boot; a later call for a key wins; an unknown key or value returns AZH_E_ARG */
int azh_boot(const char *app, const char *state_or_null); /* state: a savestate to load, or NULL */
int azh_run(const int32_t *inputs, int32_t n, const azh_batch *b, azh_result *out);
        /* n = number of input records (AZH_INPUT_INTS int32 each), not of ints; see docs/plans/phase-c.md 3.4 */
int azh_shot(int32_t screens, int32_t format, const char *path_prefix);  /* PNG: <prefix>_top.png / _bottom.png / _right.png (ABI 9: screens 1..7, a bit mask; RIGHT needs stereo) */
int azh_save_state(const char *path, int32_t *k_out);    /* k_out: VBlanks the save's drain ran */
int azh_load_state(const char *path);
int azh_state_mem_save(void **buf_out, size_t *len_out, int32_t *k_out);  /* an in-memory state (no SD); free it with azh_state_mem_free */
void azh_state_mem_free(void *buf);
int azh_state_mem_load(const void *buf, size_t len);      /* the app must be the one it was saved from; the SD is not touched */
int azh_read(uint32_t addr, uint32_t len, void *buf);    /* AZH_E_NEEDS_LAZPY_CORE on the stock core */
int azh_write(uint32_t addr, uint32_t len, const void *buf);
int azh_threads(azh_thread *out, int32_t max, int32_t *count);
        /* every guest thread; *count is the total even above max (retry larger); lazpy.2 core only (ABI 4) */
int azh_set_input(const int32_t rec[AZH_INPUT_INTS]);    /* sets the held state now (frame field ignored) */
int azh_audio_capture(const char *path_or_null);
        /* ABI 5. After azh_open: from now on the core's audio is written to path as raw interleaved int16 stereo
           (the file is truncated); NULL or "" stops and closes it. Off by default: nothing is kept or paid. */
int azh_audio_info(int64_t *frames_out, int32_t *rate_out);
        /* ABI 5. After azh_boot: stereo frames written since the last azh_audio_capture(path) and the core's sample
           rate in Hz; flushes the file. AZH_E_IO if a write failed. */
int azh_reset(void);
        /* ABI 7. After azh_boot: the core's own reset. Frame counters keep going; a shot before the next frame is
           AZH_E_ORDER; a failed reload (AZH_E_BOOT) leaves the host dead: only azh_close works. */
int azh_mem_probe(uint32_t addr, uint32_t pages, void *bitmap);
        /* ABI 7, our core only. addr is page aligned; bitmap holds (pages + 7) / 8 bytes: bit i (byte i/8, bit i%8) is 1
           when the guest page at addr + i * AZH_PAGE is mapped. An unmapped page is a 0 bit and logs nothing. */
int azh_mic_feed(const char *raw_path_or_null);
        /* ABI 9. Raw 48 kHz mono s16le, at most AZH_MIC_MAX_BYTES, an even size (AZH_E_ARG otherwise, AZH_E_IO on a read
           failure). After azh_open and before azh_boot it also makes the host answer the core's microphone request
           (without a feed the request is refused, as before). NULL or "" is silence. After azh_boot it swaps the feed
           and restarts the cursor at 0; it is AZH_E_ORDER when no feed was given before the boot. The guest hears the
           feed about 6.3 times slower than real time (the core reads 128 samples per frame): in order, run to run
           identical. The cursor also restarts at boot, azh_reset and every state load. */
int azh_mic_info(int64_t *delivered, int64_t *due, int32_t *state, int64_t *bytes);
        /* ABI 9. Samples handed to the core since the cursor restarted, samples due by frame count, 1 while the guest
           samples, and the live allocated feed bytes (0 with no feed). Any pointer may be NULL. */
int azh_regs(uint32_t tid, uint32_t out[AZH_REGS_N]);
        /* ABI 10, core lazpy.4. After azh_boot. The 84 words r0-r15, cpsr, VFP words 0-63, fpscr, fpexc of the thread tid, then word 83: the tid the core read
           (0xFFFFFFFF when the core is older and does not say; the host pre-fills it);
           AZH_TID_STOPPED: the stopped thread, else core 0's current one. AZH_E_ARG for a tid that does not exist,
           AZH_E_NEEDS_LAZPY_CORE on a core without the export. */
int azh_set_reg(uint32_t tid, uint32_t idx, uint32_t value);
        /* ABI 10, core lazpy.4. idx is the index of azh_regs' array (0..82). Same errors as azh_regs. */
int azh_step(uint32_t n, azh_result *out, int32_t *done);
        /* ABI 10, core lazpy.4. After azh_boot: n (1..AZH_STEP_MAX) single steps of the stopped thread (else core 0's current
           thread). *done gets the steps taken (it ends early on a thread switch or a breakpoint on another core). out
           (may be NULL) is zeroed, then stop_reason is AZH_STOP_THREAD_SWITCH, AZH_STOP_BREAKPOINT or 0 (the n steps ran) and
           stop_pc / stop_tid say where it ended. The host counts as stopped afterwards (azh_save_state is AZH_E_ORDER) until
           the next azh_run, azh_load_state or azh_reset. */
int azh_break(int32_t op, uint32_t addr, int32_t *count);
        /* ABI 10, core lazpy.4, JIT only. After azh_boot. op AZH_DBG_ADD / _DEL / _CLEAR; *count (may be NULL) is the list
           length after. AZH_E_UNSUPPORTED under the interpreter, AZH_E_ARG for a bad op or a full list (AZH_BREAK_MAX).
           A hit ends the running azh_run with AZH_STOP_BREAKPOINT; the next azh_run continues. */
int azh_watch(int32_t op, uint32_t addr, uint32_t len, int32_t kind, int32_t *count);
        /* ABI 10: a data watchpoint (AZH_WATCH_*), the core's lazpy_watch(op, addr, len, kind), looked up optionally:
           AZH_E_NEEDS_LAZPY_CORE on a core without it (core lazpy.4 before patch 0020 part 2). */
int azh_camera(int32_t cam, const uint8_t *rgb, int32_t w, int32_t h);
        /* ABI 11, core lazpy.5. After azh_boot, no frame open. Sets the picture camera `cam` (0..2) shows from now on: w x h
           (1..AZH_CAMERA_MAX_SIDE each) RGB bytes, rows top to bottom, 3 bytes a pixel; the host copies them. rgb NULL
           clears it to black (w and h are then ignored). Errors, in this order: AZH_E_ORDER before the boot,
           AZH_E_NEEDS_LAZPY_CORE ("camera / nfc needs core lazpy.5": the core lacks the exports; decided by the exports, not the
           version text), AZH_E_ORDER "a frame is open: run on first", AZH_E_ARG, then the core's
           codes (AZH_E_ARG -3, others below). */
int azh_nfc_place(const uint8_t *tag, int32_t len);
        /* ABI 11, core lazpy.5. Puts a plain NFC tag (len must be AZH_NFC_TAG_BYTES) on the reader; it stays until azh_nfc_remove.
           Same order of checks as azh_camera. Core codes: -2 AZH_E_ARG "not a plain (unencrypted) tag file; this project has no
           keys and cannot decrypt one"; -4 AZH_E_ORDER "a tag is on the reader: nfc_remove() first". */
int azh_nfc_remove(void);
        /* ABI 11. Takes the tag off. Returns no bytes: call azh_nfc_read first to keep them. Core code -5 AZH_E_ORDER "no tag on the reader". */
int azh_nfc_state(int32_t out[2]);
        /* ABI 11. out[0] the reader's state (0 off, 1 ready, 2 searching, 3 found, 4 removed, 5 mounted, 6 partly mounted),
           out[1] 1 when a tag is on the reader. Same order of checks as azh_camera. */
int azh_nfc_read(uint8_t *out, int32_t len);
        /* ABI 11. The tag on the reader as the guest last left it: len must be AZH_NFC_TAG_BYTES. AZH_E_ORDER "no tag on the reader" with none. */
int azh_events(const azh_event *ev, int32_t n);
        /* ABI 11. A list of changes for the NEXT azh_run only (a second call replaces it; n 0 clears it; the caller keeps each event's data
           alive until that azh_run returns; the host copies the structs, not the data). kind AZH_EV_CAMERA (cam, then w, h, len = w*h*3 and
           data, or data NULL for black), AZH_EV_NFC_PLACE (data, len AZH_NFC_TAG_BYTES) or AZH_EV_NFC_REMOVE. `frame` is the batch frame
           (1..frames) at whose start the host applies it, after that frame's inputs, in list order; frames never fall. Allowed with a frame
           open. azh_events itself checks n (0..AZH_EVENTS_MAX), NULL and the boot/exports; azh_run checks the whole list against the batch
           before anything changes (AZH_E_ARG naming the event's index; the sum of len at most AZH_EVENTS_MAX_BYTES; an event at frame 1 with a
           frame open: AZH_E_ORDER) and drops it however it ends. A core error at an event ends the batch before that frame, frames_run
           counting the frames before it, the text starting "frame N: ". Also dropped by azh_close,
           azh_reset and both state loads; a reset or load that is refused before the guest is touched keeps it. */
int azh_net_enable(const uint8_t *mac);
        /* ABI 11 (core lazpy.5). Switches local wireless on for this copy with a 6-byte address, after the boot and with no frame open; NULL
           switches it off (always AZH_OK on a booted core with the exports, also with a frame open). Errors, in this order: AZH_E_ORDER before
           the boot; AZH_E_NEEDS_LAZPY_CORE ("local wireless needs core lazpy.5": by the exports, not the version text); AZH_E_ORDER with a
           frame left open, text "a frame is open: run on first"; then the core: AZH_E_ORDER "the app already has local wireless open: join before the app opens it",
           AZH_E_NOMEM (off again). A copy with wireless on cannot be saved (azh_save_state and azh_state_mem_save are AZH_E_ORDER). Also
           switched off by azh_reset, azh_close and a state load that worked (both kinds): to go on, call it again with the address. */
int azh_net_put(const uint8_t *buf, int32_t len);
        /* ABI 11. Gives the app any number of packets (see HOST-API.md for the bytes), before azh_run, with no frame open. AZH_E_ORDER "wireless
           is off" when not enabled. The whole buffer is checked first (AZH_E_ARG "azh_net_put: packet N: <why>"); then one core call per
           packet: a packet nobody listens for is dropped and the call is still AZH_OK; a core refusal is AZH_E_CORE. */
int azh_net_take(uint8_t *buf, int32_t cap, int32_t *len);
        /* ABI 11. What the last azh_run sent: for each packet an i32 frame (the batch frame, little-endian) and then the packet. Allowed with a
           frame open. *len = the bytes (0 when off or nothing was sent) and the buffer is emptied; cap too small is AZH_E_ARG with *len the size
           needed and nothing lost. A failed batch leaves nothing; every azh_run empties the buffer first, also one that is
           refused, and both state loads do too (a load refused before the guest is touched does not). */
int azh_net_state(int32_t out[4]);
        /* ABI 11. out: open, open by the guest, connection status, node id. Allowed with a frame open; works whether or not azh_net_enable was
           called. */
int azh_stats(struct azh_stats *out);
int azh_abi_layout(azh_layout *out);
        /* Works in any state, before azh_open too. Writes only the 52 bytes before fields[], with n_fields 0, and never
           fields[]: a caller built with an older header passes a shorter record (7732 bytes in v1.5.0), and this call
           cannot know its size. abi and size_layout are enough for that caller to refuse the host. For the rows:
           azh_abi_layout_sized. */
int azh_abi_layout_sized(void *out, uint32_t size);
        /* ABI 11. The whole azh_layout, fields[] and n_fields included; size is the caller's own sizeof(azh_layout). Any
           other size, or out NULL: AZH_E_ARG with both sizes in the text and nothing written. Works in any state. */
/* ABI 12: the system controls (core lazpy.6). All need a successful azh_boot and are called between frames on the
 * emulation thread; while a debug stop has a frame open, azh_read_phys and the calls that change something are
 * AZH_E_ORDER. A core without the call's export: AZH_E_NEEDS_LAZPY_CORE. The core's codes: AZH_E_ARG (a refused
 * value), AZH_E_ORDER (not running, a message unread, the guest stopped by the debugger, the software renderer).
 * What the caller set with azh_battery_set, azh_slider, azh_steps, azh_voice_mask, azh_tex_watch and azh_cheat_set
 * is sent again after azh_load_state, azh_state_mem_load and azh_reset; the lid and POWER are not. */
int azh_lid_set(int32_t open);                  /* 0 closed, 1 open */
int azh_lid_get(void);                          /* 1 open, 0 closed, or a negative code */
int azh_battery_set(int32_t level, int32_t charging, int32_t adapter);     /* level 0..5, others 0 or 1; -1 = leave */
int azh_battery_get(int32_t out[3]);            /* level, charging, adapter */
int azh_power_press(void);                      /* AZH_E_ORDER: lid closed, message unread, no applet service yet */
int azh_voice_mask(uint32_t muted);             /* bit n mutes voice n of 24 */
/* rows of 40 words (0..23 state, 24..32 ADPCM, 33 last ended buffer; docs/HOST-API.md). Returns the rows written. */
int azh_voice_table(uint32_t *out, uint32_t row_words, uint32_t rows);
int azh_tex_watch(int32_t on);
/* rows of 16 words. Returns the rows written; *dropped counts the uses that found the list full. AZH_E_ORDER while not
 * watching. */
int azh_tex_list(uint32_t *out, uint32_t row_words, uint32_t rows, uint32_t *dropped);
int azh_read_phys(uint32_t addr, void *out, uint32_t len);      /* AZH_E_ARG: not inside one memory region */
int azh_slider(int32_t percent);                /* 0..100; -1 = the option's value */
int azh_steps(int32_t total, int32_t per_hour); /* -1 = the core's own */
int azh_cycles(uint64_t *out);
int azh_cheat_count(void);                      /* the count, or a negative code */
int azh_cheat_get(int32_t index, char *name, uint32_t max, int32_t *on);       /* name is cut to max, 0-terminated */
int azh_cheat_set(int32_t index, int32_t on);   /* index 0..count-1; over 4095 is AZH_E_ARG */

const char *azh_error(void);

#endif
