// SPDX-License-Identifier: GPL-3.0-or-later
// connect test app (laz-2510): repeats a non-blocking TCP connect to 127.0.0.1 and writes what each call gave, then ends.
// Input sdmc:/connect/control.txt: "port=N" and "mode=word" (the word is only copied to the log); optional "addr=" (an
// IPv4 address instead of 127.0.0.1), "name=" (the name to look up) and "every=N".
// Output sdmc:/connect/log.txt: "mode <word>", one "<call> <errno name>" a call, "done"; "fail <step>" on a setup fault.
// With every=N the app stays: each N frames one connect, one getaddrinfo and one httpc GET, and one line
// "net f=<frame> connect=<word> lookup=<word> http=<word>". With "accept=1" one accept follows and the line ends with
// " accept=<word>". No address is written to the log.
#include <3ds.h>
#include <arpa/inet.h>
#include <errno.h>
#include <fcntl.h>
#include <malloc.h>
#include <netdb.h>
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
#define FRAME_CAP 100000000u
#define EVERY_MAX 1000000
#define TOKENS_MAX 16
#define HTTP_WAIT_NS 3000000000ULL
#define WORD_BYTES 24

typedef struct {
    int port;
    char mode[16];
    struct in_addr addr;   // the loopback address unless addr= names another
    char name[64];         // "localhost" unless name= names another
    int every;             // 0 = the one-shot connect test
    int accept;            // with every=: 1 = one accept too, its word last in the line
} control;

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
    case ENETUNREACH: return "ENETUNREACH";
    case ENETDOWN: return "ENETDOWN";
    case EHOSTUNREACH: return "EHOSTUNREACH";
    case ETIMEDOUT: return "ETIMEDOUT";
    default: snprintf(spare, size, "errno=%d", error); return spare;
    }
}

// The value of "key=value", or NULL when the token is another key.
static const char *value_of(const char *token, const char *key)
{
    const size_t n = strlen(key);
    return strncmp(token, key, n) == 0 && token[n] == '=' ? token + n + 1 : NULL;
}

// A decimal number in 1..max, else 0.
static int number_in(const char *text, int max)
{
    char *end = NULL;
    const long value = strtol(text, &end, 10);
    return end != text && *end == '\0' && value > 0 && value <= max ? (int)value : 0;
}

// One token of the control file. Returns -1 on a bad value; an unknown key is ignored.
static int apply_token(const char *token, control *c)
{
    const char *v;
    if ((v = value_of(token, "port")) != NULL) {
        c->port = number_in(v, 65535);
        return c->port ? 0 : -1;
    }
    if ((v = value_of(token, "every")) != NULL) {
        c->every = number_in(v, EVERY_MAX);
        return c->every ? 0 : -1;
    }
    if ((v = value_of(token, "accept")) != NULL) {
        c->accept = number_in(v, 1);
        return c->accept ? 0 : -1;
    }
    if ((v = value_of(token, "mode")) != NULL) {
        return snprintf(c->mode, sizeof c->mode, "%s", v) > 0 ? 0 : -1;
    }
    if ((v = value_of(token, "name")) != NULL) {
        const int n = snprintf(c->name, sizeof c->name, "%s", v);
        return n > 0 && n < (int)sizeof c->name ? 0 : -1;
    }
    if ((v = value_of(token, "addr")) != NULL) {
        return inet_aton(v, &c->addr) ? 0 : -1;
    }
    return 0;
}

static int read_control(control *c)
{
    memset(c, 0, sizeof *c);
    c->addr.s_addr = htonl(INADDR_LOOPBACK);
    strcpy(c->name, "localhost");
    FILE *f = fopen("sdmc:/connect/control.txt", "r");
    if (!f) { return -1; }
    char token[128];
    int bad = 0;
    for (int i = 0; i < TOKENS_MAX && fscanf(f, "%127s", token) == 1; i++) {
        bad |= apply_token(token, c);
    }
    fclose(f);
    return !bad && c->port && c->mode[0] ? 0 : -1;
}

static struct sockaddr_in target_of(const control *c)
{
    struct sockaddr_in to;
    memset(&to, 0, sizeof to);
    to.sin_family = AF_INET;
    to.sin_port = htons((u16)c->port);
    to.sin_addr = c->addr;
    return to;
}

// A non-blocking TCP socket, or -1.
static int open_socket(void)
{
    const int s = socket(AF_INET, SOCK_STREAM, 0);
    if (s < 0) { return -1; }
    const int flags = fcntl(s, F_GETFL, 0);
    if (flags < 0 || fcntl(s, F_SETFL, flags | O_NONBLOCK) != 0) { close(s); return -1; }
    return s;
}

static const char *run(FILE *log, const control *c)
{
    const int s = open_socket();
    if (s < 0) { return "socket"; }
    const struct sockaddr_in to = target_of(c);
    int last = CALLS;
    int refused = 0;
    for (int call = 1; call <= last; call++) {
        const int error = connect(s, (const struct sockaddr *)&to, sizeof to) == 0 ? 0 : errno;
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

// every=N: one connect, followed until it succeeds or fails, at most CALLS calls 100 ms apart.
static void probe_connect(const control *c, char word[WORD_BYTES])
{
    const int s = open_socket();
    if (s < 0) { strcpy(word, "socket"); return; }
    const struct sockaddr_in to = target_of(c);
    int error = 0;
    for (int call = 1; call <= CALLS; call++) {
        error = connect(s, (const struct sockaddr *)&to, sizeof to) == 0 ? 0 : errno;
        if (error == EISCONN) { error = 0; }
        if (error != EINPROGRESS && error != EALREADY) { break; }
        svcSleepThread(GAP_NS);
    }
    close(s);
    char spare[WORD_BYTES];
    snprintf(word, WORD_BYTES, "%s", name_of(error, spare, sizeof spare));
}

// accept=1: one non-blocking accept on a socket asked to listen on this computer. Nobody calls, so EAGAIN with the
// network on. What bind and listen say is left aside: the word is what accept answers.
static void probe_accept(char word[WORD_BYTES])
{
    const int s = open_socket();
    if (s < 0) { strcpy(word, "socket"); return; }
    struct sockaddr_in at;
    memset(&at, 0, sizeof at);
    at.sin_family = AF_INET;
    at.sin_addr.s_addr = htonl(INADDR_LOOPBACK);
    (void)bind(s, (const struct sockaddr *)&at, sizeof at);
    (void)listen(s, 1);
    struct sockaddr_in from;
    socklen_t size = sizeof from;
    const int got = accept(s, (struct sockaddr *)&from, &size);
    const int error = got < 0 ? errno : 0;
    if (got >= 0) { close(got); }
    close(s);
    char spare[WORD_BYTES];
    snprintf(word, WORD_BYTES, "%s", name_of(error, spare, sizeof spare));
}

static void probe_lookup(const control *c, char word[WORD_BYTES])
{
    struct addrinfo hints;
    struct addrinfo *found = NULL;
    memset(&hints, 0, sizeof hints);
    hints.ai_family = AF_INET;
    hints.ai_socktype = SOCK_STREAM;
    const int error = getaddrinfo(c->name, NULL, &hints, &found);
    if (error) { snprintf(word, WORD_BYTES, "gai=%d", error); }
    else { strcpy(word, "OK"); freeaddrinfo(found); }
}

// The word is the HTTP status, or "rc=<result>" of the first call that failed.
static void probe_http(const control *c, char word[WORD_BYTES])
{
    char url[64];
    snprintf(url, sizeof url, "http://%s:%d/", inet_ntoa(c->addr), c->port);
    httpcContext context;
    u32 status = 0;
    Result rc = httpcOpenContext(&context, HTTPC_METHOD_GET, url, 1);
    if (R_SUCCEEDED(rc)) {
        rc = httpcBeginRequest(&context);
        if (R_SUCCEEDED(rc)) { rc = httpcGetResponseStatusCodeTimeout(&context, &status, HTTP_WAIT_NS); }
        if (R_FAILED(rc)) { httpcCancelConnection(&context); }
        httpcCloseContext(&context);
    }
    if (R_FAILED(rc)) { snprintf(word, WORD_BYTES, "rc=%08lx", (unsigned long)rc); }
    else { snprintf(word, WORD_BYTES, "%lu", (unsigned long)status); }
}

static const char *repeat(FILE *log, const control *c)
{
    if (R_FAILED(httpcInit(0))) { return "httpcInit"; }
    gfxInitDefault();
    for (u32 frame = 1; frame <= FRAME_CAP && aptMainLoop(); frame++) {
        if (frame % (u32)c->every == 0) {
            char connected[WORD_BYTES];
            char looked[WORD_BYTES];
            char got[WORD_BYTES];
            probe_connect(c, connected);
            probe_lookup(c, looked);
            probe_http(c, got);
            fprintf(log, "net f=%lu connect=%s lookup=%s http=%s", (unsigned long)frame, connected, looked, got);
            if (c->accept) {
                char accepted[WORD_BYTES];
                probe_accept(accepted);
                fprintf(log, " accept=%s", accepted);
            }
            fputc('\n', log);
            fflush(log);
        }
        gspWaitForVBlank();
    }
    gfxExit();
    httpcExit();
    return NULL;
}

int main(void)
{
    FILE *log = fopen("sdmc:/connect/log.txt", "w");
    if (!log) { return 1; }
    control c;
    const char *fail = "control";
    u32 *buffer = memalign(SOC_ALIGN, SOC_BYTES);
    if (read_control(&c) == 0) {
        fprintf(log, "mode %s\n", c.mode);
        fflush(log);
        fail = "socInit";
        if (buffer && R_SUCCEEDED(socInit(buffer, SOC_BYTES))) {
            fail = c.every ? repeat(log, &c) : run(log, &c);
            socExit();
        }
    }
    if (fail) { fprintf(log, "fail %s\n", fail); }
    else { fputs("done\n", log); }
    fclose(log);
    free(buffer);
    return fail ? 1 : 0;
}
