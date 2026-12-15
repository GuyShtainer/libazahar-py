/* mic.c: the microphone feed and its pacing (ABI 9, laz-1114). Pure: no libretro, no clock. The guest hears the feed
 * as the number of retro_run calls goes up, never as wall time, so two runs give the same samples (docs/plans/phase-12.md
 * D4). One azh_mic is the whole state; the callbacks that drive it are in mic_cb.c. */
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "azh_pure.h"

#define DUE_NUM 13443408000LL           /* 48000 * 4481136 / 268111856 reduced (gcd 16) */
#define DUE_DEN 16756991LL

/* samples due after `frames` retro_run calls: floor(frames * DUE_NUM / DUE_DEN). The quotient is split off first, so
 * nothing overflows int64 for any frames below about 6.8e14 (a plain frames * 48000 * 4481136 overflows at 4.2e7). */
int64_t azh__mic_due(int64_t frames)
{
    int64_t q;
    int64_t r;

    assert(frames >= 0);
    assert(frames < 600000000000000LL);
    q = frames / DUE_DEN;
    r = frames % DUE_DEN;
    return q * DUE_NUM + r * DUE_NUM / DUE_DEN;
}

void azh__mic_free(azh_mic *m)
{
    assert(m != NULL);
    assert(m->live >= 0);
    if (m->buf != NULL) {
        m->live -= (int64_t)m->len;
        free(m->buf);
    }
    m->buf = NULL;
    m->len = 0;
    m->delivered = 0;
    m->frames = 0;
    m->sampling = 0;
}

int azh__mic_set(azh_mic *m, const void *data, size_t bytes)
{
    uint8_t *nb = NULL;

    assert(m != NULL);
    assert(m->live >= 0);
    if (bytes > AZH_MIC_MAX_BYTES || (bytes & 1u) != 0u || (data == NULL && bytes != 0u)) {
        return AZH_E_ARG;
    }
    if (bytes != 0u) {
        nb = (uint8_t *)malloc(bytes);
        if (nb == NULL) {
            return AZH_E_NOMEM;
        }
        memcpy(nb, data, bytes);
        m->live += (int64_t)bytes;
    }
    if (m->buf != NULL) {
        m->live -= (int64_t)m->len;
        free(m->buf);
    }
    m->buf = nb;
    m->len = bytes;
    azh__mic_rewind(m);
    return AZH_OK;
}

/* the whole file into one block (at most AZH_MIC_MAX_BYTES + 1 bytes are read, so an over-cap file is refused cheaply) */
int azh__mic_set_file(azh_mic *m, const char *path)
{
    FILE *f;
    uint8_t *tmp;
    size_t got;
    int rc;

    assert(m != NULL);
    assert(m->live >= 0);
    if (path == NULL || *path == '\0') {
        return azh__mic_set(m, NULL, 0u);
    }
    f = fopen(path, "rb");
    if (f == NULL) {
        return AZH_E_IO;
    }
    tmp = (uint8_t *)malloc((size_t)AZH_MIC_MAX_BYTES + 1u);
    if (tmp == NULL) {
        (void)fclose(f);
        return AZH_E_NOMEM;
    }
    got = fread(tmp, 1u, (size_t)AZH_MIC_MAX_BYTES + 1u, f);
    rc = ferror(f) != 0 ? AZH_E_IO : AZH_OK;
    (void)fclose(f);
    if (rc == AZH_OK) {
        rc = azh__mic_set(m, tmp, got);        /* got > AZH_MIC_MAX_BYTES is AZH_E_ARG there */
    }
    free(tmp);
    return rc;
}

void azh__mic_rewind(azh_mic *m)
{
    assert(m != NULL);
    assert(m->frames >= 0 && m->delivered >= 0);
    m->delivered = 0;
    m->frames = 0;
}

void azh__mic_state(azh_mic *m, int on)
{
    assert(m != NULL);
    assert(on == 0 || on == 1);
    if (on != 0) {
        azh__mic_rewind(m);
    }
    m->sampling = on;
}

void azh__mic_tick(azh_mic *m)
{
    assert(m != NULL);
    assert(m->frames >= 0);
    if (m->sampling != 0) {
        m->frames++;
    }
}

int azh__mic_read(azh_mic *m, int16_t *out, size_t num)
{
    int64_t avail;
    size_t n;
    size_t i;
    size_t at;

    assert(m != NULL);
    assert(m->delivered >= 0);
    if (m->sampling == 0 || out == NULL || num > 0x7fffffffu) {
        return -1;
    }
    avail = azh__mic_due(m->frames) - m->delivered;
    n = avail <= 0 ? 0u : ((uint64_t)avail < (uint64_t)num ? (size_t)avail : num);
    for (i = 0; i < n; i++) {
        uint64_t idx = (uint64_t)m->delivered + (uint64_t)i;

        at = idx < (uint64_t)(m->len / 2u) ? (size_t)idx * 2u : m->len;
        out[i] = at < m->len ? (int16_t)(uint16_t)((unsigned)m->buf[at] | ((unsigned)m->buf[at + 1u] << 8)) : (int16_t)0;
    }
    m->delivered += (int64_t)n;
    return (int)n;
}

void azh__mic_info(const azh_mic *m, int64_t *delivered, int64_t *due, int32_t *state, int64_t *bytes)
{
    assert(m != NULL);
    assert(m->live >= 0);
    if (delivered != NULL) {
        *delivered = m->delivered;
    }
    if (due != NULL) {
        *due = azh__mic_due(m->frames);
    }
    if (state != NULL) {
        *state = m->sampling;
    }
    if (bytes != NULL) {
        *bytes = m->live;
    }
}
