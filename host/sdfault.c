/* sdfault.c (ABI 18, core lazpy.15): SD card failures on request. What is set, and how much is left, lives in the core,
 * outside every state, so a load or a reset needs nothing sent again. */
#include <assert.h>
#ifdef _WIN32
#include "plat/win_compat.h"
#else
#include <dlfcn.h>
#endif
#include <stdint.h>
#include <string.h>

#include "azh_internal.h"

/* function-pointer exception (4): the core's exports have the patch's C signatures */
static struct {
    int (*set)(int kind, uint64_t after, uint32_t code, int failed);
    int (*left)(uint64_t *after, int *failed);
} fn;

int azh__sd_bind(void *core_handle)
{
    void *found[2];

    assert(core_handle != NULL);
    found[0] = dlsym(core_handle, "lazpy_sd_fault");
    found[1] = dlsym(core_handle, "lazpy_sd_fault_left");
    memset(&fn, 0, sizeof fn);
    if (found[0] == NULL && found[1] == NULL) {
        return 0;
    }
    if (found[0] == NULL || found[1] == NULL) {
        return -1;
    }
    /* dlsym gives void *; the cast of a data pointer to a function pointer */
    memcpy(&fn.set, &found[0], sizeof found[0]);
    memcpy(&fn.left, &found[1], sizeof found[1]);
    (void)fn.set(AZH_SD_OK, 0u, 0u, 0); /* the core may stay loaded from one boot to the next */
    return 0;
}

static int gate(const char *who)
{
    if (azh_g.phase != AZH_PH_BOOTED) {
        return azh_fail(AZH_E_ORDER, "%s: needs a successful azh_boot", who);
    }
    if (fn.set == NULL) {
        return azh_fail(AZH_E_NEEDS_LAZPY_CORE, "%s needs core lazpy.15", who);
    }
    return AZH_OK;
}

int azh_sd_fault(int32_t kind, uint64_t after, uint32_t code, int32_t failed)
{
    int rc = gate("azh_sd_fault");

    if (rc != AZH_OK) {
        return rc;
    }
    if (fn.set(kind, after, code, failed != 0) != 0) {
        return azh_fail(AZH_E_ARG, "azh_sd_fault: unknown kind %d", (int)kind);
    }
    return AZH_OK;
}

int azh_sd_fault_state(int32_t *kind, uint64_t *left, int32_t *failed)
{
    int rc = gate("azh_sd_fault_state");
    uint64_t after = 0u;
    int has_failed = 0, now;

    if (rc != AZH_OK) {
        return rc;
    }
    now = fn.left(&after, &has_failed);
    if (kind != NULL) {
        *kind = now;
    }
    if (left != NULL) {
        *left = after;
    }
    if (failed != NULL) {
        *failed = has_failed;
    }
    return AZH_OK;
}
