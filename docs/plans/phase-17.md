# Phase 17 plan: release v1.6.0 (phase 16 published)

| Rev | Date | By | What |
|---|---|---|---|
| 0 | 2026-12-23 | opus, main loop (laz-1700) | Only the differences from the v1.5.0 route. Every step number means the same step in `docs/plans/phase-14.md` section 4. |

Guy 2026-12-23, asked what to do with phase 16: "Push and release (Recommended)". The option read: "I run the full legal
audit first, add the missing licence credits, push main, then publish the next release. If the audit finds a problem, I
stop and ask you." So no push to main before the source audit says SHIPPABLE, and any finding that needs a decision goes to Guy.
The PC's shared install is not part of that yes: ask before switching it to the release build (it runs a lazpy.5 dev build now).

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
3. **Licence credits (laz-1660).** The notes name the added credits: amiitool (MIT), bimg and the glslang C interface
   (BSD-2), and that earlier releases lacked them. Read all three in NOTICES-windows-x64.md of the CI run by hand:
   release_check asks only for amiitool (N7); extend that check to bimg and glslang, with a planted fault.
4. **Linux.** No Linux binary ships. README, STATUS, USING and the notes say: built and tested in CI only, build it from
   source, and what is not tested there. test-linux is dispatched on P1 and again on the tag's commit.
5. **"No release has it yet" wording** (README, STATUS "Since 1.5.0 (not released)", USING, HOST-API) becomes 1.6.0 wording.
   N4 (USING `LAZ_ANY_CORE` lists only lazpy.1 and .2) and N8 (say "up to about 15 seconds on our Mac") go in with it.
6. **Audio capture** is claimed on macOS only; camera, tags and wireless as tested on the Mac and the PC (item 1600).
7. **Not released, never staged:** live-remote-out/, the camnfc and uds app files, any path under runs/ except runs/release/v1.6.0.

## 3. Order and who
| # | What | Who | Gate line |
|---|---|---|---|
| 1 | Preflight: locks, openssl@3 pinned, PC commit headroom (not only free RAM), fixtures v1.0.0/v1.4.0/v1.5.0 on both machines, trial push check | main | runs/p17/preflight.txt |
| 2 | Lane `docs16`: version 1.6.0, notes, README, STATUS, USING, HOST-API, CI.md (2.4 to 2.6), release_check credits check (2.3) | sonnet, brief docs/briefs/p17-docs16.md | docs_check rc 0, fast suite 0 failed, self-test passes, plant RED |
| 2n | N5 comment in 0025 | main | patch diff is comment lines only; patches apply with no fuzz |
| 3a | Source audit, everything in v1.5.0..HEAD, then the merged docs diff before P1 | release-legal-audit (opus) | SHIPPABLE |
| 3r | Review of this plan | opus, fresh | go, or fixes taken |
| 3m | Merge, checks, Mac fast suite, push check + push in one gated command: **P1** | main | test-windows and test-linux green on P1 |
| 4a-d | core-win64 and host-bin dispatched at P1; Mac core re-linked at P1 (Mac lock); NOTICES.md | CI, main | as v1.5.0; lazpy.5 in both; inputs lines equal |
| 5-7 | Mac gates, PC gates, PC runner simulation. Phase 16 rows too: camera and tags, live, wireless, gate_p16_c (item 1600, G5) on both release cores | main, sonnet on the PC | 0 failed; no skip outside the lists |
| 8-10 | Stage, pins, restage, fresh clones on both machines, Mac runner simulation, pre-push | main, sonnet | as v1.5.0 |
| 11 | Audit of the staged files | release-legal-audit (opus) | SHIPPABLE |
| 12 | **P2**, tag v1.6.0, publish, download back and compare | main | every file matches SHA256SUMS |
| 13-14 | Dispatches on the tag, docs say published (**P3**), PC clone from GitHub, users told, cleanup | main | exit gate |

## 4. Traps already paid for (item laz-1400)
- Push check and push are one command: `pushcheck ... && ! grep -q '^FAIL' ... && git push`.
- The build-files archive holds HEAD: restage after the last commit; no commit between the final pre-push and the tag.
- `make && make build/mic-gate` before a full suite; a stale mic-gate fails three tests.
- PC: two emulator copies in all, count them before a smoke; watch commit and BAR1, not only RAM. No PC restart without
  asking the 3DS-MCP session; leave D:/lazpy/build/rosalina-mcp and D:/lazpy/tools alone.
- Mac timing gates need a load under 10. Never loosen a bound; use the S9 fallback of phase-14.md.
- Records never name another session or a private project.

## 5. Test plan
phase-14.md section 9 holds for v1.6.0. Added: the phase 16 rows run once on each release core, since the N5 rebuild is a new
binary (camera and tags, live, wireless, gate_p16_c: the inputs and pass lines are in item 1600, G5); the v1.5.0 fixture
joins the older two; Linux is one CI run at P1 and one at the tag. Not repeated: the soak and the leak runs of phase 16,
because only a comment changes in the core.
