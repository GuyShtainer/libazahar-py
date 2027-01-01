/* test_version.c: host test of azh_version_ok (gate A check 6b). */
#include <stdio.h>

#include "azh_pure.h"

static int failures;

static void expect(const char *v, int any_core, int want)
{
    if (azh_version_ok(v, any_core) != want) {
        printf("FAIL azh_version_ok(\"%s\", %d) != %d\n", v, any_core, want);
        failures++;
    }
}

int main(void)
{
    expect("2126.2", 0, 1);
    expect("2126.3", 0, 0);
    expect("2126.2-lazpy.1", 0, 1);
    expect("2126.2-lazpy.2", 0, 1);
    expect("2126.2-lazpy.3", 0, 1);
    expect("2126.2-lazpy.4", 0, 1);
    expect("2126.2-lazpy.5", 0, 1);
    expect("2126.2-lazpy.6", 0, 1);
    expect("2126.3-lazpy.2", 0, 0);
    expect("2126.2-lazpy", 0, 0);
    expect("2126.2-lazpy.13", 0, 1);
    expect("2126.2-lazpy.14", 0, 1);
    expect("2126.2-lazpy.15", 0, 1);
    expect("2126.2-lazpy.16", 0, 1);
    expect("2126.2-lazpy.17", 0, 1);
    expect("2126.2-lazpy.18", 0, 0);
    expect("219d743", 0, 1);
    expect("219d743-lazpy.2", 0, 0);
    expect("219d74", 0, 0);
    expect("219d743a", 0, 0);
    expect("x", 0, 0);
    expect("x", 1, 1);
    if (failures != 0) {
        return 1;
    }
    printf("test-version ok\n");
    return 0;
}
