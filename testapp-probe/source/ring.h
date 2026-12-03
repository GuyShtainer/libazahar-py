// SPDX-License-Identifier: GPL-3.0-or-later
// The probe app's log ring: a fixed layout the host reads through guest memory (the global g_probe_ring; its address is
// also the "ring=0x..." field of the start line in sdmc:/probe/log.txt). Pure C: <stdint.h> only. All fields are
// little-endian. The Python reader is tests/python/probe_ring.py; the two must agree, and the host test pins it.
//
// Header, 64 bytes at the ring address:
//    0 u32 magic        0x42505A4C (the bytes "LZPB")
//    4 u32 version      1
//    8 u32 nslots       512
//   12 u32 slot_size    128
//   16 u32 head         frames logged so far; frame n is in slot n % nslots, the last nslots frames are kept
//   20 u32 ir_period_ms the IR_RST period asked for in control.txt (0 = the library's usual one)
//   24 u32 ir_init_rc   result of the extra IRRST_Initialize call (0 when no period was asked for)
//   28 u32 fault_frame  the frame at which probe_fault_here stores to the unmapped address (0 = never)
//   32 u32 fault_addr   that address
//   36 u32 fault_state  0 = not reached, 1 = about to store (set before the store), 2 = store returned
//   40 u32 svc11_called 0 or 1
//   44 u32 svc11_frame  the frame at which svc 0x11 (svcGetProcessorID) was called
//   48 s32 svc11_value  what it returned
//   52 u32 reserved[3]
// Slot (128 bytes) at 64 + (n % nslots) * 128:
//    0 u32 frame        n
//    4 u32 flags        bit 0: this frame holds the fault store (written before it)
//    8 u64 t_vblank     svcGetSystemTick when gspWaitForVBlank returned (268111856 ticks per second)
//   16 sample[3]        at 16, 48, 80: the reads at about 0, 8 and 15 ms after t_vblank; each 32 bytes:
//        0 u32 dt_ticks   svcGetSystemTick at the read minus t_vblank
//        4 u32 target_ms  0, 8 or 15
//        8 u32 hid_keys   hidKeysHeld after hidScanInput
//       12 s16 circle_x   12 s16 circle_y at 14
//       16 u16 touch_x    16 u16 touch_y at 18
//       20 u32 ir_keys    irrstKeysHeld after irrstScanInput (ZL, ZR)
//       24 s16 cstick_x   24 s16 cstick_y at 26
//       28 u32 reserved
//  112 u64 t_end        svcGetSystemTick after the last read
//  120 u64 reserved
#ifndef LAZ_PROBE_RING_H
#define LAZ_PROBE_RING_H

#include <stddef.h>
#include <stdint.h>

#define PROBE_MAGIC 0x42505A4Cu
#define PROBE_VERSION 1u
#define PROBE_NSLOTS 512u
#define PROBE_SLOT_SIZE 128u
#define PROBE_NSAMPLES 3u
#define PROBE_TICKS_PER_SEC 268111856u

typedef struct {
    uint32_t dt_ticks, target_ms, hid_keys;
    int16_t circle_x, circle_y;
    uint16_t touch_x, touch_y;
    uint32_t ir_keys;
    int16_t cstick_x, cstick_y;
    uint32_t reserved;
} probe_sample;

typedef struct {
    uint32_t frame, flags;
    uint64_t t_vblank;
    probe_sample sample[PROBE_NSAMPLES];
    uint64_t t_end, reserved;
} probe_slot;

typedef struct {
    uint32_t magic, version, nslots, slot_size, head;
    uint32_t ir_period_ms, ir_init_rc, fault_frame, fault_addr, fault_state;
    uint32_t svc11_called, svc11_frame;
    int32_t svc11_value;
    uint32_t reserved[3];
} probe_header;

typedef struct {
    probe_header hdr;
    probe_slot slot[PROBE_NSLOTS];
} probe_ring;

_Static_assert(sizeof(probe_sample) == 32, "probe_sample is 32 bytes");
_Static_assert(sizeof(probe_slot) == PROBE_SLOT_SIZE, "probe_slot is 128 bytes");
_Static_assert(sizeof(probe_header) == 64, "probe_header is 64 bytes");
_Static_assert(offsetof(probe_header, head) == 16, "head at 16");
_Static_assert(offsetof(probe_header, fault_state) == 36, "fault_state at 36");
_Static_assert(offsetof(probe_header, svc11_value) == 48, "svc11_value at 48");
_Static_assert(offsetof(probe_slot, t_vblank) == 8, "t_vblank at 8");
_Static_assert(offsetof(probe_slot, sample) == 16, "sample at 16");
_Static_assert(offsetof(probe_slot, t_end) == 112, "t_end at 112");
_Static_assert(offsetof(probe_sample, ir_keys) == 20, "ir_keys at 20");
_Static_assert(offsetof(probe_sample, cstick_x) == 24, "cstick_x at 24");
_Static_assert(offsetof(probe_ring, slot) == 64, "slots start at 64");

#endif
