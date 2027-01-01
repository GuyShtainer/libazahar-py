/* api.c: the azh_* functions: call-order checks, parameter checks, error text, setup and teardown. */
#include <assert.h>
#include <pthread.h>
#include <stdarg.h>
#include <stddef.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <time.h>

#include "azh_internal.h"
#include "controls.h"
#ifdef _WIN32
#include "plat/win_compat.h"
#else
#include <dlfcn.h>
#include <sys/resource.h>
#endif

azh_state azh_g;                    /* the one state struct */
static char err_text[512];
static int opened_once;           /* one azh_open per process: the core and MoltenVK stay mapped after close */

int azh_fail(int code, const char *fmt, ...)
{
    va_list ap;

    assert(sizeof err_text > 1);
    assert(code < 0 && fmt != NULL);
    va_start(ap, fmt);
    (void)vsnprintf(err_text, sizeof err_text, fmt, ap);
    va_end(ap);
    azh_log(AZH_LOG_ERROR, "%s", err_text);
    return code;
}

const char *azh_error(void)
{
    return err_text;
}

static double mono_s(void)
{
    struct timespec t;

    (void)clock_gettime(CLOCK_MONOTONIC, &t);
    assert(t.tv_nsec >= 0 && t.tv_nsec < 1000000000L);
    assert(t.tv_sec >= 0);
    return (double)t.tv_sec + (double)t.tv_nsec * 1e-9;
}

/* the layout table (docs/plans/phase-c.md 3.2): one row per line, the single source of every offset and constant */
static const struct { const char *name; int32_t offset; int32_t size; } field_rows[] = {
    { "shot.frame", offsetof(azh_shot_req, frame), sizeof(((azh_shot_req *)0)->frame) },
    { "shot.screens", offsetof(azh_shot_req, screens), sizeof(((azh_shot_req *)0)->screens) },
    { "shot.format", offsetof(azh_shot_req, format), sizeof(((azh_shot_req *)0)->format) },
    { "shot.__size__", 0, sizeof(azh_shot_req) },
    { "batch.frames", offsetof(azh_batch, frames), sizeof(((azh_batch *)0)->frames) },
    { "batch.n_shots", offsetof(azh_batch, n_shots), sizeof(((azh_batch *)0)->n_shots) },
    { "batch.shots", offsetof(azh_batch, shots), sizeof(((azh_batch *)0)->shots) },
    { "batch.shot_dir", offsetof(azh_batch, shot_dir), sizeof(((azh_batch *)0)->shot_dir) },
    { "batch.sd_file", offsetof(azh_batch, sd_file), sizeof(((azh_batch *)0)->sd_file) },
    { "batch.sd_text", offsetof(azh_batch, sd_text), sizeof(((azh_batch *)0)->sd_text) },
    { "batch.sd_every", offsetof(azh_batch, sd_every), sizeof(((azh_batch *)0)->sd_every) },
    { "batch.debug_text", offsetof(azh_batch, debug_text), sizeof(((azh_batch *)0)->debug_text) },
    { "batch.wall_limit_ms", offsetof(azh_batch, wall_limit_ms), sizeof(((azh_batch *)0)->wall_limit_ms) },
    { "batch.sd_from_end", offsetof(azh_batch, sd_from_end), sizeof(((azh_batch *)0)->sd_from_end) },
    { "batch.n_watch", offsetof(azh_batch, n_watch), sizeof(((azh_batch *)0)->n_watch) },
    { "batch.watch_every", offsetof(azh_batch, watch_every), sizeof(((azh_batch *)0)->watch_every) },
    { "batch.watch", offsetof(azh_batch, watch), sizeof(((azh_batch *)0)->watch) },
    { "watch.addr", offsetof(azh_watch_t, addr), sizeof(((azh_watch_t *)0)->addr) },
    { "watch.words", offsetof(azh_watch_t, words), sizeof(((azh_watch_t *)0)->words) },
    { "watch.__size__", 0, sizeof(azh_watch_t) },
    { "batch.exact_inputs", offsetof(azh_batch, exact_inputs), sizeof(((azh_batch *)0)->exact_inputs) },
    { "batch.stop_on_fault", offsetof(azh_batch, stop_on_fault), sizeof(((azh_batch *)0)->stop_on_fault) },
    { "batch.__size__", 0, sizeof(azh_batch) },
    { "result.frames_run", offsetof(azh_result, frames_run), sizeof(((azh_result *)0)->frames_run) },
    { "result.first_frame", offsetof(azh_result, first_frame), sizeof(((azh_result *)0)->first_frame) },
    { "result.last_frame", offsetof(azh_result, last_frame), sizeof(((azh_result *)0)->last_frame) },
    { "result.stop_reason", offsetof(azh_result, stop_reason), sizeof(((azh_result *)0)->stop_reason) },
    { "result.shots_done", offsetof(azh_result, shots_done), sizeof(((azh_result *)0)->shots_done) },
    { "result.wall_s", offsetof(azh_result, wall_s), sizeof(((azh_result *)0)->wall_s) },
    { "result.vblanks", offsetof(azh_result, vblanks), sizeof(((azh_result *)0)->vblanks) },
    { "result.message", offsetof(azh_result, message), sizeof(((azh_result *)0)->message) },
    { "result.watch_rows", offsetof(azh_result, watch_rows), sizeof(((azh_result *)0)->watch_rows) },
    { "result.watch_status", offsetof(azh_result, watch_status), sizeof(((azh_result *)0)->watch_status) },
    { "result.fault_frame", offsetof(azh_result, fault_frame), sizeof(((azh_result *)0)->fault_frame) },
    { "result.fault_count", offsetof(azh_result, fault_count), sizeof(((azh_result *)0)->fault_count) },
    { "result.fault_addr", offsetof(azh_result, fault_addr), sizeof(((azh_result *)0)->fault_addr) },
    { "result.fault_pc", offsetof(azh_result, fault_pc), sizeof(((azh_result *)0)->fault_pc) },
    { "result.fault_kind", offsetof(azh_result, fault_kind), sizeof(((azh_result *)0)->fault_kind) },
    { "result.fault_size", offsetof(azh_result, fault_size), sizeof(((azh_result *)0)->fault_size) },
    { "result.stop_addr", offsetof(azh_result, stop_addr), sizeof(((azh_result *)0)->stop_addr) },
    { "result.stop_value", offsetof(azh_result, stop_value), sizeof(((azh_result *)0)->stop_value) },
    { "result.stop_size", offsetof(azh_result, stop_size), sizeof(((azh_result *)0)->stop_size) },
    { "result.stop_pc", offsetof(azh_result, stop_pc), sizeof(((azh_result *)0)->stop_pc) },
    { "result.stop_pc_exact", offsetof(azh_result, stop_pc_exact), sizeof(((azh_result *)0)->stop_pc_exact) },
    { "result.stop_tid", offsetof(azh_result, stop_tid), sizeof(((azh_result *)0)->stop_tid) },
    { "result.frame_open", offsetof(azh_result, frame_open), sizeof(((azh_result *)0)->frame_open) },
    { "result.err_type", offsetof(azh_result, err_type), sizeof(((azh_result *)0)->err_type) },
    { "result.err_pc", offsetof(azh_result, err_pc), sizeof(((azh_result *)0)->err_pc) },
    { "result.err_lr", offsetof(azh_result, err_lr), sizeof(((azh_result *)0)->err_lr) },
    { "result.err_tid", offsetof(azh_result, err_tid), sizeof(((azh_result *)0)->err_tid) },
    { "result.app_events", offsetof(azh_result, app_events), sizeof(((azh_result *)0)->app_events) },
    { "result.__size__", 0, sizeof(azh_result) },
    { "event.frame", offsetof(azh_event, frame), sizeof(((azh_event *)0)->frame) },
    { "event.kind", offsetof(azh_event, kind), sizeof(((azh_event *)0)->kind) },
    { "event.cam", offsetof(azh_event, cam), sizeof(((azh_event *)0)->cam) },
    { "event.w", offsetof(azh_event, w), sizeof(((azh_event *)0)->w) },
    { "event.h", offsetof(azh_event, h), sizeof(((azh_event *)0)->h) },
    { "event.len", offsetof(azh_event, len), sizeof(((azh_event *)0)->len) },
    { "event.data", offsetof(azh_event, data), sizeof(((azh_event *)0)->data) },
    { "event.__size__", 0, sizeof(azh_event) },
    { "app_event.frame", offsetof(azh_app_event, frame), sizeof(((azh_app_event *)0)->frame) },
    { "app_event.title_id", offsetof(azh_app_event, title_id), sizeof(((azh_app_event *)0)->title_id) },
    { "app_event.kind", offsetof(azh_app_event, kind), sizeof(((azh_app_event *)0)->kind) },
    { "app_event.pc", offsetof(azh_app_event, pc), sizeof(((azh_app_event *)0)->pc) },
    { "app_event.lr", offsetof(azh_app_event, lr), sizeof(((azh_app_event *)0)->lr) },
    { "app_event.tid", offsetof(azh_app_event, tid), sizeof(((azh_app_event *)0)->tid) },
    { "app_event.name", offsetof(azh_app_event, name), sizeof(((azh_app_event *)0)->name) },
    { "app_event.detail", offsetof(azh_app_event, detail), sizeof(((azh_app_event *)0)->detail) },
    { "app_event.__size__", 0, sizeof(azh_app_event) },
    { "running.title_id", offsetof(azh_running_t, title_id), sizeof(((azh_running_t *)0)->title_id) },
    { "running.state", offsetof(azh_running_t, state), sizeof(((azh_running_t *)0)->state) },
    { "running.pid", offsetof(azh_running_t, pid), sizeof(((azh_running_t *)0)->pid) },
    { "running.name", offsetof(azh_running_t, name), sizeof(((azh_running_t *)0)->name) },
    { "running.__size__", 0, sizeof(azh_running_t) },
    { "stats.frames", offsetof(struct azh_stats, frames), sizeof(((struct azh_stats *)0)->frames) },
    { "stats.wall_s", offsetof(struct azh_stats, wall_s), sizeof(((struct azh_stats *)0)->wall_s) },
    { "stats.user_s", offsetof(struct azh_stats, user_s), sizeof(((struct azh_stats *)0)->user_s) },
    { "stats.sys_s", offsetof(struct azh_stats, sys_s), sizeof(((struct azh_stats *)0)->sys_s) },
    { "stats.peak_rss", offsetof(struct azh_stats, peak_rss), sizeof(((struct azh_stats *)0)->peak_rss) },
    { "stats.core_name", offsetof(struct azh_stats, core_name), sizeof(((struct azh_stats *)0)->core_name) },
    { "stats.core_version", offsetof(struct azh_stats, core_version), sizeof(((struct azh_stats *)0)->core_version) },
    { "stats.is_lazpy_core", offsetof(struct azh_stats, is_lazpy_core), sizeof(((struct azh_stats *)0)->is_lazpy_core) },
    { "stats.__size__", 0, sizeof(struct azh_stats) },
    { "thread.tid", offsetof(azh_thread, tid), sizeof(((azh_thread *)0)->tid) },
    { "thread.pid", offsetof(azh_thread, pid), sizeof(((azh_thread *)0)->pid) },
    { "thread.status", offsetof(azh_thread, status), sizeof(((azh_thread *)0)->status) },
    { "thread.core", offsetof(azh_thread, core), sizeof(((azh_thread *)0)->core) },
    { "thread.priority", offsetof(azh_thread, priority), sizeof(((azh_thread *)0)->priority) },
    { "thread.flags", offsetof(azh_thread, flags), sizeof(((azh_thread *)0)->flags) },
    { "thread.pc", offsetof(azh_thread, pc), sizeof(((azh_thread *)0)->pc) },
    { "thread.lr", offsetof(azh_thread, lr), sizeof(((azh_thread *)0)->lr) },
    { "thread.sp", offsetof(azh_thread, sp), sizeof(((azh_thread *)0)->sp) },
    { "thread.cpsr", offsetof(azh_thread, cpsr), sizeof(((azh_thread *)0)->cpsr) },
    { "thread.__size__", 0, sizeof(azh_thread) },
    { "layout.abi", offsetof(azh_layout, abi), sizeof(((azh_layout *)0)->abi) },
    { "layout.size_batch", offsetof(azh_layout, size_batch), sizeof(((azh_layout *)0)->size_batch) },
    { "layout.size_result", offsetof(azh_layout, size_result), sizeof(((azh_layout *)0)->size_result) },
    { "layout.size_stats", offsetof(azh_layout, size_stats), sizeof(((azh_layout *)0)->size_stats) },
    { "layout.size_layout", offsetof(azh_layout, size_layout), sizeof(((azh_layout *)0)->size_layout) },
    { "layout.map_size", offsetof(azh_layout, map_size), sizeof(((azh_layout *)0)->map_size) },
    { "layout.map_px_off", offsetof(azh_layout, map_px_off), sizeof(((azh_layout *)0)->map_px_off) },
    { "layout.map_px_size", offsetof(azh_layout, map_px_size), sizeof(((azh_layout *)0)->map_px_size) },
    { "layout.off_heartbeat", offsetof(azh_layout, off_heartbeat), sizeof(((azh_layout *)0)->off_heartbeat) },
    { "layout.off_stop", offsetof(azh_layout, off_stop), sizeof(((azh_layout *)0)->off_stop) },
    { "layout.off_msg", offsetof(azh_layout, off_msg), sizeof(((azh_layout *)0)->off_msg) },
    { "layout.off_px_frame", offsetof(azh_layout, off_px_frame), sizeof(((azh_layout *)0)->off_px_frame) },
    { "layout.n_fields", offsetof(azh_layout, n_fields), sizeof(((azh_layout *)0)->n_fields) },
    { "layout.fields", offsetof(azh_layout, fields), sizeof(((azh_layout *)0)->fields) },
    { "layout.__size__", 0, sizeof(azh_layout) },
    { "map.magic", 0, 8 },
    { "map.version", 8, 4 },
    { "map.header_size", 12, 4 },
    { "map.heartbeat", AZH_MAP_OFF_HEARTBEAT, 8 },
    { "map.stop_code", AZH_MAP_OFF_STOP, 4 },
    { "map.msg_len", AZH_MAP_OFF_MSGLEN, 4 },
    { "map.message", AZH_MAP_OFF_MSG, AZH_MAP_MSG_MAX },
    { "map.dims", AZH_MAP_OFF_SIZES, 16 },
    { "map.px_frame", AZH_MAP_OFF_PXFRAME, 8 },
    { "map.frame_total", AZH_MAP_OFF_FRAME_TOTAL, 8 },
    { "map.vblanks_total", AZH_MAP_OFF_VBLANKS_TOTAL, 8 },
    { "map.msg_seq", AZH_MAP_OFF_MSG_SEQ, 4 },
    { "map.pid", AZH_MAP_OFF_PID, 4 },
    { "map.exit_code", AZH_MAP_OFF_EXIT_CODE, 4 },
    { "map.pixels", AZH_MAP_HEADER, AZH_MAP_PX_SIZE },
    { "map.watch_rows", AZH_MAP_OFF_WATCH_ROWS, 4 },
    { "map.watch_row_bytes", AZH_MAP_OFF_WATCH_ROW_BYTES, 4 },
    { "map.watch_words", AZH_MAP_OFF_WATCH_WORDS, 4 },
    { "map.watch_seq", AZH_MAP_OFF_WATCH_SEQ, 4 },
    { "map.watch_first", AZH_MAP_OFF_WATCH_FIRST, 8 },
    { "map.watch_data", AZH_MAP_OFF_WATCH_DATA, AZH_WATCH_AREA_BYTES - AZH_WATCH_HDR_BYTES },
    { "map.__size__", 0, AZH_MAP_SIZE },
    { "const.AZH_OK", (int32_t)AZH_OK, 0 },
    { "const.AZH_E_ARG", (int32_t)AZH_E_ARG, 0 },
    { "const.AZH_E_ORDER", (int32_t)AZH_E_ORDER, 0 },
    { "const.AZH_E_CORE", (int32_t)AZH_E_CORE, 0 },
    { "const.AZH_E_BOOT", (int32_t)AZH_E_BOOT, 0 },
    { "const.AZH_E_VULKAN", (int32_t)AZH_E_VULKAN, 0 },
    { "const.AZH_E_IO", (int32_t)AZH_E_IO, 0 },
    { "const.AZH_E_NOMEM", (int32_t)AZH_E_NOMEM, 0 },
    { "const.AZH_E_UNSUPPORTED", (int32_t)AZH_E_UNSUPPORTED, 0 },
    { "const.AZH_E_NEEDS_LAZPY_CORE", (int32_t)AZH_E_NEEDS_LAZPY_CORE, 0 },
    { "const.AZH_E_SAVESTATE", (int32_t)AZH_E_SAVESTATE, 0 },
    { "const.AZH_E_UNMAPPED", (int32_t)AZH_E_UNMAPPED, 0 },
    { "const.AZH_EXIT_OK", (int32_t)AZH_EXIT_OK, 0 },
    { "const.AZH_EXIT_USAGE", (int32_t)AZH_EXIT_USAGE, 0 },
    { "const.AZH_EXIT_BOOT", (int32_t)AZH_EXIT_BOOT, 0 },
    { "const.AZH_EXIT_CORE", (int32_t)AZH_EXIT_CORE, 0 },
    { "const.AZH_EXIT_VULKAN", (int32_t)AZH_EXIT_VULKAN, 0 },
    { "const.AZH_EXIT_IO", (int32_t)AZH_EXIT_IO, 0 },
    { "const.AZH_EXIT_NEEDS_LAZPY", (int32_t)AZH_EXIT_NEEDS_LAZPY, 0 },
    { "const.AZH_EXIT_UNSUPPORTED", (int32_t)AZH_EXIT_UNSUPPORTED, 0 },
    { "const.AZH_EXIT_STATE", (int32_t)AZH_EXIT_STATE, 0 },
    { "const.AZH_EXIT_GUEST_EXITED", (int32_t)AZH_EXIT_GUEST_EXITED, 0 },
    { "const.AZH_EXIT_GUEST_ERROR", (int32_t)AZH_EXIT_GUEST_ERROR, 0 },
    { "const.AZH_SCREEN_TOP", (int32_t)AZH_SCREEN_TOP, 0 },
    { "const.AZH_SCREEN_BOTTOM", (int32_t)AZH_SCREEN_BOTTOM, 0 },
    { "const.AZH_SCREEN_BOTH", (int32_t)AZH_SCREEN_BOTH, 0 },
    { "const.AZH_SCREEN_RIGHT", (int32_t)AZH_SCREEN_RIGHT, 0 },
    { "const.AZH_SCREEN_ALL", (int32_t)AZH_SCREEN_ALL, 0 },
    { "const.AZH_FMT_PNG", (int32_t)AZH_FMT_PNG, 0 },
    { "const.AZH_FMT_RAW", (int32_t)AZH_FMT_RAW, 0 },
    { "const.AZH_STOP_FRAMES", (int32_t)AZH_STOP_FRAMES, 0 },
    { "const.AZH_STOP_SD_TEXT", (int32_t)AZH_STOP_SD_TEXT, 0 },
    { "const.AZH_STOP_DEBUG_TEXT", (int32_t)AZH_STOP_DEBUG_TEXT, 0 },
    { "const.AZH_STOP_GUEST_BREAK", (int32_t)AZH_STOP_GUEST_BREAK, 0 },
    { "const.AZH_STOP_GUEST_EXITED", (int32_t)AZH_STOP_GUEST_EXITED, 0 },
    { "const.AZH_STOP_GUEST_ERROR", (int32_t)AZH_STOP_GUEST_ERROR, 0 },
    { "const.AZH_STOP_WALL_LIMIT", (int32_t)AZH_STOP_WALL_LIMIT, 0 },
    { "const.AZH_STOP_FAULT", (int32_t)AZH_STOP_FAULT, 0 },
    { "const.AZH_STOP_BREAKPOINT", (int32_t)AZH_STOP_BREAKPOINT, 0 },
    { "const.AZH_STOP_WATCHPOINT", (int32_t)AZH_STOP_WATCHPOINT, 0 },
    { "const.AZH_STOP_THREAD_SWITCH", (int32_t)AZH_STOP_THREAD_SWITCH, 0 },
    { "const.AZH_STOP_APP_ENDED", (int32_t)AZH_STOP_APP_ENDED, 0 },
    { "const.AZH_STOP_APP_CRASHED", (int32_t)AZH_STOP_APP_CRASHED, 0 },
    { "const.AZH_STOP_KEYBOARD", (int32_t)AZH_STOP_KEYBOARD, 0 },
    { "const.AZH_STOP_CALL", (int32_t)AZH_STOP_CALL, 0 },
    { "const.AZH_DBG_ADD", (int32_t)AZH_DBG_ADD, 0 },
    { "const.AZH_DBG_DEL", (int32_t)AZH_DBG_DEL, 0 },
    { "const.AZH_DBG_CLEAR", (int32_t)AZH_DBG_CLEAR, 0 },
    { "const.AZH_WATCH_READ", (int32_t)AZH_WATCH_READ, 0 },
    { "const.AZH_WATCH_WRITE", (int32_t)AZH_WATCH_WRITE, 0 },
    { "const.AZH_WATCH_RW", (int32_t)AZH_WATCH_RW, 0 },
    { "const.AZH_REGS_N", (int32_t)AZH_REGS_N, 0 },
    { "const.AZH_STEP_MAX", (int32_t)AZH_STEP_MAX, 0 },
    { "const.AZH_BREAK_MAX", (int32_t)AZH_BREAK_MAX, 0 },
    { "const.AZH_FAULT_LOAD", (int32_t)AZH_FAULT_LOAD, 0 },
    { "const.AZH_FAULT_STORE", (int32_t)AZH_FAULT_STORE, 0 },
    { "const.AZH_IN_CSTICK_X", (int32_t)AZH_IN_CSTICK_X, 0 },
    { "const.AZH_IN_CSTICK_Y", (int32_t)AZH_IN_CSTICK_Y, 0 },
    { "const.AZH_APP_START", (int32_t)AZH_APP_START, 0 },
    { "const.AZH_APP_END", (int32_t)AZH_APP_END, 0 },
    { "const.AZH_APP_JUMP", (int32_t)AZH_APP_JUMP, 0 },
    { "const.AZH_APP_SUSPEND", (int32_t)AZH_APP_SUSPEND, 0 },
    { "const.AZH_APP_RESUME", (int32_t)AZH_APP_RESUME, 0 },
    { "const.AZH_APP_CRASH", (int32_t)AZH_APP_CRASH, 0 },
    { "const.AZH_RUNNING_NONE", (int32_t)AZH_RUNNING_NONE, 0 },
    { "const.AZH_RUNNING_ON", (int32_t)AZH_RUNNING_ON, 0 },
    { "const.AZH_RUNNING_SUSPENDED", (int32_t)AZH_RUNNING_SUSPENDED, 0 },
    { "const.AZH_RUNNING_ENDED", (int32_t)AZH_RUNNING_ENDED, 0 },
    { "const.AZH_RUNNING_CRASHED", (int32_t)AZH_RUNNING_CRASHED, 0 },
    { "const.AZH_APP_EVENTS_MAX", (int32_t)AZH_APP_EVENTS_MAX, 0 },
    { "const.AZH_ABI_VERSION", (int32_t)AZH_ABI_VERSION, 0 },
    { "const.AZH_STATE_META_ABI", (int32_t)AZH_STATE_META_ABI, 0 },
    { "const.AZH_THREAD_CURRENT", (int32_t)AZH_THREAD_CURRENT, 0 },
    { "const.AZH_MAX_SHOTS", (int32_t)AZH_MAX_SHOTS, 0 },
    { "const.AZH_PATH_MAX", (int32_t)AZH_PATH_MAX, 0 },
    { "const.AZH_INPUT_INTS", (int32_t)AZH_INPUT_INTS, 0 },
    { "const.AZH_SCRIPT_INTS", (int32_t)AZH_SCRIPT_INTS, 0 },
    { "const.AZH_IN_ACCEL_X", (int32_t)AZH_IN_ACCEL_X, 0 },
    { "const.AZH_IN_ACCEL_Y", (int32_t)AZH_IN_ACCEL_Y, 0 },
    { "const.AZH_IN_ACCEL_Z", (int32_t)AZH_IN_ACCEL_Z, 0 },
    { "const.AZH_IN_GYRO_X", (int32_t)AZH_IN_GYRO_X, 0 },
    { "const.AZH_IN_GYRO_Y", (int32_t)AZH_IN_GYRO_Y, 0 },
    { "const.AZH_IN_GYRO_Z", (int32_t)AZH_IN_GYRO_Z, 0 },
    { "const.AZH_ACCEL_NEUTRAL_Z", (int32_t)AZH_ACCEL_NEUTRAL_Z, 0 },
    { "const.AZH_IN_FRAME", (int32_t)AZH_IN_FRAME, 0 },
    { "const.AZH_IN_BUTTONS", (int32_t)AZH_IN_BUTTONS, 0 },
    { "const.AZH_IN_TOUCH_X", (int32_t)AZH_IN_TOUCH_X, 0 },
    { "const.AZH_IN_TOUCH_Y", (int32_t)AZH_IN_TOUCH_Y, 0 },
    { "const.AZH_IN_TOUCH_DOWN", (int32_t)AZH_IN_TOUCH_DOWN, 0 },
    { "const.AZH_IN_CIRCLE_X", (int32_t)AZH_IN_CIRCLE_X, 0 },
    { "const.AZH_IN_CIRCLE_Y", (int32_t)AZH_IN_CIRCLE_Y, 0 },
    { "const.AZH_MAX_INPUTS", (int32_t)AZH_MAX_INPUTS, 0 },
    { "const.AZH_BUTTONS_MASK", (int32_t)AZH_BUTTONS_MASK, 0 },
    { "const.AZH_CIRCLE_MAX", (int32_t)AZH_CIRCLE_MAX, 0 },
    { "const.AZH_SD_EVERY_DEFAULT", (int32_t)AZH_SD_EVERY_DEFAULT, 0 },
    { "const.AZH_MSG_MAX", (int32_t)AZH_MSG_MAX, 0 },
    { "const.AZH_MAX_FIELDS", (int32_t)AZH_MAX_FIELDS, 0 },
    { "const.AZH_MEM_MAX_LEN", (int32_t)AZH_MEM_MAX_LEN, 0 },
    { "const.AZH_MAX_WATCH", (int32_t)AZH_MAX_WATCH, 0 },
    { "const.AZH_WATCH_MAX_WORDS", (int32_t)AZH_WATCH_MAX_WORDS, 0 },
    { "const.AZH_WATCH_EVERY_MAX", (int32_t)AZH_WATCH_EVERY_MAX, 0 },
    { "const.AZH_WATCH_AREA_OFF", (int32_t)AZH_WATCH_AREA_OFF, 0 },
    { "const.AZH_WATCH_AREA_BYTES", (int32_t)AZH_WATCH_AREA_BYTES, 0 },
    { "const.AZH_WATCH_HDR_BYTES", (int32_t)AZH_WATCH_HDR_BYTES, 0 },
    { "const.AZH_WATCH_ROW_HDR", (int32_t)AZH_WATCH_ROW_HDR, 0 },
};
#define FIELD_ROWS ((int32_t)(sizeof field_rows / sizeof field_rows[0]))
_Static_assert(sizeof field_rows / sizeof field_rows[0] <= AZH_MAX_FIELDS, "fields[] is too small for the table");

static void fill_fields(azh_layout *out)
{
    int32_t i;

    assert(out != NULL && FIELD_ROWS <= AZH_MAX_FIELDS);
    memset(out->fields, 0, sizeof out->fields);
    for (i = 0; i < FIELD_ROWS; i++) {
        assert(strlen(field_rows[i].name) < sizeof out->fields[i].name);
        (void)snprintf(out->fields[i].name, sizeof out->fields[i].name, "%s", field_rows[i].name);
        out->fields[i].offset = field_rows[i].offset;
        out->fields[i].size = field_rows[i].size;
    }
    out->n_fields = FIELD_ROWS;
}

/* everything before fields[]; n_fields stays 0 until fill_fields */
static void fill_head(azh_layout *out)
{
    assert(out != NULL);
    out->abi = AZH_ABI_VERSION;
    out->size_batch = (uint32_t)sizeof(azh_batch);
    out->size_result = (uint32_t)sizeof(azh_result);
    out->size_stats = (uint32_t)sizeof(struct azh_stats);
    out->size_layout = (uint32_t)sizeof(azh_layout);
    out->map_size = AZH_MAP_SIZE;
    out->map_px_off = AZH_MAP_HEADER;
    out->map_px_size = AZH_MAP_PX_SIZE;
    out->off_heartbeat = AZH_MAP_OFF_HEARTBEAT;
    out->off_stop = AZH_MAP_OFF_STOP;
    out->off_msg = AZH_MAP_OFF_MSG;
    out->off_px_frame = AZH_MAP_OFF_PXFRAME;
    out->n_fields = 0;
    assert(out->size_layout == sizeof(azh_layout) && out->map_size == AZH_WATCH_AREA_OFF + AZH_WATCH_AREA_BYTES);
}

int azh_abi_layout(azh_layout *out)
{
    if (out == NULL) {
        return azh_fail(AZH_E_ARG, "azh_abi_layout: out is NULL");
    }
    fill_head(out);                     /* never fields[]: a caller built for v1.5.0 passes a record of 7732 bytes */
    return AZH_OK;
}

int azh_abi_layout_sized(void *out, uint32_t size)
{
    azh_layout *lay = (azh_layout *)out;

    if (lay == NULL || size != (uint32_t)sizeof *lay) {
        return azh_fail(AZH_E_ARG, "azh_abi_layout_sized: %s%u bytes given, this host's azh_layout is %u bytes",
                        lay == NULL ? "out is NULL, " : "", (unsigned)size, (unsigned)sizeof *lay);
    }
    fill_head(lay);
    fill_fields(lay);
    return AZH_OK;
}

/* undo whatever open or boot set up; safe in any phase and when called twice */
static void teardown(void)
{
    assert(azh_g.n_opts >= 0 && azh_g.n_opts <= AZH_MAX_OPTS);
    assert(azh_g.phase >= AZH_PH_NONE && azh_g.phase <= AZH_PH_DEAD);
    azh_core_close();
    azh_vk_close();
    azh_frame_free();
    azh__audio_close();
    azh__mic_close();
    azh_opts_free();
    if (azh_g.vk.qmx_ready != 0) {
        (void)pthread_mutex_destroy(&azh_g.vk.qmx);
    }
    azh_map_close();
    azh_log_close();
    memset(&azh_g, 0, sizeof azh_g);
}

int azh_close(void)
{
    azh__events_drop();                 /* ABI 11 */
    azh__net_drop();                    /* ABI 11: no call to the core: it is going away */
    azh__calls_close();                 /* ABI 13 */
    azh__controls_forget();             /* ABI 12: nothing is kept */
    azh__app_forget();                  /* ABI 15 */
    teardown();
    azh__calls_drop();                  /* ABI 13 */
    return AZH_OK;
}

static int check_paths(const char *core, const char *sysdir, const char *log, const char *mapfile)
{
    struct stat st;

    assert(AZH_PATH_MAX > 1);
    if (core == NULL || sysdir == NULL || log == NULL || mapfile == NULL) {
        return azh_fail(AZH_E_ARG, "azh_open: a NULL argument");
    }
    if (strlen(core) >= AZH_PATH_MAX || strlen(sysdir) >= AZH_PATH_MAX) {
        return azh_fail(AZH_E_ARG, "azh_open: path too long");
    }
    if (stat(sysdir, &st) != 0 || !S_ISDIR(st.st_mode)) {
        return azh_fail(AZH_E_IO, "system directory %s does not exist", sysdir);
    }
    return AZH_OK;
}

/* open the files, then the core; the callbacks go in with the option store and sysdir already live */
static int open_steps(const char *core, const char *log, const char *mapfile)
{
    const char *lvl;
    int rc;

    assert(core != NULL && log != NULL && mapfile != NULL);
    assert(azh_g.phase == AZH_PH_NONE);
    /* set before any core thread exists (setenv is not thread-safe); a caller's own value wins */
    (void)setenv("MVK_CONFIG_LOG_LEVEL", "1", 0);
    if (azh_log_open(log) != 0) {
        return azh_fail(AZH_E_IO, "cannot open log %s", log);
    }
    if (azh_map_create(mapfile) != 0) {
        return azh_fail(AZH_E_IO, "cannot create map %s", mapfile);
    }
    lvl = getenv("MVK_CONFIG_LOG_LEVEL");
    azh_log(AZH_LOG_INFO, "MoltenVK log level %s (default 1; set MVK_CONFIG_LOG_LEVEL to change)",
            lvl != NULL ? lvl : "?");
    rc = azh_core_open(core);
    if (rc != AZH_OK) {
        return rc;
    }
    azh_core_install_callbacks();
    azh_g.core.init();
    azh_g.core_inited = 1;
    return AZH_OK;
}

int azh_open(const char *core, const char *sysdir, const char *log, const char *mapfile)
{
    int rc;

    assert(azh_g.phase >= AZH_PH_NONE && azh_g.phase <= AZH_PH_DEAD);
    if (azh_g.phase != AZH_PH_NONE || opened_once != 0) {
        return azh_fail(AZH_E_ORDER, "azh_open: one open per process (the core and MoltenVK stay mapped)");
    }
    rc = check_paths(core, sysdir, log, mapfile);
    if (rc != AZH_OK) {
        return rc;
    }
    memset(&azh_g, 0, sizeof azh_g);
    snprintf(azh_g.core_path, sizeof azh_g.core_path, "%s", core);
    snprintf(azh_g.sysdir, sizeof azh_g.sysdir, "%s", sysdir);
    azh_png_init();
    if (pthread_mutex_init(&azh_g.vk.qmx, NULL) != 0) {
        return azh_fail(AZH_E_NOMEM, "cannot create the queue mutex");
    }
    azh_g.vk.qmx_ready = 1;
    rc = open_steps(core, log, mapfile);
    if (rc != AZH_OK) {
        teardown();
        return rc;
    }
    azh__input_install();
    azh_g.phase = AZH_PH_OPEN;
    opened_once = 1;
    return AZH_OK;
}

int azh_set_option(const char *key, const char *value)
{
    assert(azh_g.n_opts >= 0 && azh_g.n_opts <= AZH_MAX_OPTS);
    if (azh_g.phase != AZH_PH_OPEN) {
        return azh_fail(AZH_E_ORDER, "azh_set_option: only after azh_open and before azh_boot");
    }
    if (key == NULL || value == NULL) {
        return azh_fail(AZH_E_ARG, "azh_set_option: NULL key or value");
    }
    return azh_opts_set(key, value);
}

static int boot_game(const char *app)
{
    struct retro_game_info gi;
    int rc;

    assert(app != NULL);
    assert(azh_g.phase == AZH_PH_OPEN && azh_g.core.load_game != NULL);
    memset(&gi, 0, sizeof gi);
    gi.path = app;
    azh_g.last_msg[0] = '\0';
    if (!azh_g.core.load_game(&gi)) {
        return azh_fail(AZH_E_BOOT, "%s", azh_g.last_msg[0] != '\0' ? azh_g.last_msg : "retro_load_game failed");
    }
    azh_g.game_loaded = 1;
    azh_g.core.get_system_av_info(&azh_g.av);
    azh_log(AZH_LOG_INFO, "av info base %ux%u max %ux%u fps %.3f", azh_g.av.geometry.base_width,
            azh_g.av.geometry.base_height, azh_g.av.geometry.max_width, azh_g.av.geometry.max_height,
            azh_g.av.timing.fps);
    if (azh_g.have_hw == 0 || azh_g.hw.context_reset == NULL) {
        return azh_fail(AZH_E_CORE, "the core did not ask for a Vulkan render context");
    }
    rc = azh_vk_init();
    if (rc != AZH_OK) {
        return rc;
    }
    azh_g.in_reset = 1;
    azh_g.boot_failed = 0;
    azh_g.hw.context_reset();       /* the core's Vulkan setup and System::Load run here */
    azh_g.in_reset = 0;
    if (azh_g.boot_failed != 0) {
        return azh_fail(AZH_E_BOOT, "%s", azh_g.last_msg);
    }
    return AZH_OK;
}

/* ABI 9: the crop mode comes from citra_render_3d, read once here (options cannot change after azh_open). An allow-list:
 * absent or off is the default layout, side-by-side-full is stereo and needs resolution factor 2 (the only measured
 * layout); the core's other modes (side-by-side, anaglyph, interlaced, reverse-interlaced, cardboard) keep the frame
 * size and change only its pixels, so the crop would cut them wrongly and silently. */
static int read_crop_mode(void)
{
    const char *v = azh_opts_peek("citra_render_3d");
    const char *f = azh_opts_peek("citra_resolution_factor");
    int mode = AZH_CROP_DEFAULT;

    if (azh_crop_mode_parse(v, &mode) != 0) {
        return azh_fail(AZH_E_ARG, "option citra_render_3d=%s: the host supports only off and side-by-side-full", v);
    }
    if (mode == AZH_CROP_SBS_FULL && (f == NULL || strcmp(f, "2") != 0)) {
        return azh_fail(AZH_E_ARG, "citra_render_3d=side-by-side-full needs citra_resolution_factor=2 (got %s)",
                        f != NULL ? f : "the default");
    }
    azh_g.crop_mode = mode;
    azh__input_set_stereo(mode == AZH_CROP_SBS_FULL ? 1 : 0);
    return AZH_OK;
}

int azh_boot(const char *app, const char *state_or_null)
{
    int rc;

    assert(azh_g.phase >= AZH_PH_NONE && azh_g.phase <= AZH_PH_DEAD);
    if (azh_g.phase != AZH_PH_OPEN) {
        return azh_fail(AZH_E_ORDER, "azh_boot: needs azh_open first and runs once");
    }
    if (app == NULL || *app == '\0') {
        return azh_fail(AZH_E_ARG, "azh_boot: no app path");
    }
    rc = read_crop_mode();
    if (rc != AZH_OK) {
        return rc;
    }
    azh__state_note_app(app);
    azh_opts_log();
    azh_log(AZH_LOG_INFO, "boot %s with core %s %s", app, azh_g.core_name, azh_g.core_version);
    rc = boot_game(app);
    if (rc != AZH_OK) {
        azh_g.phase = AZH_PH_DEAD;
        return rc;
    }
    azh__controls_app(app);             /* ABI 12: where its code is, for azh_write */
    azh_g.t_boot = mono_s();
    azh_g.phase = AZH_PH_BOOTED;        /* before the state boot: its warm-up frame needs it */
    if (state_or_null != NULL) {
        rc = azh__state_boot(app, state_or_null);
        if (rc != AZH_OK) {
            azh_g.phase = AZH_PH_DEAD;
            return rc;
        }
    }
    azh__mic_rewind_all();              /* ABI 9: the feed starts at sample 0 at boot, with or without a state */
    return AZH_OK;
}

/* ABI 7: the core's own reset (shutdown, reload, a new renderer). The old image and frame copy are dropped first, so a
 * shot before the next frame is AZH_E_ORDER; the frame counters keep going. A message from the core while it reloads
 * (in_reset, as at boot) is a boot failure and ends the host's life (phase DEAD). */
int azh_reset(void)
{
    assert(azh_g.phase >= AZH_PH_NONE && azh_g.phase <= AZH_PH_DEAD);
    if (azh_g.phase != AZH_PH_BOOTED || azh_g.game_loaded == 0 || azh_g.core.reset == NULL) {
        return azh_fail(AZH_E_ORDER, "azh_reset: needs a successful azh_boot");      /* a refused reset changes nothing */
    }
    azh__events_drop();                 /* ABI 11: a list is for the next batch of the old session only */
    if (azh__net_on() != 0) {
        (void)azh_net_enable(NULL);     /* ABI 11: tell the core off first (the reset reloads it) */
    }
    azh__net_drop();
    azh__frame_forget();
    azh__app_forget();                  /* ABI 15: rows of the old session; the reload adds its own start */
    azh_g.cb_calls = 0;
    azh_g.cb_null = 0;
    azh_g.in_reset = 1;
    azh_g.boot_failed = 0;
    azh_g.last_msg[0] = '\0';
    azh_g.core.reset();
    if (getenv("LAZ_TEST_RESET_MESSAGE") != NULL) {          /* test hook: the core says something while it reloads */
        struct retro_message m = { "planted reset failure", 60 };

        (void)azh_env(RETRO_ENVIRONMENT_SET_MESSAGE, &m);
    }
    azh_g.in_reset = 0;
    if (azh_g.boot_failed != 0) {
        azh_g.phase = AZH_PH_DEAD;
        return azh_fail(AZH_E_BOOT, "azh_reset: the reload failed: %s", azh_g.last_msg);
    }
    azh__mic_rewind_all();              /* ABI 9 */
    azh__dbg_clear();                   /* ABI 10: the core dropped its stop and lists with the reload (D4) */
    azh__controls_reapply();            /* ABI 12 */
    azh_log(AZH_LOG_INFO, "reset at frame %lld", (long long)azh_g.abs_frames);
    return AZH_OK;
}

/* 1 when a path has a ".." component (a bare "..", or between slashes, or at either end) */
static int has_dotdot(const char *path)
{
    const char *p = path;

    assert(path != NULL);
    while (*p != '\0') {
        size_t n = strcspn(p, "/");

        if (n == 2u && p[0] == '.' && p[1] == '.') {
            return 1;
        }
        p += n;
        if (*p == '/') {
            p++;
        }
    }
    return 0;
}

/* the stop-rule fields: terminated strings, a relative SD path, ranges, the debug-text rules of the two cores */
static int check_stop_rules(const azh_batch *b)
{
    struct retro_variable var;

    assert(b != NULL);
    if (memchr(b->sd_file, '\0', sizeof b->sd_file) == NULL || memchr(b->sd_text, '\0', sizeof b->sd_text) == NULL ||
        memchr(b->debug_text, '\0', sizeof b->debug_text) == NULL) {
        return azh_fail(AZH_E_ARG, "azh_run: sd_file, sd_text or debug_text is not terminated");
    }
    if ((b->sd_file[0] != '\0') != (b->sd_text[0] != '\0')) {
        return azh_fail(AZH_E_ARG, "azh_run: sd_file and sd_text go together");
    }
    if (b->sd_file[0] == '/' || has_dotdot(b->sd_file)) {
        return azh_fail(AZH_E_ARG, "azh_run: sd_file must be relative to the SD folder, without ..");
    }
    if (b->sd_every < 0 || b->sd_every > 100000 || b->wall_limit_ms < 0 ||
        (b->sd_from_end != 0 && b->sd_from_end != 1)) {
        return azh_fail(AZH_E_ARG, "azh_run: sd_every 0..100000, wall_limit_ms >= 0, sd_from_end 0 or 1");
    }
    if (b->debug_text[0] == '\0') {
        return AZH_OK;
    }
    if (azh_g.is_lazpy == 0) {
        return azh_fail(AZH_E_NEEDS_LAZPY_CORE, "a debug-text stop needs the libazahar core (this core is stock)");
    }
    memset(&var, 0, sizeof var);
    var.key = "citra_instant_debug_log";
    if (azh_opts_get(&var) == 0 || var.value == NULL || strcmp(var.value, "enabled") != 0) {
        return azh_fail(AZH_E_ARG, "azh_run: a debug-text stop needs the option citra_instant_debug_log=enabled");
    }
    return AZH_OK;
}

static int check_shots(const azh_batch *b)
{
    int32_t i;
    int png = 0;
    int rc;

    assert(b != NULL);
    if (b->n_shots < 0 || b->n_shots > AZH_MAX_SHOTS) {
        return azh_fail(AZH_E_ARG, "azh_run: n_shots must be 0 to %d", AZH_MAX_SHOTS);
    }
    for (i = 0; i < b->n_shots; i++) {
        if (b->shots[i].frame < 1 || b->shots[i].frame > b->frames) {
            return azh_fail(AZH_E_ARG, "azh_run: shot frame %d is outside 1..%d", b->shots[i].frame, b->frames);
        }
        rc = azh_screens_check(b->shots[i].screens, b->shots[i].format == AZH_FMT_RAW);
        if (rc != AZH_OK) {
            return rc;
        }
        if (b->shots[i].format != AZH_FMT_PNG && b->shots[i].format != AZH_FMT_RAW) {
            return azh_fail(AZH_E_ARG, "azh_run: shot format must be PNG (0) or RAW (1)");
        }
        png += (b->shots[i].format == AZH_FMT_PNG);
    }
    if (png > 0 && memchr(b->shot_dir, '\0', sizeof b->shot_dir) == NULL) {
        return azh_fail(AZH_E_ARG, "azh_run: shot_dir is not terminated");
    }
    if (png > 0 && b->shot_dir[0] == '\0') {
        return azh_fail(AZH_E_ARG, "azh_run: PNG shots need a shot_dir");
    }
    return AZH_OK;
}

static int check_batch(const azh_batch *b)
{
    int rc;

    assert(b != NULL);
    if (b->frames < 1 || b->frames > 100000000) {
        return azh_fail(AZH_E_ARG, "azh_run: frames must be 1 to 100,000,000");
    }
    if (check_shots(b) != AZH_OK) {
        return AZH_E_ARG;
    }
    rc = check_stop_rules(b);
    if (rc == AZH_OK) {
        rc = azh__watch_check(b);
    }
    return (rc != AZH_OK) ? rc : azh__core_flags_ok(b);
}

static int run_checked(const int32_t *inputs, int32_t n, const azh_batch *b, azh_result *out)
{
    char err[200];
    int rc;

    assert(azh_g.phase >= AZH_PH_NONE && azh_g.phase <= AZH_PH_DEAD);
    azh__net_batch_begin();                     /* ABI 11: first, so a refused call leaves no packets of the last batch */
    if (azh_g.phase != AZH_PH_BOOTED) {
        return azh_fail(AZH_E_ORDER, "azh_run: needs a successful azh_boot");
    }
    if (b == NULL || out == NULL || n < 0) {
        return azh_fail(AZH_E_ARG, "azh_run: NULL batch or result, or negative n");
    }
    rc = check_batch(b);
    if (rc != AZH_OK) {
        return rc;
    }
    rc = azh__events_begin(b->frames);          /* ABI 11: the event list against this batch, before anything changes */
    if (rc != AZH_OK) {
        return rc;
    }
    if (azh__input_validate(inputs, n, b->frames, err, sizeof err) != AZH_OK) {
        return azh_fail(AZH_E_ARG, "azh_run: %s", err);
    }
    memset(out, 0, sizeof *out);
    rc = azh_run_batch_inputs(inputs, n, b, out);
    if (rc != AZH_OK) {
        azh__net_batch_begin();                 /* a failed batch leaves none either */
    }
    return rc;
}

int azh_run(const int32_t *inputs, int32_t n, const azh_batch *b, azh_result *out)
{
    int rc = run_checked(inputs, n, b, out);

    azh__events_drop();                 /* ABI 11: the list serves one batch, however the call ended */
    return rc;
}

int azh_shot(int32_t screens, int32_t format, const char *path_prefix)
{
    int rc;

    assert(azh_g.phase >= AZH_PH_NONE && azh_g.phase <= AZH_PH_DEAD);
    if (azh_g.phase != AZH_PH_BOOTED) {
        return azh_fail(AZH_E_ORDER, "azh_shot: needs a successful azh_boot");
    }
    rc = azh_screens_check(screens, format == AZH_FMT_RAW);
    if (rc != AZH_OK) {
        return rc;
    }
    if (format == AZH_FMT_RAW) {
        return azh_run_raw_shot(screens);        /* the prefix is ignored */
    }
    if (format != AZH_FMT_PNG || path_prefix == NULL) {
        return azh_fail(AZH_E_ARG, "azh_shot: a PNG shot needs a prefix (format 0), or format 1 for raw");
    }
    return azh_frame_write(screens, path_prefix);
}

/* ABI 18: a keyboard that waits is not in a state, so such a state would load without it */
static int keyboard_free(const char *who)
{
    return azh__kbd_waiting() ? azh_fail(AZH_E_ORDER, "%s: a software keyboard is waiting for an answer; a state saved "
                                         "now would load without the keyboard", who) : AZH_OK;
}

int azh_save_state(const char *path, int32_t *k_out)
{
    int rc = keyboard_free("azh_save_state");

    if (rc != AZH_OK) {
        return rc;
    }
    return azh__state_save(path, k_out);
}

int azh_load_state(const char *path)
{
    int rc = azh__state_load(path);

    if (rc == AZH_OK) {
        azh__mic_rewind_all();          /* ABI 9: the core re-created the mic; the feed restarts at 0 */
        azh__dbg_clear();               /* ABI 10: no stop, no listed breakpoints (the core cleared them, D4) */
        azh__controls_reapply();        /* ABI 12 */
        azh__app_forget();              /* ABI 15: the core emptied its own list too */
    }
    return rc;
}

int azh_state_mem_save(void **buf_out, size_t *len_out, int32_t *k_out)
{
    int rc = keyboard_free("azh_state_mem_save");

    if (rc != AZH_OK) {
        return rc;
    }
    return azh__state_mem_save(buf_out, len_out, k_out);
}

void azh_state_mem_free(void *buf)
{
    azh__state_mem_free(buf);
}

int azh_state_mem_load(const void *buf, size_t len)
{
    int rc = azh__state_mem_load(buf, len);

    if (rc == AZH_OK) {
        azh__mic_rewind_all();          /* ABI 9 */
        azh__dbg_clear();               /* ABI 10 */
        azh__controls_reapply();        /* ABI 12 */
        azh__app_forget();              /* ABI 15: the core emptied its own list too */
    }
    return rc;
}

/* the order and core checks of a memory call: after boot like azh_shot, and our core only */
static int memory_gate(const char *who)
{
    assert(who != NULL);
    assert(azh_g.phase >= AZH_PH_NONE && azh_g.phase <= AZH_PH_DEAD);
    if (azh_g.phase != AZH_PH_BOOTED) {
        return azh_fail(AZH_E_ORDER, "%s: needs a successful azh_boot", who);
    }
    if (azh_g.is_lazpy == 0) {
        return azh_fail(AZH_E_NEEDS_LAZPY_CORE, "guest memory access needs the libazahar core (this core is stock)");
    }
    return AZH_OK;
}

int azh_read(uint32_t addr, uint32_t len, void *buf)
{
    int rc = memory_gate("azh_read");

    return (rc != AZH_OK) ? rc : azh__mem_read(addr, len, buf);
}

int azh_write(uint32_t addr, uint32_t len, const void *buf)
{
    int rc = memory_gate("azh_write");

    if (rc != AZH_OK) {
        return rc;
    }
    rc = azh__mem_write(addr, len, buf);
    if (rc == AZH_OK) {
        azh__controls_code_written(addr, len);      /* ABI 12: the new code runs at once */
    }
    return rc;
}

int azh_mem_probe(uint32_t addr, uint32_t pages, void *bitmap)
{
    char err[160];
    int rc = memory_gate("azh_mem_probe");

    if (rc != AZH_OK) {
        return rc;
    }
    if (bitmap == NULL) {
        return azh_fail(AZH_E_ARG, "azh_mem_probe: NULL bitmap");
    }
    if (azh__probe_check(addr, pages, err, sizeof err) != 0) {
        return azh_fail(AZH_E_ARG, "%s", err);
    }
    return azh__mem_probe(addr, pages, bitmap);
}

int azh_threads(azh_thread *out, int32_t max, int32_t *count)
{
    int rc = memory_gate("azh_threads");

    if (rc != AZH_OK && count != NULL) {
        *count = 0;
    }
    return (rc != AZH_OK) ? rc : azh__mem_threads(out, max, count);
}

int azh_set_input(const int32_t rec[AZH_INPUT_INTS])
{
    char err[200];
    int32_t one[AZH_INPUT_INTS];
    azh_held h;

    if (rec == NULL) {
        return azh_fail(AZH_E_ARG, "azh_set_input: NULL record");
    }
    memcpy(one, rec, sizeof one);
    one[AZH_IN_FRAME] = 1;          /* the frame field is ignored */
    if (azh__input_validate(one, 1, 1, err, sizeof err) != AZH_OK) {
        return azh_fail(AZH_E_ARG, "azh_set_input: %s", err);
    }
    azh__held_from_record(&h, one);
    azh__input_set(&h);
    return AZH_OK;
}

int azh_mic_feed(const char *raw_path_or_null)
{
    assert(azh_g.phase >= AZH_PH_NONE && azh_g.phase <= AZH_PH_DEAD);
    if (azh_g.phase != AZH_PH_OPEN && azh_g.phase != AZH_PH_BOOTED) {
        return azh_fail(AZH_E_ORDER, "azh_mic_feed: needs azh_open first and a live host");
    }
    switch (azh__mic_feed(raw_path_or_null, azh_g.phase == AZH_PH_BOOTED ? 1 : 0)) {
    case AZH_OK:
        return AZH_OK;
    case AZH_E_ORDER:
        return azh_fail(AZH_E_ORDER, "azh_mic_feed: give a feed before azh_boot to swap it later (the core asked for no mic)");
    case AZH_E_IO:
        return azh_fail(AZH_E_IO, "azh_mic_feed: cannot read %s", raw_path_or_null);
    case AZH_E_NOMEM:
        return azh_fail(AZH_E_NOMEM, "azh_mic_feed: out of memory");
    default:
        return azh_fail(AZH_E_ARG, "azh_mic_feed: %s must be an even size of at most %u bytes (48 kHz mono s16le)",
                        raw_path_or_null, (unsigned)AZH_MIC_MAX_BYTES);
    }
}

int azh_mic_info(int64_t *delivered, int64_t *due, int32_t *state, int64_t *bytes)
{
    assert(azh_g.phase >= AZH_PH_NONE && azh_g.phase <= AZH_PH_DEAD);
    azh__mic_info_get(delivered, due, state, bytes);
    return AZH_OK;
}

int azh_stats(struct azh_stats *out)
{
#ifdef _WIN32
    double win_user = 0.0;
    double win_sys = 0.0;
    int64_t win_peak = 0;
#else
    struct rusage ru;
#endif

    assert(azh_g.abs_frames >= 0);
    if (azh_g.phase == AZH_PH_NONE) {
        return azh_fail(AZH_E_ORDER, "azh_stats: needs azh_open first");
    }
    if (out == NULL) {
        return azh_fail(AZH_E_ARG, "azh_stats: out is NULL");
    }
    memset(out, 0, sizeof *out);
#ifdef _WIN32
    if (azh_win_proc_times(&win_user, &win_sys, &win_peak) != 0) {
        return azh_fail(AZH_E_IO, "GetProcessTimes failed");
    }
    out->frames = azh_g.abs_frames;
    out->wall_s = (azh_g.t_boot > 0.0) ? mono_s() - azh_g.t_boot : 0.0;
    out->user_s = win_user;
    out->sys_s = win_sys;
    out->peak_rss = win_peak;
#else
    if (getrusage(RUSAGE_SELF, &ru) != 0) {
        return azh_fail(AZH_E_IO, "getrusage failed");
    }
    out->frames = azh_g.abs_frames;
    out->wall_s = (azh_g.t_boot > 0.0) ? mono_s() - azh_g.t_boot : 0.0;
    out->user_s = (double)ru.ru_utime.tv_sec + (double)ru.ru_utime.tv_usec * 1e-6;
    out->sys_s = (double)ru.ru_stime.tv_sec + (double)ru.ru_stime.tv_usec * 1e-6;
#ifdef __linux__
    out->peak_rss = (int64_t)ru.ru_maxrss * 1024;    /* KiB on Linux */
#else
    out->peak_rss = (int64_t)ru.ru_maxrss;       /* bytes on macOS */
#endif
#endif
    snprintf(out->core_name, sizeof out->core_name, "%s", azh_g.core_name);
    snprintf(out->core_version, sizeof out->core_version, "%s", azh_g.core_version);
    out->is_lazpy_core = azh_g.is_lazpy;
    return AZH_OK;
}
