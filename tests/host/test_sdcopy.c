/* test_sdcopy.c: copy and clear of a folder tree, and the plain file copy (Linux's fallback). */
#ifndef _WIN32
#include <fcntl.h>
#include <fts.h>
#endif
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>

#include "azh_internal.h"
#include "plat_test.h"
#include "test_main.h"

static char root[512];

static void path(char *out, size_t cap, const char *a, const char *b)
{
    (void)snprintf(out, cap, "%s/%s", a, b);
}

static int put(const char *p, const char *data)
{
    FILE *f = fopen(p, "wb");
    size_t n = strlen(data);

    if (f == NULL) {
        return -1;
    }
    if (n > 0u && fwrite(data, 1, n, f) != n) {
        (void)fclose(f);
        return -1;
    }
    return fclose(f);
}

static int same(const char *a, const char *b)
{
    char ba[256];
    char bb[256];
    FILE *fa = fopen(a, "rb");
    FILE *fb = fopen(b, "rb");
    size_t na;
    size_t nb;
    int ok = 0;

    if (fa != NULL && fb != NULL) {
        na = fread(ba, 1, sizeof ba, fa);
        nb = fread(bb, 1, sizeof bb, fb);
        ok = na == nb && memcmp(ba, bb, na) == 0;
    }
    if (fa != NULL) {
        (void)fclose(fa);
    }
    if (fb != NULL) {
        (void)fclose(fb);
    }
    return ok;
}

#ifdef _WIN32
static void rm_all(void)
{
    (void)azh__clear_tree(root);       /* the folder itself is removed by the caller */
}
#else
static void rm_all(void)
{
    char *const roots[2] = { root, NULL };
    FTS *fts = fts_open(roots, FTS_PHYSICAL | FTS_NOCHDIR, NULL);
    FTSENT *e;

    if (fts == NULL) {
        return;
    }
    while ((e = fts_read(fts)) != NULL) {
        if (e->fts_info == FTS_DP) {
            (void)rmdir(e->fts_path);
        } else if (e->fts_info != FTS_D) {
            (void)unlink(e->fts_path);
        }
    }
    (void)fts_close(fts);
}
#endif

#ifdef _WIN32
/* the hard-link count of a file, 0 when it cannot be read (stat's st_nlink is always 1 on Windows) */
static unsigned long link_count(const char *p)
{
    BY_HANDLE_FILE_INFORMATION info;
    HANDLE h = CreateFileA(p, 0, FILE_SHARE_READ | FILE_SHARE_WRITE | FILE_SHARE_DELETE, NULL, OPEN_EXISTING,
                           FILE_ATTRIBUTE_NORMAL, NULL);
    unsigned long n = 0;

    if (h == INVALID_HANDLE_VALUE) {
        return 0;
    }
    if (GetFileInformationByHandle(h, &info) != 0) {
        n = info.nNumberOfLinks;
    }
    (void)CloseHandle(h);
    return n;
}

/* a 2-link file in a tree comes out as a link (3 links after), a 1-link file as a copy (1 link) */
static void test_sdcopy_links(void)
{
    char src[600], dst[600], p[700], q[700], twin[700];

    path(src, sizeof src, root, "lseed");
    path(dst, sizeof dst, root, "lout");
    check(mkdir(src, 0755) == 0, "mkdir lseed");
    path(p, sizeof p, src, "single.bin");
    check(put(p, "one link") == 0, "write single");
    path(p, sizeof p, src, "linked.bin");
    check(put(p, "two links") == 0, "write linked");
    path(twin, sizeof twin, root, "twin.bin");
    check(CreateHardLinkA(twin, p, NULL) != 0, "hard link the twin");
    check(link_count(p) == 2u, "the source has 2 links");
    check(azh__copy_tree(src, dst) == AZH_OK, "copy_tree of a tree with a linked file");
    path(q, sizeof q, dst, "linked.bin");
    check(same(p, q), "the linked file matches");
    check(link_count(p) == 3u && link_count(q) == 3u, "the 2-link file comes out as a link (3 links after)");
    path(p, sizeof p, src, "single.bin");
    path(q, sizeof q, dst, "single.bin");
    check(same(p, q), "the single file matches");
    check(link_count(p) == 1u && link_count(q) == 1u, "the 1-link file comes out as a copy");
    (void)unlink(twin);
}
#endif

#ifndef _WIN32
/* the plain read and write copy (Linux's fallback, built everywhere else too): bytes, mode, times, empty, 3 MB */
static int bytes_equal(const char *a, const char *b)
{
    FILE *fa = fopen(a, "rb");
    FILE *fb = fopen(b, "rb");
    int ok = fa != NULL && fb != NULL;

    while (ok) {
        char ba[4096];
        char bb[4096];
        size_t na = fread(ba, 1, sizeof ba, fa);
        size_t nb = fread(bb, 1, sizeof bb, fb);

        ok = na == nb && memcmp(ba, bb, na) == 0;
        if (na == 0u || na < sizeof ba) {
            break;
        }
    }
    if (fa != NULL) {
        (void)fclose(fa);
    }
    if (fb != NULL) {
        (void)fclose(fb);
    }
    return ok;
}

static void test_copy_plain(void)
{
    char a[700], b[700];
    struct stat sa, sb;
    struct timespec ts[2];
    unsigned char *big = malloc(3u << 20);
    FILE *f;
    size_t i;

    path(a, sizeof a, root, "plain-src.bin");
    path(b, sizeof b, root, "plain-dst.bin");
    check(big != NULL, "3 MB buffer");
    for (i = 0; big != NULL && i < (3u << 20); i++) {
        big[i] = (unsigned char)(i * 31u + (i >> 9));
    }
    f = fopen(a, "wb");
    check(f != NULL && big != NULL && fwrite(big, 1, 3u << 20, f) == (3u << 20), "write the 3 MB source");
    if (f != NULL) {
        (void)fclose(f);
    }
    free(big);
    check(chmod(a, 0640) == 0, "chmod the source 0640");
    ts[0].tv_sec = 1500000000;
    ts[0].tv_nsec = 123000000;
    ts[1].tv_sec = 1600000000;
    ts[1].tv_nsec = 456000000;
    check(utimensat(AT_FDCWD, a, ts, 0) == 0, "set the source times");
    check(azh__copy_plain(a, b) == AZH_OK, "plain copy of 3 MB");
    check(bytes_equal(a, b), "the 3 MB copy matches byte for byte");
    check(stat(a, &sa) == 0 && stat(b, &sb) == 0, "stat both");
    check((sa.st_mode & 07777) == (sb.st_mode & 07777) && (sb.st_mode & 07777) == 0640, "the mode is the source's");
#ifdef __APPLE__
    check(sa.st_mtimespec.tv_sec == sb.st_mtimespec.tv_sec && sa.st_mtimespec.tv_nsec == sb.st_mtimespec.tv_nsec,
          "the modification time is the source's");
#else
    check(sa.st_mtim.tv_sec == sb.st_mtim.tv_sec && sa.st_mtim.tv_nsec == sb.st_mtim.tv_nsec,
          "the modification time is the source's");
#endif
    check(azh__copy_plain(a, b) == AZH_E_IO, "an existing destination is refused");
    check(stat(b, &sb) == 0 && sb.st_size == (3 << 20), "the refused copy left the first one alone");
    (void)unlink(b);
    check(azh__copy_plain(root, b) == AZH_E_IO && stat(b, &sb) != 0, "a folder as source fails and leaves no file");
    (void)unlink(a);
    f = fopen(a, "wb");
    check(f != NULL, "write the empty source");
    if (f != NULL) {
        (void)fclose(f);
    }
    check(azh__copy_plain(a, b) == AZH_OK, "plain copy of an empty file");
    check(stat(b, &sb) == 0 && sb.st_size == 0, "the empty copy is empty");
    (void)unlink(a);
    (void)unlink(b);
}
#endif

void test_sdcopy(void)
{
    const char *tmp = getenv("TMPDIR");
    char src[600], dst[600], p[700], q[700], link[700];
    struct stat st;

    (void)snprintf(root, sizeof root, "%s/azh-sdcopy-XXXXXX", AZH_TEST_TMPDIR(tmp));
#ifdef _WIN32
    check(azh_test_mkdtemp(root, sizeof root) != NULL, "mkdtemp");
#else
    check(mkdtemp(root) != NULL, "mkdtemp");
#endif
    path(src, sizeof src, root, "seed");
    path(dst, sizeof dst, root, "out");
    check(mkdir(src, 0755) == 0, "mkdir seed");
    path(p, sizeof p, src, "a");
    check(mkdir(p, 0755) == 0, "mkdir a");
    path(p, sizeof p, src, "a/b");
    check(mkdir(p, 0755) == 0, "mkdir a/b");
    path(p, sizeof p, src, "a/b/deep.txt");
    check(put(p, "deep text") == 0, "write deep");
    path(p, sizeof p, src, "top.bin");
    check(put(p, "top bytes\n") == 0, "write top");
    check(azh__copy_tree(src, dst) == AZH_OK, "copy_tree of a nested tree");
    path(p, sizeof p, src, "a/b/deep.txt");
    path(q, sizeof q, dst, "a/b/deep.txt");
    check(same(p, q), "deep file matches byte for byte");
    path(p, sizeof p, src, "top.bin");
    path(q, sizeof q, dst, "top.bin");
    check(same(p, q), "top file matches byte for byte");
    check(azh__copy_tree(src, dst) == AZH_E_ARG, "an existing destination is refused");
    path(link, sizeof link, src, "link");
#ifdef _WIN32       /* a file symlink needs Developer Mode (or admin): without it the case is skipped, with the reason */
    if (azh_test_symlink("top.bin", link) != 0) {
        printf("SKIP a symlink is refused: CreateSymbolicLinkA failed (Windows error %lu; Developer Mode is off)\n",
               (unsigned long)GetLastError());
        (void)unlink(link);
    } else {
        path(dst, sizeof dst, root, "out2");
        check(azh__copy_tree(src, dst) == AZH_E_ARG, "a symlink is refused");
    }
#else
    check(symlink("top.bin", link) == 0, "symlink");
    path(dst, sizeof dst, root, "out2");
    check(azh__copy_tree(src, dst) == AZH_E_ARG, "a symlink is refused");
#endif
    path(dst, sizeof dst, root, "out");
    check(azh__clear_tree(dst) == AZH_OK, "clear_tree");
    check(stat(dst, &st) == 0 && S_ISDIR(st.st_mode), "clear_tree keeps the folder");
    path(q, sizeof q, dst, "a");
    check(stat(q, &st) != 0, "clear_tree removed the contents");
    check(azh__clear_tree("/") == AZH_E_ARG, "clear_tree refuses /");
#ifdef _WIN32
    test_sdcopy_links();
#else
    test_copy_plain();
#endif
    rm_all();
    (void)rmdir(root);
}
