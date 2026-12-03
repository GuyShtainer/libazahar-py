// SPDX-License-Identifier: GPL-3.0-or-later
#include "settings.h"

#include <assert.h>
#include <string.h>

enum { MAX_DIGITS = 8, MAX_LINE = 64 };

static int parse_number(const char *s, uint32_t n, uint32_t lo, uint32_t hi, uint32_t *out)
{
    uint32_t value = 0;
    if (s == NULL || out == NULL || n == 0 || n > MAX_DIGITS) {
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

static int key_is(const char *key, uint32_t klen, const char *name)
{
    return strlen(name) == klen && memcmp(key, name, klen) == 0;
}

static int apply_line(const char *line, uint32_t n, probe_settings *out)
{
    assert(line != NULL && out != NULL);
    const char *eq = memchr(line, '=', n);
    if (eq == NULL) {
        return 0;
    }
    const uint32_t klen = (uint32_t)(eq - line);
    const char *val = eq + 1;
    const uint32_t vlen = n - klen - 1u;
    if (key_is(line, klen, "ir_period_ms")) {
        return parse_number(val, vlen, 1u, 1000u, &out->ir_period_ms);
    }
    if (key_is(line, klen, "fault_frame")) {
        return parse_number(val, vlen, 1u, 1000000u, &out->fault_frame);
    }
    if (key_is(line, klen, "exit_at")) {
        return parse_number(val, vlen, 1u, 1000000u, &out->exit_at);
    }
    return 0;
}

static void handle_line(const char *line, uint32_t n, probe_settings *out)
{
    assert(line != NULL && out != NULL);
    if (n > 0 && line[n - 1u] == '\r') {
        n--;
    }
    if (n == 0 || line[0] == '#') {
        return;
    }
    if (n > MAX_LINE || !apply_line(line, n, out)) {
        out->error_count++;
    }
}

uint32_t settings_parse(const char *text, uint32_t len, probe_settings *out)
{
    if (out == NULL) {
        return 0;
    }
    memset(out, 0, sizeof(*out));
    if (text == NULL) {
        return 0;
    }
    uint32_t start = 0;
    for (uint32_t i = 0; i <= len; i++) {
        if (i == len || text[i] == '\n') {
            handle_line(text + start, i - start, out);
            start = i + 1u;
        }
    }
    return out->error_count;
}
