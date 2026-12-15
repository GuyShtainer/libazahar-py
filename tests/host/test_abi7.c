/* test_abi7.c: ABI 7 (laz-1103, laz-1101 probe): the ABI number, the exports list and the probe's argument check.
 * Pure code only (watch.c); the reset and the probe's core calls are gated against the emulator. */
#include <stdint.h>
#include <stdio.h>
#include <string.h>

#include "azh_pure.h"
#include "test_main.h"

/* 1 when host/libazhost.exports holds the line "_<name>" */
static int exported(const char *name)
{
    char want[96];
    char line[96];
    FILE *f = fopen("host/libazhost.exports", "r");
    int found = 0;

    (void)snprintf(want, sizeof want, "_%s", name);
    if (f == NULL) {
        return 0;
    }
    while (fgets(line, sizeof line, f) != NULL) {
        line[strcspn(line, "\r\n")] = '\0';
        found |= (strcmp(line, want) == 0);
    }
    (void)fclose(f);
    return found;
}

static void test_exports(void)
{
    check(AZH_ABI_VERSION >= 7, "abi 7 or later");
    check(exported("azh_reset") == 1, "azh_reset is exported");
    check(exported("azh_mem_probe") == 1, "azh_mem_probe is exported");
    check(exported("azh_read") == 1 && exported("azh_boot") == 1, "older exports stay");
    check(exported("azh_no_such_call") == 0, "an unknown name is not exported");
}

static void test_probe_check(void)
{
    char err[160];

    check(azh__probe_check(0u, 1u, err, sizeof err) == 0, "probe: one page at 0");
    check(azh__probe_check(0u, AZH_PROBE_MAX_PAGES, err, sizeof err) == 0, "probe: the whole space");
    check(azh__probe_check(0xFFFFF000u, 1u, err, sizeof err) == 0, "probe: the last page");
    check(azh__probe_check(0xFFFFF000u, 2u, err, sizeof err) == AZH_E_ARG && strstr(err, "4 GiB") != NULL,
          "probe: one page past the end");
    check(azh__probe_check(0x1001u, 1u, err, sizeof err) == AZH_E_ARG && strstr(err, "aligned") != NULL,
          "probe: unaligned address");
    check(azh__probe_check(0u, 0u, err, sizeof err) == AZH_E_ARG, "probe: zero pages");
    check(azh__probe_check(0u, AZH_PROBE_MAX_PAGES + 1u, err, sizeof err) == AZH_E_ARG, "probe: too many pages");
}

void test_abi7(void)
{
    test_exports();
    test_probe_check();
}
