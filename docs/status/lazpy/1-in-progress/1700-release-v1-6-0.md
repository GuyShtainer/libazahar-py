---
id: laz-1700
title: lazpy
order: 1700
kind: phase
page: Release v1.6.0: phase 16 (cameras, NFC tags, local wireless, audio capture, Linux) published on GitHub
hours: phase-17
---
# Phase 17: release v1.6.0

## What it is
Publish phase 16 as v1.6.0 by the v1.5.0 route: the legal audit, the licence credits, a push to GitHub's main, both
lazpy.5 cores built again, staging, fresh clones on the Mac and the PC, the tag, the release, and the checks after it.

## Exit gate
docs/plans/phase-17.md section 1.

## Evidence
- 2026-12-23 14:09 started on Guy's word (asked with the choices push and release / push main only / not yet): "Push and release (Recommended)". The option read: "I run the full legal audit first, add the missing licence credits, push main, then publish the next release. If the audit finds a problem, I stop and ask you."
- 2026-12-23 14:18 plan review (docs/reviews/p17-review.md): go with changes, 1 blocker, 10 should-fix, 8 nits; all taken in plan rev 1. The blocker (fresh clones cannot run the phase 16 live tests) has its own lane, clone16.
- 2026-12-23 14:19 source audit of v1.5.0..f5a3304e (304 commits): SHIPPABLE for the push of main, 0 blockers, 0 risk-accepts, 9 notes. It asks for the push check with the real word list and a fresh key-bytes scan at the pushed commit (both in plan row 3m). The staged files get their own audit (row 11).
- 2026-12-23 14:21 audit notes: 1 and 2 fixed before (OPENSSL.md, plan section 4). 3 fixed: patch 0020 gives arm_dynarmic.h its notice; all 25 patches apply in order to the pinned source with no fuzz and no offset. 4 needs no change: the comment the IP report describes is Azahar's own, in uds_beacon.cpp above the zero key. 7 fixed (`*.so` ignored). 8 left: 31 of the 32 host .c files carry no licence line and `LICENSE` covers them. 5, 6 and 9 go with the docs lane. The auditor reads the diff since f5a3304e before the push.
- 2026-12-23 14:25 docs16 merged: version 1.6.0, release notes, README, STATUS, USING, release_check asks for the bimg and glslang credits (self-test 69/69, red with the phrases out). Its gate: report runs/p17/docs16-report.md, docs_check rc 0; 1437 passed, 23 skipped, 0 failed. At merge the rough wireless speed ratio left USING (audit note 6). Open for the publish commit (P3): README 'staged' lines, STATUS line 3 and the release-core runs, examples/ci/macos.yml, docs/CI.md:56, fetch pins.
- 2026-12-23 14:28 clone16 merged (plan review blocker B1): clone_check takes `--p16-apps DIR` and `--old4-core PATH`, the wireless test starts PowerShell by its full path. Gate: test_clone_check 24 passed; fast 1453 passed, 23 skipped, 0 failed; plants red (runs/p17/clone16-report.md). The Windows side was read, not run: row 9b is its first real run. testapp-tone isn't copied, so the audio live test skips in a clone.
- 2026-12-23 14:32 plan row 3m at b9aff18a: make and mic-gate rc 0; fast suite in three parts 503 + 510 + 445 passed, 18 skipped, 0 failed (runs/p17/fast/); key-bytes scan 5830 blobs, 0 hits.
- 2026-12-23 14:32 delta audit f5a3304e..b9aff18a (runs/reviews/release-legal-audit-v1.6.0-delta.md): SHIPPABLE for the push of main, 0 blockers, 0 risk-accepts, 6 notes. Notes 2 to 6 fixed in the texts (release runs come after publishing, lazpy.3 states load but the folder change was not tested with them, "in preparation" for "staged", rows that ran on the Mac only); note 1 left (project names already public). Key scan and push check run again at the commit that is pushed.
- 2026-12-23 14:35 P1 = e6d9e020 pushed to GitHub's main (e972b7d8..e6d9e020, 263 commits): key scan at that commit 5842 blobs, 0 hits; push check rc 0, no FAIL (runs/p17/push-p1.txt). test-linux and test dispatched on it.
- 2026-12-23 14:37 row 4c started at P1 in .claude/worktrees/rel17 instead of the main checkout (plan change): PC jobs compare the PC's stamp with the main checkout's build-core/build.inputs, and another project has PC runs that a mismatch would move to the Mac. Started before CI was green on P1: this build leaves nothing permanent, and only a fix in core/ would mean building again.
- 2026-12-23 14:49 GitHub's tests on P1: test-windows-live "RESULT: PASS (lavapipe)"; test-windows 1411 passed, 65 skipped, red only because five new clone_check skips were not on the allowed list (same cause as their siblings: no PC venv there); test on macOS with Python 3.10.11: 14 failed, all from tools/untar_checked.py. That is a real defect: `tarfile` got its filters in 3.10.12, we promise 3.10 or newer, and tools/build-core.sh uses the same helper, so a core build stopped there on 3.10.0 to 3.10.11.
- 2026-12-23 14:49 both fixed. The helper sets the same modes itself on a Python with no filters; the pinned source unpacked with macOS's Python 3.9.6 (no filters) and with 3.14 gives the same 20129 members, modes and bytes; new tests/python/test_untar_checked.py. No core input changed, so the Mac core that is building stays valid. The corrected commit replaces e6d9e020 as P1.
- 2026-12-23 14:50 P1 = c97d5047 pushed (e6d9e020..c97d5047): key scan 5852 blobs, 0 hits; push check rc 0, no FAIL (runs/p17/push-p1b.txt). All four test workflows started on it.
- 2026-12-23 14:56 row 4c: the Mac release core is built (14:36 to 14:54, build.exit 0) in .claude/worktrees/rel17/build-core: 2126.2-lazpy.5, sha256 0451569ebd738b3b..., head=e6d9e020. Against the dev core's build.inputs only the sums of patches 0020 and 0025 and the head line differ; nothing in core/ changed since. Mac lock released.
- 2026-12-23 14:56 row 4d: NOTICES.md made again from that build is identical to the committed file (patches 0000 to 0025), so there is nothing to commit. The five small test apps rebuilt with unchanged sums; testapp is unchanged since its last source commit (runs/p17/main/testapps.txt).
- 2026-12-23 14:56 row 5 started on that core: runs/p17/main/gates5.sh, results in runs/p17/main/gates5.sum. The Mac's load is above 60, so a red timing row is run again on a quieter Mac; no bound is loosened.
- 2026-12-23 14:57 row 5, first results: v1.0.0, v1.4.0 and v1.5.0 states load (3 passed); gate_f2 has 2 FAIL lines, both the state time (5.32 and 5.55 s, bound 2.5) at load 87, its gate_c part 0 failed. It runs again on a quiet Mac. The PC brief (docs/briefs/p17-pc.md) and the pin script (runs/p17/pins.py, dry run passed) are ready.
- 2026-12-23 15:08 GitHub's tests on P1: test-windows green (both Pythons), test-windows-live green with "RESULT: PASS (lavapipe)"; test-linux's host job green, its core job still going. The Mac run (test) ended with no test run: GitHub had no Mac runner for 15 minutes ("The job was not acquired by Runner of type hosted"). Started again (run 51336511342).
- 2026-12-23 15:08 the unpack fix on a real Python 3.10.11 (macOS arm64, no tar filters): 32 passed, the unpack and core-build tests.
- 2026-12-23 15:08 row 5, the Mac gates on the release core (14:56 to 15:07, load 55 to 87; runs/p17/main/gates5.sum): old states 3 passed, state paths 4, camera and tags 20, live 3, gate_p16_c 13 passed 0 failed, audio 3, gate_c 28 passed 0 failed, wireless 16, "E2E: 39/40 PASS, 1 SKIP, 0 FAIL" golden equal; the Mac fixture v1.6.0 made (2126.2-lazpy.5, app ba106998) and 4 passed with it. Open: gate_f2's two state times (5.32 and 5.55 s, bound 2.5), all its other lines pass; runs/p17/main/f2-quiet.sh runs it again when the load is under 10.
- 2026-12-23 15:30 row 3m done: all four GitHub runs on P1 c97d5047 are green. test (Mac, Python 3.14 and 3.10): 1467 passed, 22 skipped on each; test-linux: host 1466 passed, 23 skipped, core-live 104 passed, 133 skipped; test-windows green on both Pythons; test-windows-live "RESULT: PASS (lavapipe)".
- 2026-12-23 15:30 rows 4a and 4b started on P1 at 15:28: core-win64 run 51344021098, host-bin run 51344027476.
- 2026-12-23 16:00 rows 4a and 4b done: core-win64 (51344021098) and host-bin (51344027476) green on P1 c97d5047. `gh attestation verify` passes for the DLL (sha256 ffc7e9fd...) and both host zips (Windows 3780dea6..., Mac c6edc53f...), each naming that commit (runs/p17/attest.txt). gate_f2.txt: every line PASS, key windows hits=0; the text "-lazpy.5" is in the DLL. Its build.inputs has the same 25 patch lines as the Mac core; the rest differs by target. The three licence credits (amiitool, bimg, glslang C interface) are in its NOTICES-windows-x64.md.
- 2026-12-23 16:00 row 8, first half: 14 files staged in runs/release/v1.6.0, pins written by runs/p17/pins.py, p16_core off both optional lists, docs/CI.md names the present list. 88 tests that read these files pass; docs_check and the skips self-test pass.
- 2026-12-23 16:00 rows 6 and 7 started: lane pc17 on the PC, base f0f4beec, the attested DLL.
- 2026-12-23 16:11 pins c7a83ae6; the staged files made again from f7705935 (runs/p17/stage.sh, 14 files). The check before a push on f7705935: 21 PASS lines, the only FAIL is the known 37 history hits. f7705935 is a narrow exception in release_check: one exact line of tools/build-core-linux.sh, a list of refused path prefixes, is not a leak (self-test 73/73).
- 2026-12-23 16:11 row 11, the audit of the staged files (opus af8c278f27913ae81, runs/reviews/release-legal-audit-v1.6.0.md): SHIPPABLE, 0 blockers, 0 risk-accepts, 5 notes. It still holds after a restage if only the build-files line of SHA256SUMS moves. For the publish commit (P3): the "in preparation" lines in README and STATUS, the CI example's pin with its sentence in docs/CI.md, and the release cores' runs in STATUS with any row that failed. The tag goes up before the draft is made public.
- 2026-12-23 16:11 rows 6 and 7 on the PC (lane pc17, attested DLL ffc7e9fd): "test-host: 308441 checks, 0 failed"; clone_check and unpack tests 34 passed, 3 skipped. Every release row passed on its first try: old states 3, "gate_p16_c: 13 passed, 0 failed", camera 11, tags 8 + 1 skip, live 3, state paths 4, wireless 5, "E2E: 39/40 PASS, 1 SKIP, 0 FAIL" golden equal, PC fixture v1.6.0 made (win32, 2126.2-lazpy.5, app ba106998) and 4 passed with it. The runner simulation is still running.
- 2026-12-23 16:11 row 9 started from f7705935: the Mac clone and its runner simulation since 16:07 (runs/p17/clone/mac.sh); the PC clone is queued on the PC lock (runs/p17/pc9b/clone.sh, output runs/p17/clone/pc.out). Both three-copy pool tests are left out there, because the PC takes two copies at most; they run in the Mac clone.

## Pointers
- Plan: docs/plans/phase-17.md (the differences), docs/plans/phase-14.md section 4 (the steps)
- Last release: docs/status/lazpy/5-done/1400-release-v1-5-0.md. Licence credits: item laz-1660.

## Lessons and notes
- The yes does not cover switching the PC's shared install to the release build. Ask first.
