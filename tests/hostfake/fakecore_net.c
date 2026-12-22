/* fakecore_net.c: a stand-in for a core's four local-wireless exports, built three ways by the Makefile for
 * tests/hostfake/test_netbind.c and test_netrun.c: -DFAKE_ALL (all four), -DFAKE_THREE (enable, take, put) and -DFAKE_NONE (none). Codes follow
 * docs/plans/phase-16-b.md 4.1: enable 0, -1 not running, -2 wireless open already (off is always 0 and clears the outbox); take 0, -3 buffer too small (*len = needed),
 * -4 packets dropped; put 0, 1 nobody listening, -3 bad; state 0. The fake_* functions are the test's levers and readbacks. */
#include <stdint.h>
#include <string.h>

#if defined(FAKE_ALL) || defined(FAKE_THREE)
static int on;
static int app_open;
static int overflow;
static int listening = 1;
static int puts_seen;
static int not_running;
static uint32_t say_count;                      /* not 0: the next take reports this many bytes, whatever it copied */
static uint8_t mac_seen[6];
static uint8_t outbox[3 * 1024 * 1024];
static uint32_t outbox_len;

int lazpy_net_enable(const uint8_t *mac)
{
    if (mac == NULL) {
        on = 0;
        outbox_len = 0u;
        overflow = 0;
        return 0;
    }
    if (not_running != 0) {
        return -1;
    }
    if (app_open != 0) {
        return -2;
    }
    memcpy(mac_seen, mac, sizeof mac_seen);
    on = 1;
    return 0;
}

int lazpy_net_take(uint8_t *buf, uint32_t cap, uint32_t *len)
{
    if (overflow != 0) {
        overflow = 0;
        outbox_len = 0u;
        return -4;
    }
    if (outbox_len > cap) {
        *len = outbox_len;
        return -3;
    }
    memcpy(buf, outbox, outbox_len);
    *len = (say_count != 0u) ? say_count : outbox_len;
    say_count = 0u;
    outbox_len = 0u;
    return 0;
}

int lazpy_net_put(const uint8_t *buf, uint32_t len)
{
    uint32_t size;

    if (buf == NULL || len < 20u || buf[5] == 0xeeu) {         /* a packet whose channel is 0xee is refused */
        return -3;
    }
    size = (uint32_t)buf[0] | ((uint32_t)buf[1] << 8) | ((uint32_t)buf[2] << 16) | ((uint32_t)buf[3] << 24);
    if (len != 20u + size) {                    /* one packet a call, exactly */
        return -3;
    }
    puts_seen++;
    return listening != 0 ? 0 : 1;
}

void fake_net_push(const uint8_t *p, uint32_t len)
{
    memcpy(outbox + outbox_len, p, len);
    outbox_len += len;
}

void fake_net_set(int open_by_app, int overflow_next, int listen)
{
    app_open = open_by_app;
    overflow = overflow_next;
    listening = listen;
}

void fake_net_not_running(int v) { not_running = v; }
void fake_net_say_count(uint32_t n) { say_count = n; }
int fake_net_on(void) { return on; }
int fake_net_puts(void) { return puts_seen; }
int fake_net_mac0(void) { return mac_seen[0]; }
#endif

#ifdef FAKE_ALL
int lazpy_net_state(uint32_t out[4])
{
    out[0] = (uint32_t)on;
    out[1] = (uint32_t)app_open;
    out[2] = 3u;
    out[3] = 7u;
    return 0;
}
#endif
