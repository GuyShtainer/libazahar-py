/* keyboard.c (ABI 18, core lazpy.15): scripted answers for the software keyboard. The line, its marks and the rows live
 * in the core; here are the calls, the frame number on each new row, the batch's stop while the keyboard waits and the
 * sentence that says why. Everything runs on the thread that calls retro_run. No text is logged. */
#include <assert.h>
#ifdef _WIN32
#include "plat/win_compat.h"
#else
#include <dlfcn.h>
#endif
#include <stdint.h>
#include <stdio.h>
#include <string.h>

#include "azh_internal.h"

#define NO_FRAME UINT64_MAX             /* lazpy_keyboard_rows: read, stamp nothing */
#define SHOWN_TEXT 64                   /* bytes of an answer the sentence quotes */

/* function-pointer exception (4): the core's exports have the patches' C signatures */
static struct {
    int (*answer)(const char *text, int button);
    int (*rows)(uint64_t frame, void *out, uint32_t row_size, uint32_t max, void *info);
    int (*used)(uint64_t *marks, int set);
} fn;

static int waiting_after_frame;

static int bound(void)
{
    return fn.answer != NULL;
}

int azh__kbd_bind(void *core_handle)
{
    void *found[3];
    int n = 0, i;

    assert(core_handle != NULL);
    found[0] = dlsym(core_handle, "lazpy_keyboard_answer");
    found[1] = dlsym(core_handle, "lazpy_keyboard_rows");
    found[2] = dlsym(core_handle, "lazpy_keyboard_used");
    for (i = 0; i < 3; i++) {
        n += found[i] != NULL;
    }
    memset(&fn, 0, sizeof fn);
    waiting_after_frame = 0;
    if (n == 0) {
        return 0;
    }
    if (n != 3) {
        return -1;
    }
    /* dlsym gives void *; the cast of a data pointer to a function pointer */
    memcpy(&fn.answer, &found[0], sizeof found[0]);
    memcpy(&fn.rows, &found[1], sizeof found[1]);
    memcpy(&fn.used, &found[2], sizeof found[2]);
    (void)fn.answer(NULL, -1);          /* the core may stay loaded from one boot to the next */
    return 0;
}

static int gate(const char *who)
{
    if (azh_g.phase != AZH_PH_BOOTED) {
        return azh_fail(AZH_E_ORDER, "%s: needs a successful azh_boot", who);
    }
    if (!bound()) {
        return azh_fail(AZH_E_NEEDS_LAZPY_CORE, "%s needs core lazpy.15", who);
    }
    return AZH_OK;
}

int azh_keyboard_answer(const char *utf8, int32_t button)
{
    int rc = gate("azh_keyboard_answer");
    size_t len;

    if (rc != AZH_OK) {
        return rc;
    }
    if (utf8 == NULL || button < AZH_KEY_OK || button > AZH_KEY_MIDDLE) {
        return azh_fail(AZH_E_ARG, "azh_keyboard_answer: needs a text and a button 0 (ok), 1 (cancel) or 2 (middle)");
    }
    len = strlen(utf8);
    if (len >= AZH_KEY_TEXT_BYTES || !azh__utf8_ok((const unsigned char *)utf8, len)) {
        return azh_fail(AZH_E_ARG, "azh_keyboard_answer: the text must be UTF-8 of at most %d bytes",
                        AZH_KEY_TEXT_BYTES - 1);
    }
    switch (fn.answer(utf8, button)) {
    case 0:
        return AZH_OK;
    case -2:
        return azh_fail(AZH_E_ORDER, "azh_keyboard_answer: %d answers are waiting already", AZH_KEY_WAITING_MAX);
    default:
        return azh_fail(AZH_E_ARG, "azh_keyboard_answer: the core refused the answer");
    }
}

int azh_keyboard_clear(void)
{
    int rc = gate("azh_keyboard_clear");

    if (rc == AZH_OK) {
        (void)fn.answer(NULL, -1);
    }
    return rc;
}

int azh_keyboard_rows(azh_keyboard_row *out, int32_t max, azh_keyboard_info *info)
{
    int rc = gate("azh_keyboard_rows");
    azh_keyboard_info unused;

    if (rc != AZH_OK) {
        return rc;
    }
    if (max < 0 || (max > 0 && out == NULL)) {
        return azh_fail(AZH_E_ARG, "azh_keyboard_rows: bad out or max");
    }
    rc = fn.rows(NO_FRAME, out, (uint32_t)sizeof *out, (uint32_t)max, info != NULL ? info : &unused);
    return rc < 0 ? azh_fail(AZH_E_CORE, "azh_keyboard_rows: the core has rows of another size") : rc;
}

int azh_keyboard_marks(uint64_t marks[4], int32_t set)
{
    int rc = gate("azh_keyboard_marks");

    if (rc != AZH_OK) {
        return rc;
    }
    if (marks == NULL || fn.used(marks, set != 0) != 0) {
        return azh_fail(AZH_E_ARG, "azh_keyboard_marks: bad marks");
    }
    return AZH_OK;
}

int azh__kbd_waiting(void)
{
    azh_keyboard_info info;

    if (!bound()) {
        return 0;
    }
    (void)fn.rows(NO_FRAME, NULL, 0u, 0u, &info);
    return info.waiting != 0u;
}

void azh__kbd_after_frame(int64_t frame)
{
    azh_keyboard_info info;

    if (!bound()) {
        return;
    }
    (void)fn.rows((uint64_t)frame, NULL, 0u, 0u, &info);
    waiting_after_frame = info.waiting != 0u;
}

int azh__kbd_stop(void)
{
    return waiting_after_frame ? AZH_STOP_KEYBOARD : -1;
}

/* why the newest row's answer did not reach the app, or what the app said to it */
static void why(const azh_keyboard_row *r, char *out, size_t cap)
{
    static const char *const names[] = { "ok", "cancel", "middle" };

    if ((r->flags & AZH_KEY_APP_AGAIN) != 0u) {
        (void)snprintf(out, cap, "the app said: %s; no answer is left", r->app_said);
        return;
    }
    switch (r->rule) {
    case AZH_KEY_RULE_LENGTH:
        (void)snprintf(out, cap, "the app allows %u characters", (unsigned)r->max_length);
        break;
    case AZH_KEY_RULE_MEMORY:
        (void)snprintf(out, cap, "the app's memory holds %u characters", (unsigned)r->memory_chars);
        break;
    case AZH_KEY_RULE_EMPTY:
        (void)snprintf(out, cap, "the app takes no empty text");
        break;
    case AZH_KEY_RULE_BLANK:
        (void)snprintf(out, cap, "the app takes no blank text");
        break;
    case AZH_KEY_RULE_FIXED:
        (void)snprintf(out, cap, "the app wants exactly %u characters", (unsigned)r->max_length);
        break;
    case AZH_KEY_RULE_DIGITS:
        (void)snprintf(out, cap, "the app allows %u digits", (unsigned)r->max_digits);
        break;
    case AZH_KEY_RULE_AT:
        (void)snprintf(out, cap, "the app allows no @");
        break;
    case AZH_KEY_RULE_PERCENT:
        (void)snprintf(out, cap, "the app allows no %%");
        break;
    case AZH_KEY_RULE_BACKSLASH:
        (void)snprintf(out, cap, "the app allows no backslash");
        break;
    case AZH_KEY_RULE_BUTTON:
        (void)snprintf(out, cap, "the keyboard has no %s button", names[r->button % 3u]);
        break;
    default:
        (void)snprintf(out, cap, "the answer given without a script breaks the app's rules");
        break;
    }
}

void azh__kbd_message(char *out, size_t cap)
{
    static azh_keyboard_row row;        /* 6 KB: not on the stack */
    azh_keyboard_info info;
    char reason[sizeof row.app_said + 64];
    size_t n;

    assert(out != NULL && cap > 0);
    if (!bound() || fn.rows(NO_FRAME, &row, (uint32_t)sizeof row, 1u, &info) != 1) {
        return;
    }
    why(&row, reason, sizeof reason);
    n = strlen(row.text);
    if (n > SHOWN_TEXT) {
        for (n = SHOWN_TEXT; n > 0 && ((unsigned char)row.text[n] & 0xC0) == 0x80; n--) {
        }
    }
    if (row.password_mode != 0u) {
        (void)snprintf(out, cap, "keyboard answer %u (a password): %s", (unsigned)row.answer, reason);
    } else {
        (void)snprintf(out, cap, "keyboard answer %u \"%.*s\": %s", (unsigned)row.answer, (int)n, row.text, reason);
    }
}
