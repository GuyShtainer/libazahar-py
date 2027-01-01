/* cardwork.c (ABI 20, core lazpy.17): the counts of card work. One optional export; not
 * kept in a state. */
#include <assert.h>
#ifdef _WIN32
#include "plat/win_compat.h"
#else
#include <dlfcn.h>
#endif
#include <stdint.h>
#include <string.h>

#include "azh_internal.h"

/* function-pointer exception (4): the core's exports have the patches' C signatures */
static int (*core_card_work)(uint64_t *out);

void azh__cardwork_bind(void *core_handle)
{
    void *found;

    assert(core_handle != NULL);
    core_card_work = NULL;
    found = dlsym(core_handle, "lazpy_card_work");
    memcpy(&core_card_work, &found, sizeof found);  /* dlsym gives void *: a data pointer to a function pointer */
}

static int gate(const char *who, int have)
{
    assert(who != NULL);
    assert(have == 0 || have == 1);
    if (azh_g.phase != AZH_PH_BOOTED) {
        return azh_fail(AZH_E_ORDER, "%s: needs a successful azh_boot", who);
    }
    if (have == 0) {
        return azh_fail(AZH_E_NEEDS_LAZPY_CORE, "%s needs core lazpy.17", who);
    }
    return AZH_OK;
}

int azh_card_work(uint64_t out[AZH_CARD_WORK])
{
    int rc = gate("azh_card_work", core_card_work != NULL);

    if (rc != AZH_OK) {
        return rc;
    }
    if (out == NULL) {
        return azh_fail(AZH_E_ARG, "azh_card_work: out is NULL");
    }
    rc = core_card_work(out);
    return rc == 0 ? AZH_OK : azh_fail(AZH_E_CORE, "azh_card_work: the core returned %d", rc);
}
