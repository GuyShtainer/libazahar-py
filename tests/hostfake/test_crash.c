/* test_crash.c: the handler chain of host/crash.c with a stand-in for Python's faulthandler (it prints, puts the older
 * handler back and raises again). Every crash is in a child that has an exit handler on the six signals before anything
 * else, so no run of this can open a crash window. */
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/wait.h>
#include <unistd.h>

#include "azh_internal.h"

#define BAD_ADDR 0x10

void crash_here(int sig);
static const int sigs[] = { SIGILL, SIGTRAP, SIGABRT, SIGFPE, SIGBUS, SIGSEGV };
#define N_SIGS ((int)(sizeof sigs / sizeof sigs[0]))
static struct sigaction older[64];
static int pipe_fd;
static int checks, failed;

int azh_fail(int code, const char *fmt, ...)    /* crash.c's one need from the library */
{
    (void)fmt;
    return code;
}

static void standin(int sig)
{
    (void)!write(pipe_fd, "standin ran\n", 12);
    (void)sigaction(sig, &older[sig], NULL);
    (void)raise(sig);
}

__attribute__((noinline)) void crash_here(int sig)
{
    if (sig == SIGSEGV) {
        volatile uintptr_t bad = BAD_ADDR;        /* read at run time: GCC refuses a constant address it knows is bad */

        *(volatile int *)bad = 1;
    } else if (sig == SIGABRT) {
        void (*volatile stop)(void) = abort;      /* so that the return address stays inside this function */

        stop();
    } else {
        (void)kill(getpid(), sig);
    }
    (void)!write(pipe_fd, "lived\n", 6);
}

static void child(int sig, int with_standin)
{
    struct sigaction sa;
    int i;

    for (i = 0; i < N_SIGS; i++) {
        (void)signal(sigs[i], (void (*)(int))(void *)_exit);   /* the guard: no window even with crash.c broken */
    }
    if (azh_crash_quiet(pipe_fd, 0) != AZH_OK) {
        _exit(1);
    }
    if (with_standin) {
        memset(&sa, 0, sizeof sa);
        sa.sa_handler = standin;
        sa.sa_flags = SA_NODEFER | SA_ONSTACK;
        for (i = 0; i < N_SIGS; i++) {
            if (sigs[i] != SIGTRAP) {                   /* faulthandler does not take SIGTRAP */
                (void)sigaction(sigs[i], &sa, &older[sigs[i]]);
            }
        }
    }
    if (azh_crash_quiet(pipe_fd, 1) != AZH_OK) {
        _exit(1);
    }
    crash_here(sig);
    _exit(2);
}

static void check(int ok, const char *what, int sig, const char *text)
{
    checks++;
    if (!ok) {
        failed++;
        printf("FAIL signal %d: %s; got: %.600s\n", sig, what, text);
    }
}

static void one_case(int sig, int with_standin)
{
    char text[8192], head[96];
    size_t n = 0;
    ssize_t got = 1;
    int fds[2], status = 0;
    pid_t pid;

    if (pipe(fds) != 0) {
        check(0, "pipe", sig, "");
        return;
    }
    (void)fflush(stdout);
    pid = fork();
    if (pid == 0) {
        (void)close(fds[0]);
        pipe_fd = fds[1];
        child(sig, with_standin);
    }
    (void)close(fds[1]);
    while (got > 0 && n < sizeof text - 1u) {
        got = read(fds[0], text + n, sizeof text - 1u - n);
        n += got > 0 ? (size_t)got : 0u;
    }
    text[n] = '\0';
    (void)close(fds[0]);
    (void)waitpid(pid, &status, 0);
    check(pid > 0 && WIFEXITED(status) && WEXITSTATUS(status) == 128 + sig, "exit code is 128 + signal", sig, text);
    (void)snprintf(head, sizeof head, "azh crash: signal %d at address 0x", sig);
    check(strstr(text, head) != NULL, "our line", sig, text);
    check(strstr(text, "crash_here") != NULL, "the native frame that crashed", sig, text);
    check(strstr(text, "lived") == NULL, "nothing after the crash", sig, text);
    check((strstr(text, "standin ran") != NULL) == (with_standin && sig != SIGTRAP), "the older handler's text", sig, text);
    if (sig == SIGSEGV) {
        (void)snprintf(head, sizeof head, "at address 0x%x\n", BAD_ADDR);
        check(strstr(text, head) != NULL, "the true fault address", sig, text);
    }
}

int main(void)
{
    int i;

    for (i = 0; i < N_SIGS; i++) {
        one_case(sigs[i], 1);
    }
    one_case(SIGSEGV, 0);                   /* nobody between ours and the exit handler */
    printf("test-crash: %d checks, %d failed\n", checks, failed);
    return failed == 0 ? 0 : 1;
}
