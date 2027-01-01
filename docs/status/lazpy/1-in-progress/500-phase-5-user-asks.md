---
id: laz-500
title: lazpy
order: 500
kind: phase
page: Asks from the projects that use it (Gen3D, 3DPlatinum)
hours: phase-5
---
# Phase 5: asks from the projects that use libazahar-py

## What it is
Since 2026-11-13 Gen3D and 3DPlatinum use only libazahar-py for their automated emulator runs (Guy: "they can and
need to use only it"). Their asks land here as steps, each with its repro, tests and docs. Work that changes the core
goes on a branch and merges after v0.1.0 is tagged, unless Guy rules otherwise.

## Exit gate
Open-ended: each step has its own gate; the phase closes when Guy closes it.

## Evidence
none yet

## Pointers
- Steps: `docs/status/lazpy/5-done/510-step-k-core-rev-2.md`, `docs/status/lazpy/5-done/520-step-l-stencil-readback.md`

## Lessons and notes
Read this part only when you work on this item. Blockers, numbers and Guy's words go here verbatim.
- 2026-11-13 09:40, 3DPlatinum (3ds-toolkit-f4), verbatim asks: "A4 (wanted): expose the 3DS tick seed
  `init_ticks_override` as a core option. Why: the sibling project's old windowed profile pins init_ticks_type=1 (Fixed) and
  init_ticks_override=1000 ...; our core leaves the override at 0 (core/patches/0002-lazpy-options.patch:136), so the
  guest's tick counter starts from another value and count lines may differ. Repro: boot 3DP.3dsx with
  citra_init_ticks_type=Fixed on both routes and compare the hwlog count lines. ... We may also ask about lle_applets
  later" and "A1 (low priority): read pc, lr and sp of each guest thread between batches on our core, to replace a
  gdb-based debug aid (the sibling project's tools/emu/boot/where.py halts and reads each thread over gdb). Repro: boot 3DP.3dsx on
  an empty SD for 600 frames, then compare with what where.py gets on the windowed route."
- 2026-11-13 09:32, 3DPlatinum: its sound lane will need an audio route (audio output is not built); an ask with a
  repro follows when that lane nears.
- 2026-11-13 13:47, the PC worker session (3ds-toolkit-11) asked whether we accept a Linux port in principle: about 200
  lines in `#ifdef __linux__` / `sys.platform` branches, the Mac build unchanged, plus `LAZ_VK_DEVICE` and a bare
  `libvulkan.so.1` loader name. The plan is in the toolkit's docs/pc-worker/GPU-PLAN-v2.md section 2.1. Answered yes,
  on conditions: it merges after v1.0.0 as 1.1.0, rebased only after our push; its core uses core/PIN-nokeys; the
  Darwin Makefile block stays verbatim; device choice unchanged on a one-GPU Mac; `DEFAULT_CAP` stays (the PC sets
  `LAZ_MAX_INSTANCES`); no core/ or build-core.sh change on main before v1.0.0; no Linux release asset without
  Guy and the legal audit; our own review and Mac gates before the merge; USING.md wording is ours.
- 2026-11-13 14:12, the PC worker's reply: the 8 conditions are binding in its final plan (toolkit
  docs/pc-worker/GPU-PLAN-v3.md section 8). No GPU-preference logic, only an index override (unset = the first
  device, as today). Its texts for us, verbatim, for the 1.1.0 merge:
  1. USING section 15 row: `| LAZ_VK_DEVICE | which Vulkan device the host uses: its index in the loader's list,
     from 0 | unset: the first device (as before) | host |`. Same name in tests/python's env list. Out of range or
     not a number = AZH_E_VULKAN at boot, message "LAZ_VK_DEVICE=<v>: <n> devices".
  2. CI: a second job `fast-linux`, runs-on ubuntu-24.04, same matrix, `sudo apt-get install -y zlib1g-dev
     libssl-dev`, then the same steps as `fast` minus `make check` (Darwin-only); its name says it runs no emulator.
  It waits for our "v1.0.0 is out" before any rebase; the bundle, its reviewed handover note and logs come after.
- 2026-11-13 19:20, the PC worker (3ds-toolkit-11), told of the G8d rewrite, verbatim: "noted. Nothing will be pushed
  or merged from the old history. I'll rebase port-linux onto the new main (via docs/commit-map-g8d.tsv) when you
  say v1.0.0 is tagged, and re-run the Mac no-regression check then."
- 2026-11-13 21:28, the PC worker (3ds-toolkit-11): Guy chose (20:07) to plan a native-Windows port (toolkit
  docs/pc-worker/NATIVE-PLAN-v2.md, in review). It runs the same model as port-linux: Windows code only under _WIN32
  and host/plat/, Darwin blocks verbatim, DEFAULT_CAP unchanged, handed to us as a branch, nothing published. Its
  questions and our answers, in short: (1) 0537394 is not yet the v1.0.0 commit (the push is held). Cut on it; no
  change under host/, python/, core/, tools/, tests/, testapp/, examples/, Makefile, pyproject.toml or .github/ until
  the tag. (2) A private DLL on Guy's PC before our review: yes, if it is built from PIN-nokeys with our patches
  unchanged, keyblob_findings is empty, and its sha256 is recorded; it is never copied off his PC. (3) A slot lock as
  an exclusive Windows handle inherited by the worker: yes, if it is inherited only into that worker, kept from the
  worker's children and not held by the parent, and a hard-kill test gets the slot back. (4) O_BINARY at the 8 sites,
  0 by default in one plat header, with a grep check. (5) TerminateProcess after the close reply is written, exit
  code 0: yes. (6) A build-only Windows CI job in its own file, non-blocking: yes. LAZ_VK_DEVICE: yes, if the default
  stays the first device, a value that matches nothing fails with a clear error, the chosen device is reported, and
  USING documents it.
- 2026-11-13 22:42, the PC worker: native-Windows phase A started on Guy's go (toolkit docs/pc-worker/NATIVE-PLAN-v3.md,
  49e673a). port-linux and port-win are cut on 0537394 in its own PC clone; nothing lands here. The DLL is built from
  the nokeys source with our patches unchanged and checked by a PE twin of keyblob_findings. Its sha256, and the
  earlier probe azhost.exe's, are recorded as "unreviewed private build, Guy's PC only". Our host/ and python/
  changes come in phase B, only if Gen3D's speed test passes. At handover, review the PE twin against
  keyblob_findings.
- 2026-11-14 00:15, the PC worker, port-win B1 (LAZ_VK_DEVICE) done. Its question: the device is reported in host.log
  (always) and on stderr (when the variable decided), not as a summary key, since the summary keys and azh_stats are
  frozen. Our answer: accepted, with no device= key for now (USING:70 would allow one before msg=; a minor release
  can add it). Also print the stderr line when the variable is unset and more than one device exists. The USING row
  gets "a value of digits only is always an index". azhost_main.c's strtol needs no change: every range is at most
  2000000000, inside a 32-bit long. The input.c strtoll fix needs a -2147483648 test. tools/check-obinary.sh (9
  O_BINARY sites, hostmap.c the ninth) needs map lines and a call from make check at handover.
- 2026-12-25 01:43 Still open: the phase takes asks as they come and closes only when Guy closes it. The one ask being worked on is laz-2510 (a TCP connect repeated on Windows, from the native Gen-5 port).
- 2026-12-27 15:40 Still open: the phase takes asks as they come and closes only when Guy closes it; no work on it is planned now.
- 2026-12-29 13:25 Still open: takes asks as they come. Three wishes for a version after 1.15.0: `screens()` into a buffer of the caller, a paced run loop without a log line per `run()`, closing one of two programs.
- 2026-12-29 21:22 A new ask from a peer project, wanted by Guy, to do after 1.15.0: why the emulator's Old 3DS crashed where a real one runs, and a list of what "Old 3DS" still lacks. All of it: runs/p51/ask-old3ds.md.
- 2026-12-30 17:23 Two asks from a user project: (1) answered outside this repo; (2) the GPU's load per frame in `speed` (pixels filled with overdraw, texture changes, command words): given to the planner of laz-5800 and laz-5900.
- 2026-12-30 17:28 Guy approved both asks. Ask 2 (GPU load per frame) is planned by the planner of laz-5800 as a part of its own and then built.
- 2026-12-30 17:57 Ask 1 is closed. Ask 2 (GPU load) has its plan and review; the plan is being corrected.
- 2026-12-30 18:35 Ask 2, first half built (58-g, 09e7916b): `speed` shows texture changes per frame; our test app gives 14 by hand and by run on both systems, 8 planted faults red. Report runs/p58/report-g.md. Words and pixels wait for lazpy.14.
- 2026-12-30 19:11 Three asks of a user project's session, approved by Guy:
  1 and 2, `busy` and `Emulator.record` are missing in its PC copy (1.5.0 or older): after 1.16.0 is public, put a copy of
  1.16.0 in a new folder C:/lazpy/deploy-1.16.0 (the old ones and STAMP.json stay) and send that session the path.
  3, an Emulator that waits for a slot says nothing for up to 3600 s: branch 60-b (worktree 60-b, from 58-g 09e7916b),
  `python/libazahar/_slots.py` `acquire` and `acquire_many`: after 5 s one stderr line, then one each minute: how long, the
  cap, who holds the slots (pid from a small file beside each lock; a missing or old file = "unknown"), and when all are held
  by this very process say so plainly. A test in tests/python/test_slots.py that is red before; USING.md section on slots.
- 2026-12-30 19:12 Ask 3 is built: branch 60-b at 202bf2f3 (one line on stderr after 5 s, then each minute, with the processes that last took the slots). Mac: slot tests 15 passed, its users 132 passed; the new test is red without the change. PC: the slot tests pass but for `test_speed_rule_cap_rule`, whose helper was not in the small package sent there; the full suite runs at the join with 58-g and 60-a.
- 2026-12-30 22:45 C:/lazpy/deploy-1.16.0 is on the PC (57 MB, from the tested install; core, azhost.exe and libazhost.dll equal the published files; imports as 1.16.0, ABI 15); a user project's session has the path. No emulator was started from that folder.
- 2027-01-01 00:21 Clean-up round 2: 35.80 to 26.88 GB (limit 30). Gone: worktrees 57-j, 60-x, 53-l2 (branches kept) and the unpacked core sources and objects of p30, p54, p55, p57, p58, p60. Built cores are in runs/p60/kept-cores, edits in runs/p60/kept-diffs. The old release folders of p51, p53, p54 are only 1.8 GB, partly unique and not compared with GitHub: they stay while the project is under its limit.
- 2027-01-01 18:38 Clean-up round 3 (runs/p67/clean/report.md): 35.14 to 22.72 GB (limit 30). Gone: worktrees 61-k2, 63-w, 64-k, 64-l, rel61 (branches kept), runs/p63/sim, runs/p61/sim; in p51, p53, p54, p56 and p61 the clones, PC payloads, Mac builds, raw gate data, and release files equal to the public ones by SHA-256. Kept: 0.75 GB that matches nothing public (runs/p54/rel/old-938d7b28, runs/p51/ci).
