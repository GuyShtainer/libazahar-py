/* test_logcap.c: the caps of host/log.c. 100,000 core lines in one run with the wanted debug text in the last one, then
 * the whole file's cap. Writes one scratch file beside the program and removes it. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "azh_internal.h"

#define LINES 100000
#define MB (1024 * 1024)

static int checks, failed;

static void check(int ok, const char *what, long long got)
{
    checks++;
    if (!ok) {
        failed++;
        printf("FAIL %s (got %lld)\n", what, got);
    }
}

/* the file's size, and how many lines hold the text */
static long scan(const char *path, const char *text, int *found)
{
    char line[4096];
    long size = 0;
    FILE *f = fopen(path, "rb");

    *found = 0;
    if (f == NULL) {
        return -1;
    }
    while (fgets(line, sizeof line, f) != NULL) {
        size += (long)strlen(line);
        *found += strstr(line, text) != NULL ? 1 : 0;
    }
    (void)fclose(f);
    return size;
}

static void flood(void)
{
    int i;

    for (i = 0; i < LINES; i++) {
        azh_core_log(RETRO_LOG_INFO, "[  12.345678] Debug.Emulated <Info> core/hle/kernel/svc.cpp: a chatty program\n");
    }
}

int main(int argc, char **argv)
{
    char path[1024];
    long size;
    int found;

    (void)argc;
    (void)snprintf(path, sizeof path, "%s.log", argv[0]);
    (void)unsetenv("LAZ_LOG_LEVEL");
    (void)unsetenv("LAZ_LOG_MAX_MB");

    check(azh_log_open(path) == 0, "open", 0);
    azh__log_set_debug_stop("THE WANTED TEXT");
    azh__log_run_begin(10);                                 /* 10 frames: the floor of 2 MB */
    flood();
    azh_core_log(RETRO_LOG_INFO, "THE WANTED TEXT\n");
    azh_log(AZH_LOG_INFO, "a line of the host");
    check(azh__log_debug_hit() == 1, "the debug-text stop saw a dropped line", azh__log_debug_hit());
    azh__log_run_end();
    azh_log_close();
    size = scan(path, "a chatty program", &found);
    check(size <= 2 * MB + 4096, "one run stays under 2 MB", size);
    check(found > 1000, "the run's first lines are there", found);
    (void)scan(path, "THE WANTED TEXT", &found);
    check(found == 0, "the last line was dropped", found);
    (void)scan(path, "host.log: dropped ", &found);
    check(found == 1, "one line says what was dropped", found);
    (void)scan(path, "a line of the host", &found);
    check(found == 1, "the host's own line stays", found);

    check(azh_log_open(path) == 0, "open again", 0);
    azh__log_run_begin(100);                                /* 100 frames: 6.4 MB, room for more than the floor */
    flood();
    azh__log_run_end();
    azh_log_close();
    size = scan(path, "a chatty program", &found);
    check(size > 4 * MB && size <= 100 * 64 * 1024 + 4096, "the budget grows with the frames", size);

    (void)setenv("LAZ_LOG_MAX_MB", "1", 1);
    check(azh_log_open(path) == 0, "open with LAZ_LOG_MAX_MB", 0);
    flood();                                                /* outside a run: the file's cap alone */
    flood();
    azh_log(AZH_LOG_INFO, "a line of the host");
    azh_log_close();
    size = scan(path, "no more core lines", &found);
    check(found == 1, "one last line", found);
    check(size <= MB + 4096, "the file stays under its cap", size);
    (void)scan(path, "a line of the host", &found);
    check(found == 1, "the host still writes after the cap", found);

    (void)remove(path);
    printf("test-logcap: %d checks, %d failed\n", checks, failed);
    return failed == 0 ? 0 : 1;
}
