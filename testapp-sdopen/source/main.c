// SPDX-License-Identifier: GPL-3.0-or-later
// sdopen test app (laz-530): opens a NEW SD file on a button press and records what happened, so a host can tell whether
// the guest can still open new files after a state restore. Each press makes a fresh file name from a counter.
//   A: read  - fopen("sdmc:/sd530/rd_<n>.txt") and FSUSER_OpenFile of "/sd530/rd_<n>.txt" in the archive opened at start
//   B: write - fopen("sdmc:/sd530/wf_<n>.txt","w") and create+write "/sd530/ws_<n>.txt" with FSUSER_* (start archive)
//   X: both, through an SDMC archive opened fresh for this press (closed after)
//   L: create+write "/ext_<n>.txt" (16 bytes, text EX<n>) in an extra-data archive on the SD card (own id 0x4C5A0530), kept open
//   R: create+write "/nd_<n>.txt" (text ND<n>) in the NAND read-write archive, kept open
//   Y: read the next 16 bytes of "/sd530/held.bin", opened at the first press and kept open (kind 19; printable text)
//   SELECT, the d-pad and START: the card failure presses, see card.h (global g_sd60)
//   Start-up records (press 0): kind 16 create ext data, 17 open ext archive, 18 open NAND archive. L: kinds 12 create, 13 write; R: 14 create, 15 write.
// A read file that does not exist gives a result code too (that is the "cannot see it" case: the host's seed holds rd_<n>.txt
// with the text "SEED<n>" for each n it plans to use). Results: global g_sd530 (ELF symbol), and sdmc:/sd530/log.txt
// (one fopen-append per line, which is itself an open of a possibly new file).
#include <3ds.h>
#include <errno.h>
#include <stdio.h>
#include <string.h>
#include <sys/stat.h>

#include "card.h"

#define NREC 64
typedef struct {
    u32 seq;        // 1.. per record
    u32 press;      // press counter n
    u32 kind;       // 1 fopen-read, 2 fs-read, 3 fopen-write, 4 fs-write, 5 fs-create (6 fs-readfresh, 7 fs-writefresh, 8 fs-createfresh, 9 fopen-read-in-X, 10 fopen-write-in-X), 12-15 ext/NAND create+write, 16-18 start-up opens, 19 held read
    u32 rc;         // Result code (fs) or fopen: 0 ok / errno
    u32 nbytes;     // bytes read or written
    char data[32];  // first bytes read
} rec;

typedef struct {
    u32 magic;      // 0x35333053 "S035"
    u32 count;
    u32 frame;
    u32 arch_rc;    // result of the start-up SDMC archive open
    rec r[NREC];
} sdres;

sdres g_sd530;
static FS_Archive g_arch;
static int g_arch_ok;
static FS_Archive g_ext, g_nand;
static int g_ext_ok, g_nand_ok;

static void logline(const char *s)
{
    FILE *f = fopen("sdmc:/sd530/log.txt", "a");
    if (f) { fputs(s, f); fclose(f); }
}

static rec *add(u32 press, u32 kind, u32 rc, u32 n, const char *d)
{
    rec *r = &g_sd530.r[g_sd530.count % NREC];
    memset(r, 0, sizeof *r);
    r->seq = ++g_sd530.count;
    r->press = press; r->kind = kind; r->rc = rc; r->nbytes = n;
    if (d) { memcpy(r->data, d, n < 31 ? n : 31); }
    char line[96];
    snprintf(line, sizeof line, "n=%lu kind=%lu rc=0x%08lX bytes=%lu data=%.16s\n", (unsigned long)press, (unsigned long)kind, (unsigned long)rc, (unsigned long)n, d ? d : "");
    logline(line);
    return r;
}

static void fopen_read(u32 n, u32 kind)
{
    char p[48]; char buf[32] = {0};
    snprintf(p, sizeof p, "sdmc:/sd530/rd_%lu.txt", (unsigned long)n);
    FILE *f = fopen(p, "rb");
    if (!f) { add(n, kind, 0xE0000000u | (u32)errno, 0, NULL); return; }
    size_t k = fread(buf, 1, 31, f); fclose(f);
    add(n, kind, 0, (u32)k, buf);
}

static void fopen_write(u32 n, u32 kind)
{
    char p[48];
    snprintf(p, sizeof p, "sdmc:/sd530/wf_%lu.txt", (unsigned long)n);
    FILE *f = fopen(p, "wb");
    if (!f) { add(n, kind, 0xE0000000u | (u32)errno, 0, NULL); return; }
    char t[16]; int l = snprintf(t, sizeof t, "WF%lu", (unsigned long)n);
    size_t k = fwrite(t, 1, (size_t)l, f); fclose(f);
    add(n, kind, 0, (u32)k, t);
}

static void fs_read(FS_Archive a, u32 n, u32 kind)
{
    char p[48]; char buf[32] = {0};
    snprintf(p, sizeof p, "/sd530/rd_%lu.txt", (unsigned long)n);
    Handle h = 0;
    Result rc = FSUSER_OpenFile(&h, a, fsMakePath(PATH_ASCII, p), FS_OPEN_READ, 0);
    if (R_FAILED(rc)) { add(n, kind, (u32)rc, 0, NULL); return; }
    u32 got = 0;
    rc = FSFILE_Read(h, &got, 0, buf, 31);
    FSFILE_Close(h);
    add(n, kind, (u32)rc, got, buf);
}

static void fs_write(FS_Archive a, u32 n, u32 kind_create, u32 kind_write)
{
    char p[48];
    snprintf(p, sizeof p, "/sd530/ws_%lu.txt", (unsigned long)n);
    Result rc = FSUSER_CreateFile(a, fsMakePath(PATH_ASCII, p), 0, 16);
    add(n, kind_create, (u32)rc, 0, NULL);
    Handle h = 0;
    rc = FSUSER_OpenFile(&h, a, fsMakePath(PATH_ASCII, p), FS_OPEN_WRITE, 0);
    if (R_FAILED(rc)) { add(n, kind_write, (u32)rc, 0, NULL); return; }
    char t[16]; int l = snprintf(t, sizeof t, "WS%lu", (unsigned long)n);
    u32 wrote = 0;
    rc = FSFILE_Write(h, &wrote, 0, t, (u32)l, FS_WRITE_FLUSH);
    FSFILE_Close(h);
    add(n, kind_write, (u32)rc, wrote, t);
}

static void ext_nand_write(FS_Archive a, u32 n, const char *pre, const char *tag, u32 kind_create, u32 kind_write, u32 size)
{
    char p[32];
    snprintf(p, sizeof p, "/%s_%lu.txt", pre, (unsigned long)n);
    Result rc = FSUSER_CreateFile(a, fsMakePath(PATH_ASCII, p), 0, size);
    add(n, kind_create, (u32)rc, 0, NULL);
    Handle h = 0;
    rc = FSUSER_OpenFile(&h, a, fsMakePath(PATH_ASCII, p), FS_OPEN_WRITE, 0);
    if (R_FAILED(rc)) { add(n, kind_write, (u32)rc, 0, NULL); return; }
    char t[16]; int l = snprintf(t, sizeof t, "%s%lu", tag, (unsigned long)n);
    u32 wrote = 0;
    rc = FSFILE_Write(h, &wrote, 0, t, (u32)l, FS_WRITE_FLUSH);
    FSFILE_Close(h);
    add(n, kind_write, (u32)rc, wrote, t);
}

// The file stays open between presses, so a state saved after a press holds an open file. Unbuffered: every press reads
// from the file itself.
static void held_read(u32 n)
{
    static FILE *f;
    if (!f) {
        f = fopen("sdmc:/sd530/held.bin", "rb");
        if (!f) { add(n, 19, 0xE0000000u | (u32)errno, 0, NULL); return; }
        setvbuf(f, NULL, _IONBF, 0);
    }
    char buf[16] = {0};
    size_t k = fread(buf, 1, sizeof buf, f);
    add(n, 19, 0, (u32)k, buf);
}

int main(void)
{
    gfxInitDefault();
    mkdir("sdmc:/sd530", 0777);
    g_sd530.magic = 0x35333053u;
    g_sd530.arch_rc = (u32)FSUSER_OpenArchive(&g_arch, ARCHIVE_SDMC, fsMakePath(PATH_EMPTY, ""));
    g_arch_ok = R_SUCCEEDED(g_sd530.arch_rc);
    {
        // extra data on the SD card, our own id; "already exists" is fine
        FS_ExtSaveDataInfo info = { .mediaType = MEDIATYPE_SD, .saveId = 0x4C5A0530ull };
        Result rc = FSUSER_CreateExtSaveData(info, 8, 8, 0x1000, 0, NULL);
        add(0, 16, (u32)rc, 0, NULL);
        u32 path[3] = { MEDIATYPE_SD, 0x4C5A0530u, 0 };
        FS_Path ep = { PATH_BINARY, sizeof path, path };
        rc = FSUSER_OpenArchive(&g_ext, ARCHIVE_EXTDATA, ep);
        g_ext_ok = R_SUCCEEDED(rc);
        add(0, 17, (u32)rc, 0, NULL);
        rc = FSUSER_OpenArchive(&g_nand, ARCHIVE_NAND_RW, fsMakePath(PATH_EMPTY, ""));
        g_nand_ok = R_SUCCEEDED(rc);
        add(0, 18, (u32)rc, 0, NULL);
    }
    u32 n = 0;
    while (aptMainLoop()) {
        hidScanInput();
        u32 d = hidKeysDown();
        g_sd530.frame++;
        if (d & KEY_A) {
            n++;
            fopen_read(n, 1);
            if (g_arch_ok) { fs_read(g_arch, n, 2); }
        }
        if (d & KEY_B) {
            n++;
            fopen_write(n, 3);
            if (g_arch_ok) { fs_write(g_arch, n, 5, 4); }
        }
        if (d & KEY_X) {
            n++;
            FS_Archive a; Result rc = FSUSER_OpenArchive(&a, ARCHIVE_SDMC, fsMakePath(PATH_EMPTY, ""));
            add(n, 11, (u32)rc, 0, NULL);   // 11 = fresh archive open
            if (R_SUCCEEDED(rc)) {
                fs_read(a, n, 6);
                fs_write(a, n, 8, 7);
                FSUSER_CloseArchive(a);
            }
            fopen_read(n, 9);
            fopen_write(n, 10);
        }
        if (d & KEY_Y) {
            n++;
            held_read(n);
        }
        if ((d & KEY_L) && g_ext_ok) {
            n++;
            ext_nand_write(g_ext, n, "ext", "EX", 12, 13, 16);
        }
        if ((d & KEY_R) && g_nand_ok) {
            n++;
            ext_nand_write(g_nand, n, "nd", "ND", 14, 15, 16);
        }
        card_press(d, g_arch);
        gfxFlushBuffers(); gfxSwapBuffers(); gspWaitForVBlank();
    }
    if (g_arch_ok) { FSUSER_CloseArchive(g_arch); }
    if (g_ext_ok) { FSUSER_CloseArchive(g_ext); }
    if (g_nand_ok) { FSUSER_CloseArchive(g_nand); }
    gfxExit();
    return 0;
}
