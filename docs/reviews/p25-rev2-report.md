# Phase 25, rev 2 and lane briefs: what was done with each finding (laz-2500, 2026-12-24)
Reading only: no build, no emulator, no test of the design was run. Files: `docs/plans/phase-25.md` (rev 2), `docs/briefs/p25-lanes.md`.

## Findings
- B1 followed: `core/EXPORTS` + `tools/core_exports.py`; all build scripts, both gates, `release_check.py` and one more reader (`tests/gate_f2_pe.py`) take names from it; PC dev build right after the join; Linux sentence corrected.
- B2 followed: 0030 lists colour and depth targets (hook in `GetFramebufferSurfaces`); two viewport words added, since a buffer can be larger than the scene; phase 26 line rewritten.
- B3 followed: 40-word voice row and 16-word texture row written out. `adpcm_ps`/`adpcm_yn` are not kept for the current buffer (only in the queued `Buffer`, `source.h:81-99`); the decoder's yn1/yn2 go in instead and the plan says so.
- B4 followed, except one bullet. Followed: ACCEPT with the lid open sends nothing; `ReplySleepNotificationComplete` with the lid open sends `SleepAwake`; unread `SleepAwake` is not replaced; one pure function with a table test.
  **Not followed:** "an unread SleepQuery or SleepAccepted at opening becomes SleepCancelledByOpen". libctru `apt.c:577-580` only clears FLAG_SHOULDSLEEP on it; `apt.c:591-603` (wake) clears it, signals the sleeper and wakes the sound driver. With two accepts in one closing (the review's own order 2) the app may already sleep while the second message is unread: Cancelled would leave it asleep. So `SleepAwake` always.
  Added: a message read while the lid is closed is followed by a `SleepQuery` if the slot is empty, so that a closing that found the slot full is not lost.
- S1 followed: `old5_core`; lane A's first step keeps the lazpy.5 core. L6 swaps lazpy.2 for lazpy.5, so no added boots (the lazpy.2 crossing is no longer run there).
- S2 followed: `sys_allow_at=N`, second fault `accept`.
- S3 followed: hook at the :555 overload and before the new-cube test; L5 compares the whole list.
- S4 followed, simpler: the shared page is the only store, PTM always reads it.
- S5 followed for lid, POWER and sleep messages. HOME keeps going to the active slot, as today, so nothing changes when the controls are unused.
- S6 followed: hook pointers in 0026, drop table for the four may-drop parts. The fault patch is gone: each part's patch carries its own fault line, compiled to `false`.
- S7 followed (-5 and its sentence). S8 followed (module fixture, one function per part, cheat file). S9 followed (end of L4).
- S10 followed: `pins.h` to F, P2 to the main session, 0026 writes the "Modified by" lines.
- S11 followed. S12 followed.
- N1 followed. N2 half: no `hid.cpp` edit; **no re-send after an option change**, because options cannot change while running: `host/api.c:420-424` refuses it after boot and `host/env.c:187-189` always tells the core "no change". N3 to N7 followed.
- Cuts 0033, 0036, 0037, 0039: one line each in the plan. Order kept: 0038, 0035, 0034, 0040.
- 0036's host step (H4): not an add and a remove but one remove of an unlisted address. `lazpy_debug.cpp:236-261` clears every core's code for each operation; the user's breakpoints stay and no list place is needed. Only for writes into the program's code. Proof in L1's boot.

## Not checked
The glob and the link; `-fsyntax-only` with the build tree's flags; the Windows list; states both ways; the moment of libctru's second accept; the list being equal at N and N+5; the code clearing by an unlisted address; the cost of the hooks; whether the app's cube quad needs more than one small texture unit set-up.

## For the main session
- Storage rows: `/tmp/libazahar-py-p25-rev2-report.md`, later `runs/p25/`, the lane worktrees and reports.
- Items for 4-not-started: 0033, 0036 (core version, only if the host step fails), 0037, 0039.
- The PC's lazpy.5 core must be kept before the first PC build of this phase.
