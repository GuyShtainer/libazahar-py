/* mic_cb.c: the libretro microphone interface over the pure feed in mic.c (ABI 9, laz-1114). The host answers
 * GET_MICROPHONE_INTERFACE only after azh_mic_feed; without a feed it is refused, as before. Spike S3 (docs/reviews/
 * p12-s3-report.md): every callback arrives on the thread that runs retro_run, inside a batch or, on a state load, between
 * batches, so there is no lock. A repeated GET or open_mic is a reopen (the core re-creates the mic on every load). */
#include <assert.h>
#include <string.h>

#include "azh_internal.h"

static azh_mic mic;                     /* the feed and its cursor */
static int fed;                         /* azh_mic_feed ran: the interface is answered */
static int opened;                      /* open_mic ran and close_mic has not */
static unsigned rate;                   /* what open_mic asked for (the core says 48000) */
static int handle_obj;                  /* its address is the one handle open_mic returns */

static retro_microphone_t *open_mic_cb(const retro_microphone_params_t *params)
{
    assert(azh__in_run_thread() != 0);
    if (params == NULL) {
        return NULL;
    }
    if (opened != 0) {
        azh_log(AZH_LOG_WARN, "mic: open_mic while open; the feed restarts (a reopen)");
    }
    opened = 1;
    rate = params->rate;
    azh__mic_state(&mic, 0);
    azh__mic_rewind(&mic);
    azh_log(AZH_LOG_INFO, "mic: opened at %u Hz", rate);
    return (retro_microphone_t *)(void *)&handle_obj;
}

static void close_mic_cb(retro_microphone_t *h)
{
    assert(azh__in_run_thread() != 0);
    if (h != (retro_microphone_t *)(void *)&handle_obj || opened == 0) {
        return;                         /* idempotent */
    }
    opened = 0;
    azh__mic_state(&mic, 0);
    azh_log(AZH_LOG_INFO, "mic: closed");
}

static bool get_params_cb(const retro_microphone_t *h, retro_microphone_params_t *params)
{
    assert(azh__in_run_thread() != 0);
    if (h != (const retro_microphone_t *)(const void *)&handle_obj || opened == 0 || params == NULL) {
        return false;
    }
    params->rate = rate;
    return true;
}

static bool set_mic_state_cb(retro_microphone_t *h, bool state)
{
    assert(azh__in_run_thread() != 0);
    if (h != (retro_microphone_t *)(void *)&handle_obj || opened == 0) {
        return false;
    }
    azh__mic_state(&mic, state ? 1 : 0);
    azh_log(AZH_LOG_INFO, "mic: sampling %s", state ? "on (cursor 0)" : "off");
    return true;
}

static bool get_mic_state_cb(const retro_microphone_t *h)
{
    assert(azh__in_run_thread() != 0);
    return h == (const retro_microphone_t *)(const void *)&handle_obj && opened != 0 && mic.sampling != 0;
}

static int read_mic_cb(retro_microphone_t *h, int16_t *samples, size_t num)
{
    assert(azh__in_run_thread() != 0);
    if (h != (retro_microphone_t *)(void *)&handle_obj || opened == 0) {
        return -1;
    }
    return azh__mic_read(&mic, samples, num);
}

/* env.c: the GET_MICROPHONE_INTERFACE answer; false (refused) until a feed was given */
bool azh__mic_interface(struct retro_microphone_interface *out)
{
    assert(out != NULL);
    if (fed == 0) {
        return false;
    }
    if (opened != 0) {
        azh_log(AZH_LOG_INFO, "mic: interface asked again (a reopen)");
    }
    out->interface_version = RETRO_MICROPHONE_INTERFACE_VERSION;
    out->open_mic = open_mic_cb;
    out->close_mic = close_mic_cb;
    out->get_params = get_params_cb;
    out->set_mic_state = set_mic_state_cb;
    out->get_mic_state = get_mic_state_cb;
    out->read_mic = read_mic_cb;
    return true;
}

/* api.c: azh_mic_feed. Before the boot a feed makes the interface answered; after it, a swap that needs that first. */
int azh__mic_feed(const char *path, int booted)
{
    int rc;

    assert(booted == 0 || booted == 1);
    if (booted != 0 && fed == 0) {
        return AZH_E_ORDER;
    }
    rc = azh__mic_set_file(&mic, path);
    if (rc == AZH_OK) {
        fed = 1;
    }
    return rc;
}

void azh__mic_tick_run(void)                    /* run.c: before every retro_run */
{
    azh__mic_tick(&mic);
}

void azh__mic_rewind_all(void)                  /* api.c: boot, reset, every state load */
{
    azh__mic_rewind(&mic);
}

void azh__mic_info_get(int64_t *delivered, int64_t *due, int32_t *state, int64_t *bytes)
{
    azh__mic_info(&mic, delivered, due, state, bytes);
}

void azh__mic_close(void)                       /* api.c teardown: the feed, the flags */
{
    azh__mic_free(&mic);
    assert(mic.live == 0);
    fed = 0;
    opened = 0;
    rate = 0;
}
