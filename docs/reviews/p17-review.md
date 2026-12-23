# Review of the v1.6.0 release plan (docs/plans/phase-17.md rev 0)

2026-12-23, fresh adversarial reviewer (opus), read-only, at main 66f1b3e1. Nothing was built or run: every finding is by
reading the code, the git history, the item evidence and `gh run list`. "p14" = docs/plans/phase-14.md, "plan" = docs/plans/phase-17.md.

**Verdict: GO WITH CHANGES.** 1 blocker, 10 should-fix, 8 nits. The blocker stops steps 8-10 and 13, not the audit or lane docs16,
but its fix is a tool change and must be in P1's tree or at least before step 8.

## BLOCKER

**B1. The fresh clones fail on every phase 16 live test.** (steps 9a, 9b, and 13's PC clone)
- `tools/clone_check.sh:185-189` runs the whole suite with `LAZ_REQUIRE_EMULATOR=1`; the only optional input it ever names is `mic_gate`.
- `tests/python/conftest.py:48-54`: a missing input that is not named optional is a `pytest.fail`, not a skip. That holds for
  the camera/NFC, wireless and SD-open apps (:190, :200, :210) and the kept lazpy.4 core (:222).
- clone_check can copy only testapp and testapp-probe (:226-228), and its clean environment passes only `LAZ_CORE_OLD` (:138), not `LAZ_CORE_OLD4`.
- `tests/data/allowed-skips/w7.txt` has phase 16 lines only for N3, N15, N16, N17 (:55-58), so naming the inputs optional gives "NOT ALLOWED" skips.
- Item 1600 (18:27) foresaw this for the lazpy.4 release only; with lazpy.5 the apps are still missing in a clone.
- A second fault behind it, on the PC: the wireless test N1/N9 starts `powershell` by name (`tests/python/test_p16_wireless_live.py:175`),
  and cenv.sh's PATH is Python, /mingw64/bin, /usr/bin, /bin (clone_check.sh:128). docs/reviews/p16-pc-report.md finding 2 already saw this.

Change to the plan: new row **2t**, before 3m, a small sonnet lane:
> `clone_check.sh` gains `--p16-apps DIR` (copies testapp-camnfc, testapp-uds, testapp-sdopen, .3dsx and .elf, into the clone's build/) and
> `--old4-core PATH` (sets LAZ_CORE_OLD4 in cenv.sh); the Windows PATH in cenv.sh gains the PowerShell folder under SystemRoot. Rows in the
> clone_check tests, each RED without the change. Gate: a `--dry-run` on both machines shows both options.

And in row 8-10 and row 13-14: "9a, 9b and the PC clone from GitHub pass `--p16-apps` and `--old4-core` (Mac runs/p16/core-lazpy4, PC
D:/lazpy/p16/core-lazpy4); the six app files are shipped to the PC with their sums". The cheaper way (name the inputs optional, add w7 lines)
leaves phase 16 unproven in the clones; take it only for the PC `--no-build` clone, and then with the w7 lines.

## SHOULD

**S1. The runner simulations use an old optional list.** p14:105 (step 7) and p14:109 (9c) hard-code
`LAZ_OPTIONAL_INPUTS="probe_app old_core source_app"`; the workflows now have eight names (test-windows-live.yml:80, macos-live.yml:52).
With the old list every phase 16 live test is an error, by the rule in B1.
Change, plan section 2 item 2, add: "Steps 7 and 9c use `probe_app camnfc_app uds_app sdopen_app old_core old4_core source_app`, without p16_core: they
run on the release cores and so prove the step-8 workflow edit before it is pushed."

**S2. Rows 5-7 and 8-10 miss gates that belong to v1.6.0.** Row 5-7 names camera, tags, live, wireless and gate_p16_c. Missing:
- `test_p16_state_paths_live.py` (S1-S4): the test of patch 0025, the very patch that is touched.
- `tests/p11_e2e.py --phase 16` (item 1600: "39/40 PASS, 1 SKIP, 0 FAIL", golden equal). "As v1.5.0" means `--phase 13`, 31/32.
- Audio, claimed on macOS (plan 2.6): `test_audio_live.py` skips quietly without build/testapp-tone (:25-28); no gate asks for its 3 rows.
- "On both release cores" cannot hold for wireless: the PC ran N1, N2, N6 and N9 only, and states S1 and S3 (item 1600, 21:55).
Change, replace row 5-7's text after "Phase 16 rows too:" with: "Mac: camera and tags 20, live 3, wireless 16, state paths 4, gate_p16_c 13, audio 3,
`p11_e2e.py --phase 16` 39/40 + 1 skip, golden equal, nothing else skipped. PC: camera 11, tags 8 + 1 skip, live 3, state paths S1 and S3, wireless N1, N2, N6, N9,
gate_p16_c 13, `--phase 16` 39/40 + 1 skip." `--phase 16` contains the phase 13 checks, so `--phase 13` is not run again. Section 5 gets the same list.

**S3. Dispatch the core builds only after test-windows and test-linux are green on P1.** Row 4a-d says "dispatched at P1". Both
workflows end in attestations that cannot be withdrawn. No phase 16 code has run on a GitHub Windows runner: the last Windows run is
e972b7d8 (12-22), the linux-ci pushes ran test-linux only, and the new Windows C test targets are untested there (item 1600, 23:07). One of the last
four test-windows runs on main was red. If a fix then touches host/ or the Makefile, host-bin must run again (release_check 1c); if core/, both cores.
Change, row 4a-d: "after 3m's gate line is met; a fix commit after P1 that touches host/, Makefile or core/ makes a new P1 and restarts 4."

**S4. The history checks run after the push that needs them.** The key-bytes scan (release_check check 13) and check 12 run at step 10, long after P1.
`tools/pushcheck.py:165` and :186 print them as MANUAL, and the gated command in plan section 4 stops on `^FAIL` only, so it pushes with both open.
Change, row 3m: "before the push: release_check check 13 alone on the Mac at P1's commit, its line (`0 hits`) in runs/p17/check13-p1.txt; the push command
also tests `grep -q ' 0 hits' runs/p17/check13-p1.txt` and that the file names HEAD's sha." The same for P2 and P3 (cheap: about 30 s).

**S5. Most of phase 16 is public already; the plan reads as if P1 were the first time.** The branch linux-ci on GitHub is at a78e0f43, an ancestor of main:
241 of the 249 commits in origin/main..HEAD. So the source audit (3a) cannot keep them private, and an audit finding in them is already published.
Guy approved those pushes after the privacy check (item 1600, 10:12), not after a legal audit.
Change, plan section 0 or row 3a: "241 of these commits are already on GitHub (linux-ci). If the audit finds something in them, tell Guy that at once, with the finding."
Row 13-14: delete the remote branches linux-ci and the older p9 after the tag, if Guy says yes; deletion does not make the commits unreachable by id.

**S6. "Mac core re-linked at P1" is a full rebuild.** `tools/build-core.sh:81-83`: the stamp is a sum over all patch files, so one changed comment byte
removes the source tree, unpacks, patches and compiles everything (p14 says 30-55 min; the last one took 10 at low load, 27 under load). It also deletes build.exit and
build.inputs (:25) and overwrites the lazpy.5 dev core, the only Mac file of sha256 35053e45...
Change, row 4a-d: "Mac core built again in full at P1 (10-55 min, Mac lock); first copy build-core/azahar_lazpy_libretro.dylib and build.inputs to runs/p17/pre-4c/".

**S7. The rebuild moves the deploy fingerprint.** build.inputs lists each patch's sum. Patch 0025 goes from d0a977e2... to 3d8f80ea..., so the release
cores no longer match the PC's shared install (fingerprint 4d8f10c93a42 on both machines today, item 1600, 11:04). The plan says to ask before switching the PC, but not
what holds until the answer. How the job tools behave on a mismatch was not checked.
Change, section 2, new item 8: "After 4c the Mac's build-core and the PC's shared install differ in fingerprint. Before 4c, tell the users of the shared
install; check on the PC whether a job with the old stamp is refused; ask Guy the switch question at step 12, not after."

**S8. Preflight covers the PC in one line.** Row 1 asks for the fixtures on both machines. runs/p17/preflight.txt lists only the Mac's; the PC line has RAM, commit, disk,
lock. Item 1600 (03:35 and 10:56) says the PC has **no** fixture folder, so test_release_fixture skipped there. The Mac's load was 89.62 at the time.
Change, row 1, add: "PC: fixtures v1.0.0, v1.4.0, v1.5.0 (win32 copies; v1.5.0 is kept in runs/p14/fixture-win) shipped and listed; stock core, lazpy.2 core, lazpy.4 core, probe,
source and phase 16 apps each present, with sha256; 7 GB of free commit before a recipe test."

**S9. Test apps in build/ go stale silently.** Item 1600 (12-22 19:35) lost four rows to an old testapp-uds. That trap is not in section 4, and B1 copies these files into two
clones and to the PC.
Change, section 4, add: "Run every `make testapp-*` before step 5 and record the sums; `make testapp` only after comparing its source's last commit, the golden is tied to its bytes."

**S10. Publishing is one irreversible command, and the comparison comes after it.** Row 12: create, then download and compare. A wrong asset is public by then.
Change, row 12: "push the tag; `gh release create v1.6.0 --verify-tag --draft ...`; `gh release download`, compare with SHA256SUMS; then `gh release edit v1.6.0 --draft=false`."
Costs one command.

## NIT

- **N1. fetch.sh lines for step 8**, since p14 section 6 is stale: pins :59, :67-68, :73-74, :76-77; comments :28, :31, :69, :227. REL_TAG_PREV stays v1.0.0. Put them in plan 2.2.
- **N2. With p16_core removed, two allowed-skip lines go too:** tests/data/allowed-skips/winlive.txt:56-57 (the T16 pair). Left in, they hide a core without the calls.
  Only these two tests start to run on the runners; everything else in phase 16 still skips there for lack of the apps. Say so in 2.2, so that a green run is not read as proof of phase 16.
- **N3. docs/CI.md:53** quotes the three-name optional list; the workflows have eight, seven after step 8. docs/CI.md:55-56 and examples/ci/macos.yml:27 move at step 13.
- **N4. core/OPENSSL.md:95** says "No CI run has built it yet" of the Linux core. Fix it before P1, not after: the file is in core/ and goes into the build-files archive.
- **N5. test.yml is never dispatched**, though the Makefile changed since v1.5.0. One dispatch at P1 is cheap; or write down why not.
- **N6. release_check version check** (:320) asks only for "2126.2", so a lazpy.4 core would pass that line. gate_f2 and the export list do catch it. Name them as the lazpy.5 proof in row 4a-d.
- **N7. Section 4 of the plan names another project's session**, against its own last line. Reword before P1. It is not on GitHub yet: it is in the 8 local commits,
  so a new commit still leaves the old text in the history P1 publishes. Whether that matters is the main loop's call (the name is public elsewhere in the repo).
- **N8. Overkill:** test-linux on the tag repeats P1's run, unless a file outside docs changed between them. Keep it (it is free), but do not wait on it before announcing.

## The five questions

1. **Pinned to the old release and not in the plan:** fetch.sh comments and pins (N1), winlive.txt:56-57 (N2), CI.md:53 (N3), the optional list in p14's steps 7 and 9c (S1),
   `--phase 13` (S2), clone_check's inputs (B1). Fine as they are: RELEASE_REV "5", the 21 export names in release_check and core-win64.yml, host/pins.h, tools/build-files.txt,
   the commit map g13, runs/p17/pre.sh (already v1.6.0). The Windows credits check is on branch docs16 (85d92a2d), not reviewed here.
2. **The order.** P1: nothing in the design makes test-windows red, but its phase 16 part has never run there (S3). test-windows-live runs on the published lazpy.4 with p16_core optional and winlive.txt covering the skips, so it should print
   `RESULT: PASS`; unlike v1.5.0's P1, a NOT A PASS there is a real fault. test-linux builds its own core. It and macos-live start by hand only.
   P2: fetch.sh names v1.6.0 files that do not exist yet, so test-windows-live is NOT A PASS by design until the release is up; test-windows (headers only) stays green.
   continue-on-error keeps both live jobs' conclusions green: read the summary line. Add these expectations to rows 3m and 12.
3. **Gates:** missing S2 and B1; overkill N8 only. Leaving out the soak and leak runs is right: only a comment changes.
4. **What moves with patch 0025's comment:** NOTICES.md (done, f5a3304e), the patch line in both build.inputs, SOURCE.md, NOTICES-windows-x64.md, the build-files archive, both core
   zips and their fetch.sh pins, core_sha256 in gate_f2.txt, the attestation, the build-src stamp (S6), the deploy fingerprint (S7). The lazpy.5 dev cores' recorded gate results do
   not carry over to the release cores.
5. **What cannot be undone:** P1, P2, P3: a pushed commit stays reachable by id (S4, S5). 4a and 4b: attestations (S3). The tag and the release: anyone may have fetched them within minutes; after that a fault means
   v1.6.1, never a moved tag (S10). The PC switch can be undone. The checks before P2 and the tag are strong (release_check --pre-push, audit 11); those before P1 and before the attestations are the weak ones.

## Not checked
The PC itself, the docs16 lane's texts, how the deploy tools act on a fingerprint mismatch, and any test result: nothing was run.
