// SPDX-License-Identifier: GPL-3.0-or-later
#include "card.h"

#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>

#define CARD_RECS 64
#define CARD_MAX 8192u
#define OLD_BYTES 4096u
#define HELD_BYTES 100u

// Kinds: 29 free bytes of the console's own storage, 20 fopen "w" of a new file, 21 fopen "r", 22 fwrite past the end, 23 fflush, 24 fclose, 25 fsync,
// 26 ftruncate to 8192, 27 size after it, 28 a close of DOWN (n = which), 30 to 32 free bytes (val) of
// GetArchiveResource, GetSdmcArchiveResource, GetFreeBytes, 33 is there a card, 34 can it be written (n),
// 35 buffered fwrite, 36 its fclose, 37 to 39 fopen, fwrite, fclose of START, 40 SELECT (rc: files that failed),
// 41 fwrite over old bytes, 42 the raw write of RIGHT, 43 its fclose, 44 and 45 fopen of LEFT and RIGHT.
typedef struct {
    u32 kind;
    u32 rc;   // 0 = ok, else errno (C library calls) or the Result (service calls)
    u32 n;    // bytes, or an answer
    u64 val;  // free bytes
} card_rec;

typedef struct {
    u32 magic;  // 0x30364453 "SD60"
    u32 count;
    u32 size;   // the host may set it before LEFT, RIGHT and START; at most CARD_MAX
    card_rec r[CARD_RECS];
} card_res;

card_res g_sd60 = {0x30364453u, 0, OLD_BYTES, {{0, 0, 0, 0}}};

static u8 g_bytes[CARD_MAX];
static FILE *g_raw, *g_buffered, *g_closing;
static int g_sync = -1;

static void rec(u32 kind, u32 rc, u32 n, u64 val)
{
    card_rec *r = &g_sd60.r[g_sd60.count % CARD_RECS];
    r->kind = kind;
    r->rc = rc;
    r->n = n;
    r->val = val;
    g_sd60.count++;
}

static u32 failed(int bad)
{
    return bad ? (u32)errno : 0;
}

static u32 size_wanted(void)
{
    return g_sd60.size <= CARD_MAX ? g_sd60.size : CARD_MAX;
}

static void ask(FS_Archive sd)
{
    FS_ArchiveResource res = {0};
    Result rc = FSUSER_GetArchiveResource(&res, SYSTEM_MEDIATYPE_SD);
    rec(30, (u32)rc, 0, (u64)res.freeClusters * res.clusterSize);
    memset(&res, 0, sizeof res);
    rc = FSUSER_GetSdmcArchiveResource(&res);
    rec(31, (u32)rc, 0, (u64)res.freeClusters * res.clusterSize);
    u64 bytes = 0;
    rc = FSUSER_GetFreeBytes(&bytes, sd);
    rec(32, (u32)rc, 0, bytes);
    bool there = false;
    rc = FSUSER_IsSdmcDetected(&there);
    rec(33, (u32)rc, there ? 1 : 0, 0);
    bool writable = false;
    rc = FSUSER_IsSdmcWritable(&writable);
    rec(34, (u32)rc, writable ? 1 : 0, 0);
    memset(&res, 0, sizeof res);
    rc = FSUSER_GetArchiveResource(&res, SYSTEM_MEDIATYPE_CTR_NAND);
    rec(29, (u32)rc, 0, (u64)res.freeClusters * res.clusterSize);
}

static void close_all(int tell)
{
    FILE **files[] = {&g_raw, &g_buffered, &g_closing};
    for (u32 i = 0; i < 3; i++) {
        if (*files[i] != NULL) {
            errno = 0;
            const u32 rc = failed(fclose(*files[i]) != 0);
            *files[i] = NULL;
            if (tell) {
                rec(28, rc, i, 0);
            }
        }
    }
    if (g_sync >= 0) {
        errno = 0;
        const u32 rc = failed(close(g_sync) != 0);
        g_sync = -1;
        if (tell) {
            rec(28, rc, 3, 0);
        }
    }
}

// A new file of `size` bytes written and closed; returns 1 when it is not whole.
static int make(const char *path, u32 size)
{
    FILE *f = fopen(path, "wb");
    if (f == NULL) {
        return 1;
    }
    const int short_write = fwrite(g_bytes, 1, size, f) != size;
    return (fclose(f) != 0) | short_write;
}

static void prepare(void)
{
    close_all(0);
    (void)mkdir("sdmc:/sd60", 0777);
    memset(g_bytes, 'o', sizeof g_bytes);
    u32 bad = (u32)make("sdmc:/sd60/old.bin", OLD_BYTES);
    bad += (u32)make("sdmc:/sd60/read.bin", HELD_BYTES);
    g_raw = fopen("sdmc:/sd60/old.bin", "r+b");
    if (g_raw != NULL) {
        setvbuf(g_raw, NULL, _IONBF, 0);
    }
    g_buffered = fopen("sdmc:/sd60/buffered.bin", "wb");
    bad += g_buffered == NULL || fwrite(g_bytes, 1, HELD_BYTES, g_buffered) != HELD_BYTES;
    g_closing = fopen("sdmc:/sd60/closing.bin", "wb");
    bad += g_closing == NULL || fwrite(g_bytes, 1, HELD_BYTES, g_closing) != HELD_BYTES;
    g_sync = open("sdmc:/sd60/sync.bin", O_WRONLY | O_CREAT | O_TRUNC, 0666);
    bad += g_sync < 0 || write(g_sync, g_bytes, HELD_BYTES) != (int)HELD_BYTES;
    bad += g_raw == NULL;
    rec(40, bad, 0, 0);
}

static void write_at(u32 kind, long at)
{
    if (g_raw == NULL) {
        return;
    }
    clearerr(g_raw);
    errno = 0;
    const int moved = fseek(g_raw, at, SEEK_SET) == 0;
    const u32 n = moved ? (u32)fwrite(g_bytes, 1, OLD_BYTES, g_raw) : 0;
    rec(kind, failed(n != OLD_BYTES), n, 0);
}

static void act(void)
{
    errno = 0;
    FILE *f = fopen("sdmc:/sd60/new.bin", "wb");
    rec(20, failed(f == NULL), 0, 0);
    if (f != NULL) {
        (void)fclose(f);
    }
    errno = 0;
    f = fopen("sdmc:/sd60/read.bin", "rb");
    rec(21, failed(f == NULL), 0, 0);
    if (f != NULL) {
        (void)fclose(f);
    }
    memset(g_bytes, 'n', sizeof g_bytes);
    write_at(41, 0);
    write_at(22, (long)OLD_BYTES);
    if (g_buffered != NULL) {
        errno = 0;
        rec(23, failed(fflush(g_buffered) != 0), 0, 0);
    }
    if (g_closing != NULL) {
        errno = 0;
        const u32 rc = failed(fclose(g_closing) != 0);
        g_closing = NULL;
        rec(24, rc, 0, 0);
    }
    if (g_sync >= 0) {
        errno = 0;
        rec(25, failed(fsync(g_sync) != 0), 0, 0);
        errno = 0;
        rec(26, failed(ftruncate(g_sync, (off_t)CARD_MAX) != 0), 0, 0);
        struct stat st;
        memset(&st, 0, sizeof st);
        errno = 0;
        const u32 rc = failed(fstat(g_sync, &st) != 0);
        rec(27, rc, (u32)st.st_size, 0);
    }
}

// fopen(path, "w"), one write of the wanted size, fclose; the three answers as kinds open, write, close.
static void write_file(const char *path, int buffered, u32 kind_open, u32 kind_write, u32 kind_close)
{
    const u32 size = size_wanted();
    memset(g_bytes, 'n', sizeof g_bytes);
    errno = 0;
    FILE *f = fopen(path, "wb");
    rec(kind_open, failed(f == NULL), 0, 0);
    if (f == NULL) {
        return;
    }
    if (!buffered) {
        setvbuf(f, NULL, _IONBF, 0);
    }
    errno = 0;
    const u32 n = (u32)fwrite(g_bytes, 1, size, f);
    rec(kind_write, failed(n != size), n, 0);
    errno = 0;
    rec(kind_close, failed(fclose(f) != 0), 0, 0);
}

void card_press(u32 down, FS_Archive sd)
{
    if (down & KEY_SELECT) {
        prepare();
    } else if (down & KEY_DUP) {
        act();
    } else if (down & KEY_DDOWN) {
        close_all(1);
    } else if (down & KEY_DLEFT) {
        write_file("sdmc:/sd60/buf4k.bin", 1, 44, 35, 36);
    } else if (down & KEY_DRIGHT) {
        write_file("sdmc:/sd60/raw4k.bin", 0, 45, 42, 43);
    } else if (down & KEY_START) {
        write_file("sdmc:/sd60/old.bin", 0, 37, 38, 39);
    } else {
        return;
    }
    ask(sd);
}
