/* test_abi9.c: ABI 9 (laz-1113 right eye, laz-1114 mic): the ABI number, the exports list and the screen and mic
 * constants the Python layer mirrors. Pure code only; the mic feed and the right eye are gated against the emulator
 * (tests/python/test_p12_mic_host.py, tests/python/test_stereo_host_live.py). */
#include <stdint.h>
#include <stdio.h>
#include <string.h>

#include "azh_pure.h"
#include "test_main.h"

/* 1 when host/libazhost.exports holds the line "_<name>" (the .def for the DLL is made from the same file) */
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
    check(AZH_ABI_VERSION >= 9, "abi 9 or later");
    check(exported("azh_mic_feed") == 1, "azh_mic_feed is exported");
    check(exported("azh_mic_info") == 1, "azh_mic_info is exported");
    check(exported("azh_reset") == 1 && exported("azh_mem_probe") == 1, "abi 7 exports stay");
    check(exported("azh_frame") == 1 || exported("azh_read") == 1, "older exports stay");
    check(exported("azh_mic") == 0, "a name that only prefixes an export is not exported");
}

static void test_constants(void)
{
    /* python/libazahar mirrors these; a change here is an ABI break */
    check(AZH_SCREEN_TOP == 1 && AZH_SCREEN_BOTTOM == 2 && AZH_SCREEN_BOTH == 3, "abi 1 screens unchanged");
    check(AZH_SCREEN_RIGHT == 4, "the right eye is bit 4");
    check(AZH_SCREEN_ALL == (AZH_SCREEN_BOTH | AZH_SCREEN_RIGHT), "all = both eyes' screens");
    check((AZH_SCREEN_RIGHT & AZH_SCREEN_BOTH) == 0, "the right eye shares no bit with the old screens");
    check(AZH_MIC_MAX_BYTES == 8u * 1024u * 1024u, "mic feed cap is 8 MiB");
    check(AZH_MIC_MAX_BYTES % 2u == 0u, "mic feed cap is whole s16 samples");
}

void test_abi9(void)
{
    test_exports();
    test_constants();
}
