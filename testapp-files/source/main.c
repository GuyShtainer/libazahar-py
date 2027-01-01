// SPDX-License-Identifier: GPL-3.0-or-later
// files test app: a small app with a RomFS and save data, built as .cxi and .cia, for the host's tests of patches and
// replaced files. At the start it mounts its RomFS (once, kept open), reads romfs:/a.txt and romfs:/b.txt, formats its
// save data, writes /save.txt and reads it back. Every A press reads b.txt again. It draws one clear colour.
// Results: the global g_files (ELF symbol). k_built (ELF symbol) is the value a patch changes.
#include <3ds.h>
#include <fcntl.h>
#include <stdio.h>
#include <string.h>
#include <unistd.h>

#define TEXT_SIZE 16
#define SAVE_BLOCKS 256 // 128 KiB in blocks of 512 bytes

typedef struct {
    u32 magic;       // 0x454C4946 "FILE"
    u32 frame;       // main loop passes
    u32 built;       // k_built as read at the start
    u32 reads;       // file reads that worked: 2 after the start, then 1 per A press
    u32 save_result; // first failing result code of the save steps, else 0
    char a[TEXT_SIZE]; // first bytes of a.txt, zero filled
    char b[TEXT_SIZE]; // first bytes of b.txt, zero filled
    u32 big_got;     // bytes of big.bin read in one call at the start
    u32 big_ticks;   // the ticks of that call
} files_state;

files_state g_files;

// volatile: without it the compiler puts the value into the code and a patch of this word shows nothing
volatile const u32 k_built = 0x11111111;

static void read_text(const char *path, char out[TEXT_SIZE])
{
    memset(out, 0, TEXT_SIZE);
    FILE *f = fopen(path, "rb");
    if (!f) {
        return;
    }
    size_t got = fread(out, 1, TEXT_SIZE, f);
    if (!ferror(f) && got > 0) {
        g_files.reads++;
    }
    (void)fclose(f); // opened for reading: nothing to lose
}

// One read of 64 KiB from the RomFS, too much for the reader's cache: its time is part of the test of equal runs.
static void read_big(void)
{
    static u8 big[0x10000];
    const int fd = open("romfs:/big.bin", O_RDONLY);
    if (fd < 0) {
        return;
    }
    const u64 start = svcGetSystemTick();
    const ssize_t got = read(fd, big, sizeof big);
    g_files.big_ticks = (u32)(svcGetSystemTick() - start);
    g_files.big_got = got > 0 ? (u32)got : 0;
    (void)close(fd); // opened for reading: nothing to lose
}

static Result write_save_file(FS_Archive archive)
{
    static const char text[] = "saved";
    const u32 length = sizeof text - 1;
    Handle file = 0;
    Result rc = FSUSER_OpenFile(&file, archive, fsMakePath(PATH_ASCII, "/save.txt"), FS_OPEN_CREATE | FS_OPEN_WRITE, 0);
    if (R_FAILED(rc)) {
        return rc;
    }
    u32 wrote = 0;
    rc = FSFILE_Write(file, &wrote, 0, text, length, FS_WRITE_FLUSH);
    Result closed = FSFILE_Close(file);
    if (R_FAILED(rc)) {
        return rc;
    }
    return closed;
}

// A read that asks for more than the file holds: a count of bytes moved and one of bytes asked for differ here.
static void read_save_back(void)
{
    static u8 back[64];
    FS_Archive archive = 0;
    Handle file = 0;
    u32 got = 0;
    if (R_FAILED(FSUSER_OpenArchive(&archive, ARCHIVE_SAVEDATA, fsMakePath(PATH_EMPTY, "")))) {
        return;
    }
    if (R_SUCCEEDED(FSUSER_OpenFile(&file, archive, fsMakePath(PATH_ASCII, "/save.txt"), FS_OPEN_READ, 0))) {
        (void)FSFILE_Read(file, &got, 0, back, sizeof back); // nothing to do with the bytes
        (void)FSFILE_Close(file);                            // opened for reading: nothing to lose
    }
    (void)FSUSER_CloseArchive(archive);
}

static Result make_save(void)
{
    const FS_Path empty = fsMakePath(PATH_EMPTY, "");
    Result rc = FSUSER_FormatSaveData(ARCHIVE_SAVEDATA, empty, SAVE_BLOCKS, 10, 10, 11, 11, true);
    if (R_FAILED(rc)) {
        return rc;
    }
    FS_Archive archive = 0;
    rc = FSUSER_OpenArchive(&archive, ARCHIVE_SAVEDATA, empty);
    if (R_FAILED(rc)) {
        return rc;
    }
    rc = write_save_file(archive);
    if (R_SUCCEEDED(rc)) {
        rc = FSUSER_ControlArchive(archive, ARCHIVE_ACTION_COMMIT_SAVE_DATA, NULL, 0, NULL, 0);
    }
    Result closed = FSUSER_CloseArchive(archive);
    if (R_FAILED(rc)) {
        return rc;
    }
    return closed;
}

static void clear_screen(gfxScreen_t screen)
{
    u16 width = 0;
    u16 height = 0;
    u8 *pixels = gfxGetFramebuffer(screen, GFX_LEFT, &width, &height);
    memset(pixels, 0x40, (size_t)width * height * 3); // BGR8: dark grey
}

int main(void)
{
    gfxInitDefault();
    g_files.magic = 0x454C4946u;
    g_files.built = k_built;
    bool mounted = R_SUCCEEDED(romfsInit()); // never romfsExit: a state must hold an open RomFS
    if (mounted) {
        read_text("romfs:/a.txt", g_files.a);
        read_text("romfs:/b.txt", g_files.b);
        read_big();
    }
    g_files.save_result = (u32)make_save();
    read_save_back();
    while (aptMainLoop()) { // bounded by the system: ends when the app is asked to close
        hidScanInput();
        if (mounted && (hidKeysDown() & KEY_A)) {
            read_text("romfs:/b.txt", g_files.b);
        }
        g_files.frame++;
        clear_screen(GFX_TOP);
        clear_screen(GFX_BOTTOM);
        gfxFlushBuffers();
        gfxSwapBuffers();
        gspWaitForVBlank();
    }
    gfxExit();
    return 0;
}
