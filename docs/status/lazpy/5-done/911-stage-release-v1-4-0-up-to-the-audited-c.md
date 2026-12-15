---
id: laz-911
title: lazpy
order: 911
kind: step
parent: laz-900
page: Phase 9: stage release v1.4.0 up to the audited candidate
hours: -
---
# Phase 9: stage release v1.4.0 up to the audited candidate

## What it is
Section 6's list in order: version and docs, fixtures on both machines, the candidate with push P2 for host-bin, fresh-clone runs on both machines, the pre-push release check, the Gen3D and 3DP runs, the legal audit, then stop.

## Exit gate
`release_check.py --pre-push` PASS (check 13 PASS on the Mac); both fresh-clone runs pass; the audit says shippable. Plan: `docs/plans/phase-9.md:180`.

## Evidence
- 2026-12-03 04:11 started: 911.1 (version 1.4.0 and the release docs) dispatched in lane rel14docs from 9754c0a, brief `docs/briefs/911-docs.md`; 911.2's PC half and 911.3 wait for P1.
- 2026-12-03 04:14 911.1 merged a8ceecd (lane rel14docs 49f04ba..046170c): version 1.4.0, `docs/release-notes/v1.4.0.md`, README and STATUS (staged, not published); docs_check rc 0; release_check self-test 66 of 66; fast suite on main after merge 450 passed, 10 skipped. Report `/tmp/libazahar-py-rel14docs-report.md`. 912 follow-ups: CI.md and `examples/ci/macos.yml:27` to v1.4.0 at publish; STATUS's pending claims and head after publish.
- 2026-12-03 04:15 911.2 Mac half: on the Mac release core (sha a9eed52e...), v1.0.0's fixture loads (1 passed); the v1.4.0 fixture made (`tools/mkfixture.py v1.4.0`: core 2126.2-lazpy.3, app ba106998..., 600 frames); both load (2 passed). Script and lines: `runs/p9/911/mac-fixtures.sh`, `mac-fixtures.txt`. The PC half waits for the attested DLL (P1).
- 2026-12-03 08:48 911.2's PC half: both release fixtures (v1.0.0 and v1.4.0) load on the attested Windows DLL in PC G (pass, 1.3 s and 1.5 s; 909 Evidence).
- 2026-12-03 08:50 911.3 part 1: `tools/mkrelease.sh --inherit v1.0.0 --win-artifact runs/p9/909b/attested --out runs/release/v1.4.0` rc 0 in 31 s (runs/p9/911/mkrelease-1.log): 12 assets, both lazpy.3 core zips, SHA256SUMS f45dbc1c... Push check on origin/p9..50047bc (runs/p9/push-3.txt) parts 1, 3, 4, 5 PASS; check 13 2647 blobs 0 hits; part 6 = PC G 08:47 on the same code. P2: p9 f702d3e..50047bc; host-bin.yml run 47053076455 dispatched; test-windows 47053076277 on p9.
- 2026-12-03 08:58 911.3 part 2: host-bin run 47053076455 green (and test-windows 47053076277 on p9); both host zips attested, SOURCE.md names 50047bc, the Windows one lists 7 MSYS2 packages (845 N6 proven). Restaged with --host-artifact-win/-mac (runs/p9/911/mkrelease-2.log): 14 assets, SHA256SUMS 0927dc71...; only SOURCE.md and the two host zips differ from stage 1. release_check in inherit mode (`--inherit v1.0.0 --gate-f2 runs/p9/909b/attested/gate_f2.txt --skip-pins`, needles on stdin; runs/p9/911/relcheck-4.log): all PASS but 12, after one fix: the v1.4.0 notes had extended a sentence check 16 wants word for word (split in two). Check 12 in a clean bundle clone of main and tags (relcheck-5.log): refs clean; history needles 37 hits, all the Mac user name in old plan docs public since v1.0.0, the same 37 as v1.2.0 and v1.3.0 (830 notes), no new line.
- 2026-12-03 08:59 pins: tools/fetch.sh's four TBD pins set from the staged SHA256SUMS (both lazpy.3 core zips bcf4c683... / 5c90d56b..., both host zips 7017b941... / c380ff68...); the core zips are byte-identical across restages.
- 2026-12-03 09:12 911.4 first runs (bundle 56d9147): PC 537 passed, 19 skipped, 17 errors, Mac 28+6 errors and test_state_boot
  2.88 s / 2.60 s over 2.5 s (load ~40). Every error is a phase-9 prerequisite a release does not ship: 14 need
  build/testapp-probe.3dsx, 3 (Mac 6) a lazpy.2 old core (LAZ_CORE_OLD); under LAZ_REQUIRE_EMULATOR=1 they fail by
  design. Named deviation: clone_check.sh gains --old-core PATH (LAZ_CORE_OLD in cenv) and --probe-app DIR (copies
  testapp-probe.3dsx and .elf into the clone's build/), like --stock-core and --fixture. Logs runs/p9/911/clone/.
- 2026-12-03 09:34 911.4 PC PASSED (Windows 10, bundle of 6067c1a, candidate restaged there, SHA256SUMS d268142f...):
  clone_check rc 0, 559 passed, 14 skipped, skips_check --list w7 0 problems, clone ok 566 s (runs/p9/911/clone/
  pc-clone5.log). Run 4 (no --stock-core) had 4 stock-core skips the list refuses; the PC's stock core is
  C:/lazpy/probe/azahar_libretro.dll. mkfixture v1.4.0 in the clone rc 0: win32, core 2126.2-lazpy.3 cf1319aa...,
  app ba106998..., 600 frames (copy runs/p9/911/fixture-win/v1.4.0).
- 2026-12-03 09:40 911.4 Mac run 2 (6067c1a, load 53-65, another session's VM at ~280 % CPU): 548 passed, 23 skipped,
  2 failed, both time bounds: test_state_boot 5.01 s (2.5 s) and test_sigsegv_raises_host_crashed_fast kill-to-raise
  1.02 s (1.0 s); the old core and probe app options worked (0 errors). clone_check's TIMED now names the crash test
  too (a -E pattern). A quiet Mac rerun (load under ~10) is still needed.
- 2026-12-03 09:40 911.5: release_check --inherit v1.0.0 --gate-f2 runs/p9/909b/attested/gate_f2.txt --pre-push (needles on
  stdin) on the candidate restaged at bd72e3b (SHA256SUMS d883b85a...), from a bundle clone of main with origin removed,
  the main checkout's build-core/ and dl/ linked in, `fetch.sh --headers` + `make` for the host binaries check 16
  reads, and the no-reply identity in the clone's config: 21 PASS, check 13 PASS (2645 blobs, 0 hits), FAIL only 12 =
  the 37 history-only path hits accepted since v1.2.0 (runs/p9/911/relcheck-7.log). Found: a missing
  dl/openssl-src tarball is a traceback in openssl_findings, not a FAIL row (run 6).
- 2026-12-03 09:46 911.6 started on Guy's word ("Yes, message them (Recommended)", asked whether to message Gen3D and 3DP
  directly for one normal job each on the candidate). Toolkit deploy_win.py gains DRY=1 (build and verify a
  deploy-win folder; no runner upload, no STAMP write) for the candidate's opt-in folder.
- 2026-12-03 09:48 911.6 opt-in PC folders built (toolkit 269c407 deploy_win DRY=1, 2d1476c deploy_py INPUTS=): C:\lazpy\
  deploy-win-7e660cc307 (attested DLL cf1319aa... + host-bin zip's azhost.exe/libazhost.dll) and deploy-py-0bc0268abc
  (PC clone 6067c1a, core from that folder, inputs = the attested build.inputs; lazfp Mac = PC 504f8ab23118); STAMP and
  runner untouched. A first try with the live STAMP's core inputs gave a different fp (folder removed). 3DP asked for one
  job (LAZPY_DEPLOY / job.json deploy); no Gen3D session is running (3DP passes it on if one appears).
- 2026-12-03 09:51 911.7 release-legal-audit (opus, abdb1ec22c9104dd1) on candidate 19bae47 and the staged copy: SHIPPABLE, no
  blocker (recorded 09:57). Should-fix S1 (the notes and STATUS say nothing of the 08:03 history rewrite; the v1.4.0 macOS core's
  build.inputs and SOURCE.md name pre-rewrite bdc622c = 9a6c196 now) and S2 (notes and STATUS still said "not yet run"
  for PC runs that have passed); fixed: docs/commit-map-g9.tsv (306 pairs, tags v1.1.0-v1.3.0 checked), a
  "History rewritten" section in the notes, a STATUS line, the run results in the notes and STATUS, README's no-compiler
  sentence tied to v1.3.0 (fixed by 09:57). Notes N1-N7 in the report (runs/reviews/release-legal-audit-v1.4.0.md, private); check 13: 0 hits.
- 2026-12-03 09:57 911.6 3DP: one normal job (emu-boot-title-menu) on the opt-in folders deploy-py-0bc0268abc /
  deploy-win-7e660cc307: PASS (DETERMINISM all 167 CPU count lines identical + PICA delta 0, ENGINE GATE PASS 13.505
  ms/frame <= 15.6, TIMING GATE PASS 15.0 ms/frame <= 24). Gen3D: no session running, not asked. 3DP's note: boot
  jobs refuse a deploy-py-* name (a deploy-win-* name is needed), as designed.
- 2026-12-03 09:56 audit note N1 done: docs/reviews/p9-legal-patches.md drops the sibling-name list, the private KB pointers, and
  the exploit framing (now "a debugger-class observer: it gates and decrypts nothing"). N2 (ask GitHub Support to purge
  the pre-rewrite commits, outward-facing) goes to Guy; N4 (the macOS host binaries are not run after signing in
  host-bin.yml) and N5 (two never-commit name patterns) stay as notes; the KB entries the audit proposed go in at /learn.
- 2026-12-03 09:59 trial pre-push check on 188acba (fresh clone, runs/p9/911/pre2.sh, needles on stdin): 21 PASS, FAIL 12 = the same
  37 accepted history hits, check 13 0 hits in 2667 blobs. Its build.inputs note and the staged SOURCE.md's commit-map
  line named only the g8 maps; both now name docs/commit-map-g9.tsv too (also the map index), which covers the audit's
  optional S1 sentence in SOURCE.md. Self-test 66 of 66. Restage after this commit; sums changed only in the build-files
  archive (it embeds the commit).
- 2026-12-03 10:01 the macOS core zip holds that SOURCE.md, so its sha256 moved (bcf4c683... -> 6092d50c...; the dylib inside is
  unchanged, and the line names the build commit, not HEAD, so it stays fixed now). tools/fetch.sh's LAZPY_CORE_SHA
  moved with it. Restaged after this commit.
- 2026-12-03 10:04 911.8: restaged from 07f5df9 (runs/release/v1.4.0, 14 files, SHA256SUMS sha256 8f76beac...; pins PASS, the
  macOS core zip held 6092d50c... across the restage). Stopped and reported to Guy; 912 waits for his word. The Mac
  quiet rerun (state boot, the Mac fresh clone) still waits for the load (59 at 10:03).
- 2026-12-15 18:39 911.4 Mac PASSED (quiet-rerun recipe fixed: the 12-03 bundle of 9e5aac2 pinned the pre-restage macOS zip bcf4c683.., the restaged asset is 6092d50c..; the clone now comes from a bundle of the published tag v1.4.0, 24c47b2): clone_check rc 0, 550 passed, 23 skipped, clone ok 373 s, load 50 at start (runs/p9/911/clone/mac.out, mac/clone.log). With the PC clone (09:34), the pre-push check and the SHIPPABLE audit, the exit gate holds: done.

## Pointers
- Plan section: `docs/plans/phase-9.md:180`
- Review: `docs/reviews/phase-9-plan-review.md`

## Lessons and notes
Read this part only when you work on this item.
- The 911.1 brief listed movie play as new; it is not (`lazpy_movie_play` unused by host and Python), so the notes say "Not new".
- Step name in the plan: stage v1.4.0 (911, with sub-steps 911.1-911.8).
- Lessons (2026-12-03): release_check on an inherited release needs `--inherit v1.0.0 --gate-f2 <CI gate_f2.txt>` (plain mode fails check 1 on the Windows assets). Check 12 counts every ref outside heads and tags (remotes, refs/backup), so it runs in a bundle clone with origin removed (711 notes); the main checkout keeps refs/backup/* from the history rewrite until publish. A PC lane wipe must keep or re-ship build/'s test apps (testapp*.3dsx/.elf), or the full suite errors at setup (105 errors in 26 s).
- Lessons (2026-12-03, 911.4-911.5, measured): a fresh clone has neither the probe app nor a lazpy.2 core, and under
  LAZ_REQUIRE_EMULATOR=1 the phase-9 live tests then fail on purpose: clone_check needs `--probe-app <dir with
  testapp-probe.3dsx/.elf>` and `--old-core <lazpy.2 core>` (Mac runs/p9/core-lazpy2/, PC
  D:\lazpy\p7\w10\repo\dl\lazpy-core\). The PC clone also needs `--stock-core C:/lazpy/probe/azahar_libretro.dll`, or the
  four stock-core tests skip and skips_check w7 refuses them. The Mac clone run under load 50+ fails time bounds only
  (state boot 5 s vs 2.5 s, crash kill-to-raise 1.02 s vs 1.0 s): TIMED covers both now; the pass needs load under ~10.
- The --pre-push recipe that passes (runs/p9/911/pre): bundle clone of main, `git remote remove origin`, symlink the
  main checkout's build-core/ and dl/ (whole dl/: check 6 reads dl/openssl-src; a missing tarball is a traceback, not a
  FAIL row), add both links to .git/info/exclude (else check 15 "git status is not clean"), set the no-reply identity
  in the clone's config, `sh tools/fetch.sh --headers && make` (check 16 reads build/azhost and libazhost.dylib), then
  run release_check with `--repo <clone>` and the needles on stdin.
- Getting files back from the PC: scp with a user name holding a space fails ("keyword user extra arguments"); ship a
  tiny script with runs/p8/bin/pc that prints `tar -cf - ... | base64 -w0`, decode on the Mac. A wait loop on
  `pgrep -f <text>` is blocked by a hook (it matches itself): wait on a PID with `kill -0`.
- Lesson (measured 2026-12-03): mkrelease.sh writes SOURCE.md into the macOS core zip, so any change to that text
  changes the zip's sha256 and fetch.sh's LAZPY_CORE_SHA must move with it (the line names the build commit, not
  HEAD, so the zip is stable across later restages). The Windows core zip comes from the attested artifact.
- The pre-push recipe as a script: runs/p9/911/pre2.sh <outdir> (bundle clone of main, links build-core and dl,
  fetch.sh --headers, make, release_check --pre-push), private needles piped on stdin; pass an absolute or
  repo-relative outdir (it absolutises it).
- 2026-12-15 (Mac clone, measured): a clone bundle made before a restage pins the old asset hashes (fetch.sh SHA256
  MISMATCH bcf4c683 vs 6092d50c); the right source is the published tag: `git bundle create X refs/tags/v1.4.0`,
  clone_check --repo X --branch v1.4.0 (git clone --branch takes a tag). 550 passed, 23 skipped, rc 0 in 373 s.
