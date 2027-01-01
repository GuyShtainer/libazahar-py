// SPDX-License-Identifier: GPL-3.0-or-later
#include "cardwork.h"

#include <3ds.h>
#include <assert.h>
#include <stdlib.h>

#define READS_PATH "/testapp/reads.bin"
#define READS_STEP 7919u  // a prime: the small reads jump about in the file

volatile uint32_t g_reads[READS_WORDS];

__attribute__((noinline)) void reads_begin(void)
{
    __asm__ volatile("" ::: "memory");
}

__attribute__((noinline)) void reads_end(void)
{
    __asm__ volatile("" ::: "memory");
}

static int make_file(FS_Archive sd, const uint8_t *data)
{
    Handle h = 0;
    u32 done = 0;
    (void)FSUSER_DeleteFile(sd, fsMakePath(PATH_ASCII, READS_PATH));  // absent is fine
    if (R_FAILED(FSUSER_OpenFile(&h, sd, fsMakePath(PATH_ASCII, READS_PATH), FS_OPEN_CREATE | FS_OPEN_WRITE, 0))) {
        return 0;
    }
    const Result written = FSFILE_Write(h, &done, 0, data, LAZ_READS_FILE_BYTES, FS_WRITE_FLUSH);
    const Result closed = FSFILE_Close(h);
    return R_SUCCEEDED(written) && R_SUCCEEDED(closed) && done == LAZ_READS_FILE_BYTES;
}

static void read_at(Handle h, uint8_t *data, uint32_t offset, uint32_t size)
{
    u32 done = 0;
    if (R_SUCCEEDED(FSFILE_Read(h, &done, offset, data, size))) {
        g_reads[READS_READS]++;
        g_reads[READS_BYTES] += done;
    }
}

static void timed_reads(FS_Archive sd, uint8_t *data, uint32_t n, uint32_t size)
{
    const uint32_t slots = LAZ_READS_FILE_BYTES / size;
    Handle h = 0;
    reads_begin();
    if (R_SUCCEEDED(FSUSER_OpenFile(&h, sd, fsMakePath(PATH_ASCII, READS_PATH), FS_OPEN_READ, 0))) {
        g_reads[READS_OPENS]++;
        const uint64_t start = svcGetSystemTick();
        for (uint32_t i = 0; i < n; i++) {
            read_at(h, data, (i * READS_STEP) % slots * size, size);
        }
        const uint64_t middle = svcGetSystemTick();
        read_at(h, data, 0, n * size);
        g_reads[READS_ONE_TICKS] = (uint32_t)(svcGetSystemTick() - middle);
        g_reads[READS_TICKS] = (uint32_t)(middle - start);
        (void)FSFILE_Close(h);  // opened for reading: nothing to lose
    }
    reads_end();
}

void reads_run(uint32_t n, uint32_t size)
{
    assert(n > 0 && size > 0 && (uint64_t)n * size <= LAZ_READS_FILE_BYTES);
    uint8_t *data = calloc(1, LAZ_READS_FILE_BYTES);
    FS_Archive sd = 0;
    if (data == NULL || R_FAILED(FSUSER_OpenArchive(&sd, ARCHIVE_SDMC, fsMakePath(PATH_EMPTY, "")))) {
        free(data);
        return;
    }
    if (make_file(sd, data)) {
        timed_reads(sd, data, n, size);
    }
    (void)FSUSER_DeleteFile(sd, fsMakePath(PATH_ASCII, READS_PATH));
    (void)FSUSER_CloseArchive(sd);
    free(data);
}
