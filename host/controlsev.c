/* controlsev.c (ABI 12): the pure part of the system controls: range checks, the core's 40-word voice and 16-word
 * texture rows as structs, the core's codes as sentences, the app's code range and the encrypted-file sentence.
 * No core, no globals: tests/host/test_abi12.c runs all of it. */
#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

#include "azhost.h"
#include "controls.h"

#define ELF_HEADER_BYTES 52u
#define ELF_PHDR_BYTES 32u

int azh__switch_ok(int32_t v)
{
    return v == 0 || v == 1;
}

int azh__battery_ok(int32_t level, int32_t charging, int32_t adapter)
{
    return level >= -1 && level <= 5 && charging >= -1 && charging <= 1 && adapter >= -1 && adapter <= 1;
}

int azh__slider_ok(int32_t percent)
{
    return percent >= -1 && percent <= 100;
}

int azh__mask_ok(uint32_t muted)
{
    return (muted >> AZH_VOICES) == 0u;
}

int azh__steps_ok(int32_t total, int32_t per_hour)
{
    return total >= -1 && per_hour >= -1;
}

int azh__rows_ok(const void *out, uint32_t row_words, uint32_t rows)
{
    return out != NULL && row_words > 0u && rows > 0u;
}

static float word_float(uint32_t w)
{
    float f;

    assert(sizeof f == sizeof w);
    memcpy(&f, &w, sizeof f);
    return f;
}

void azh__voice_decode(const uint32_t words[AZH_VOICE_ROW_WORDS], azh__voice *out)
{
    int i;

    assert(words != NULL && out != NULL);
    memset(out, 0, sizeof *out);
    out->enabled = words[0];
    out->sync_count = words[1];
    out->format = words[2];
    out->stereo = words[3];
    out->looping = words[4];
    for (i = 0; i < 12; i++) {
        out->gains[i / 4][i % 4] = word_float(words[5 + i]);
    }
    out->rate = word_float(words[17]);
    out->interpolation = words[18];
    out->sample = words[19];
    out->buffer_addr = words[20];
    out->buffer_len = words[21];
    out->buffer_id = words[22];
    out->queue_len = words[23];
    for (i = 0; i < 16; i++) {
        out->adpcm[i] = (int16_t)(uint16_t)(words[24 + i / 2] >> ((i % 2) * 16));
    }
    out->yn1 = (int16_t)(uint16_t)words[32];
    out->yn2 = (int16_t)(uint16_t)(words[32] >> 16);
    assert(out->enabled == words[0] && out->queue_len == words[23]);
}

void azh__tex_decode(const uint32_t words[AZH_TEX_ROW_WORDS], azh__tex *out)
{
    assert(words != NULL && out != NULL);
    memset(out, 0, sizeof *out);
    out->kind = words[0];
    out->face = words[1];
    out->addr = words[2];
    out->width = words[3];
    out->height = words[4];
    out->format = words[5];
    out->levels = words[6];
    out->stride = words[7];
    out->uses = words[8];
    out->flipped = words[9] & 1u;
    out->left = words[10] & 0xFFFFu;
    out->bottom = words[10] >> 16;
    out->vp_width = words[11] & 0xFFFFu;
    out->vp_height = words[11] >> 16;
    assert(out->flipped <= 1u && out->left <= 0xFFFFu);
}

int azh__controls_code(int core_rc, int power, const char **text)
{
    assert(text != NULL);
    assert(power == 0 || power == 1);
    *text = NULL;
    switch (core_rc) {
    case 0:
        return AZH_OK;
    case -1:
        *text = power ? "the app has not started its applet service yet" :
                        "the core is not running a game, or has no such data";
        return AZH_E_ORDER;
    case -3:
        *text = power ? "the lid is closed" : "the core refused the value";
        return power ? AZH_E_ORDER : AZH_E_ARG;
    case -4:
        *text = "a message to the app is still unread";
        return AZH_E_ORDER;
    case -5:
        *text = "the guest is stopped: run on first";
        return AZH_E_ORDER;
    case -6:
        *text = "the software renderer keeps no texture list";
        return AZH_E_ORDER;
    default:
        *text = "the core returned a code the host does not know";
        return AZH_E_CORE;
    }
}

static uint32_t le32(const uint8_t *p)
{
    assert(p != NULL);
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8) | ((uint32_t)p[2] << 16) | ((uint32_t)p[3] << 24);
}

static uint32_t le16(const uint8_t *p)
{
    assert(p != NULL);
    return (uint32_t)p[0] | ((uint32_t)p[1] << 8);
}

/* The span of the executable PT_LOAD segments of a 32-bit little-endian ET_EXEC ELF (another type is moved when it is
 * loaded). *size stays 0 when the len bytes read do not hold every program header, or there is no such segment. */
static void elf_code_span(const uint8_t *head, size_t len, uint32_t *at, uint32_t *size)
{
    uint32_t lo = UINT32_MAX;
    uint32_t hi = 0u;
    size_t off;
    size_t count;
    size_t i;

    assert(head != NULL && at != NULL && size != NULL);
    assert(*size == 0u);
    if (len < ELF_HEADER_BYTES || head[4] != 1u || head[5] != 1u || le16(head + 16) != 2u ||
        le16(head + 42) != ELF_PHDR_BYTES) {
        return;
    }
    off = le32(head + 28);
    count = le16(head + 44);
    if (off > len || count > (len - off) / ELF_PHDR_BYTES) {
        return;
    }
    for (i = 0u; i < count; i++) {
        const uint8_t *ph = head + off + i * ELF_PHDR_BYTES;
        uint32_t vaddr = le32(ph + 8);
        uint32_t filesz = le32(ph + 16);

        if (le32(ph) != 1u || (le32(ph + 24) & 1u) == 0u || filesz == 0u) {     /* PT_LOAD, PF_X */
            continue;
        }
        if (vaddr > UINT32_MAX - filesz) {
            return;
        }
        lo = vaddr < lo ? vaddr : lo;
        hi = vaddr + filesz > hi ? vaddr + filesz : hi;
    }
    if (hi > lo) {
        *at = lo;
        *size = hi - lo;
    }
}

void azh__code_range(const uint8_t *head, size_t len, uint32_t *start, uint32_t *end)
{
    uint32_t at = 0u;
    uint32_t size = 0u;

    assert(start != NULL && end != NULL);
    assert(head != NULL || len == 0u);
    if (len >= 0x14u && memcmp(head, "3DSX", 4) == 0) {             /* code segment size at 0x10 */
        at = AZH_CODE_BASE;
        size = le32(head + 0x10);
    } else if (len >= AZH_APP_HEADER_BYTES && memcmp(head + 0x100, "NCCH", 4) == 0) {
        at = le32(head + 0x210);                                    /* exheader at 0x200: text address at 0x10, */
        size = le32(head + 0x218);                                  /* text size at 0x18 */
    } else if (len >= 4u && memcmp(head, "\x7f" "ELF", 4) == 0) {
        elf_code_span(head, len, &at, &size);
    }
    if (size == 0u || at > UINT32_MAX - size) {
        at = AZH_CODE_BASE;
        size = AZH_CODE_END - AZH_CODE_BASE;
    }
    *start = at;
    *end = at + size;
}

int azh__range_hit(uint32_t addr, uint32_t len, uint32_t start, uint32_t end)
{
    return len > 0u && addr < end && (uint64_t)addr + len > start;
}

const char *azh__boot_text(const char *core_msg, const char *app, char *out, size_t cap)
{
    const char *name;
    const char *p;

    assert(core_msg != NULL && app != NULL);
    assert(out != NULL && cap > 0u);
    if (strstr(core_msg, "decrypted") == NULL) {       /* both of the core's two sentences have this word */
        return core_msg;
    }
    name = app;
    for (p = app; *p != '\0'; p++) {
        if (*p == '/' || *p == '\\') {
            name = p + 1;
        }
    }
    (void)snprintf(out, cap, "%s is encrypted. libazahar runs unencrypted homebrew only.", name);
    return out;
}
