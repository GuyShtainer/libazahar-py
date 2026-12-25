/* test_abi12.c: ABI 12 (phase 25), the pure parts of host/controlsev.c: the core's voice and texture rows as structs, the
 * app's code range and which writes touch it, and the encrypted-file sentence. The calls against fake cores (range checks,
 * binding, kept values) are tests/hostfake/test_controls.c. */
#include <stdint.h>
#include <string.h>

#include "azhost.h"
#include "controls.h"
#include "test_main.h"

static void put32(uint8_t *p, uint32_t v)
{
    p[0] = (uint8_t)v;
    p[1] = (uint8_t)(v >> 8);
    p[2] = (uint8_t)(v >> 16);
    p[3] = (uint8_t)(v >> 24);
}

/* every word of a row is its own number, so a slip of one word shows */
static void test_rows(void)
{
    uint32_t w[AZH_VOICE_ROW_WORDS] = { 0 };
    azh__voice v;
    azh__tex t;
    float gain = 0.5f;
    float rate = 1.25f;
    uint32_t i;

    for (i = 0; i < 24; i++) {
        w[i] = 100u + i;
    }
    memcpy(&w[5], &gain, 4);
    memcpy(&w[16], &rate, 4);           /* the last gain */
    memcpy(&w[17], &rate, 4);
    w[24] = 0x00020001u;
    w[31] = 0xFFFF0010u;
    w[32] = 0x0009FFF8u;
    azh__voice_decode(w, &v);
    check(v.enabled == 100u && v.sync_count == 101u && v.format == 102u && v.stereo == 103u && v.looping == 104u,
          "voice words 0..4");
    check(v.gains[0][0] == 0.5f && v.gains[2][3] == 1.25f && v.rate == 1.25f, "voice gains 5..16 and rate 17");
    check(v.interpolation == 118u && v.sample == 119u && v.buffer_addr == 120u && v.buffer_len == 121u &&
              v.buffer_id == 122u && v.queue_len == 123u, "voice words 18..23");
    check(v.adpcm[0] == 1 && v.adpcm[1] == 2 && v.adpcm[14] == 16 && v.adpcm[15] == -1, "voice coefficients");
    check(v.yn1 == -8 && v.yn2 == 9, "voice yn1, yn2");

    for (i = 0; i < AZH_TEX_ROW_WORDS; i++) {
        w[i] = 200u + i;
    }
    w[9] = 3u;
    w[10] = 0x00050004u;
    w[11] = 0x00070006u;
    azh__tex_decode(w, &t);
    check(t.kind == 200u && t.face == 201u && t.addr == 202u && t.width == 203u && t.height == 204u, "tex words 0..4");
    check(t.format == 205u && t.levels == 206u && t.stride == 207u && t.uses == 208u && t.flipped == 1u, "tex words 5..9");
    check(t.left == 4u && t.bottom == 5u && t.vp_width == 6u && t.vp_height == 7u, "tex viewport");
}

static void write_case(uint32_t start, uint32_t end, const char *who)
{
    check(azh__range_hit(start - 8u, 8u, start, end) == 0, "%s: a write before the code", who);
    check(azh__range_hit(start - 8u, 9u, start, end) == 1, "%s: a write across its start", who);
    check(azh__range_hit(end - 1u, 4u, start, end) == 1, "%s: a write across its end", who);
    check(azh__range_hit(end, 4u, start, end) == 0, "%s: a write after the code", who);
}

static void test_code_range(void)
{
    static uint8_t h[AZH_APP_HEADER_BYTES];
    uint32_t start = 0;
    uint32_t end = 0;

    memcpy(h, "3DSX", 4);
    put32(h + 0x10, 0x2000u);
    azh__code_range(h, sizeof h, &start, &end);
    check(start == 0x00100000u && end == 0x00102000u, ".3dsx range %x..%x", start, end);
    write_case(start, end, ".3dsx");

    memset(h, 0, sizeof h);
    memcpy(h + 0x100, "NCCH", 4);
    put32(h + 0x210, 0x00200000u);
    put32(h + 0x218, 0x3456u);
    azh__code_range(h, sizeof h, &start, &end);
    check(start == 0x00200000u && end == 0x00203456u, ".cxi range %x..%x", start, end);
    write_case(start, end, ".cxi");

    azh__code_range(h, sizeof h - 1u, &start, &end);
    check(start == AZH_CODE_BASE && end == AZH_CODE_END, "a short header: the whole code region");
}

/* program header `n` of an ELF32 at `off`: type, address, bytes in the file, flags */
static void put_phdr(uint8_t *h, uint32_t off, uint32_t n, uint32_t type, uint32_t vaddr, uint32_t filesz,
                     uint32_t flags)
{
    uint8_t *ph = h + off + n * 32u;

    put32(ph, type);
    put32(ph + 8, vaddr);
    put32(ph + 16, filesz);
    put32(ph + 24, flags);
}

static void test_code_range_elf(void)
{
    static uint8_t h[AZH_APP_HEADER_BYTES];
    uint32_t start = 0;
    uint32_t end = 0;

    memset(h, 0, sizeof h);
    memcpy(h, "\x7f" "ELF\x01\x01\x01", 7);
    h[16] = 2;                                  /* ET_EXEC */
    put32(h + 28, 52u);                         /* e_phoff */
    h[42] = 32;                                 /* e_phentsize */
    h[44] = 2;                                  /* e_phnum */
    put_phdr(h, 52u, 0u, 1u, 0x00100000u, 0x4000u, 5u);     /* code: read and execute */
    put_phdr(h, 52u, 1u, 1u, 0x00104000u, 0x1000u, 6u);     /* data: read and write */
    azh__code_range(h, sizeof h, &start, &end);
    check(start == 0x00100000u && end == 0x00104000u, ".elf range %x..%x", start, end);
    write_case(start, end, ".elf");

    put32(h + 28, 0x100u);                      /* headers at 0x100, of which only 0x110 bytes are read */
    put_phdr(h, 0x100u, 0u, 1u, 0x00100000u, 0x4000u, 5u);  /* what a reader without the bound would take */
    azh__code_range(h, 0x110u, &start, &end);
    check(start == AZH_CODE_BASE && end == AZH_CODE_END, "an .elf with its headers outside: %x..%x", start, end);
}

static void test_boot_text(void)
{
    char out[256];
    const char *s;

    s = azh__boot_text("This ROM is encrypted and must be decrypted before use with Azahar.", "/a/b/game.3ds", out,
                       sizeof out);
    check(strcmp(s, "game.3ds is encrypted. libazahar runs unencrypted homebrew only.") == 0, "our sentence: %s", s);
    s = azh__boot_text("The ROM format is not supported.", "/a/b/game.3ds", out, sizeof out);
    check(strcmp(s, "The ROM format is not supported.") == 0, "another message is kept: %s", s);
}

void test_abi12(void)
{
    test_rows();
    test_code_range();
    test_code_range_elf();
    test_boot_text();
}
