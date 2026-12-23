# Phase 17 plan: release v1.6.0 (phase 16 published)

| Rev | Date | By | What |
|---|---|---|---|
| 0 | 2026-12-23 | opus, main loop (laz-1700) | Only the differences from the v1.5.0 route. Every step number means the same step in `docs/plans/phase-14.md` section 4. |
| 1 | 2026-12-23 | opus, main loop | Review docs/reviews/p17-review.md (go with changes): B1, S1 to S10 and N1 to N8 all taken, in the rows below. |

Guy 2026-12-23, asked what to do with phase 16: "Push and release (Recommended)". The option read: "I run the full legal
audit first, add the missing licence credits, push main, then publish the next release. If the audit finds a problem, I
stop and ask you." So no push to main before the source audit says SHIPPABLE, and any finding that needs a decision goes to Guy.
The PC's shared install is not part of that yes: ask before switching it to the release build (it runs a lazpy.5 dev build now).
241 of the 249 commits above GitHub's main are public already on the branch linux-ci. An audit finding in one of them goes to Guy at once.

## 1. Exit gate
As phase-14.md section 1, with v1.6.0, runs/release/v1.6.0 and runs/p17/attested in place of the v1.5.0 names. Check 12
may fail only on the 37 accepted history hits. After publishing: test-windows-live says `RESULT: PASS`, both macos-live
runs and test-linux have 0 failed in their summary lines, and the PC no-compiler clone from GitHub passes.

## 2. What differs from v1.5.0
1. **Cores: lazpy.5, both built again.** Finding N5 (docs/reviews/p16-r-report.md) corrects a comment in
   core/patches/0025, so its sum moves; LAZPY_REV stays 5. The code does not change: the diff of the patch must touch
   comment lines only. Do it before any core build. NOTICES.md is regenerated (step 4d; patches 0000 to 0025).
2. **p16_core comes off `LAZ_OPTIONAL_INPUTS`** in macos-live.yml and test-windows-live.yml (N6), in the step-8 commit
   beside the new fetch.sh pins, not before: until then fetch.sh gives lazpy.4 and the rows cannot run. The probe,
   camnfc, uds and sdopen apps stay optional: the camnfc and uds app files are not published (an absolute build path is inside).
   The same commit takes winlive.txt:56-57 (the T16 pair) and docs/CI.md:53 with it. Corrected by the runner simulation (lane pc17): those two
   skip on a runner all the same, because they need the source-built test app (`source_app`). A green run there proves nothing of phase 16. Pins in fetch.sh: :59, :67-68, :73-74, :76-77; comments :28, :31, :69, :227; REL_TAG_PREV stays v1.0.0.
   Steps 7 and 9c use `probe_app camnfc_app uds_app sdopen_app old_core old4_core source_app`, without p16_core.
3. **Licence credits (laz-1660).** The notes name the added credits: amiitool (MIT), bimg and the glslang C interface
   (BSD-2), and that earlier releases lacked them. Read all three in NOTICES-windows-x64.md of the CI run by hand:
   release_check asks only for amiitool (N7); extend that check to bimg and glslang, with a planted fault.
4. **Linux.** No Linux binary ships. README, STATUS, USING and the notes say: built and tested in CI only, build it from
   source, and what is not tested there. test-linux is dispatched on P1 and again on the tag's commit.
5. **"No release has it yet" wording** (README, STATUS "Since 1.5.0 (not released)", USING, HOST-API) becomes 1.6.0 wording.
   N4 (USING `LAZ_ANY_CORE` lists only lazpy.1 and .2) and N8 (say "up to about 15 seconds on our Mac") go in with it.
6. **Audio capture** is claimed on macOS only; camera, tags and wireless as tested on the Mac and the PC (item 1600).
7. **The core's fingerprint moves** with patch 0025's sum, so the Mac's core and the PC's shared install differ after 4c. Before 4c tell the
   install's users, and check on the PC whether a job with the old stamp is refused. Ask Guy the switch question at step 12.
8. **Not released, never staged:** live-remote-out/, the camnfc and uds app files, any path under runs/ except runs/release/v1.6.0.

## 3. Order and who
| # | What | Who | Gate line |
|---|---|---|---|
| 1 | Preflight: locks, openssl@3 pinned, PC commit headroom (7 GB before a recipe test), fixtures v1.0.0/v1.4.0/v1.5.0 on both machines (win32 v1.5.0: runs/p14/fixture-win). PC inputs present with sha256: stock, lazpy.2 and lazpy.4 cores, probe, source and phase 16 apps. Trial push check | main | runs/p17/preflight.txt |
| 2 | Lane `docs16`: version 1.6.0, notes, README, STATUS, USING, HOST-API, CI.md (2.4 to 2.6), release_check credits check (2.3) | sonnet, brief docs/briefs/p17-docs16.md | docs_check rc 0, fast suite 0 failed, self-test passes, plant RED |
| 2n | N5 comment in 0025 | main | patch diff is comment lines only; patches apply with no fuzz |
| 2t | Lane `clone16`: `clone_check.sh` takes the phase 16 apps and the lazpy.4 core, PowerShell by full path in the wireless test | sonnet, brief docs/briefs/p17-clone16.md | test_clone_check 0 failed, plants RED |
| 3a | Source audit, everything in v1.5.0..HEAD, then the merged docs diff before P1 | release-legal-audit (opus) | SHIPPABLE |
| 3r | Review of this plan | opus, fresh | go, or fixes taken |
| 3m | core/OPENSSL.md:95 brought up to date; merge, checks, Mac fast suite; check 13 (key-bytes history scan) alone at P1's commit into runs/p17/check13-p1.txt; push check + push in one gated command that also wants `0 hits` and HEAD's sha in that file: **P1**. The same scan before P2 and P3 | main | test-windows green, test-windows-live `RESULT: PASS`, test-linux and test.yml (dispatched) green on P1 |
| 4a-d | Only after 3m's gate line (attestations are permanent). core-win64 and host-bin dispatched at P1; the Mac core built again in full (10 to 55 min, Mac lock) after the dev core and build.inputs are copied to runs/p17/pre-4c/; NOTICES.md. A later fix in host/ or the Makefile builds the host again, one in core/ both cores | CI, main | as v1.5.0; gate_f2 and the export list prove lazpy.5; inputs lines equal |
| 5-7 | Mac gates, PC gates, PC runner simulation on the release cores. **Mac:** camera and tags 20, live 3, wireless 16, state paths 4, gate_p16_c 13, audio 3 (with build/testapp-tone), `p11_e2e.py --phase 16` 39/40 + 1 skip, golden equal. **PC:** camera 11, tags 8 + 1 skip, live 3, state paths S1 and S3, wireless N1, N2, N6, N9, gate_p16_c 13, `--phase 16` 39/40 + 1 skip. `--phase 16` holds the phase 13 checks, so `--phase 13` is not run again | main, sonnet on the PC | those counts, 0 failed; no skip outside the lists |
| 8-10 | Stage, pins, restage, fresh clones on both machines (`--p16-apps`, `--old4-core`; the app files go to the PC with their sums), Mac runner simulation, pre-push | main, sonnet | as v1.5.0 |
| 11 | Audit of the staged files | release-legal-audit (opus) | SHIPPABLE |
| 12 | **P2**, tag v1.6.0, `gh release create --verify-tag --draft`, download and compare, then `gh release edit --draft=false`. test-windows-live says NOT A PASS on P2 by design until the release is up | main | every file matches SHA256SUMS before the draft goes public |
| 13-14 | Dispatches on the tag, docs say published (**P3**), PC clone from GitHub, users told, cleanup | main | exit gate |

## 4. Traps already paid for (item laz-1400)
- Push check and push are one command: `pushcheck ... && ! grep -q '^FAIL' ... && git push`.
- The build-files archive holds HEAD: restage after the last commit; no commit between the final pre-push and the tag.
- `make && make build/mic-gate` before a full suite; a stale mic-gate fails three tests.
- PC: two emulator copies in all, count them before a smoke; watch commit and BAR1, not only RAM. No PC restart without asking its
  other users; the folders to leave alone are in the handoff.
- Test apps in build/ go stale silently: run every `make testapp-*` before step 5 and record the sums; `make testapp` only after comparing
  its source's last commit (the golden is tied to its bytes).
- The live jobs' conclusions are green even when a test fails: read the summary line.
- Mac timing gates need a load under 10. Never loosen a bound; use the S9 fallback of phase-14.md.
- Records never name another session or a private project.

## 5. Test plan
phase-14.md section 9 holds for v1.6.0. Added: the phase 16 rows run once on each release core, since the N5 rebuild is a new
binary (the counts in row 5-7; inputs in item 1600, G5); the v1.5.0 fixture
joins the older two; Linux is one CI run at P1; the one on the tag is free but nothing waits on it. Not repeated: the soak and the leak runs of phase 16,
because only a comment changes in the core.
