/* log.c: host.log. One mutex, one write() per line, level threshold from LAZ_LOG_LEVEL (default info).
 * The core logs from several threads, so every line is formatted into a local buffer first.
 * The core's lines are capped so that a chatty core or program cannot fill the disk: in one azh_run at most
 * max(2 MB, 64 KB x frames) of them, in the whole file LAZ_LOG_MAX_MB (default 256 MB). The host's own lines are never
 * dropped. A debug-text stop looks at a line before it may be dropped.
 * With LAZ_LOG_RUNS=0 the batches that ran all their frames get no line each: one sum line at close. */
#include <assert.h>
#include <fcntl.h>
#include <pthread.h>
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

#include "azh_internal.h"

#define LOG_LINE_MAX 2048
#define RUN_FLOOR (2LL * 1024 * 1024)   /* a batch's core lines: at least this much */
#define RUN_PER_FRAME (64LL * 1024)
#define FILE_DEFAULT_MB 256

static int log_fd = -1;
static int threshold = AZH_LOG_INFO;
static pthread_mutex_t log_mx = PTHREAD_MUTEX_INITIALIZER;
static int dbg_armed;                   /* atomic */
static int dbg_hit;                     /* atomic */
static char dbg_text[256];
/* the caps, all under log_mx: bytes written to the file, and in a run the core's bytes, its budget and what was dropped */
static int64_t file_bytes, file_max, run_bytes, run_budget, dropped_lines, dropped_bytes;
static int file_full;
/* LAZ_LOG_RUNS=0: the batches counted in place of their lines. Only the thread that calls the API touches them */
static int runs_quiet;
static long long quiet_runs, quiet_frames;
static double quiet_wall_s;

static int parse_level(const char *s)
{
    assert(s != NULL);
    if (strcmp(s, "debug") == 0 || strcmp(s, "0") == 0) {
        return AZH_LOG_DEBUG;
    }
    if (strcmp(s, "warn") == 0 || strcmp(s, "2") == 0) {
        return AZH_LOG_WARN;
    }
    if (strcmp(s, "error") == 0 || strcmp(s, "3") == 0) {
        return AZH_LOG_ERROR;
    }
    return AZH_LOG_INFO;
}

int azh_log_open(const char *path)
{
    const char *lv = getenv("LAZ_LOG_LEVEL");
    const char *mb;
    const char *runs;
    int fd;

    assert(path != NULL);
    fd = open(path, O_WRONLY | O_CREAT | O_TRUNC | O_BINARY, 0644);
    if (fd < 0) {
        return -1;
    }
    (void)pthread_mutex_lock(&log_mx);
    log_fd = fd;
    file_bytes = run_bytes = dropped_lines = dropped_bytes = 0;
    run_budget = -1;                    /* no run: only the file's cap */
    file_full = 0;
    mb = getenv("LAZ_LOG_MAX_MB");
    file_max = (mb != NULL && atoll(mb) > 0 ? atoll(mb) : FILE_DEFAULT_MB) * 1024 * 1024;
    threshold = (lv != NULL) ? parse_level(lv) : AZH_LOG_INFO;
    runs = getenv("LAZ_LOG_RUNS");
    runs_quiet = (runs != NULL && strcmp(runs, "0") == 0) ? 1 : 0;
    quiet_runs = quiet_frames = 0;
    quiet_wall_s = 0.0;
    (void)pthread_mutex_unlock(&log_mx);
    return 0;
}

int azh__log_run_counted(int32_t frames, double wall_s)
{
    assert(frames >= 0);
    if (runs_quiet == 0) {
        return 0;
    }
    quiet_runs++;
    quiet_frames += frames;
    quiet_wall_s += wall_s;
    return 1;
}

void azh_log_close(void)
{
    if (quiet_runs != 0) {      /* before the lock: azh_log takes it */
        azh_log(AZH_LOG_INFO, "runs not logged: n=%lld frames=%lld wall_ms=%.3f", quiet_runs, quiet_frames,
                quiet_wall_s * 1e3);
        quiet_runs = 0;
    }
    (void)pthread_mutex_lock(&log_mx);
    if (log_fd >= 0) {
        (void)close(log_fd);     /* nothing useful to do if close fails */
        log_fd = -1;
    }
    (void)pthread_mutex_unlock(&log_mx);
}

/* format "[level] text\n" in one buffer, mark truncation, write it in one call */
/* one finished line into the file; log_mx is held */
static void put_line(const char *line, size_t len)
{
    if (write(log_fd, line, len) < 0) {
        /* a failed log write has nowhere to be reported (an if, not a cast: gcc on Ubuntu warns about a cast write) */
    }
    file_bytes += (int64_t)len;
}

/* 1 when a core line of len bytes is over a cap and is dropped; log_mx is held */
static int core_line_dropped(size_t len)
{
    char last[96];
    int n;

    if (file_full == 0 && file_bytes + (int64_t)len > file_max) {
        file_full = 1;
        n = snprintf(last, sizeof last, "[warn] host.log: reached %lld MB (LAZ_LOG_MAX_MB), no more core lines\n",
                     (long long)(file_max / (1024 * 1024)));
        put_line(last, (size_t)n);
    }
    /* once a run dropped a line it drops the rest: what is in the file is the run's beginning, not a sieve of it */
    if (file_full == 0 && (run_budget < 0 || (dropped_lines == 0 && run_bytes + (int64_t)len <= run_budget))) {
        run_bytes += (int64_t)len;
        return 0;
    }
    dropped_lines++;
    dropped_bytes += (int64_t)len;
    return 1;
}

static void emit(int level, int from_core, const char *fmt, va_list ap)
{
    static const char *const names[4] = { "debug", "info", "warn", "error" };
    char buf[LOG_LINE_MAX];
    int head;
    int n;
    size_t len;

    assert(fmt != NULL);
    if (level < 0) {
        level = 0;
    }
    if (level > AZH_LOG_ERROR) {
        level = AZH_LOG_ERROR;
    }
    head = snprintf(buf, sizeof buf, "[%s] ", names[level]);
    if (head < 0 || (size_t)head >= sizeof buf) {
        return;
    }
    n = vsnprintf(buf + head, sizeof buf - (size_t)head - 2u, fmt, ap);
    if (n < 0) {
        return;
    }
    len = (size_t)head + (size_t)n;
    if (len >= sizeof buf - 2u) {
        len = sizeof buf - 2u;
        memcpy(buf + len - 14u, "...[truncated]", 14u);
    }
    while (len > (size_t)head && buf[len - 1u] == '\n') {
        len--;
    }
    buf[len++] = '\n';
    (void)pthread_mutex_lock(&log_mx);
    if (log_fd >= 0 && level >= threshold && (from_core == 0 || core_line_dropped(len) == 0)) {
        put_line(buf, len);
    }
    (void)pthread_mutex_unlock(&log_mx);
}

void azh_log(int level, const char *fmt, ...)
{
    va_list ap;

    va_start(ap, fmt);
    emit(level, 0, fmt, ap);
    va_end(ap);
}

static void core_emit(int level, const char *fmt, ...)
{
    va_list ap;

    va_start(ap, fmt);
    emit(level, 1, fmt, ap);
    va_end(ap);
}

void azh__log_run_begin(int32_t frames)
{
    const int64_t budget = (int64_t)frames * RUN_PER_FRAME;

    (void)pthread_mutex_lock(&log_mx);
    run_budget = budget > RUN_FLOOR ? budget : RUN_FLOOR;
    run_bytes = dropped_lines = dropped_bytes = 0;
    (void)pthread_mutex_unlock(&log_mx);
}

void azh__log_run_end(void)
{
    int64_t lines, bytes;

    (void)pthread_mutex_lock(&log_mx);
    lines = dropped_lines;
    bytes = dropped_bytes;
    run_budget = -1;
    dropped_lines = dropped_bytes = 0;
    (void)pthread_mutex_unlock(&log_mx);
    if (lines > 0) {
        azh_log(AZH_LOG_WARN, "host.log: dropped %lld core lines (%lld bytes) in this run", (long long)lines,
                (long long)bytes);
    }
}

/* Azahar's backend passes the finished guest line as the FORMAT string (backend.cpp:97-98), so a '%' in guest
 * text must never be interpreted: the string is logged as the argument of "%s", and the arguments the core may
 * have passed are ignored. The threshold is checked first so filtered lines cost nothing. */
void azh_core_log(enum retro_log_level level, const char *fmt, ...)
{
    if (fmt == NULL) {
        return;
    }
    if (__atomic_load_n(&dbg_armed, __ATOMIC_ACQUIRE) != 0 && strstr(fmt, dbg_text) != NULL) {
        __atomic_store_n(&dbg_hit, 1, __ATOMIC_RELEASE);     /* whatever the line's level */
    }
    if ((int)level < threshold) {
        return;
    }
    core_emit((int)level, "%s", fmt);
}

/* the debug-text observer (our core only): armed by azh_run for one batch, a hit sets a flag the batch loop reads. The
 * core's lines arrive whole, so no carry. The arm order (flag off, text, flag on) keeps a reader on another thread
 * from seeing a half-written text. */
void azh__log_set_debug_stop(const char *text_or_null)
{
    __atomic_store_n(&dbg_armed, 0, __ATOMIC_RELEASE);
    __atomic_store_n(&dbg_hit, 0, __ATOMIC_RELEASE);
    if (text_or_null != NULL && text_or_null[0] != '\0') {
        (void)snprintf(dbg_text, sizeof dbg_text, "%s", text_or_null);
        __atomic_store_n(&dbg_armed, 1, __ATOMIC_RELEASE);
    }
}

int azh__log_debug_hit(void)
{
    return __atomic_load_n(&dbg_hit, __ATOMIC_ACQUIRE);
}

int azh__log_fd(void)
{
    return log_fd;
}
