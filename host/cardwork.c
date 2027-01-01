/* cardwork.c (ABI 20, core lazpy.17): the counts of card work and when each thread last ran. One optional export each;
 * neither is kept in a state. */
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
static int (*core_thread_runs)(void *out, uint32_t max, uint32_t *count);

void azh__cardwork_bind(void *core_handle)
{
    void *found;

    assert(core_handle != NULL);
    core_card_work = NULL;
    core_thread_runs = NULL;
    found = dlsym(core_handle, "lazpy_card_work");
    memcpy(&core_card_work, &found, sizeof found);  /* dlsym gives void *: a data pointer to a function pointer */
    found = dlsym(core_handle, "lazpy_thread_runs");
    memcpy(&core_thread_runs, &found, sizeof found);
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

int azh_thread_runs(azh_thread_run *out, int32_t max, int32_t *count)
{
    uint32_t n = 0u;
    int rc = gate("azh_thread_runs", core_thread_runs != NULL);

    if (rc != AZH_OK) {
        return rc;
    }
    if (count == NULL || max < 0 || (out == NULL && max > 0)) {
        return azh_fail(AZH_E_ARG, "azh_thread_runs: needs count, max >= 0, and out when max > 0");
    }
    *count = 0;
    rc = core_thread_runs(out, (uint32_t)max, &n);
    if (rc != 0) {
        return azh_fail(AZH_E_CORE, "azh_thread_runs: the core returned %d", rc);
    }
    *count = n > (uint32_t)INT32_MAX ? INT32_MAX : (int32_t)n;
    return AZH_OK;
}
