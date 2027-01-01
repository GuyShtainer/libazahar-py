// SPDX-License-Identifier: GPL-3.0-or-later
// Parse sdmc:/testapp/control.txt (pure C: <stdint.h> and <string.h> only).
#ifndef LAZ_CONTROL_H
#define LAZ_CONTROL_H

#include <stdint.h>

#define LAZ_CONTROL_MAX_LINES 16
#define LAZ_CONTROL_MAX_LINE_BYTES 64
#define LAZ_ROOMS_MAX 8u
#define LAZ_UPLOADS_MAX 16u

enum { LAZ_ALIGN_MAX = 8 };

typedef struct {
    int mode3d;            // 0 = 2d (default), 1 = 3d
    uint32_t break_at;     // 0 = off
    uint32_t exit_at;      // 0 = off
    uint32_t ready_at;     // 0 = off
    uint32_t boot_frames;  // 0 = no busy boot
    uint32_t stencil;      // 0 = off; 1/2 = stencil self-test variant a+d / b; 3/4 = the same with EQUAL+INCR ops
    uint32_t cheatword;    // 0 = off; 1 = log g_cheat_word every 30 frames (opt-in hook, laz-1109)
    uint32_t kbd;          // 0 = off; 1 = open the software keyboard once and log the text
    uint32_t kbds;         // 0 = off; 1 = four keyboards from frame 120; 2 = one whose app refuses every text (kbds.c)
    uint32_t motion;       // 0 = off; 1 = enable accelerometer + gyroscope, log raw values every 10 frames
    uint32_t stereo;       // 0 = off; 1 = gfxSet3D(true) and draw the right eye too (laz-1200)
    uint32_t mic;          // 0 = off; 1 = start the microphone and log its buffer every 10 frames (laz-1200)
    uint32_t home;         // 0 = off; 1 = HOME presses are rejected and logged; 2 = aptHook logs suspend/restore (laz-1300)
    uint32_t bp;           // 0 = off; 1 = call the breakpoint targets at frame 120; 2 = also a core-1 thread (laz-1300)
    uint32_t watch;        // 0 = off; 1 = store watch_word at frame 150, read it back at frame 160; 2 = also the w2 sites at frame 170 (laz-1300)
    uint32_t sys;          // 0 = off; N = log one "sys" line every N frames, and log sleep, wake and exit (lazpy.6)
    uint32_t sys_refuse;   // 0 = off; 1 = aptSetSleepAllowed(false) at start
    uint32_t sys_allow_at; // 0 = off; N = aptSetSleepAllowed(true) at frame N
    uint32_t cube;         // 0 = off; 1 = draw a cube-mapped quad in the 3D scene
    uint32_t view;         // 0 = off; 1 = draw the 14 texture quads and two depth quads in the 3D scene
    uint32_t busy;         // 0 = off; N = from frame N a second thread sleeps 0.1 ms over and over (lazpy.7)
    uint32_t badcall;      // 0 = off; N = at frame N make refused and unimplemented calls, and start a thread that sleeps once and spins
    uint32_t hang;         // 0 = off; N = at frame N the main thread waits for an event nobody signals
    uint32_t rooms;        // 0 = off; N = draw=2d shows N rooms, A opens the next one 400 frames after entering (laz-4100)
    uint32_t load;         // 0 = off; N = N thousand rounds of plain arithmetic every frame
    uint32_t fast;         // 0 = off; 1 = osSetSpeedupEnable(true) at start
    uint32_t abort_at;     // abort=F, 0 = off: at frame F one read of address 0 (crash_abort)
    uint32_t undef_at;     // undef=F, 0 = off: at frame F an undefined instruction (crash_undef), after the read
    uint32_t spin_at;      // spin=F, 0 = off: at frame F the main thread loops for ever (spin_forever)
    uint32_t uploads;      // uploads=N, 0 = off: N changed 512x512 textures every frame; turns draw=3d on
    uint32_t irrst;        // irrst=1: call irrstInit() and log what ir:rst reads each frame (ZL, ZR, C-stick)
    uint32_t jump_at;      // jump=F:TITLEID, 0 = off: at frame F the app asks APT to jump to that title
    uint64_t jump_title;   // that title's id, 0 when jump_at is 0
    uint32_t limits;       // limits=1: at boot, objects of each kind until refused (limits.c, phase 54)
    uint32_t core1;        // core1=1: at boot, a thread on core 1 without and with a processor limit
    uint32_t svcinfo;      // svcinfo=1: at boot, three service names and svcGetSystemInfo(0x10001)
    uint32_t sdtime;       // sdtime=1: at boot, the ticks of SD card jobs (times.c)
    uint32_t gputime;      // gputime=1: at boot, the ticks of drawing work
    uint32_t wakes;        // wakes=1: at boot, how timed waits end and what short reads cost
    uint32_t mix;          // mix=F, 0 = off: after frame F a long draw, then a file write; turns draw=3d on
    uint32_t pixels;       // pixels=1: at boot, scenes of known covered area (pixels.c, phase 56)
    uint32_t bigdraw;      // bigdraw=1..8, 0 = off: every frame one heavy draw, or 100 (pixels.c); turns draw=3d off
    uint32_t cycles;       // cycles=1: at boot, the ticks of seven loops (cycles.c)
    uint32_t handover;     // handover=1: at boot, the ticks of system calls and round trips (handover.c)
    uint32_t origin;       // origin=F, 0 = off: writes of known kinds on frames F-8..F, a fatal error at F+1 (origin.c)
    uint32_t rewrite;      // rewrite=1: every frame the app writes a small function into its heap and calls it
    uint32_t misses;       // misses=F: in frame F one load runs five times, over 0x000BAD00 the 2nd, 4th and 5th time
    uint32_t hot;          // hot=1: every frame the same work in known functions on two threads (hot.c)
    uint32_t cmdwords;     // cmdwords=1: at boot, a command list of 16 words that jumps after 6 to one of 12 (cmdwords.c)
    uint32_t scroll;       // scroll=N, 0 = off: a scrolling picture, a new one every N frames (scroll.c); draw=3d off
    uint32_t align_at;     // align=F:MODE[+MODE...], 0 = off: from frame F one mode a frame (align.c)
    uint32_t align_count;  // how many modes follow
    uint8_t align_modes[LAZ_ALIGN_MAX];  // align_mode values, in order
    uint32_t ask;          // ask=F, 0 = off: at frame F one svcGetProcessorID and one ptm:u battery request (align.c)
    uint32_t flip;         // flip=K, 0 = off: with draw=3d the top scene changes every K frames, the bottom every 2K
    uint32_t reads;        // reads=N:SIZE, 0 = off: at boot, N reads of SIZE bytes of one SD card file (cardwork.c)
    uint32_t reads_size;   // that SIZE, 0 when reads is 0
    uint32_t starve;       // starve=F, 0 = off: from frame F a thread above the main thread loops for ever (starve.c)
    uint32_t poll;         // poll=1: a thread below the main thread sleeps 0.1 ms over and over (starve.c)
    uint32_t error_count;  // number of bad lines (recorded in error_line)
    uint32_t error_line[LAZ_CONTROL_MAX_LINES + 1];  // 1-based line numbers
} laz_control;

// Set every field to its default.
void control_defaults(laz_control *ctl);

// Parse `len` bytes of `text` (not NUL-terminated) into `ctl`; the defaults are set first.
// Returns the number of bad lines. A bad line (unknown key, bad value, too long, past line 16)
// keeps the default for that line.
uint32_t control_parse(const char *text, uint32_t len, laz_control *ctl);

// The `ctl` of the last control_parse, NULL before the first: hooks.c reads the keys main.c does not hand it.
const laz_control *control_last(void);

// The enabled hook keys of `ctl` as a comma list in fixed order (cheatword,kbd,motion,stereo,mic,home,bp,watch,sys,sys_refuse,sys_allow_at,cube,view,busy,badcall,hang,rooms,load,fast,abort,undef,spin,uploads,irrst,jump,limits,core1,svcinfo,sdtime,gputime,wakes,mix,pixels,bigdraw,cycles,handover,origin,rewrite,misses,kbds,hot,cmdwords,scroll,align,ask,flip) into buf;
// "" when none. Returns the length, or 0 when buf is NULL or cap is too small (buf then holds "" if cap > 0).
uint32_t control_hooks(const laz_control *ctl, char *buf, uint32_t cap);

#endif
