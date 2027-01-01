/* azh_internal.h: the one state struct and the prototypes shared by the host's files. Everything else is file-static.
 *
 * Function-pointer exception (C golden rule 9, documented): function pointers appear only for (1) the libretro
 * callbacks and the core's retro_* table, (2) the Vulkan interface callbacks, (3) the two Vulkan proc tables, (4) the exports of our core (mem.c, dbg.c). */
#ifndef AZH_INTERNAL_H
#define AZH_INTERNAL_H

#include <pthread.h>
#include <stdarg.h>
#include <stddef.h>
#include <stdint.h>

#define VK_NO_PROTOTYPES
#include <libretro.h>
#include <libretro_vulkan.h>

#include "azh_pure.h"
#include "azhost.h"
#ifdef _WIN32
#include "plat/win_compat.h"
#define AZH_FMT gnu_printf
#else
#define AZH_FMT printf
#endif

/* ---- host.map layout (hostmap.c) ---- */
#define AZH_MAP_HEADER 4096u
#define AZH_MAP_PX_SIZE (400u * 240u * 4u + 320u * 240u * 4u)      /* top RGBA, then bottom RGBA: 691,200 */
#define AZH_MAP_SIZE (AZH_WATCH_AREA_OFF + AZH_WATCH_AREA_BYTES)    /* 4,890,624: header, pixels, watch area */
#define AZH_MAP_PX_END (AZH_MAP_HEADER + AZH_MAP_PX_SIZE)           /* 695,296; the watch area starts at the next page */
#define AZH_MAP_OFF_WATCH_ROWS 696320u    /* = AZH_WATCH_AREA_OFF: u32 rows written */
#define AZH_MAP_OFF_WATCH_ROW_BYTES 696324u
#define AZH_MAP_OFF_WATCH_WORDS 696328u
#define AZH_MAP_OFF_WATCH_SEQ 696332u
#define AZH_MAP_OFF_WATCH_FIRST 696336u   /* i64 */
#define AZH_MAP_OFF_WATCH_DATA 696384u    /* AZH_WATCH_AREA_OFF + AZH_WATCH_HDR_BYTES */
#define AZH_MAP_OFF_HEARTBEAT 16u
#define AZH_MAP_OFF_STOP 24u
#define AZH_MAP_OFF_MSGLEN 28u
#define AZH_MAP_OFF_MSG 32u
#define AZH_MAP_MSG_MAX 1024u
#define AZH_MAP_OFF_SIZES 1056u
#define AZH_MAP_OFF_PXFRAME 1072u
#define AZH_MAP_OFF_FRAME_TOTAL 1080u
#define AZH_MAP_OFF_VBLANKS_TOTAL 1088u
#define AZH_MAP_OFF_MSG_SEQ 1096u
#define AZH_MAP_OFF_PID 1100u
#define AZH_MAP_OFF_EXIT_CODE 1104u
#define AZH_MAP_VERSION 3u

/* ---- log levels (same numbers as retro_log_level) ---- */
enum { AZH_LOG_DEBUG = 0, AZH_LOG_INFO = 1, AZH_LOG_WARN = 2, AZH_LOG_ERROR = 3 };

/* ---- call phases ---- */
enum { AZH_PH_NONE = 0, AZH_PH_OPEN = 1, AZH_PH_BOOTED = 2, AZH_PH_DEAD = 3 /* boot failed: only close works */ };

#define AZH_MAX_OPTS 128
#define AZH_OPT_KEY_MAX 64
#define AZH_OPT_VAL_MAX 128
#define AZH_SEEN_MAX 64
#define AZH_LASTMSG_MAX 1024                    /* the last SET_MESSAGE text kept in the state */

typedef struct {
    char key[AZH_OPT_KEY_MAX];
    char *allowed;                  /* "a|b|c" copied from the core's "desc; a|b|c" (owned) */
    char value[AZH_OPT_VAL_MAX];    /* meaningful only when is_set */
    int is_set;
    int warned;
} azh_opt;

/* the 25 symbols of libretro.osx.def */
typedef struct {
    void *dl;
    unsigned (*api_version)(void);
    void (*set_environment)(retro_environment_t);
    void (*set_video_refresh)(retro_video_refresh_t);
    void (*set_audio_sample)(retro_audio_sample_t);
    void (*set_audio_sample_batch)(retro_audio_sample_batch_t);
    void (*set_input_poll)(retro_input_poll_t);
    void (*set_input_state)(retro_input_state_t);
    void (*init)(void);
    void (*deinit)(void);
    void (*get_system_info)(struct retro_system_info *);
    void (*get_system_av_info)(struct retro_system_av_info *);
    void (*set_controller_port_device)(unsigned, unsigned);
    void (*reset)(void);
    void (*run)(void);
    size_t (*serialize_size)(void);
    bool (*serialize)(void *, size_t);
    bool (*unserialize)(const void *, size_t);
    void (*cheat_reset)(void);
    void (*cheat_set)(unsigned, bool, const char *);
    bool (*load_game)(const struct retro_game_info *);
    bool (*load_game_special)(unsigned, const struct retro_game_info *, size_t);
    void (*unload_game)(void);
    unsigned (*get_region)(void);
    void *(*get_memory_data)(unsigned);
    size_t (*get_memory_size)(unsigned);
} azh_core;

/* Vulkan procs, assigned one by one in vk.c (no token pasting) */
typedef struct {
    PFN_vkCreateInstance CreateInstance;
    PFN_vkEnumeratePhysicalDevices EnumeratePhysicalDevices;
    PFN_vkGetPhysicalDeviceMemoryProperties GetPhysicalDeviceMemoryProperties;
    PFN_vkGetDeviceProcAddr GetDeviceProcAddr;
    PFN_vkDeviceWaitIdle DeviceWaitIdle;
    PFN_vkCreateBuffer CreateBuffer;
    PFN_vkDestroyBuffer DestroyBuffer;
    PFN_vkGetBufferMemoryRequirements GetBufferMemoryRequirements;
    PFN_vkAllocateMemory AllocateMemory;
    PFN_vkFreeMemory FreeMemory;
    PFN_vkBindBufferMemory BindBufferMemory;
    PFN_vkMapMemory MapMemory;
    PFN_vkUnmapMemory UnmapMemory;
    PFN_vkCreateCommandPool CreateCommandPool;
    PFN_vkDestroyCommandPool DestroyCommandPool;
    PFN_vkAllocateCommandBuffers AllocateCommandBuffers;
    PFN_vkResetCommandBuffer ResetCommandBuffer;
    PFN_vkBeginCommandBuffer BeginCommandBuffer;
    PFN_vkEndCommandBuffer EndCommandBuffer;
    PFN_vkCmdPipelineBarrier CmdPipelineBarrier;
    PFN_vkCmdCopyImageToBuffer CmdCopyImageToBuffer;
    PFN_vkQueueSubmit QueueSubmit;
    PFN_vkQueueWaitIdle QueueWaitIdle;
    PFN_vkCreateFence CreateFence;
    PFN_vkDestroyFence DestroyFence;
    PFN_vkWaitForFences WaitForFences;
    PFN_vkResetFences ResetFences;
} azh_vkfn;

typedef struct {
    void *dl;                                   /* MoltenVK; never dlclosed (it owns threads) */
    PFN_vkGetInstanceProcAddr gipa;
    azh_vkfn fn;
    VkInstance inst;
    struct retro_vulkan_context ctx;
    struct retro_hw_render_interface_vulkan iface;
    pthread_mutex_t qmx;
    int qmx_ready;
    /* the last image the core presented (copied by set_image, never the pointer) */
    int img_valid;
    VkImage img;
    VkImageLayout layout;
    VkFormat fmt;
    uint32_t src_qf;
    /* readback resources, sized from the first HW frame and grown when a frame is larger */
    VkBuffer buf;
    VkDeviceMemory mem;
    VkDeviceSize cap;
    void *mapped;
    VkCommandPool pool;
    VkCommandBuffer cb;
    uint8_t *rgba;
    size_t rgba_cap;
    VkPhysicalDeviceMemoryProperties memprops;
    /* ABI 20: the two picture buffers of pictures.c, their command buffers and the one fence */
    VkBuffer pbuf[2];
    VkDeviceMemory pmem[2];
    void *pmap[2];
    VkCommandBuffer pcb[2];
    VkFence pfence;
} azh_vk;

typedef struct {
    int phase;
    azh_core core;
    char core_path[AZH_PATH_MAX];
    char sysdir[AZH_PATH_MAX];
    char core_name[64];
    char core_version[128];
    int is_lazpy;
    int core_inited;
    int game_loaded;
    int vk_ready;
    /* boot failure detection */
    int in_reset;                               /* context_reset is running */
    int boot_failed;
    char last_msg[AZH_LASTMSG_MAX];                 /* last SET_MESSAGE text */
    /* frames */
    int64_t abs_frames;                         /* retro_run calls since boot */
    int first_run_done;
    double t_boot;
    int cb_calls;                               /* video callbacks during the current retro_run */
    int cb_null;                                /* the last video callback carried no frame */
    int frame_kind;                             /* 0 none, 1 HW image (Vulkan), 2 software copy */
    unsigned fw, fh;
    int crop_mode;                              /* AZH_CROP_DEFAULT or AZH_CROP_SBS_FULL, read once at azh_boot (ABI 9) */
    uint8_t *sw;
    size_t sw_cap;
    /* libretro state */
    struct retro_hw_render_callback hw;
    int have_hw;
    struct retro_hw_render_context_negotiation_interface_vulkan neg;
    int have_neg;
    struct retro_system_av_info av;
    int mm_logged;
    unsigned seen[AZH_SEEN_MAX];
    int n_seen;
    int n_unset_warned;
    int old_3ds;                        /* ABI 14: citra_is_new_3ds was set to "Old 3DS" (host/options.c) */
    azh_opt opts[AZH_MAX_OPTS];
    int n_opts;
    azh_vk vk;
} azh_state;

extern azh_state azh_g;

/* before a reset or a state load: the core may free the image it presented last, so a shot before the next frame is
 * AZH_E_ORDER and never reads that image */
void azh__pic_cut(void);                /* pictures.c: lands the copy under way (the image still exists), then cuts */
static inline void azh__frame_forget(void)
{
    azh__pic_cut();
    azh_g.vk.img_valid = 0;
    azh_g.frame_kind = 0;
}

/* ABI 18 (keyboard.c, sdfault.c, hot.c). bind: 0, or -1 when the core has only some of the part's exports. */
int azh__kbd_bind(void *core_handle);
int azh__sd_bind(void *core_handle);
int azh__hot_bind(void *core_handle);
/* ABI 19 (align.c, callstop.c): one optional export each */
void azh__align_bind(void *core_handle);
/* ABI 20 (cardwork.c, core lazpy.17): optional exports */
void azh__cardwork_bind(void *core_handle);
void azh__callstop_bind(void *core_handle);
int azh__kbd_waiting(void);             /* 1: the software keyboard waits for an answer */
void azh__kbd_after_frame(int64_t frame);       /* stamps the rows made in it */
int azh__kbd_stop(void);                /* AZH_STOP_KEYBOARD when it waited at the end of the last frame, else -1 */
void azh__kbd_message(char *out, size_t cap);   /* why it waits */

/* error text (api.c) */
int azh_fail(int code, const char *fmt, ...) __attribute__((format(AZH_FMT, 2, 3)));

/* log.c */
int azh_log_open(const char *path);
void azh_log_close(void);
/* 1 when LAZ_LOG_RUNS=0: the batch is counted for the sum line and gets no line of its own */
int azh__log_run_counted(int32_t frames, double wall_s);
void azh_log(int level, const char *fmt, ...) __attribute__((format(AZH_FMT, 2, 3)));
void azh_core_log(enum retro_log_level level, const char *fmt, ...);

/* hostmap.c */
int azh_map_create(const char *path);
void azh_map_close(void);
void azh_map_heartbeat(void);
void azh_map_set_stop(int32_t code);
void azh_map_set_message(const char *msg);                  /* copies it, sets the length, msg_seq + 1 */
void azh_map_set_counters(int64_t frame_total, int64_t vblanks_total);   /* release stores */
void azh_map_set_exit_code(int32_t code);
void azh_map_sync(void);                                    /* msync(MS_SYNC) of the whole map */
uint8_t *azh_map_pixels(void);                              /* the pixel area (4096 on), NULL when no map */
void azh_map_raw_begin(const uint32_t dims[4]);             /* px_frame = -1, then the dims */
void azh_map_raw_end(int64_t px_frame);                     /* px_frame = the frame, release store */
uint8_t *azh_map_watch(void);                               /* the watch area (at AZH_WATCH_AREA_OFF), NULL when no map */

/* mem.c (step G): guest memory through our core's two exports, and the watch rows */
int azh__mem_bind(void *core_handle);                       /* dlsym both exports: 1 both, 0 neither, -1 only one (lazpy_threads: optional) */
int azh__mem_read(uint32_t addr, uint32_t len, void *buf);  /* AZH_E_* of azh__mem_code, with the error text set */
int azh__mem_write(uint32_t addr, uint32_t len, const void *buf);
int azh__mem_probe(uint32_t addr, uint32_t pages, uint8_t *bitmap);   /* quiet on unmapped pages */
int azh__mem_threads(azh_thread *out, int32_t max, int32_t *count); /* AZH_E_NEEDS_LAZPY_CORE on a lazpy.1 core */
int azh__watch_check(const azh_batch *b);                   /* stock core / plan check, no side effects */
void azh__watch_begin(const azh_batch *b);                  /* batch start: map header, counters (no-op without entries) */
void azh__watch_row(const azh_batch *b, int32_t i);         /* after batch frame i (1-based): a row when i % every == 0 */
void azh__watch_finish(const azh_batch *b, int32_t frames_run, azh_result *out);  /* last-frame row, result fields */

/* dbg.c (ABI 10, core lazpy.4): registers, step, breakpoints, watchpoints and the stop record */
int azh__dbg_bind(void *core_handle);                       /* dlsym the six exports: 1 the five lazpy.4 ones bound, 0 none, -1 only some */
int azh__dbg_after_run(void);                               /* after each retro_run: reads the stop record; 1 the frame is complete, 0 it is open (a mid-frame stop) */
int azh__dbg_midframe(void);                                /* 1: the next retro_run continues an open frame (no mic tick, no new message state) */
int azh__dbg_stop_now(void);                                /* the AZH_STOP_* of the record the last retro_run left, or -1 */
void azh__dbg_fill_result(azh_result *out);                 /* zero the stop_* fields, then fill them from the last record when there is one */
void azh__dbg_continue(void);                               /* a batch starts: the host is no longer stopped (the open frame stays open) */
int azh__dbg_stopped(void);                                 /* 1 from a stop or a step until azh_run, azh_load_state or azh_reset: saves are refused */
void azh__dbg_clear(void);                                  /* load and reset: no stop, no open frame, no record */

/* guestdev.c (ABI 11, core lazpy.5): the camera and NFC calls and the event list */
int azh__guest_bind(void *core_handle);                     /* dlsym the five exports: 1 all bound, 0 none, -1 only some */
int azh__events_begin(int32_t frames);                      /* azh_run: check the list against the batch (0, or a code with the text set) and start it */
int azh__events_at(int32_t i);                              /* batch frame i's turn: applies its events; a core error becomes a code with "frame N: <text>" */
void azh__events_drop(void);                                /* forget the list: every end of azh_run, close, reset, both loads */

/* net.c (ABI 11, core lazpy.5): local wireless; the four calls are in azhost.h */
int azh__net_bind(void *core_handle);                       /* dlsym the four exports: 1 all bound, 0 none, -1 only some; also clears the state */
int azh__net_on(void);                                      /* 1: azh_net_enable switched wireless on for this copy (a state cannot be saved) */
void azh__net_batch_begin(void);                            /* empty the batch buffer: a batch starts, a batch failed, a state loaded */
int azh__net_after_frame(int32_t i);                        /* after batch frame i finished: the core's outbox into the batch buffer (0 or a code with text) */
void azh__net_drop(void);                                   /* free, off, without calling the core: close, reset */

/* ABI 6 (mem.c): exact inputs and the fault hook, per batch */
int azh__core_flags_ok(const azh_batch *b);                 /* before the batch: NEEDS_LAZPY_CORE or ARG, text set */
int azh__core_flags_begin(const azh_batch *b);              /* batch start: exact mode on, fault hook armed */
int azh__fault_poll(void);                                  /* after each retro_run: 1 when a fault was seen this frame */
void azh__core_flags_end(const azh_batch *b, azh_result *out);   /* batch end: both off, the fault fields filled */

/* options.c */
void azh_opts_register(const struct retro_variable *vars);
int azh_opts_set(const char *key, const char *value);
int azh_opts_get(struct retro_variable *var);
const char *azh_opts_peek(const char *key);          /* the set value of a key, or NULL; never logs */
void azh_opts_log(void);
void azh_opts_free(void);

/* core.c */
int azh_core_open(const char *path);
void azh_core_install_callbacks(void);
void azh_core_close(void);

/* env.c */
bool azh_env(unsigned cmd, void *data);

/* frame.c */
void azh_video_cb(const void *data, unsigned w, unsigned h, size_t pitch);
void azh_audio_sample_cb(int16_t l, int16_t r);
size_t azh_audio_batch_cb(const int16_t *data, size_t frames);
void azh_input_poll_cb(void);
int16_t azh_input_state_cb(unsigned port, unsigned device, unsigned index, unsigned id);
int azh_frame_write(int32_t screens, const char *prefix);
int azh_screens_check(int32_t screens, int raw);   /* AZH_OK or AZH_E_ARG: 1..7, RIGHT only in stereo, a raw RIGHT alone */
void azh_frame_free(void);

/* audio.c (ABI 5): the capture the two audio callbacks feed */
void azh__audio_push(const int16_t *lr, size_t frames);   /* interleaved L,R int16; a no-op when no capture is armed */
int azh__in_run_thread(void);                            /* run.c: 1 off a batch, or on the thread inside retro_run */
void azh__audio_close(void);                              /* flush and close the capture file; the count stays */

/* vk.c */
int azh_vk_init(void);
int azh_vk_readback(unsigned w, unsigned h, const uint8_t **out);
void azh_vk_close(void);
const struct retro_hw_render_interface_vulkan *azh_vk_iface(void);

/* ABI 20: the picture copy that does not wait (vk.c). open: once, both buffers of `bytes`. copy: hands the current
 * image to the GPU under the queue lock and returns; wait: until that copy is done (5 s at most). */
int azh_vk_pic_open(size_t bytes);
int azh_vk_pic_copy(int slot, unsigned w, unsigned h);
int azh_vk_pic_wait(void);
const uint8_t *azh_vk_pic_data(int slot);

/* pictures.c (ABI 20) */
void azh__pic_land_quiet(void);         /* lands the copy under way; an error is kept for the next run and read */
int azh__pic_after_frame(int64_t frame);        /* after a completed frame of a batch */
void azh__pic_drop(void);               /* close: forgets everything */

/* run.c */
int azh_run_batch_inputs(const int32_t *inputs, int32_t n, const azh_batch *b, azh_result *out);
int azh_run_raw_shot(int32_t screens);                  /* a raw shot of the current frame into the map */
extern azh_msgstate azh_msgs;                           /* env.c's guest-message state, read by run.c */
/* input glue (run.c): the held state, the two libretro input callbacks, the vblank counter */
void azh__input_set(const azh_held *h);
void azh__input_get(azh_held *h);
void azh__sensor_interface(struct retro_sensor_interface *out);   /* ABI 8: the GET_SENSOR_INTERFACE answer */
void azh__input_install(void);                          /* api.c calls it at the end of azh_open */
int64_t azh__vblanks_total(void);
/* mic_cb.c (ABI 9): the microphone interface over mic.c's feed */
bool azh__mic_interface(struct retro_microphone_interface *out);   /* env.c: false until azh_mic_feed ran */
int azh__mic_feed(const char *path, int booted);        /* api.c: AZH_E_ORDER for a swap with no feed given before boot */
void azh__mic_tick_run(void);                           /* run.c: once before every retro_run */
void azh__mic_rewind_all(void);                         /* api.c: the cursor to 0 at boot, reset and every state load */
void azh__mic_info_get(int64_t *delivered, int64_t *due, int32_t *state, int64_t *bytes);
void azh__mic_close(void);                              /* api.c teardown */
/* sdcopy.c (POSIX only; macOS copyfile, Linux reflink then read/write) */
int azh__copy_tree(const char *src, const char *dst);   /* dst must not exist; regular files and dirs only */
int azh__copy_plain(const char *src, const char *dst);  /* one file by read and write (Linux's fallback); dst must not exist */
int azh__clear_tree(const char *dir);                   /* removes dir's contents, keeps dir */
/* log.c additions */
void azh__log_set_debug_stop(const char *text_or_null); /* arms or disarms; clears the hit flag */
int azh__log_debug_hit(void);                           /* atomic */
int azh__log_fd(void);
void azh__log_run_begin(int32_t frames);    /* the core's lines of one azh_run get their budget */
void azh__log_run_end(void);                /* one line about what was dropped, if anything was */
/* run.c additions, for step D */
int azh__run_one_frame(int64_t *run_ns);
                                /* one retro_run (its wall ns into *run_ns when not NULL) with the message, heartbeat
                                   and counter handling of a batch frame, including A's first-frame boot check, which
                                   it marks done so the next batch does not repeat it; AZH_E_BOOT on a NULL or 0x0
                                   frame; no shots, no stops */
void azh__counters_set(int64_t frame_total, int64_t vblanks_total);
void azh__counters_get(int64_t *frame_total, int64_t *vblanks_total);
int azh__sd_root(char *buf, size_t cap);                /* <sysdir>/Azahar/sdmc */
/* state.c: step D owns it; C1 creates the stub */
void azh__state_note_app(const char *app);              /* api.c's azh_boot calls it on every boot */
const char *azh__state_app(void);                       /* the path of the last azh_boot; "" before one */
int azh__state_boot(const char *app, const char *state_path);
int azh__state_save(const char *path, int32_t *k_out);
int azh__state_load(const char *path);
int azh__state_mem_save(void **buf_out, size_t *len_out, int32_t *k_out);
void azh__state_mem_free(void *buf);
int azh__state_mem_load(const void *buf, size_t len);

/* appev.c (ABI 15) */
void azh__app_bind(void *core_handle);
void azh__app_drain(int64_t frame);     /* the core's waiting events, stamped with this frame */
int32_t azh__app_waiting(void);
void azh__app_forget(void);             /* azh_close, a reset and a state load: nothing waits */
void azh__app_begin_batch(void);        /* a batch starts: no end or crash yet */
int azh__app_stop(void);                /* with citra_lazpy_stay: AZH_STOP_APP_CRASHED or _ENDED from the batch's rows, else -1 */
const azh_app_event *azh__app_crash(void);      /* the batch's last crash row, or NULL */

#endif
