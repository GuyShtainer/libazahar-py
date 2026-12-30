// SPDX-License-Identifier: GPL-3.0-or-later
// The keyboards of "kbds=1" and "kbds=2". Each logs one line after it closed:
//   kbds f=<frame that opened it> n=<scene> button=<button> result=<SwkbdResult> len=<units> text=<text>
// Scene 4 starts the applet by hand: swkbdInputText sizes the shared memory from the text limit, so it can never hand
// the system a memory smaller than the limit. Here the memory holds 2047 characters and the limit is 3000; the block
// behind it is filled with a pattern and the line says guard=ok when the pattern is still there.
#include "kbds.h"

#include <3ds.h>
#include <malloc.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define TEXT_BYTES 64
#define MEM_BYTES 0x1000u
#define GUARD_BYTE 0xA5
#define BIG_LIMIT 3000

static uint32_t g_asked;  // texts the filter of the running keyboard has seen

static SwkbdCallbackResult again_once(void *user, const char **message, const char *text, size_t textlen)
{
    (void)user;
    (void)textlen;
    g_asked++;
    if (strcmp(text, "CLOSE") == 0) {
        *message = "closed by the app";
        return SWKBD_CALLBACK_CLOSE;
    }
    if (g_asked == 1u) {
        *message = "again please";
        return SWKBD_CALLBACK_CONTINUE;
    }
    return SWKBD_CALLBACK_OK;
}

static SwkbdCallbackResult never(void *user, const char **message, const char *text, size_t textlen)
{
    (void)user;
    (void)text;
    (void)textlen;
    g_asked++;
    *message = "no";
    return SWKBD_CALLBACK_CONTINUE;
}

static int line_of(char *line, size_t cap, uint32_t f, uint32_t n, int button, int result, const char *text)
{
    char clean[TEXT_BYTES];
    size_t k = 0;
    while (k + 1u < sizeof(clean) && text[k] >= 0x20 && text[k] <= 0x7E) {
        clean[k] = text[k];
        k++;
    }
    clean[k] = '\0';
    const int len = snprintf(line, cap, "kbds f=%lu n=%lu button=%d result=%d len=%u text=%s\n", (unsigned long)f,
                             (unsigned long)n, button, result, (unsigned)strlen(text), clean);
    return len > 0 && (size_t)len < cap ? len : 0;
}

// Scenes 1 to 3 and the one of kbds=2, through libctru's own call.
static int usual(char *line, size_t cap, uint32_t f, uint32_t n)
{
    SwkbdState s;
    char text[TEXT_BYTES];
    memset(text, 0, sizeof(text));
    g_asked = 0;
    if (n == 2u) {
        swkbdInit(&s, SWKBD_TYPE_NUMPAD, 3, 8);
        swkbdSetPasswordMode(&s, SWKBD_PASSWORD_HIDE_DELAY);
    } else if (n == 3u) {
        swkbdInit(&s, SWKBD_TYPE_NORMAL, 2, 16);
        swkbdSetFilterCallback(&s, again_once, NULL);
    } else {
        swkbdInit(&s, SWKBD_TYPE_NORMAL, 1, 8);
        swkbdSetHintText(&s, "name");
        if (n == 0u) {
            swkbdSetFilterCallback(&s, never, NULL);
        }
    }
    const SwkbdButton button = swkbdInputText(&s, text, sizeof(text));
    return line_of(line, cap, f, n, (int)button, (int)swkbdGetResult(&s), text);
}

static int by_hand(char *line, size_t cap, uint32_t f)
{
    static SwkbdState s;
    uint8_t *block = memalign(MEM_BYTES, 2u * MEM_BYTES);
    Handle shared = 0;
    if (block == NULL) {
        return 0;
    }
    memset(block, 0, MEM_BYTES);
    memset(block + MEM_BYTES, GUARD_BYTE, MEM_BYTES);
    swkbdInit(&s, SWKBD_TYPE_NORMAL, 1, BIG_LIMIT);
    s.initial_text_offset = -1;
    s.dict_offset = -1;
    s.initial_status_offset = -1;
    s.initial_learning_offset = -1;
    s.status_offset = -1;
    s.learning_offset = -1;
    s.shared_memory_size = MEM_BYTES;
    const Result rc = svcCreateMemoryBlock(&shared, (u32)block, MEM_BYTES, MEMPERM_READ | MEMPERM_WRITE,
                                           MEMPERM_READ | MEMPERM_WRITE);
    if (R_FAILED(rc)) {
        free(block);
        return 0;
    }
    aptLaunchLibraryApplet(APPID_SOFTWARE_KEYBOARD, &s, sizeof(s), shared);
    svcCloseHandle(shared);

    char text[TEXT_BYTES];
    size_t k = 0;
    const uint16_t *units = (const uint16_t *)(const void *)(block + s.text_offset);
    while (k < s.text_length && k + 1u < sizeof(text) && s.text_offset + 2u * k + 1u < MEM_BYTES) {
        text[k] = units[k] < 0x80u ? (char)units[k] : '?';
        k++;
    }
    text[k] = '\0';
    int clean = 1;
    for (uint32_t i = 0; i < MEM_BYTES; i++) {
        clean &= block[MEM_BYTES + i] == GUARD_BYTE;
    }
    free(block);
    const int len = snprintf(line, cap, "kbds f=%lu n=4 result=%d len=%u guard=%s text=%s\n", (unsigned long)f,
                             (int)s.result, (unsigned)s.text_length, clean ? "ok" : "BROKEN", text);
    return len > 0 && (size_t)len < cap ? len : 0;
}

int kbds_frame(uint32_t f, uint32_t mode, char *line, size_t cap)
{
    if (line == NULL || cap == 0 || f < LAZ_KBDS_FIRST || (f - LAZ_KBDS_FIRST) % LAZ_KBDS_STEP != 0) {
        return 0;
    }
    const uint32_t n = 1u + (f - LAZ_KBDS_FIRST) / LAZ_KBDS_STEP;
    if (mode == 2u) {
        return n == 1u ? usual(line, cap, f, 0) : 0;
    }
    if (n == 4u) {
        return by_hand(line, cap, f);
    }
    return n < 4u ? usual(line, cap, f, n) : 0;
}
