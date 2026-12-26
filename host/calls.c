/* calls.c (ABI 13): the call log of core lazpy.7; the layouts and rules are in azhost.h. The ring is a file of its own
 * that the host maps and the core writes; Python only reads the file, so the rows outlive this process. */
#include <assert.h>
#include <fcntl.h>
#include <stddef.h>
#include <stdint.h>
#include <string.h>
#include <unistd.h>
#ifndef _WIN32
#include <sys/mman.h>
#endif

#include "azh_internal.h"
#include "controls.h"
#ifdef _WIN32
#include "plat/win_compat.h"
#endif

#define RING_PATH_MAX 1024u

static void *ring;                      /* the mapping of the last ring file, kept while the log is off */
static char ring_path[RING_PATH_MAX];

/* a new, empty ring file of the ring's size, mapped; NULL on failure */
static void *ring_map(const char *path)
{
#ifdef _WIN32
    assert(path != NULL);
    return azh_win_map_create(path, AZH_CALL_RING_BYTES);
#else
    int fd;
    void *p;

    assert(path != NULL);
    fd = open(path, O_RDWR | O_CREAT | O_TRUNC | O_BINARY, 0644);
    if (fd < 0) {
        return NULL;
    }
    if (ftruncate(fd, (off_t)AZH_CALL_RING_BYTES) != 0) {
        (void)close(fd);
        return NULL;
    }
    p = mmap(NULL, AZH_CALL_RING_BYTES, PROT_READ | PROT_WRITE, MAP_SHARED, fd, 0);
    (void)close(fd);                    /* the mapping keeps the file */
    return (p == MAP_FAILED) ? NULL : p;
#endif
}

static void ring_unmap(void *p)
{
    if (p == NULL) {
        return;
    }
#ifdef _WIN32
    azh_win_map_close(p);
#else
    (void)munmap(p, AZH_CALL_RING_BYTES);   /* nothing to do on failure */
#endif
}

int azh_calls_watch(const char *path, int32_t mode)
{
    void *target = ring;
    int rc;

    if (mode < AZH_CALLS_OFF || mode > AZH_CALLS_ALL || (mode != AZH_CALLS_OFF
        && (path == NULL || strlen(path) >= RING_PATH_MAX))) {
        return azh_fail(AZH_E_ARG, "azh_calls_watch: a value or a size is out of range");
    }
    if (mode == AZH_CALLS_OFF) {
        /* the mapping stays: switching on again for the same file finds its rows */
        return azh__calls_core_watch("azh_calls_watch", NULL, 0u, AZH_CALLS_OFF);
    }
    /* a second watch of the same file keeps the mapping, so the rows stay */
    if (ring == NULL || strcmp(path, ring_path) != 0) {
        target = ring_map(path);
        if (target == NULL) {
            return azh_fail(AZH_E_IO, "azh_calls_watch: cannot make the ring file %s", path);
        }
    }
    rc = azh__calls_core_watch("azh_calls_watch", target, AZH_CALL_RING_BYTES, mode);
    if (target != ring) {
        if (rc != AZH_OK) {
            ring_unmap(target);
        } else {
            ring_unmap(ring);
            ring = target;
            memcpy(ring_path, path, strlen(path) + 1u);
        }
    }
    assert(rc != AZH_OK || ring != NULL);
    return rc;
}

void azh__calls_close(void)
{
    if (ring != NULL) {                 /* refused on a stopped or dead core, which writes no more */
        (void)azh__calls_core_watch("azh_close", NULL, 0u, AZH_CALLS_OFF);
    }
}

void azh__calls_drop(void)
{
    ring_unmap(ring);                   /* the file stays, with its rows */
    ring = NULL;
}
