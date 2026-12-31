/* hot.c (ABI 18, core lazpy.15): time by function. The table is the core's, outside every state; a load or a reset
 * keeps it and the counting goes on. */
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
    int (*op)(int op);
    int (*read)(uint64_t first, void *out, uint32_t row_size, uint32_t max, void *info);
} fn;

int azh__hot_bind(void *core_handle)
{
    void *found[2];

    assert(core_handle != NULL);
    found[0] = dlsym(core_handle, "lazpy_hot");
    found[1] = dlsym(core_handle, "lazpy_hot_read");
    memset(&fn, 0, sizeof fn);
    if (found[0] == NULL && found[1] == NULL) {
        return 0;
    }
    if (found[0] == NULL || found[1] == NULL) {
        return -1;
    }
    /* dlsym gives void *; the cast of a data pointer to a function pointer */
    memcpy(&fn.op, &found[0], sizeof found[0]);
    memcpy(&fn.read, &found[1], sizeof found[1]);
    (void)fn.op(AZH_HOT_STOP); /* the core may stay loaded from one boot to the next */
    (void)fn.op(AZH_HOT_RESUME);
    (void)fn.op(AZH_HOT_CLEAR);
    return 0;
}

static int gate(const char *who)
{
    if (azh_g.phase != AZH_PH_BOOTED) {
        return azh_fail(AZH_E_ORDER, "%s: needs a successful azh_boot", who);
    }
    if (fn.op == NULL) {
        return azh_fail(AZH_E_NEEDS_LAZPY_CORE, "%s needs core lazpy.15", who);
    }
    return AZH_OK;
}

int azh_hot(int32_t op)
{
    int rc = gate("azh_hot");

    if (rc != AZH_OK) {
        return rc;
    }
    switch (fn.op(op)) {
    case 0:
        return AZH_OK;
    case -4:
        return azh_fail(AZH_E_UNSUPPORTED, "azh_hot: time by function needs the CPU JIT, not the interpreter");
    case -3:
        return azh_fail(AZH_E_ARG, "azh_hot: unknown op %d", (int)op);
    default:
        return azh_fail(AZH_E_CORE, "azh_hot: the core could not switch");
    }
}

int azh_hot_read(uint64_t first, azh_hot_row *out, int32_t max, azh_hot_info *info)
{
    int rc = gate("azh_hot_read");
    int got;

    if (rc != AZH_OK) {
        return rc;
    }
    if (max < 0 || (out == NULL && max != 0)) {
        return azh_fail(AZH_E_ARG, "azh_hot_read: no room for %d rows", (int)max);
    }
    got = fn.read(first, out, (uint32_t)sizeof *out, (uint32_t)max, info);
    if (got < 0) {
        return azh_fail(AZH_E_CORE, "azh_hot_read: the core refused");
    }
    return got;
}
