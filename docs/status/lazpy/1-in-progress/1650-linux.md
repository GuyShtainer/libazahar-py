---
id: laz-1650
title: lazpy
order: 1650
kind: step
parent: laz-1600
page: Linux support
hours: -
---
# Linux port

## What it is
The host, the core and the Python layer build and run on x86-64 Linux, proven in GitHub's CI (no WSL on the PC).

## Exit gate
Set by the plan.

## Evidence
none yet
- 2026-12-22 11:46 the plan is approved and lane L1 is building from b95c58c (brief `docs/briefs/p16-l1.md`).
- 2026-12-22 12:47 L1 merged (tip ee02eed): the host library, CLI and Python layer have a Linux half (Makefile, SHA-256 of our own, /proc and flock paths). On the Mac the merged tree is green: test-host 309623 checks, pytest 1213 passed 18 skipped, skips_check 0 problems; the macOS build commands are the same as v1.5.0 (test programs left out; a planted -O1 shows as different). Not proven: no Linux machine has built it yet, lane L4 is the first.
- 2026-12-22 15:44 lane L4 is held: the Mac's swap had under 1 GB left of 23.5 and other projects' virtual machines run; a third one would slow every session.
- 2026-12-22 22:34 lane l3 part one merged: tools/build-core-linux.sh, test-linux.yml, two skip lists, fetch.sh on Linux. Mac checks: 25 patches 0 rejects on the real tarball, 17 script tests passed again on the merged tree, skips_check self-test 26/26; the lane's fast suite 1429 passed, 19 skipped, 0 list problems. At the merge test-windows.yml got a tags filter, because its new branch filter alone would have stopped runs on tag pushes. Nothing Linux has compiled or run: P5, P6 and L4 are open, README and STATUS keep saying Linux is not supported, and the linux-ci push trigger stays until the first green run. docs/USING.md's line that a Linux worker ends only between batches does not match _worker.py (it watches the caller by pidfd or getppid): settle it with a live run.
- 2026-12-23 10:12 Guy: up to 5 pushes to `linux-ci` granted, after the Mac and PC checks (item 1600 has his words).
- 2026-12-23 11:24 before push 1 to `linux-ci`: the legal audit of origin/main..4bc88af (228 commits, 963 file versions; opus, afb7eee393e92a2d9) says SHIPPABLE for the push: 0 blockers, 0 accepted risks, 7 notes; report runs/reviews/release-legal-audit-linux-ci.md. Nothing of laz-1660 is due at this push. For the release: name the credits in its notes, and read the Windows notices file that CI writes. Key-byte history scan (release check 13): "5688 blobs, 0 hits". Privacy check: 0 findings on 228 commits.
- 2026-12-23 11:35 PUSH 1 of 5 to `linux-ci`: 1e355c6 (230 commits; runs/p16/l3/push-1.txt no FAIL; main untouched). Before it, on this commit on the PC: `make check` rc 0, C tests 0 failed, 40 exports equal, fast suite 1408 passed, 0 failed, 45 skipped, all allowed (17 more than on 2026-12-22: the Linux build script's own tests). Run: test-linux 51299426816.
- 2026-12-23 11:44 push 1's run (51299426816, 11:35 to 11:36) is red at `make check`: host/statemeta.c gives `int64_t *` to a `long long *`; on Linux int64_t is a long, on macOS and Windows a long long, so neither showed it. Job core-live did not start. Fixed: `parse_int` stores an int64_t. Found before push 2: two `(void)write(...)` in host/env.c and host/log.c, which Ubuntu's gcc (fortify on) warns about even with the cast, and only in a full compile, not in the `-fsyntax-only` pass; they are an `if` now. The whole Linux host and all its C test programs now compile and link on the Mac: `runs/p16/l3/xlinux.sh` (zig 0.17.1's clang, glibc 2.39 headers; red on the pushed statemeta.c with the same three errors; nothing can run there; its one "failed to rename" error is zig's own on `-fsyntax-only`). Mac: `make check` rc 0, host tests 309651, 7, 63, 65, 80 checks, 0 failed. Workflow, for the trial only: core-live no longer waits for job host, host may take 30 minutes.
- 2026-12-23 11:50 PUSH 2 of 5 to `linux-ci`: cee88f0 (233 commits; runs/p16/l3/push-2.txt no FAIL; main untouched). Before it, on this commit: Mac fast suite 465 + 429 + 541 = 1435 passed, 0 failed, 18 skipped, `make check` rc 0, key-byte history scan 5710 blobs, 0 hits; on the PC `make check` rc 0, C tests 0 failed, 40 exports equal (the PC's fast suite was run on 1e355c6, not again). Run 51302251450, both jobs at the same time.
- 2026-12-23 11:59 run 51302251450, job host (over 11:55, red; core-live still runs): the host builds with Ubuntu's gcc and all C tests pass (308447, 7, 63, 65, 80 checks, 0 failed); fast suite 1423 passed, 7 failed, 23 skipped, each skip on the linux list by its message (the check step did not run: it was skipped after the red step, now it always runs). Log runs/p16/l3/run-2-job-158479991001.log. The 7: (a) 5 in test_clone_check: tools/clone_check.sh knew only macOS's Python folder; Linux takes the python3 on PATH, 3.10 or newer. (b) test_parent_death mid-batch: the tests' stand-in worker started the parent watch on macOS only; the real worker already has it on Linux. (c) test_live_teardown: `ps -axo pid=,command=` did not show the booting holder. Cause NOT found (the source of Ubuntu's ps reads that form right); Linux now reads /proc, and the test says so if it finds nothing. Also: the CPU time helper reads /proc/<pid>/stat on Linux, whose ps has whole seconds. Fixed on the Mac: 49 passed, 5 skipped in the four files; not yet run on Linux.
- 2026-12-23 12:14 run 51302251450, job core-live (over 12:09, red after 19 min; log runs/p16/l3/run-2.log): OpenSSL, the patched tree and the core build and link on Linux, 1189 of 1189 steps in about 17 min. Then our own check of the finished file refused it: 23 lazpy_ names, 21 wanted. The two extra are the extern "C" variables lazpy_home_on and lazpy_exact_inputs_flag of patches 0016 and 0017, which the export lists of macOS and Windows hide; Linux has no list. The check now leaves out those two by name and refuses any other. It also runs all its checks and names every refusal, instead of stopping at the first. The later steps (key search, lavapipe, the emulator tests) have not run on Linux yet. Script tests: 19 passed on the Mac.
- 2026-12-23 12:25 PUSH 3 of 5 to `linux-ci`: 4c4726a (238 commits; runs/p16/l3/push-3.txt no FAIL; main untouched). Before it, on this commit: Linux compile check on the Mac rc 0; Mac fast suite 465 + 433 + 543 = 1441 passed, 0 failed, 19 skipped, `make check` rc 0, key-byte history scan 5742 blobs, 0 hits; PC `make check` rc 0, C tests 0 failed, fast suite 1411 passed, 49 skipped, all allowed. The changes since the legal audit (4bc88af) were read by the main loop. Run 51308889919, both jobs at the same time.
- 2026-12-23 12:49 run 51308889919 (push 3, over 12:48; log runs/p16/l3/run-3.log): THE EMULATOR RUNS ON LINUX. Job host green: C tests 0 failed, fast suite 1437 passed, 23 skipped, all allowed; so the fixes for push 2's 7 failures hold on Linux. Job core-live: core built and accepted in under 13 min, key search 24 windows, 0 hits; doctor boots 60 frames on llvmpipe (LLVM 20.1.2), core 2126.2-lazpy.5; slow tests 104 passed, 0 failed, 133 skipped in 584 s. The job is red for one skip that was not on the linuxlive list: test_split_batches_join_and_repeat needs the tone app (devkitARM), like its two listed neighbours; it was added on 2026-12-22 and no list got it. winlive and w7 had the same gap. All three lists now have one row for the file that matches only the tone app's message; proven on a sample (three tone skips pass, another reason is refused). `needs: host` is back in core-live, so push 4 tries the final form. Not covered on Linux: camera, tags, wireless, probe and source-built app tests (no devkitARM there), two copies at once (test_pool_live is left out), stencil read-back.
- 2026-12-23 12:58 PUSH 4 of 5 to `linux-ci`: a78e0f4 (241 commits; runs/p16/l3/push-4.txt no FAIL; main untouched). Before it, on this commit: Linux compile check on the Mac rc 0; Mac fast suite 465 + 433 + 544 = 1442 passed, 0 failed, 18 skipped, `make check` rc 0, key-byte history scan 5756 blobs, 0 hits; PC `make check` rc 0, C tests 0 failed, fast suite 1411 passed, 49 skipped, all allowed. Run 51315275949, core-live after host.

## Pointers
- Plan section: none yet (the phase 16 plan comes after the facts)
- Brief: `docs/briefs/p16-facts.md`
- Review: none yet
- Facts: `docs/reviews/p16-lin-report.md`; legal consult: `docs/reviews/p16-ip-report.md`

## Lessons and notes
Read this part only when you work on this item. Blockers, numbers and Guy's words go here verbatim.
- 2026-12-22 11:03 legal consult (`docs/reviews/p16-ip-report.md`): fine with conditions for a release file: build without the key data, ship no system libraries, notices from the real link map, and upload
  no CI artifact that has not passed the gates. A release still needs Guy's word and the release audit.
- 2026-12-22 11:03 facts lane: about 350 to 450 lines for build-from-source plus two CI workflows; a release file adds 100 to 150 lines of tooling. The core's
  own patches applied cleanly on Linux before. The old Linux port is not in this repo: redo about 13 edits from the notes the report names.
  Azahar's own Linux recipe is gcc-12 with LTO off. Runs without a GPU on lavapipe. A worker outlives a dead parent until its batch ends (no kqueue): fix it in the port.
- Recommended there: source only first. A release file needs Guy's own yes.
- 2026-12-22 11:21 plan section: `docs/plans/phase-16-b.md` 5 (no core patch; host and fast tests in a local container first, then CI, which needs Guy's push grant). Not reviewed yet.
- 2026-12-22 21:58 L4 waits for memory on the Mac (0.6 GB of swap free, 4 needed), so lane l3 starts first with the parts that need no virtual machine (docs/briefs/p16-l3.md, part one).
