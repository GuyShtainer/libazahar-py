/* calls.c (ABI 13): the call log of core lazpy.7; the layouts and rules are in azhost.h. The base: azh_calls_watch
 * answers "off" for every mode, so no ring file is made and the core's log stays off. */
#include <assert.h>
#include <stddef.h>
#include <stdint.h>

#include "azh_internal.h"
#include "controls.h"

int azh_calls_watch(const char *path, int32_t mode)
{
    (void)path;                         /* the ring file: not made yet */
    if (mode < AZH_CALLS_OFF || mode > AZH_CALLS_ALL) {
        return azh_fail(AZH_E_ARG, "azh_calls_watch: a value or a size is out of range");
    }
    return azh__calls_core_watch("azh_calls_watch", NULL, 0u, AZH_CALLS_OFF);
}
