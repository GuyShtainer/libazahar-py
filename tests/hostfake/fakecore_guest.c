/* fakecore_guest.c: a stand-in for a core's camera / NFC exports, built three ways by the Makefile for
 * tests/hostfake/test_guestbind.c: -DFAKE_ALL (all five), -DFAKE_THREE (camera, place, remove) and -DFAKE_NONE (none).
 * It follows the codes of docs/plans/phase-16-a.md 4.2: 0 ok, -2 not a plain tag, -3 bad argument or size, -4 a tag is
 * on, -5 none on. A plain tag here starts with the byte 0x01. */
#include <stdint.h>
#include <string.h>

#if defined(FAKE_ALL) || defined(FAKE_THREE)
static uint8_t held[540];
static int tag_on;
static uint32_t pic_w[3], pic_h[3];
static int pic_set[3];

int lazpy_camera_frame(uint32_t cam, const uint8_t *rgb, uint32_t w, uint32_t h)
{
    if (cam > 2u) {
        return -3;
    }
    pic_set[cam] = (rgb != NULL);
    pic_w[cam] = rgb != NULL ? w : 0u;
    pic_h[cam] = rgb != NULL ? h : 0u;
    return 0;
}

int lazpy_nfc_place(const uint8_t *tag, uint32_t len)
{
    if (tag == NULL || len != 540u) {
        return -3;
    }
    if (tag_on != 0) {
        return -4;
    }
    if (tag[0] != 1u) {
        return -2;
    }
    memcpy(held, tag, sizeof held);
    tag_on = 1;
    return 0;
}

int lazpy_nfc_remove(void)
{
    if (tag_on == 0) {
        return -5;
    }
    tag_on = 0;
    return 0;
}
#endif

#ifdef FAKE_ALL
int lazpy_nfc_state(uint32_t out[2])
{
    out[0] = 2u;
    out[1] = (uint32_t)tag_on;
    return 0;
}

int lazpy_nfc_read(uint8_t *out, uint32_t len)
{
    if (len != 540u) {
        return -3;
    }
    if (tag_on == 0) {
        return -5;
    }
    memcpy(out, held, sizeof held);
    return 0;
}

/* what the test reads back: the last picture's size on camera cam (0 when cleared) */
int fake_pic_w(int cam) { return (int)pic_w[cam]; }
int fake_pic_h(int cam) { return (int)pic_h[cam]; }
int fake_pic_set(int cam) { return pic_set[cam]; }
#endif

#ifdef FAKE_NONE
int fake_nothing_here(void)
{
    return 0;
}
#endif
