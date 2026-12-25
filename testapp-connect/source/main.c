// SPDX-License-Identifier: GPL-3.0-or-later
// connect test app (laz-2510): repeats a non-blocking TCP connect to 127.0.0.1 and writes what each call gave, then ends.
// Input sdmc:/connect/control.txt: "port=N" and "mode=word" (the word is only copied to the log).
// Output sdmc:/connect/log.txt: "mode <word>", one "<call> <errno name>" a call, "done"; "fail <step>" on a setup fault.
#include <3ds.h>
#include <arpa/inet.h>
#include <errno.h>
#include <fcntl.h>
#include <malloc.h>
#include <netinet/in.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/socket.h>
#include <unistd.h>

#define CALLS 20
#define GAP_NS 100000000LL
#define SOC_BYTES 0x100000
#define SOC_ALIGN 0x1000

static const char *name_of(int error, char *spare, size_t size)
{
    switch (error) {
    case 0: return "OK";
    case EINPROGRESS: return "EINPROGRESS";
    case EALREADY: return "EALREADY";
    case EISCONN: return "EISCONN";
    case ECONNREFUSED: return "ECONNREFUSED";
    case EINVAL: return "EINVAL";
    case EAGAIN: return "EAGAIN";
    case ECONNABORTED: return "ECONNABORTED";
    default: snprintf(spare, size, "errno=%d", error); return spare;
    }
}

static int read_control(int *port, char mode[16])
{
    FILE *f = fopen("sdmc:/connect/control.txt", "r");
    if (!f) { return -1; }
    const int got = fscanf(f, " port=%d mode=%15s", port, mode);
    fclose(f);
    return got == 2 && *port > 0 && *port < 65536 ? 0 : -1;
}

static const char *run(FILE *log, int port)
{
    const int s = socket(AF_INET, SOCK_STREAM, 0);
    if (s < 0) { return "socket"; }
    const int flags = fcntl(s, F_GETFL, 0);
    if (flags < 0 || fcntl(s, F_SETFL, flags | O_NONBLOCK) != 0) { close(s); return "nonblock"; }
    struct sockaddr_in to;
    memset(&to, 0, sizeof to);
    to.sin_family = AF_INET;
    to.sin_port = htons((u16)port);
    to.sin_addr.s_addr = htonl(INADDR_LOOPBACK);
    int last = CALLS;
    int refused = 0;
    for (int call = 1; call <= last; call++) {
        const int error = connect(s, (struct sockaddr *)&to, sizeof to) == 0 ? 0 : errno;
        char spare[24];
        fprintf(log, "%d %s\n", call, name_of(error, spare, sizeof spare));
        // after the first refusal two more calls, whatever they give: what a socket that failed answers next
        if (!refused && (error == 0 || error == EISCONN)) { break; }
        if (!refused && error == ECONNREFUSED) { refused = 1; last = call + 2; }
        if (call < last) { svcSleepThread(GAP_NS); }
    }
    close(s);
    return NULL;
}

int main(void)
{
    FILE *log = fopen("sdmc:/connect/log.txt", "w");
    if (!log) { return 1; }
    int port = 0;
    char mode[16] = "";
    const char *fail = "control";
    u32 *buffer = memalign(SOC_ALIGN, SOC_BYTES);
    if (read_control(&port, mode) == 0) {
        fprintf(log, "mode %s\n", mode);
        fail = "socInit";
        if (buffer && R_SUCCEEDED(socInit(buffer, SOC_BYTES))) {
            fail = run(log, port);
            socExit();
        }
    }
    if (fail) { fprintf(log, "fail %s\n", fail); }
    else { fputs("done\n", log); }
    fclose(log);
    free(buffer);
    return fail ? 1 : 0;
}
