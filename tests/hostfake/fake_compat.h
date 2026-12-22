/* fake_compat.h: what the fake-core tests need and Windows (mingw-w64) lacks: a temp place, mkdtemp and dlopen(NULL).
 * host/plat/win_compat.h, which azh_internal.h includes there, already gives dlopen, dlsym, dlerror and mkdir with a
 * mode. On macOS and Linux this header only names the fake cores' file ending and /tmp. Test code only; include it
 * after the host headers. */
#ifndef LAZ_FAKE_COMPAT_H
#define LAZ_FAKE_COMPAT_H

#include <stddef.h>
#include <stdio.h>

/* the fake cores' file ending: the Makefile says it (-DFAKE_EXT) where it is not .dylib */
#ifndef FAKE_EXT
#define FAKE_EXT ".dylib"
#endif

#define FAKE_TMP_CAP 512

#ifdef _WIN32
#include <direct.h>
#include <io.h>
#include <string.h>
#define WIN32_LEAN_AND_MEAN
#include <windows.h>

/* buf = <the user's temp folder>\name; an empty string (which mkstemp and mkdtemp refuse) when it cannot be had */
static inline void fake_tmp(char *buf, size_t cap, const char *name)
{
    char top[MAX_PATH + 1];
    DWORD n = GetTempPathA((DWORD)sizeof top, top);         /* ends with a backslash */

    buf[0] = '\0';
    if (n > 0u && n < (DWORD)sizeof top) {
        (void)snprintf(buf, cap, "%s%s", top, name);
    }
}

/* newer mingw-w64 declares its own mkdtemp, older has none: ours goes under its own name */
static inline char *fake_mkdtemp(char *t)
{
    if (_mktemp_s(t, strlen(t) + 1u) != 0 || _mkdir(t) != 0) {
        return NULL;
    }
    return t;
}
#define mkdtemp(t) fake_mkdtemp(t)

/* dlopen(NULL): the running program, whose exported functions dlsym then finds */
static inline void *fake_dlopen(const char *path)
{
    return path == NULL ? (void *)GetModuleHandleA(NULL) : azh_win_dlopen(path, 0);
}
#undef dlopen
#define dlopen(p, f) fake_dlopen(p)

#else
#include <dlfcn.h>

static inline void fake_tmp(char *buf, size_t cap, const char *name)
{
    (void)snprintf(buf, cap, "/tmp/%s", name);
}
#endif

#endif
