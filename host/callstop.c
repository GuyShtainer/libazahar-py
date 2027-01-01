/* callstop.c (ABI 19, core lazpy.16): a stop before a chosen system call is made. The list is the core's; a load or a
 * reset empties it, as it empties the breakpoint list. */
#include <assert.h>
#ifdef _WIN32
#include "plat/win_compat.h"
#else
#include <dlfcn.h>
#endif
#include <stdint.h>
#include <string.h>

#include "azh_internal.h"

/* function-pointer exception (4): the core's export has the patch's C signature */
static int (*core_break_call)(int op, uint32_t kind, uint32_t number, const char *port);

void azh__callstop_bind(void *core_handle)
{
    void *found;

    assert(core_handle != NULL);
    found = dlsym(core_handle, "lazpy_break_call");
    core_break_call = NULL;
    memcpy(&core_break_call, &found, sizeof found);  /* a data pointer cast to a function pointer */
}

int azh_break_call(int32_t op, uint32_t kind, uint32_t number, const char *port)
{
    int n;

    if (azh_g.phase != AZH_PH_BOOTED) {
        return azh_fail(AZH_E_ORDER, "azh_break_call: needs a successful azh_boot");
    }
    if (core_break_call == NULL) {
        return azh_fail(AZH_E_NEEDS_LAZPY_CORE, "azh_break_call needs core lazpy.16");
    }
    if (op < AZH_DBG_ADD || op > AZH_DBG_CLEAR) {
        return azh_fail(AZH_E_ARG, "azh_break_call: op must be AZH_DBG_ADD, _DEL or _CLEAR");
    }
    n = core_break_call(op, kind, number, port);
    if (n == -4) {
        return azh_fail(AZH_E_UNSUPPORTED, "azh_break_call: call stops need the JIT (this core runs the interpreter)");
    }
    if (n == -1) {
        return azh_fail(AZH_E_ARG, "azh_break_call: the list holds %d call stops", AZH_CALL_STOPS_MAX);
    }
    if (n < 0) {
        return azh_fail(AZH_E_ARG, "azh_break_call: bad kind, or a port that is not 1 to 11 printable letters");
    }
    return AZH_OK;
}
