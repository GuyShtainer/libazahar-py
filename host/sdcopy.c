/* sdcopy.c: copy and clear a folder tree for SD seeding (POSIX fts, no libretro). A file is copied by macOS
 * copyfile (an APFS clone where possible); on Linux by an ioctl(FICLONE) reflink where the filesystem has one, else by
 * a plain read and write loop (azh__copy_plain, which also builds and is tested on the Mac).
 * Regular files and folders only: a symlink or anything else is refused. At most AZH_TREE_MAX entries. */
#include <assert.h>
#ifdef __APPLE__
#include <copyfile.h>
#endif
#include <errno.h>
#include <fcntl.h>
#include <fts.h>
#include <limits.h>
#include <stdio.h>
#include <string.h>
#include <sys/stat.h>
#ifdef __linux__
#include <linux/fs.h>
#include <sys/ioctl.h>
#endif
#include <unistd.h>

#include "azh_internal.h"

#define AZH_TREE_MAX 100000
#define COPY_CHUNK 65536
#define COPY_CHUNKS_MAX (1 << 24)       /* 1 TiB of one file: more is a mistake */

/* a writable copy of a path without trailing slashes */
static int clean_path(const char *in, char *out, size_t cap)
{
    size_t n;

    assert(in != NULL && out != NULL && cap > 1u);
    n = strnlen(in, cap);
    if (n == 0u || n >= cap) {
        return AZH_E_ARG;
    }
    memcpy(out, in, n + 1u);
    while (n > 1u && out[n - 1u] == '/') {
        out[--n] = '\0';
    }
    return AZH_OK;
}

#ifdef __APPLE__
#define ST_ATIM(st) ((st).st_atimespec)
#define ST_MTIM(st) ((st).st_mtimespec)
#else
#define ST_ATIM(st) ((st).st_atim)
#define ST_MTIM(st) ((st).st_mtim)
#endif

/* write all of buf, through short writes and EINTR */
static int write_full(int fd, const unsigned char *buf, size_t n)
{
    int i;

    for (i = 0; n > 0u && i < COPY_CHUNKS_MAX; i++) {
        ssize_t w = write(fd, buf, n);

        if (w < 0) {
            if (errno == EINTR) {
                continue;
            }
            return AZH_E_IO;
        }
        buf += w;
        n -= (size_t)w;
    }
    return n == 0u ? AZH_OK : AZH_E_IO;
}

/* the bytes of in to out, a bounded loop; short reads and EINTR handled */
static int copy_bytes(int in, int out)
{
    static unsigned char chunk[COPY_CHUNK];
    int i;

    for (i = 0; i < COPY_CHUNKS_MAX; i++) {
        ssize_t r = read(in, chunk, sizeof chunk);

        if (r < 0) {
            if (errno == EINTR) {
                continue;
            }
            return AZH_E_IO;
        }
        if (r == 0) {
            return AZH_OK;
        }
        if (write_full(out, chunk, (size_t)r) != AZH_OK) {
            return AZH_E_IO;
        }
    }
    return AZH_E_IO;
}

/* one regular file: dst is created (it must not exist), then its mode and times are the source's. With clone set, a
 * reflink is tried first (Linux only). Any failure removes the half file. */
static int copy_file_impl(const char *src, const char *dst, int clone)
{
    struct stat st;
    struct timespec ts[2];
    int in;
    int out;
    int rc = AZH_E_IO;

    assert(src != NULL && dst != NULL);
    in = open(src, O_RDONLY | O_BINARY);
    if (in < 0) {
        return AZH_E_IO;
    }
    if (fstat(in, &st) != 0 || !S_ISREG(st.st_mode)) {
        (void)close(in);
        return AZH_E_IO;
    }
    out = open(dst, O_WRONLY | O_CREAT | O_EXCL | O_BINARY, 0600);
    if (out < 0) {
        (void)close(in);
        return AZH_E_IO;
    }
    {
        int cloned = 0;

#ifdef __linux__
        if (clone != 0 && ioctl(out, FICLONE, in) == 0) {
            cloned = 1;
        }
#else
        (void)clone;
#endif
        if (cloned != 0 || copy_bytes(in, out) == AZH_OK) {
            ts[0] = ST_ATIM(st);
            ts[1] = ST_MTIM(st);
            if (fchmod(out, st.st_mode & 07777) == 0 && futimens(out, ts) == 0) {
                rc = AZH_OK;
            }
        }
    }
    if (close(out) != 0) {
        rc = AZH_E_IO;
    }
    (void)close(in);
    if (rc != AZH_OK) {
        (void)unlink(dst);
    }
    return rc;
}

int azh__copy_plain(const char *src, const char *dst)
{
    return copy_file_impl(src, dst, 0);
}

static int copy_file(const char *src, const char *dst)
{
#ifdef __APPLE__                /* an APFS clone where possible, a plain copy otherwise */
    return (copyfile(src, dst, NULL, COPYFILE_ALL | COPYFILE_CLONE) == 0) ? AZH_OK : AZH_E_IO;
#else
    return copy_file_impl(src, dst, 1);
#endif
}

static int copy_entry(const FTSENT *e, const char *src, const char *dst)
{
    char to[PATH_MAX];
    int n;

    assert(e != NULL && strlen(e->fts_path) >= strlen(src));
    n = snprintf(to, sizeof to, "%s%s", dst, e->fts_path + strlen(src));
    if (n < 0 || (size_t)n >= sizeof to) {
        return AZH_E_ARG;
    }
    if (e->fts_info == FTS_D) {
        return (mkdir(to, 0755) == 0) ? AZH_OK : AZH_E_IO;
    }
    if (e->fts_info == FTS_F) {
        return copy_file(e->fts_path, to);
    }
    if (e->fts_info == FTS_DP) {
        return AZH_OK;
    }
    return AZH_E_ARG;               /* symlink, device, socket, unreadable: refused */
}

int azh__copy_tree(const char *src, const char *dst)
{
    char s[PATH_MAX];
    char d[PATH_MAX];
    char *const roots[2] = { s, NULL };
    struct stat st;
    FTS *fts;
    FTSENT *e;
    int rc = AZH_OK;
    int count = 0;

    assert(src != NULL && dst != NULL);
    if (clean_path(src, s, sizeof s) != AZH_OK || clean_path(dst, d, sizeof d) != AZH_OK) {
        return AZH_E_ARG;
    }
    if (lstat(d, &st) == 0 || errno != ENOENT) {
        return AZH_E_ARG;           /* the destination must not exist */
    }
    if (lstat(s, &st) != 0 || !S_ISDIR(st.st_mode)) {
        return AZH_E_ARG;
    }
    fts = fts_open(roots, FTS_PHYSICAL | FTS_NOCHDIR, NULL);
    if (fts == NULL) {
        return AZH_E_IO;
    }
    while (rc == AZH_OK && (e = fts_read(fts)) != NULL) {
        rc = (++count > AZH_TREE_MAX) ? AZH_E_ARG : copy_entry(e, s, d);
    }
    if (fts_close(fts) != 0 && rc == AZH_OK) {
        rc = AZH_E_IO;
    }
    return rc;
}

static int clear_entry(const FTSENT *e)
{
    assert(e != NULL);
    if (e->fts_level == 0) {
        return AZH_OK;              /* the folder itself stays */
    }
    if (e->fts_info == FTS_DP) {
        return (rmdir(e->fts_path) == 0) ? AZH_OK : AZH_E_IO;
    }
    if (e->fts_info == FTS_D) {
        return AZH_OK;
    }
    return (unlink(e->fts_path) == 0) ? AZH_OK : AZH_E_IO;
}

int azh__clear_tree(const char *dir)
{
    char p[PATH_MAX];
    char *const roots[2] = { p, NULL };
    FTS *fts;
    FTSENT *e;
    int rc = AZH_OK;
    int count = 0;

    assert(dir != NULL);
    if (clean_path(dir, p, sizeof p) != AZH_OK || strcmp(p, "/") == 0) {
        return AZH_E_ARG;
    }
    fts = fts_open(roots, FTS_PHYSICAL | FTS_NOCHDIR, NULL);
    if (fts == NULL) {
        return AZH_E_IO;
    }
    while (rc == AZH_OK && (e = fts_read(fts)) != NULL) {
        rc = (++count > AZH_TREE_MAX) ? AZH_E_ARG : clear_entry(e);
    }
    if (fts_close(fts) != 0 && rc == AZH_OK) {
        rc = AZH_E_IO;
    }
    return rc;
}
