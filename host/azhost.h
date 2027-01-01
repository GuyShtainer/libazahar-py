/* azhost.h: the public API of libazhost (docs/PLAN.md 2.2, docs/plans/phase-a.md section 3).
 * Every function returns 0 or a negative AZH_E_*; azh_error() gives the last error text. No libretro or Vulkan
 * types here, and fixed-size arrays only in the structs, so ctypes needs no allocation. */
#ifndef AZHOST_H
#define AZHOST_H

#include <stddef.h>
#include <stdint.h>

#define AZH_ABI_VERSION 20                      /* 20: new pictures per screen counted in the host: azh_pictures, azh_pictures_read; card work and when threads last ran (core lazpy.17): azh_card_work, azh_thread_runs; 19: badly aligned 64-bit atomics, a stop at a chosen call, which instructions ran (core lazpy.16): azh_align, azh_break_call, AZH_STOP_CALL, azh_cover_ran_*; 18: scripted keyboard answers and SD card failures (core lazpy.15): azh_keyboard_*, azh_sd_fault*, AZH_STOP_KEYBOARD, azh_hot*; 17: drawing times with covered pixels (core lazpy.14); 16: counted debugger hits and numbered slices (core lazpy.13): azh_past_set, azh_past_read; 15: what the application does, HOME with the program held, the guest network, quiet crashes; 14: which code ran and the busy ticks (core lazpy.9): azh_cover_watch, azh_cover_read, azh_busy; a state of the other console is refused before anything changes; 13: the call log and the draw list (core lazpy.7): azh_calls_watch, azh_draw_watch, azh_draw_list; 12: the system controls (core lazpy.6): azh_lid_*, azh_battery_*, azh_power_press, azh_voice_*, azh_tex_*, azh_read_phys, azh_slider, azh_steps, azh_cycles, azh_cheat_*; 11: azh_camera, azh_nfc_place, azh_nfc_remove, azh_nfc_state, azh_nfc_read, azh_events (core lazpy.5), azh_result.frame_open, AZH_MAX_FIELDS 256; 10: azh_regs, azh_set_reg, azh_step, azh_break, azh_watch, stops 8-10, the stop_* result fields, completed-frame counting, stereo touch in left-eye coordinates (core lazpy.4); 9: azh_mic_feed, azh_mic_info, the right eye (AZH_SCREEN_RIGHT/ALL, the crop mode from citra_render_3d); 8: the input record grows to 15 ints (accel, gyro), the sensor interface; 7: azh_reset, azh_mem_probe; 6: exact inputs, C-stick, fault stop (core lazpy.3); 5: audio capture;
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
       AZH_STOP_THREAD_SWITCH = 10 /* ABI 10: a step ended because the stepped thread blocked or exited */,
       AZH_STOP_APP_ENDED = 11, AZH_STOP_APP_CRASHED = 12,     /* ABI 15: the program ended, or crashed */
       AZH_STOP_KEYBOARD = 13,                                 /* ABI 18: the software keyboard waits for an answer */
       AZH_STOP_CALL = 14 };      /* ABI 19: a listed system call is about to be made (core lazpy.16, azh_break_call) */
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
                 int32_t fault_count;              /* faults seen up to a fault stop or a crash (0: none, or another stop) */
                 uint32_t fault_addr, fault_pc;    /* the first fault's address and the JIT block's PC (approximate) */
                 int32_t fault_kind, fault_size;   /* AZH_FAULT_LOAD or _STORE; width in bytes */
                 uint32_t stop_addr, stop_value, stop_size;   /* ABI 10: a watchpoint's address, value and width (0 for a breakpoint or a step) */
                 uint32_t stop_pc, stop_pc_exact;  /* ABI 10: where the stop landed; pc_exact 1 when it is the instruction itself */
                 uint32_t stop_tid;                /* ABI 10: the stopped thread (after a thread switch, the thread now running); 0 with no stop */
                 int32_t frame_open;               /* ABI 11: 1 when the batch or step ended inside a frame (a debug stop); 0 at a frame boundary */
                   /* ABI 15: the details of a crash (empty, 0, 0 and -1 = unknown) and the application events waiting */
    char err_type[32];
    uint32_t err_pc, err_lr;
    int32_t err_tid;
    int32_t app_events;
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

/* ABI 16, core lazpy.13 (patch 0074): counted hits, for backwards debugging. While counting is on, a hit of a listed
 * breakpoint, of a watched range or (flag AZH_PAST_FAULTS) an unmapped load or store gets a number, 1 on, and the guest
 * goes on; only hit number stop_hit stops the running azh_run. The CPU's run slices are numbered too, 0 on, and one of
 * them can be given a smaller tick budget and stopped at its end. One instruction (or one system call) that touches
 * several watched words is one hit. Needs the JIT and exact_watch. A state load or a reset turns counting off.
 *
 * azh_past_set: op AZH_PAST_OFF; AZH_PAST_START (all counters to zero, counting on); AZH_PAST_TARGET (new stop
 * targets, counters kept; only while counting). stop_hit 0: no stop at a hit. stop_ticks 0: no slice stop; else slice
 * number stop_slice gets at most that many ticks and the run stops when it ends. A block may run a little over, and a
 * system call's ticks come in one step (thousands): a budget that falls inside them ends where the call ends. flags:
 * AZH_PAST_FAULTS or 0. AZH_E_ARG for a bad op or flags (or AZH_PAST_TARGET while off), AZH_E_UNSUPPORTED without the
 * JIT and exact_watch, AZH_E_ORDER with an unread stop, AZH_E_NEEDS_LAZPY_CORE on an older core.
 *
 * The stop: a hit ends azh_run with AZH_STOP_BREAKPOINT (a counted breakpoint) or AZH_STOP_WATCHPOINT (watch or
 * unmapped access); a slice stop with AZH_STOP_BREAKPOINT at the next instruction, listed or not. azh_past_read says
 * which. A stop at an exact breakpoint or access is before that instruction took effect: registers, and for a store the
 * watched ranges, are as before it (words it stores outside them stay written); the next azh_run runs it once without counting it again. Not exact (a system
 * call, LDREX/STREX): the instruction has run.
 *
 * azh_past_read: `out` holds max_rows rows of 64-bit words; *rows gets the rows written, or AZH_PAST_GONE when row
 * `first` is older than the rows kept (the newest 1024 hits, 65536 slices).
 *   AZH_PAST_STATUS (first ignored, 1 row of 12): 0 counting on, 1 unmapped accesses counted, 2 hits so far, 3 slices
 *     begun, 4 number of the present (newest) slice, 5 its core, 6 its thread id, 7 its ticks so far, 8 why stopped
 *     (0 not, 1 at hit stop_hit, 2 at the end of slice stop_slice), 9 stop_hit, 10 stop_slice, 11 stop_ticks.
 *   AZH_PAST_HITS (from hit number `first`, 9 words): 0 number, 1 kind (1 breakpoint, 2 watched read, 3 watched write,
 *     4 unmapped load, 5 unmapped store), 2 address (of the breakpoint or the access), 3 pc (of the instruction; not
 *     exact in a system call), 4 thread id, 5 core, 6 flags (1 exact, 2 in a system call), 7 slice, 8 bytes accessed (0
 *     for a breakpoint). One instruction is one hit for its reads and one for its writes: 2 and 8 then cover every
 *     listed byte of it. A system call that writes apart is a hit for each part.
 *     A stop inside an instruction comes at its first listed word; the rest is added when going on repeats it, also
 *     after AZH_PAST_START, or AZH_PAST_OFF and a start again (the repeat is followed only while counting is on). With
 *     `first` 0: the row of the last stop inside an instruction that was run again, with what the repeat reached so far
 *     (0 rows: none). Its number is of the counting it stopped in. A load or a reset drops it.
 *   AZH_PAST_SLICES (from slice number `first`, 4 words): 0 number, 1 thread id, 2 core, 3 ticks it ran (0 while it
 *     runs). */
#define AZH_PAST_OFF 0
#define AZH_PAST_START 1
#define AZH_PAST_TARGET 2
#define AZH_PAST_FAULTS 1u
#define AZH_PAST_STATUS 0u
#define AZH_PAST_HITS 1u
#define AZH_PAST_SLICES 2u
#define AZH_PAST_STATUS_WORDS 12
#define AZH_PAST_HIT_WORDS 9
#define AZH_PAST_SLICE_WORDS 4
#define AZH_PAST_GONE (-1)
int azh_past_set(int32_t op, uint64_t stop_hit, uint64_t stop_slice, uint32_t stop_ticks, uint32_t flags);
int azh_past_read(uint32_t what, uint64_t first, uint64_t *out, uint32_t max_rows, int32_t *rows);

/* ABI 13: the call log and the draw list (core lazpy.7). This block is the one description of both: the core's exports
 * and hooks, the row layouts, the host's calls and the worker's operations. Both are off until asked for, only read
 * the guest, and change no state file. All values are little-endian, as the CPU writes them.
 *
 * Core side. Exports (core/EXPORTS):
 *   void lazpy_frame(uint64_t frame)          a new frame starts; its number is frame_total after it has run. The host
 *                                             calls it before retro_run, only while a list is on and no frame is open.
 *                                             It also calls it with the number of the last frame run (before a calls
 *                                             watch): the draw list is emptied only when the number changes
 *   int lazpy_calls_watch(void *memory, size_t bytes, int mode)   mode AZH_CALLS_*; memory holds the ring below,
 *                                             bytes >= AZH_CALL_RING_BYTES; mode off ignores memory. 0, -1 no game,
 *                                             -3 refused. It always drops the old binding first. After a reset, a
 *                                             state load or an app restart it writes a mark row; the rows stay
 *   int lazpy_calls_waiting(void)             writes every thread's present status into the thread table; the host
 *                                             calls it after each frame and after a load or a reset. 0 or -1
 *   int lazpy_draw_watch(int on)              0, -1 no game
 *   int lazpy_draw_list(uint32_t *out, uint32_t row_words, uint32_t rows, uint32_t *dropped)
 *                                             the rows of the frame since the last lazpy_frame: the count copied,
 *                                             -1 not watching; *dropped = rows that found the list full
 *   int lazpy_gpu_load(uint32_t *out, uint32_t words)        (lazpy.14) the load of the same frame: at most `words` of
 *                                             AZH_GPU_LOAD_WORDS; the count written, -1 not watching, -3 bad arguments
 * lazpy_draw_watch(3) counts the pixels of every draw too (lazpy.14); an older core takes 3 as 1.
 * Hooks (lazpy/hooks.h in patch 0026; a part sets its own pointers inside its watch export): calls_frame and
 * draws_frame (from lazpy_frame), calls_reload and draws_reload (Reload::Reset from retro_reset, Reload::State from
 * retro_unserialize: the core drops its binding, the host then watches again), svc_before / svc_after and
 * app_restarted (patch 0039 adds their call sites), draw_arrays, draw_immediate, gpu_fill, gpu_transfer (patch 0042), gpu_words (patch 0075).
 *
 * The ring (calls.ring, a file the host maps): azh_call_head, then AZH_CALL_ROWS azh_call_row, then AZH_CALL_THREADS
 * azh_call_thread. Python only reads the file. Row number n (from 0) lives at n % AZH_CALL_ROWS. Its writer stores
 * seq = 2n+1, fills the row, then stores seq = 2n+2 with release order, then head.rows_written = n+1; a reader skips
 * a row whose seq is odd, not the expected one, or changes while it copies. seq 0: never written. A thread entry's
 * seq is odd while it is written and even after. A new thread takes a free entry, then the entry of an ended thread;
 * head.threads_over counts the threads that have none now. A blocking system call's row says AZH_CALL_WAITING; its
 * result is "not seen" (AZH_CALL_UNSEEN) once the thread makes its next call or no longer waits after a frame.
 * A service request with a command Azahar does not implement, and (mode all) a system call number it has no handler
 * for, say AZH_CALL_UNIMPLEMENTED: nothing was done, and no result is to be read. A successful SendSyncRequest (0x32)
 * makes no system-call row when the mode is services or all (its service row says more); a failed one closes the
 * thread's open service row with that result, else writes an svc row. */
enum { AZH_CALLS_OFF = 0, AZH_CALLS_SERVICES = 1, AZH_CALLS_ALL = 2 };
enum { AZH_CALL_SERVICE = 1, AZH_CALL_SVC = 2, AZH_CALL_MARK = 3 };    /* azh_call_row.kind; a mark's text is in path */
enum { AZH_CALL_DONE = 1 /* the answer is in the row */, AZH_CALL_WAITING = 2 /* not answered yet */,
       AZH_CALL_UNSEEN = 3 /* returned after a wait; the result was not seen */,
       AZH_CALL_BEFORE_LOG = 4 /* was waiting before the log: which call is not known */,
       AZH_CALL_UNIMPLEMENTED = 5 /* Azahar has no handler for it */ };
/* azh_call_thread.status: the kernel's ThreadStatus. 2..7 are waiting */
enum { AZH_THREAD_RUNNING = 0, AZH_THREAD_READY = 1, AZH_THREAD_WAIT_ARB = 2, AZH_THREAD_WAIT_SLEEP = 3,
       AZH_THREAD_WAIT_IPC = 4, AZH_THREAD_WAIT_SYNCH_ANY = 5, AZH_THREAD_WAIT_SYNCH_ALL = 6,
       AZH_THREAD_WAIT_HLE_EVENT = 7, AZH_THREAD_DORMANT = 8, AZH_THREAD_DEAD = 9 };
enum { AZH_ENTRY_FREE = 0, AZH_ENTRY_LIVE = 1, AZH_ENTRY_ENDED = 2 };  /* azh_call_thread.state */

#define AZH_CALL_MAGIC 0x4C43414Cu              /* "LACL": azh_call_head.magic, written by the core's watch */
#define AZH_CALL_ROWS 4096u
#define AZH_CALL_THREADS 64u
#define AZH_CALL_WORDS 8                        /* words kept of a request and of an answer */

typedef struct {
    uint32_t magic, mode;                       /* AZH_CALL_MAGIC, AZH_CALLS_* */
    uint64_t frame;                             /* the frame now (lazpy_frame) */
    uint64_t rows_written;
    uint32_t threads_over, reserved[9];
} azh_call_head;                                /* 64 bytes */

typedef struct {
    uint64_t seq;
    uint64_t frame;
    uint32_t kind, process, thread;             /* AZH_CALL_*, process id, thread id */
    uint32_t status, svc, result;               /* AZH_CALL_DONE ..; svc number (0x32 on a service row); the result */
    uint32_t request_count, answer_count;       /* true word counts; the arrays keep the first AZH_CALL_WORDS */
    uint32_t request[AZH_CALL_WORDS];           /* service: command buffer; svc: r0-r3 before */
    uint32_t answer[AZH_CALL_WORDS];            /* service: command buffer; svc: r0, r1 after */
    char port[16];                              /* 0-terminated, cut if longer; empty for a session without a port */
    char function[48];                          /* 0-terminated; empty when not known */
    char path[80];                              /* the session's name (a file path), its end if too long */
} azh_call_row;                                 /* 256 bytes */

typedef struct {
    uint64_t seq;
    uint32_t state, process, thread, status;    /* AZH_ENTRY_*, ids, AZH_THREAD_* now */
    uint32_t reserved[2];
    azh_call_row last;                          /* a copy of the thread's last row; last.seq 0 = none yet */
} azh_call_thread;                              /* 288 bytes */

#define AZH_CALL_RING_BYTES (sizeof(azh_call_head) + AZH_CALL_ROWS * sizeof(azh_call_row) \
                             + AZH_CALL_THREADS * sizeof(azh_call_thread))

/* One row of the draw list: 32 words, read from the GPU registers when the draw, fill or copy starts. Formats are the
 * PICA200's own register numbers. Fields a kind does not use are 0. */
enum { AZH_DRAW_DRAW = 1, AZH_DRAW_FILL = 2, AZH_DRAW_COPY = 3 /* display transfer */, AZH_DRAW_TEXCOPY = 4 };
enum { AZH_DRAW_TEST_DEPTH = 1, AZH_DRAW_TEST_ALPHA = 2, AZH_DRAW_TEST_STENCIL = 4 };
#define AZH_DRAW_ROWS 2048u
#define AZH_DRAW_WORDS 32u

typedef struct {
    uint32_t number, kind, vertices, topology;  /* from 0 in the frame; vertices and the topology register of a draw */
    uint32_t addr, width, height, format;       /* the target: colour buffer, filled range (width = bytes), or copy
                                                   destination; physical addresses */
    uint32_t source_addr, source_width, source_height, source_format;       /* copies */
    uint32_t tex_addr[3], tex_size[3], tex_format[3];       /* draws; tex_size = width << 16 | height, 0 = unit off */
    uint32_t blend_on, blend;                   /* 0 or 1; the blend function register */
    uint32_t tests, depth_func, alpha_func, stencil_func;   /* AZH_DRAW_TEST_* that are on, and their functions */
    uint32_t depth_addr, value, screen;         /* value of a fill; screen a copy feeds: 0 none, 1 top, 2 bottom */
    uint32_t reserved[2];                       /* a draw while pixels are counted (lazpy.14): its pixels, low and high
                                                   word, with AZH_DRAW_PIXELS in the high one and, for a draw that cannot
                                                   be followed, AZH_DRAW_NOT_FOLLOWED; else both 0 */
} azh_draw_row;                                 /* 128 bytes */
#define AZH_DRAW_PIXELS 0x80000000u
#define AZH_DRAW_NOT_FOLLOWED 0x40000000u

/* The words of azh_gpu_load (lazpy.14): the load of one frame. Each pair is one number, low word first. */
enum { AZH_LOAD_FRAME = 0, AZH_LOAD_LISTS = 2,  /* command lists read; a jump starts another */
       AZH_LOAD_NOT_FOLLOWED = 3,               /* draws whose pixels are not known */
       AZH_LOAD_WORDS = 4,                      /* words of the command lists that were read */
       AZH_LOAD_PIXELS = 6,                     /* pixels filled, by the triangles' area */
       AZH_LOAD_FLAGS = 8 };                    /* 1: the pixels are counted */
#define AZH_GPU_LOAD_WORDS 9u

#ifdef __cplusplus
#define AZH_SIZE_IS(type, bytes) static_assert(sizeof(type) == (bytes), #type " layout")
#else
#define AZH_SIZE_IS(type, bytes) _Static_assert(sizeof(type) == (bytes), #type " layout")
#endif
AZH_SIZE_IS(azh_call_head, 64);
AZH_SIZE_IS(azh_call_row, 256);
AZH_SIZE_IS(azh_call_thread, 288);
AZH_SIZE_IS(azh_draw_row, AZH_DRAW_WORDS * 4u);

/* Host calls. Booted, on the emulation thread, between frames; the switches and azh_draw_list refuse an open frame
 * (AZH_E_ORDER). A core without the export: AZH_E_NEEDS_LAZPY_CORE. What was switched on is switched on again after
 * azh_load_state, azh_state_mem_load and azh_reset (the draw list is then empty).
 * Worker operations (python/libazahar/_worker.py): "calls_watch" (path, mode), "draw_watch" (on), "draw_list" ()
 * -> (rows as bytes, AZH_DRAW_WORDS words each; dropped), "gpu_load" () -> (the AZH_GPU_LOAD_WORDS words).
 * azh_draw_watch: on 0, 1, or 3 = with the pixels of every draw (core lazpy.14, else AZH_E_NEEDS_LAZPY_CORE and
 * nothing changes). azh_gpu_load (core lazpy.14) returns the words written; it needs the draw watch. */
int azh_calls_watch(const char *path, int32_t mode);        /* path: the ring file to make; unused with mode off.
 * Off then on with the same path keeps the rows; another path makes a new file. azh_close switches the log off. */
int azh_draw_watch(int32_t on);
int azh_draw_list(uint32_t *out, uint32_t row_words, uint32_t rows, uint32_t *dropped);    /* returns the rows */
int azh_gpu_load(uint32_t *out, uint32_t words);

/* ABI 14 (core lazpy.9; a core without the export: AZH_E_NEEDS_LAZPY_CORE). Booted, between frames.
 * azh_cover_watch: note which code runs in [start, start + bytes), both multiples of 4, at most 63 MB; bytes 0 = off.
 * Every call that works clears the marks. A load or a reset keeps the marks and the watch.
 * azh_cover_read: copies the marks, (bytes / 4 + 7) / 8 bytes, lowest bit first: bit n = a block of code that starts in
 * the 4 bytes at start + 4n has been translated to run. Returns the bytes written; AZH_E_ORDER while off.
 * azh_busy: four numbers, one per processor core: the ticks (268,111,856 a second) in which it had something to run,
 * since the core started or a state was loaded. Only a difference with no load or reset between means something.
 * Worker operations: "cover_watch" (start, bytes), "cover_read" (bytes) -> bytes, "busy" () -> 4 ints. */
int azh_cover_watch(uint32_t start, uint32_t bytes);
int azh_cover_read(uint8_t *out, uint32_t cap);
int azh_busy(uint64_t out[4]);

/* ---- ABI 15: what the application does, HOME with the program held, the guest's network, quiet crashes ----
 * Worker operations: app_events, running, home_resume, home_close, net_mode. All five need a successful azh_boot and a
 * core that has the export: without it AZH_E_NEEDS_LAZPY_CORE, "needs core lazpy.10 or newer". The three that change
 * something also refuse an open frame. */
enum {                                  /* azh_app_event.kind */
    AZH_APP_START = 1,
    AZH_APP_END = 2,
    AZH_APP_JUMP = 3,
    AZH_APP_SUSPEND = 4,
    AZH_APP_RESUME = 5,
    AZH_APP_CRASH = 6
};
enum {                                  /* azh_running_t.state */
    AZH_RUNNING_NONE = 0,
    AZH_RUNNING_ON = 1,
    AZH_RUNNING_SUSPENDED = 2,
    AZH_RUNNING_ENDED = 3,
    AZH_RUNNING_CRASHED = 4
};
#define AZH_APP_EVENTS_MAX 64           /* rows the host keeps; later ones are counted as dropped */

typedef struct {
    int64_t frame;                      /* the frame it happened in */
    uint64_t title_id;                  /* from here on the core's row of lazpy_app_events */
    int32_t kind;
    uint32_t pc, lr;
    int32_t tid;
    char name[16], detail[64];
} azh_app_event;

typedef struct {
    uint64_t title_id;
    int32_t state;
    uint32_t pid;
    char name[16];
} azh_running_t;
AZH_SIZE_IS(azh_app_event, 112);
AZH_SIZE_IS(azh_running_t, 32);

/* step 0 before faulthandler, step 1 after it; fd gets the text. Not on Windows. */
int azh_crash_quiet(int fd, int step);
/* up to max rows, oldest first, taken off the host's list; returns how many. *dropped (may be NULL): rows lost because
 * the list was full, since the last call. */
int azh_app_events(azh_app_event *out, int32_t max, int32_t *dropped);
int azh_running(azh_running_t *out);
/* AZH_E_ORDER when no program is held, or when a real HOME Menu runs */
int azh_home_resume(void);
int azh_home_close(void);
int azh_net_mode(int32_t mode);         /* 0 on, 1 off, 2 loopback */

/* ABI 18, core lazpy.15: scripted answers for the software keyboard. An answer (UTF-8 text and a button) waits in line,
 * up to AZH_KEY_WAITING_MAX, and one is taken each time the app asks. With none given the keyboard behaves as before. An
 * answer that the keyboard's rules refuse, or an app that asks again when the line is used up, leaves the keyboard open:
 * the batch ends at that frame with AZH_STOP_KEYBOARD and the result's message says why, and no state is saved
 * (AZH_E_ORDER) until another answer or azh_keyboard_clear lets the app go on. azh_keyboard_clear drops the line and the
 * rows. azh_keyboard_rows copies the newest rows, oldest first, one per asking, and returns how many; info may be NULL.
 * azh_keyboard_marks reads (set 0) or puts back (set 1) the line's start, next answer and end and the rows made since
 * the last clear, for going back: rows made after the mark are no longer given out. The line is outside every state: a
 * load or a reset keeps it. */
enum { AZH_KEY_OK = 0, AZH_KEY_CANCEL = 1, AZH_KEY_MIDDLE = 2 };
enum { AZH_KEY_SCRIPTED = 1, AZH_KEY_GIVEN = 2, AZH_KEY_REFUSED = 4, AZH_KEY_APP_AGAIN = 8, AZH_KEY_APP_CLOSED = 16 };
enum { AZH_KEY_RULE_NONE = 0, AZH_KEY_RULE_LENGTH = 1, AZH_KEY_RULE_MEMORY = 2, AZH_KEY_RULE_EMPTY = 3,
       AZH_KEY_RULE_BLANK = 4, AZH_KEY_RULE_FIXED = 5, AZH_KEY_RULE_DIGITS = 6, AZH_KEY_RULE_AT = 7,
       AZH_KEY_RULE_PERCENT = 8, AZH_KEY_RULE_BACKSLASH = 9, AZH_KEY_RULE_BUTTON = 10, AZH_KEY_RULE_USUAL = 11 };
#define AZH_KEY_WAITING_MAX 64
#define AZH_KEY_ROWS_MAX 64             /* rows the core keeps; info->missed counts the older ones */
#define AZH_KEY_TEXT_BYTES 4096         /* an answer's UTF-8 text with its end */

typedef struct {
    uint64_t seq, frame;                /* frame UINT64_MAX: the batch that made the row has not ended a frame */
    uint32_t answer;                    /* its number in the line since the last clear, from 1; 0: today's answer */
    uint32_t flags, rule, button;       /* AZH_KEY_*; button 0 ok, 1 cancel, 2 middle */
    uint32_t buttons, submits;          /* how many; bit i: slot i (0 left, 1 middle, 2 right) hands over the text */
    uint32_t max_length, max_digits, valid_input, filter_flags, password_mode, type, multiline, memory_chars;
    char hint[256], button_text[3][64], initial[512], text[AZH_KEY_TEXT_BYTES], app_said[1024];
} azh_keyboard_row;
typedef struct {
    uint64_t total, missed;             /* rows since the last clear; of them no longer kept */
    uint32_t waiting, refused;          /* the keyboard waits now; an answer was refused since the last frame run */
} azh_keyboard_info;
AZH_SIZE_IS(azh_keyboard_row, 6152);
AZH_SIZE_IS(azh_keyboard_info, 24);

int azh_keyboard_answer(const char *utf8, int32_t button);
int azh_keyboard_clear(void);
int azh_keyboard_rows(azh_keyboard_row *out, int32_t max, azh_keyboard_info *info);
int azh_keyboard_marks(uint64_t marks[4], int32_t set);

/* ABI 18, core lazpy.15: SD card failures on request, for the SD card's archives and files only. `after`: with FULL the
 * bytes that still fit, with WRITE the bytes written before the one failure. `code`: the result the app gets, 0 for the
 * core's (guesses). `failed` 1: WRITE's one failure is over already, for going back. Outside every state. */
enum { AZH_SD_OK = 0, AZH_SD_FULL = 1, AZH_SD_WRITE = 2, AZH_SD_LOCKED = 3, AZH_SD_OUT = 4 };
int azh_sd_fault(int32_t kind, uint64_t after, uint32_t code, int32_t failed);
int azh_sd_fault_state(int32_t *kind, uint64_t *left, int32_t *failed);

/* ABI 18, core lazpy.15: time by function. While counting, every guest tick that the app's code hands to the clock is
 * booked to the block of code, the guest thread and the processor core that used it, at the scale the clock takes it at
 * (a clock over or under 100 %). The ticks a system call costs are in info->total and in emu.busy, and in no row, so
 * info->total is the sum of the rows and of those (within a tick a row when the clock is scaled). Counting drops the code translated so far and each block then carries a probe; off (the state after
 * azh_boot), no block has one. The table is outside every state: a load or a reset keeps it and the counting goes on.
 * azh_hot: STOP keeps the rows, CLEAR forgets them and the total, HOLD books nothing until RESUME (for running counted
 * frames again); STOP and CLEAR leave a hold as it is. AZH_E_UNSUPPORTED from START with the interpreter. azh_hot_read
 * copies rows `first` .. first + max - 1 and returns how many; out may be NULL with max 0, info may be NULL. Rows come
 * thread by thread in the order in which each first ran, and in one thread in the order in which the blocks were first
 * translated; a block that used no tick has no row. Block 0xFFFFFFFF holds what did not fit in the core's 262,144
 * columns. Call between frames. Times are the emulator's, not a console's. */
enum { AZH_HOT_STOP = 0, AZH_HOT_START = 1, AZH_HOT_CLEAR = 2, AZH_HOT_HOLD = 3, AZH_HOT_RESUME = 4 };
typedef struct {
    uint32_t block, thread, core, zero;  /* the block's first address, the guest thread's id, the processor core */
    uint64_t ticks;
} azh_hot_row;
typedef struct {
    uint64_t total, rows;
    uint32_t on, held;
} azh_hot_info;
AZH_SIZE_IS(azh_hot_row, 24);
AZH_SIZE_IS(azh_hot_info, 24);

int azh_hot(int32_t op);
int azh_hot_read(uint64_t first, azh_hot_row *out, int32_t max, azh_hot_info *info);

/* ABI 19, core lazpy.16 (a core without the export: AZH_E_NEEDS_LAZPY_CORE). Booted.
 * azh_align: LDREXD and STREXD at an address that does not divide by 8, counted since the boot, replays of a rewind
 * included: how many loads and stores, and the address, kind (1 load, 2 store; 0 none yet) and guest thread of the
 * first. The count names no instruction: boot with the core option citra_lazpy_align_stop=on and the program ends as a
 * data abort at the first one (AZH_E_UNSUPPORTED here then if the interpreter runs). The 4- and 2-byte forms are not
 * looked at. */
typedef struct { uint32_t loads, stores, addr, kind, tid; } azh_align_info;
AZH_SIZE_IS(azh_align_info, 20);
int azh_align(azh_align_info *out);

/* ABI 19, core lazpy.16, JIT only: stop before a chosen system call is made. op AZH_DBG_ADD / _DEL / _CLEAR. kind
 * AZH_CALLSTOP_SVC: `number` is the system call; _PORT: any request to port `port`; _PORT_WORD: a request to `port` whose
 * first command word is `number`; _WORD: a request with that word to any port. `port` (1 to 11 printable letters) is
 * read for _PORT and _PORT_WORD only, `number` for all but _PORT. At most AZH_CALL_STOPS_MAX. A hit ends azh_run with
 * AZH_STOP_CALL: stop_addr = the system call, stop_value = the request's first command word (else 0), stop_pc = the SVC
 * instruction, which has not run; the next azh_run makes the call. A load or a reset empties the list. */
enum { AZH_CALLSTOP_SVC = 1, AZH_CALLSTOP_PORT = 2, AZH_CALLSTOP_PORT_WORD = 3, AZH_CALLSTOP_WORD = 4 };
#define AZH_CALL_STOPS_MAX 8
int azh_break_call(int32_t op, uint32_t kind, uint32_t number, const char *port);

/* ABI 19, core lazpy.16: which ARM instructions ran. As azh_cover_watch and azh_cover_read (same range rules, a table
 * of its own), but bit n = the ARM instruction at start + 4n was translated to run: every unconditional one of a block
 * that ran, and B, BL, BX and BLX whatever their condition. A conditional instruction other than those, and Thumb code,
 * get no mark. */
int azh_cover_ran_watch(uint32_t start, uint32_t bytes);
int azh_cover_ran_read(uint8_t *out, uint32_t cap);

/* ABI 20: how many new pictures each screen got, counted in the host without waiting for the GPU. Booted, between
 * frames. op: AZH_PICTURES_START clears the numbers and counts from now (the picture on the screen now is the base,
 * if there is one, else the first completed frame is); AZH_PICTURES_STOP keeps the numbers. After each completed
 * frame of azh_run the picture is copied and, one frame later, compared with the one before: the top screen (left eye)
 * and the bottom one apart, colour only. compared = the comparisons made. still_* is the longest time one picture
 * stood, in frames, its first one included, and that frame's absolute number. A state load or azh_reset is a cut
 * (cuts + 1): nothing is compared across it. AZH_E_ORDER before the boot or (START) inside an open frame;
 * AZH_E_UNSUPPORTED from START and from azh_pictures_read for a picture that is neither 400x480 nor the
 * side-by-side stereo one, also when its size changes while counting. */
enum { AZH_PICTURES_STOP = 0, AZH_PICTURES_START = 1 };
typedef struct {
    int64_t compared, new_top, new_bottom;
    int64_t still_top, still_top_at, still_bottom, still_bottom_at;
    int32_t on, cuts;
} azh_pictures_info;
AZH_SIZE_IS(azh_pictures_info, 64);
int azh_pictures(int32_t op);
int azh_pictures_read(azh_pictures_info *out);

/* ABI 20, core lazpy.17 (a core without the export: AZH_E_NEEDS_LAZPY_CORE). Booted, also inside an open frame.
 * azh_card_work: what any program asked of the file service since the core was loaded, AZH_CARD_WORK numbers: five for
 * the SD card's own archives, five for RomFS, five for the rest, each five: good opens, read requests, bytes read, write
 * requests, bytes written. A load does not change them; only a difference means something.
 * azh_thread_runs: the threads of azh_threads, with whether each may be scheduled and the guest tick at which it last
 * stopped running. *count gets the total even when it exceeds max; min(total, max) rows are written.
 * Worker operations: "card_work" () -> 15 ints, "thread_runs" () -> [(tid, flags, tick)]. */
#define AZH_CARD_WORK 15
#define AZH_RUN_SCHEDULABLE 1u                 /* azh_thread_run.flags */
typedef struct { uint32_t tid, flags; uint64_t tick; } azh_thread_run;
AZH_SIZE_IS(azh_thread_run, 16);
int azh_card_work(uint64_t out[AZH_CARD_WORK]);
int azh_thread_runs(azh_thread_run *out, int32_t max, int32_t *count);

const char *azh_error(void);

#endif
