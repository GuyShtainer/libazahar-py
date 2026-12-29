/* crash.c (ABI 15): a crash of the worker ends it with exit code 128 + signal, with text that says where, and no system
 * crash window.
 *
 * Python's faulthandler keeps the handler it replaced, prints, puts that one back and raises again. So the worker calls
 * azh_crash_quiet in two steps around faulthandler.enable(): step 0 installs the exit handler that faulthandler keeps;
 * step 1 installs ours last, so it runs first and sees the true fault address. Ours writes the signal, the address and
 * the native frames, then calls the handler it replaced. Only async-signal-safe calls in the handlers; one backtrace()
 * at install time loads what it needs.
 *
 * The alternate stack belongs to the installing thread only: a stack overflow on another thread may end without text,
 * never with a window. Nothing on Windows. LAZ_CRASH_REPORT=1 leaves all of it out. */
#include <assert.h>
#include <stdlib.h>
#include <string.h>
#ifndef _WIN32
#include <execinfo.h>
#include <signal.h>
#include <stdint.h>
#include <unistd.h>
#ifdef __APPLE__
#include <mach/thread_status.h>
#include <sys/ucontext.h>
#else
#include <ucontext.h>
#endif
#endif

#include "azh_internal.h"

#ifndef _WIN32
#define FRAMES_MAX 64
#define SIGNALS ((int)(sizeof quiet_signals / sizeof quiet_signals[0]))
static const int quiet_signals[] = { SIGILL, SIGTRAP, SIGABRT, SIGFPE, SIGBUS, SIGSEGV };

static struct sigaction before[sizeof quiet_signals / sizeof quiet_signals[0]];
static volatile sig_atomic_t entered;
static int out_fd = 2;
static unsigned char alt_stack[128 * 1024];

static void exit_only(int sig)
{
    _exit(128 + sig);
}

/* "azh crash: signal N at address 0x...\n" without stdio */
static void write_head(int sig, uintptr_t addr)
{
    static const char digits[] = "0123456789abcdef";
    static const char lead[] = "azh crash: signal ", mid[] = " at address 0x";
    char line[96];
    size_t n = 0;
    int shift = (int)(sizeof addr * 8u) - 4;

    memcpy(line, lead, sizeof lead - 1u);
    n = sizeof lead - 1u;
    if (sig >= 10) {
        line[n++] = digits[(sig / 10) % 10];
    }
    line[n++] = digits[sig % 10];
    memcpy(line + n, mid, sizeof mid - 1u);
    n += sizeof mid - 1u;
    while (shift > 0 && ((addr >> shift) & 0xFu) == 0u) {
        shift -= 4;
    }
    for (; shift >= 0; shift -= 4) {
        line[n++] = digits[(addr >> shift) & 0xFu];
    }
    line[n++] = '\n';
    (void)!write(out_fd, line, n);
}

/* where the faulting instruction is: backtrace() from a handler starts at the caller of that function; 0 = unknown */
static uintptr_t fault_pc(void *context)
{
    const ucontext_t *uc = (const ucontext_t *)context;

    if (uc == NULL) {
        return 0u;
    }
#if defined(__APPLE__) && defined(__aarch64__)
    return (uintptr_t)arm_thread_state64_get_pc(uc->uc_mcontext->__ss);
#elif defined(__APPLE__) && defined(__x86_64__)
    return (uintptr_t)uc->uc_mcontext->__ss.__rip;
#elif defined(__linux__) && defined(__x86_64__)
    return (uintptr_t)uc->uc_mcontext.gregs[REG_RIP];
#elif defined(__linux__) && defined(__aarch64__)
    return (uintptr_t)uc->uc_mcontext.pc;
#else
    return 0u;
#endif
}

static void report(int sig, siginfo_t *info, void *context)
{
    void *frames[FRAMES_MAX];
    int i;

    if (entered != 0) {
        _exit(128 + sig);
    }
    entered = 1;
    write_head(sig, (uintptr_t)(info != NULL ? info->si_addr : NULL));
    frames[0] = (void *)fault_pc(context);
    if (frames[0] != NULL) {
        backtrace_symbols_fd(frames, 1, out_fd);        /* the first line is the faulting instruction itself */
    }
    backtrace_symbols_fd(frames, backtrace(frames, FRAMES_MAX), out_fd);
    for (i = 0; i < SIGNALS; i++) {
        if (quiet_signals[i] != sig) {
            continue;
        }
        if ((before[i].sa_flags & SA_SIGINFO) != 0) {
            before[i].sa_sigaction(sig, info, context);
        } else if (before[i].sa_handler != SIG_DFL && before[i].sa_handler != SIG_IGN) {
            before[i].sa_handler(sig);
        }
    }
    _exit(128 + sig);
}

static int install(int step)
{
    struct sigaction sa;
    int i;

    assert(step == 0 || step == 1);
    memset(&sa, 0, sizeof sa);
    (void)sigemptyset(&sa.sa_mask);
    sa.sa_flags = SA_ONSTACK | SA_NODEFER;
    if (step == 0) {
        sa.sa_handler = exit_only;
    } else {
        sa.sa_flags |= SA_SIGINFO;
        sa.sa_sigaction = report;
    }
    for (i = 0; i < SIGNALS; i++) {
        struct sigaction old;

        if (sigaction(quiet_signals[i], &sa, &old) != 0) {
            return -1;
        }
        /* a second step 1 must not keep ourselves as the older handler */
        if (step == 1 && !((old.sa_flags & SA_SIGINFO) != 0 && old.sa_sigaction == report)) {
            before[i] = old;
        }
    }
    return 0;
}
#endif

int azh_crash_quiet(int fd, int step)
{
    if (fd < 0 || (step != 0 && step != 1)) {
        return azh_fail(AZH_E_ARG, "azh_crash_quiet: a bad fd or step");
    }
#ifndef _WIN32
    const char *keep = getenv("LAZ_CRASH_REPORT");

    if (keep != NULL && strcmp(keep, "1") == 0) {
        return AZH_OK;
    }
    out_fd = fd;
    if (step == 1) {
        void *frames[2];
        stack_t alt;

        (void)backtrace(frames, 2);     /* loads the unwinder now, not inside a handler */
        memset(&alt, 0, sizeof alt);
        alt.ss_sp = alt_stack;
        alt.ss_size = sizeof alt_stack;
        if (sigaltstack(&alt, NULL) != 0) {
            return azh_fail(AZH_E_IO, "azh_crash_quiet: sigaltstack failed");
        }
    }
    if (install(step) != 0) {
        return azh_fail(AZH_E_IO, "azh_crash_quiet: sigaction failed");
    }
#endif
    return AZH_OK;
}
