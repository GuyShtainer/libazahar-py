// SPDX-License-Identifier: GPL-3.0-or-later
#include "align.h"
#include "cardwork.h"
#include "control.h"
#include "origin.h"

#include <assert.h>
#include <string.h>

enum { LAZ_MAX_VALUE_DIGITS = 8, LAZ_TITLE_DIGITS = 16 };

static const laz_control *g_last;

const laz_control *control_last(void)
{
    return g_last;
}

void control_defaults(laz_control *ctl)
{
    if (ctl == NULL) {
        return;
    }
    memset(ctl, 0, sizeof(*ctl));
}

// Parse decimal digits only; accept lo..hi. Returns 1 on success.
static int parse_number(const char *s, uint32_t n, uint32_t lo, uint32_t hi, uint32_t *out)
{
    uint32_t value = 0;
    if (s == NULL || out == NULL || n == 0 || n > LAZ_MAX_VALUE_DIGITS) {
        return 0;
    }
    for (uint32_t i = 0; i < n; i++) {
        if (s[i] < '0' || s[i] > '9') {
            return 0;
        }
        value = value * 10u + (uint32_t)(s[i] - '0');
    }
    if (value < lo || value > hi) {
        return 0;
    }
    *out = value;
    return 1;
}

// Parse exactly 16 hex digits, not all zero. Returns 1 on success.
static int parse_title(const char *s, uint32_t n, uint64_t *out)
{
    uint64_t value = 0;
    if (s == NULL || out == NULL || n != LAZ_TITLE_DIGITS) {
        return 0;
    }
    for (uint32_t i = 0; i < n; i++) {
        const char c = s[i];
        uint32_t digit = 16u;
        if (c >= '0' && c <= '9') {
            digit = (uint32_t)(c - '0');
        } else if (c >= 'a' && c <= 'f') {
            digit = (uint32_t)(c - 'a') + 10u;
        } else if (c >= 'A' && c <= 'F') {
            digit = (uint32_t)(c - 'A') + 10u;
        }
        if (digit > 15u) {
            return 0;
        }
        value = value << 4 | digit;
    }
    if (value == 0) {
        return 0;
    }
    *out = value;
    return 1;
}

// jump=F:TITLEID. Nothing is set unless both halves are good.
static int parse_jump(const char *val, uint32_t n, laz_control *ctl)
{
    const char *colon = memchr(val, ':', n);
    if (colon == NULL) {
        return 0;
    }
    const uint32_t flen = (uint32_t)(colon - val);
    assert(flen < n);
    uint32_t frame = 0;
    uint64_t title = 0;
    if (!parse_number(val, flen, 1, 1000000u, &frame) || !parse_title(colon + 1, n - flen - 1u, &title)) {
        return 0;
    }
    ctl->jump_at = frame;
    ctl->jump_title = title;
    return 1;
}

// align=F:MODE[+MODE...]. Nothing is set unless all of it is good.
static int parse_align(const char *val, uint32_t n, laz_control *ctl)
{
    static const char *const names[ALIGN_MODES] = {"",     "ld",     "st",   "add", "plain",
                                                   "cond", "atomic", "loop", "w",   "h"};
    const char *colon = memchr(val, ':', n);
    uint32_t frame = 0;
    uint8_t modes[LAZ_ALIGN_MAX];
    uint32_t count = 0;
    if (colon == NULL || !parse_number(val, (uint32_t)(colon - val), 1, 1000000u, &frame)) {
        return 0;
    }
    for (uint32_t at = (uint32_t)(colon - val) + 1u; at <= n && count < LAZ_ALIGN_MAX; count++) {
        uint32_t end = at;
        while (end < n && val[end] != '+') {
            end++;
        }
        uint8_t mode = ALIGN_NONE;
        for (uint8_t m = ALIGN_NONE + 1; m < ALIGN_MODES; m++) {
            if (strlen(names[m]) == end - at && memcmp(val + at, names[m], end - at) == 0) {
                mode = m;
            }
        }
        if (mode == ALIGN_NONE) {
            return 0;
        }
        modes[count] = mode;
        at = end + 1u;
        if (end == n) {
            count++;
            ctl->align_at = frame;
            ctl->align_count = count;
            memcpy(ctl->align_modes, modes, count);
            return 1;
        }
    }
    return 0;  // an empty list, or more modes than fit
}

// reads=N:SIZE. Nothing is set unless both are good and N * SIZE fits the file.
static int parse_reads(const char *val, uint32_t n, laz_control *ctl)
{
    const char *colon = memchr(val, ':', n);
    uint32_t count = 0;
    uint32_t size = 0;
    if (colon == NULL || !parse_number(val, (uint32_t)(colon - val), 1, 100000u, &count) ||
        !parse_number(colon + 1, n - (uint32_t)(colon - val) - 1u, 1, 0x10000u, &size) ||
        (uint64_t)count * size > LAZ_READS_FILE_BYTES) {
        return 0;
    }
    ctl->reads = count;
    ctl->reads_size = size;
    return 1;
}

static int key_is(const char *key, uint32_t klen, const char *name)
{
    return strlen(name) == klen && memcmp(key, name, klen) == 0;
}

// The keys that make the app fail, load the GPU or leave. Returns 1 if accepted.
static int apply_fault_key(const char *key, uint32_t klen, const char *val, uint32_t vlen, laz_control *ctl)
{
    assert(key != NULL && val != NULL && ctl != NULL);
    if (key_is(key, klen, "abort")) {
        return parse_number(val, vlen, 1, 1000000u, &ctl->abort_at);
    }
    if (key_is(key, klen, "undef")) {
        return parse_number(val, vlen, 1, 1000000u, &ctl->undef_at);
    }
    if (key_is(key, klen, "spin")) {
        return parse_number(val, vlen, 1, 1000000u, &ctl->spin_at);
    }
    if (key_is(key, klen, "uploads")) {
        return parse_number(val, vlen, 1, LAZ_UPLOADS_MAX, &ctl->uploads);
    }
    if (key_is(key, klen, "irrst")) {
        return parse_number(val, vlen, 1, 1, &ctl->irrst);
    }
    if (key_is(key, klen, "jump")) {
        return parse_jump(val, vlen, ctl);
    }
    return 0;
}

// Apply one "key=value" line (no newline). Returns 1 if accepted.
static int apply_line(const char *line, uint32_t n, laz_control *ctl)
{
    const char *eq = memchr(line, '=', n);
    if (eq == NULL || ctl == NULL) {
        return 0;
    }
    const uint32_t klen = (uint32_t)(eq - line);
    assert(klen < n);
    const char *val = eq + 1;
    const uint32_t vlen = n - klen - 1u;
    if (key_is(line, klen, "draw")) {
        if (vlen == 2 && memcmp(val, "2d", 2) == 0) {
            ctl->mode3d = 0;
            return 1;
        }
        if (vlen == 2 && memcmp(val, "3d", 2) == 0) {
            ctl->mode3d = 1;
            return 1;
        }
        return 0;
    }
    if (key_is(line, klen, "break_at")) {
        return parse_number(val, vlen, 1, 1000000u, &ctl->break_at);
    }
    if (key_is(line, klen, "exit_at")) {
        return parse_number(val, vlen, 1, 1000000u, &ctl->exit_at);
    }
    if (key_is(line, klen, "ready_at")) {
        return parse_number(val, vlen, 1, 1000000u, &ctl->ready_at);
    }
    if (key_is(line, klen, "boot_frames")) {
        return parse_number(val, vlen, 1, 10000u, &ctl->boot_frames);
    }
    if (key_is(line, klen, "stencil")) {
        return parse_number(val, vlen, 1, 4u, &ctl->stencil);
    }
    if (key_is(line, klen, "cheatword")) {
        return parse_number(val, vlen, 1, 1, &ctl->cheatword);
    }
    if (key_is(line, klen, "kbd")) {
        return parse_number(val, vlen, 1, 1, &ctl->kbd);
    }
    if (key_is(line, klen, "kbds")) {
        return parse_number(val, vlen, 1, 2, &ctl->kbds);
    }
    if (key_is(line, klen, "motion")) {
        return parse_number(val, vlen, 1, 1, &ctl->motion);
    }
    if (key_is(line, klen, "stereo")) {
        return parse_number(val, vlen, 1, 1, &ctl->stereo);
    }
    if (key_is(line, klen, "mic")) {
        return parse_number(val, vlen, 1, 1, &ctl->mic);
    }
    if (key_is(line, klen, "home")) {
        return parse_number(val, vlen, 1, 2, &ctl->home);
    }
    if (key_is(line, klen, "bp")) {
        return parse_number(val, vlen, 1, 2, &ctl->bp);
    }
    if (key_is(line, klen, "watch")) {
        return parse_number(val, vlen, 1, 2, &ctl->watch);
    }
    if (key_is(line, klen, "sys")) {
        return parse_number(val, vlen, 1, 1000000u, &ctl->sys);
    }
    if (key_is(line, klen, "sys_refuse")) {
        return parse_number(val, vlen, 1, 1, &ctl->sys_refuse);
    }
    if (key_is(line, klen, "sys_allow_at")) {
        return parse_number(val, vlen, 1, 1000000u, &ctl->sys_allow_at);
    }
    if (key_is(line, klen, "cube")) {
        return parse_number(val, vlen, 1, 1, &ctl->cube);
    }
    if (key_is(line, klen, "view")) {
        return parse_number(val, vlen, 1, 1, &ctl->view);
    }
    if (key_is(line, klen, "origin")) {
        return parse_number(val, vlen, LAZ_ORIGIN_MIN, 1000000u, &ctl->origin);
    }
    if (key_is(line, klen, "misses")) {
        return parse_number(val, vlen, 1, 1000000u, &ctl->misses);
    }
    if (key_is(line, klen, "rewrite")) {
        return parse_number(val, vlen, 1, 1, &ctl->rewrite);
    }
    if (key_is(line, klen, "busy")) {
        return parse_number(val, vlen, 1, 1000000u, &ctl->busy);
    }
    if (key_is(line, klen, "badcall")) {
        return parse_number(val, vlen, 1, 1000000u, &ctl->badcall);
    }
    if (key_is(line, klen, "hang")) {
        return parse_number(val, vlen, 1, 1000000u, &ctl->hang);
    }
    if (key_is(line, klen, "rooms")) {
        return parse_number(val, vlen, 1, LAZ_ROOMS_MAX, &ctl->rooms);
    }
    if (key_is(line, klen, "load")) {
        return parse_number(val, vlen, 1, 100000u, &ctl->load);
    }
    if (key_is(line, klen, "flip")) {
        return parse_number(val, vlen, 1, 1000000u, &ctl->flip);
    }
    if (key_is(line, klen, "fast")) {
        return parse_number(val, vlen, 1, 1, &ctl->fast);
    }
    const struct {
        const char *name;
        uint32_t *value;
    } boot[] = {{"limits", &ctl->limits}, {"core1", &ctl->core1}, {"svcinfo", &ctl->svcinfo},
                {"sdtime", &ctl->sdtime}, {"gputime", &ctl->gputime}, {"wakes", &ctl->wakes},
                {"pixels", &ctl->pixels}, {"cycles", &ctl->cycles}, {"handover", &ctl->handover},
                {"cmdwords", &ctl->cmdwords}};
    for (uint32_t i = 0; i < sizeof(boot) / sizeof(boot[0]); i++) {
        if (key_is(line, klen, boot[i].name)) {
            return parse_number(val, vlen, 1, 1, boot[i].value);
        }
    }
    if (key_is(line, klen, "hot")) {
        return parse_number(val, vlen, 1, 1, &ctl->hot);
    }
    if (key_is(line, klen, "reads")) {
        return parse_reads(val, vlen, ctl);
    }
    if (key_is(line, klen, "starve")) {
        return parse_number(val, vlen, 1, 1000000u, &ctl->starve);
    }
    if (key_is(line, klen, "poll")) {
        return parse_number(val, vlen, 1, 1, &ctl->poll);
    }
    if (key_is(line, klen, "align")) {
        return parse_align(val, vlen, ctl);
    }
    if (key_is(line, klen, "ask")) {
        return parse_number(val, vlen, 1, 1000000u, &ctl->ask);
    }
    if (key_is(line, klen, "scroll")) {
        return parse_number(val, vlen, 1, 1000000u, &ctl->scroll);
    }
    if (key_is(line, klen, "bigdraw")) {
        return parse_number(val, vlen, 1, 8, &ctl->bigdraw);
    }
    if (key_is(line, klen, "mix")) {
        return parse_number(val, vlen, 1, 1000000u, &ctl->mix);
    }
    return apply_fault_key(line, klen, val, vlen, ctl);
}

static void add_error(laz_control *ctl, uint32_t line_no)
{
    assert(ctl != NULL && line_no >= 1);
    if (ctl->error_count < LAZ_CONTROL_MAX_LINES + 1u) {
        ctl->error_line[ctl->error_count] = line_no;
    }
    ctl->error_count++;
}

// Handle one line: comment/blank lines are skipped, others applied or recorded as errors.
static void handle_line(const char *line, uint32_t n, uint32_t line_no, laz_control *ctl)
{
    assert(line != NULL && ctl != NULL);
    if (n > 0 && line[n - 1u] == '\r') {
        n--;
    }
    if (n == 0 || line[0] == '#') {
        return;
    }
    if (line_no > LAZ_CONTROL_MAX_LINES || n > LAZ_CONTROL_MAX_LINE_BYTES || !apply_line(line, n, ctl)) {
        add_error(ctl, line_no);
    }
}

uint32_t control_parse(const char *text, uint32_t len, laz_control *ctl)
{
    if (ctl == NULL) {
        return 0;
    }
    control_defaults(ctl);
    g_last = ctl;
    if (text == NULL) {
        return 0;
    }
    uint32_t start = 0;
    uint32_t line_no = 1;
    for (uint32_t i = 0; i <= len; i++) {
        if (i == len || text[i] == '\n') {
            if (i > start || i < len) {
                handle_line(text + start, i - start, line_no, ctl);
            }
            start = i + 1u;
            line_no++;
        }
    }
    if (ctl->uploads != 0 || ctl->mix != 0) {
        ctl->mode3d = 1;  // only the GPU uploads a texture or draws
    }
    if (ctl->bigdraw != 0) {
        ctl->mode3d = 0;  // the heavy draws are the frame
    }
    if (ctl->scroll != 0) {
        ctl->mode3d = 0;  // the scrolling picture is drawn by the processor
    }
    return ctl->error_count;
}

uint32_t control_hooks(const laz_control *ctl, char *buf, uint32_t cap)
{
    if (buf == NULL || cap == 0) {
        return 0;
    }
    buf[0] = '\0';
    if (ctl == NULL) {
        return 0;
    }
    const struct {
        uint32_t on;
        const char *name;
    } hooks[] = {{ctl->cheatword, "cheatword"}, {ctl->kbd, "kbd"}, {ctl->motion, "motion"},
                 {ctl->stereo, "stereo"}, {ctl->mic, "mic"}, {ctl->home, "home"}, {ctl->bp, "bp"},
                 {ctl->watch, "watch"}, {ctl->sys, "sys"}, {ctl->sys_refuse, "sys_refuse"},
                 {ctl->sys_allow_at, "sys_allow_at"}, {ctl->cube, "cube"}, {ctl->view, "view"},
                 {ctl->busy, "busy"}, {ctl->badcall, "badcall"}, {ctl->hang, "hang"},
                 {ctl->rooms, "rooms"}, {ctl->load, "load"}, {ctl->fast, "fast"},
                 {ctl->abort_at, "abort"}, {ctl->undef_at, "undef"}, {ctl->spin_at, "spin"},
                 {ctl->uploads, "uploads"}, {ctl->irrst, "irrst"}, {ctl->jump_at, "jump"},
                 {ctl->limits, "limits"}, {ctl->core1, "core1"}, {ctl->svcinfo, "svcinfo"},
                 {ctl->sdtime, "sdtime"}, {ctl->gputime, "gputime"}, {ctl->wakes, "wakes"}, {ctl->mix, "mix"},
                 {ctl->pixels, "pixels"}, {ctl->bigdraw, "bigdraw"}, {ctl->cycles, "cycles"},
                 {ctl->handover, "handover"}, {ctl->origin, "origin"}, {ctl->rewrite, "rewrite"},
                 {ctl->misses, "misses"}, {ctl->kbds, "kbds"},
                 {ctl->hot, "hot"}, {ctl->cmdwords, "cmdwords"},
                 {ctl->scroll, "scroll"}, {ctl->align_at, "align"},
                 {ctl->ask, "ask"}, {ctl->flip, "flip"}};
    uint32_t len = 0;
    for (uint32_t i = 0; i < sizeof(hooks) / sizeof(hooks[0]); i++) {
        if (!hooks[i].on) {
            continue;
        }
        const uint32_t add = (uint32_t)strlen(hooks[i].name) + (len > 0 ? 1u : 0u);
        if (len + add + 1u > cap) {
            buf[0] = '\0';
            return 0;
        }
        if (len > 0) {
            buf[len++] = ',';
        }
        memcpy(buf + len, hooks[i].name, strlen(hooks[i].name));
        len += (uint32_t)strlen(hooks[i].name);
        buf[len] = '\0';
    }
    return len;
}
