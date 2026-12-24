# Review of the phase 27 plan: release v1.8.0
Reviewer: opus, fresh, read-only (laz-2700), 2026-12-24. Read at main 5d94c281, p25 4d479379, p26 f7a64266. Plan lines are lines of `docs/plans/phase-27.md`; tool and workflow lines are p25's. No command of the plan was run: flags, paths and rules were read in the scripts.

**Verdict: go with changes.** One blocker (the pins cannot be written where the plan puts them), 14 SHOULD, 8 NIT. The main idea holds: push to a branch, publish, then move `main`.

## BLOCKER

**B1. Step 9 writes pins that do not exist yet.** Plan :43-44.
Step 9 puts "both core zips and their sums" into `fetch.sh`, and step 10 stages. But both core zips are made **during** staging (`tools/mkrelease.sh:189-207`), and `runs/p17/pins.py` reads the sums from the staged `SHA256SUMS`. In the plan's order there is nothing to read. v1.6.0 staged twice for this reason (record 1700).
*Change:* 9a: stage at P1 (the command of step 10). 9b: `runs/p27/pins.py` reads `runs/release/v1.8.0/SHA256SUMS`; commit P2. 10: stage again at P2, into a new folder. Gate: a `diff` of the two `SHA256SUMS` shows only the line of `libazahar-py-core-build-v1.8.0.tar.gz`. Then `pre.sh`.

## SHOULD

**S1. The licence check must come before phase 25 builds the Mac release core.** Plan :27, :39, :139.
A licence line or a dated notice missing in a patch is fixed in `core/patches/`. That changes a patch sum, so the core is void and steps 3, 4, 7 and 8 run again.
*Change:* :27 "Before that build, lane N has reported 0 gaps, and the legal look at `core/patches` (section 7, first two points) is done." Mark lane N "first, now". Step 5 then audits only the rest.

**S2. Start the Windows build earlier.** Plan :35-42.
The release compiler (mingw in the Ubuntu container, with LTO) has never compiled lazpy.6. The plan learns this in step 7, after the Mac build, its gates, the fixture and NOTICES.md. A compile fix in `core/` voids all of them.
*Change:* order 2 (C) → 5 (audit) → 6 (first word, push) → 7 (`core-win64`, `host-bin`), with 3 and 4 on the Mac beside 7. NOTICES.md and fixes go to the branch as later commits; the first word covers "P1 and its fixes" already (:121). `core-win64.yml:198` reads only the font texts from `NOTICES.md`, and `host-bin.yml:67` makes its own notices, so neither needs the new NOTICES.md. Guy is still asked twice.

**S3. The rule for "same source" is too wide for one core and too narrow for the other.** Plan :20, :52, :60.
Point 1 compares all of `tools/build-files.txt` for both cores. That list holds the Linux and Windows scripts, so a fix in `tools/build-core-win64.sh` would void the Mac core. :52 has no case for a fault that only the Windows build has.
*Change:* compare per core.
- Mac: `core ':!core/README.md' tools/build-core.sh tools/core_exports.py tools/untar_checked.py`
- DLL: `core ':!core/README.md' tools/build-core-win64.sh tools/toolchain-win64.cmake tools/core_exports.py tools/untar_checked.py .github/workflows/core-win64.yml`

Add to :52: "In the Windows build files only: new DLL (7, 8), then 9 to 12; the Mac core stays."

**S4. No script checks points 1 and 2 of section 4.** Plan :59-61, :160.
`release_check.py` prints the Mac core's `head=` only as a NOTE; the ancestor test at :207-220 is for the host zips. Nothing compares the 36 patch lines of the two cores with each other or with the tag. A Mac core with a commit id from before the history rewrite would pass every gate.
*Change:* lane S writes `runs/p27/source-check.sh <mac build.inputs> <dll build.inputs> <ref>`: ancestor, `clean=yes`, the diff of S3, 36 patch sums equal in both files and to `core/patches/*` at the ref, `tarball=`. `pre.sh` calls it. Planted: an old `head=` → RED; one changed patch sum → RED.

**S5. The fixture and the suite can run on the wrong core and pass.** Plan :38, :42.
`tools/mkfixture.py` has no core option. It takes `LAZ_CORE`, else `dl/lazpy-core/` (`python/libazahar/_paths.py`), and that is the fetched lazpy.5. The full suite does the same.
*Change:* steps 4 and 8 set `LAZ_CORE` to the core under test and `LAZ_HOST` to its host. Gate: `core_sha256` in `fixture.json` equals the sha256 of the shipped core and `core_version` ends in `-lazpy.6`; the suite's log starts with the same sha256. Also: the tool refuses to overwrite, so a core fix first deletes the old fixture; a fixture made in the worktree is copied to `runs/release-fixtures/` of the main checkout.

**S6. "The three things above" are not enough to check the carried core.** Plan :20, :27.
`tests/gate_f2.py:198-231` needs `build.exit`, `build/CMakeCache.txt` **older** than the dylib, the `.o.d` files, `link.txt`, the OpenSSL keg and the patched tree under `dl/azahar-src/build-src`. A plain copy gives new file times. `dl` is shared by link, so a build with another patch set replaces that tree.
*Change:* :27 "keep the whole `build-core` folder, moved or copied with `cp -Rp`; keep the OpenSSL keg at 3.6.5 (no `brew upgrade`) and the patched tree until 1.8.0 is public; build no other patch set on this `dl`." `pre.sh` links that folder; a skipped macOS check is a FAIL under `--pre-push`.

**S7. Between step 1 and step 14 an ordinary push of `main` breaks installs.** Plan :35, :54, :142.
After the merge, local `main` has ABI 12 and `REL_TAG=v1.7.0`. If any other work pushes it, the exact fault of :54 happens. And if anything lands on `origin/main` in between, step 14's push is refused after the release is already public.
*Change:* step 1: "1.7.0's last texts (its P3) are pushed first. From the merge until step 14 nobody pushes `main`; the handoff says so." Marks in :142: add `git fetch origin && git merge-base --is-ancestor origin/main HEAD`, checked in `p1`, `p2` and `publish.sh go`.

**S8. Taking 1.8.0 back has no way for people who install from `main`.** Plan :126, :128.
With the release a draft again, `main`'s pins give 404. `--latest v1.7.0` changes only the release page; the README installs from `main`.
*Change:* add one line to both cases: "On Guy's word, an ordinary commit on `main` that restores the tree of v1.7.0 (`git restore --source=v1.7.0 --staged --worktree .`, commit, normal push); no forced push." Try it once in a scratch clone in step 11, without a push.

**S9. The way-back test fails or tests the wrong files.** Plan :116.
(a) `runs/p17/pre.sh` bundles `main` only, so the clone may have no tag v1.7.0. (b) quickstart takes `build/testapp.3dsx`, which here is the one from `--app-dir`. (c) After `--force` the clone holds lazpy.5, so "the new core" needs a path.
*Change:* (a) the bundle holds the branch and the tag v1.7.0. (b) `sh tools/fetch.sh --lazpy-core --host --testapp --force`. (c) `LAZ_CORE=<core unpacked from the staged v1.8.0 macOS zip>`; pass = the text of `host/core.c:78`, "core version ... refused (accepted: ...", and exit code not 0.

**S10. Step 8 must use GitHub's host zip, and one test is there twice.** Plan :42.
The brief it copies (`docs/briefs/p17-pc.md`, step 1) builds the host **on the PC**. The shipped host would run for the first time in step 11.
*Change:* step 8 unpacks the host zip of step 7 and sets `LAZ_HOST`. Cut `test_release_fixture.py` from step 8: step 11's full suite runs it with the same core and fixture. In section 6, row 1, "steps 4 and 8" becomes "steps 4 and 11".

**S11. The Mac clone: cut one file and correct one claim.** Plan :115, :168.
`test_p26_live.py` tests Python on the same core as step 4: same proof twice. Keep `test_p25_live.py` (it drives the new ABI on GitHub's Mac host) and the fixture. The claim "both hosts run the whole suite once" is not true for the Mac host.
*Change:* drop `test_p26_live.py` from :115. :168: "both shipped cores and the Windows host run the whole suite; GitHub's Mac host runs quickstart and two files."

**S12. Do not start `test-windows-live` by hand.** Plan :56.
Its trigger is `push: branches: [main]` (:15-16), so step 14 starts it by itself, with the release already public. A run on the tag is the same proof.
*Change:* "`test-windows-live` starts by itself at step 14; read it in step 16."

**S13. Lane T2 misses two files and starts too early.** Plan :137.
`tests/data/allowed-skips/winlive.txt:17` and `linuxlive.txt:20` allow skips of `test_state_cores_live.py` by the old reason (`old_core`). The new skip reason names `old5_core`, and `test_p25_live.py` skips where the apps have no `.elf`; both would be unknown skips.
*Change:* T2 updates those two lines and adds lines for `test_p25_live.py`. T2 starts once branch `p25-i` is merged into p25, because `p25-i` still changes both test files.

**S14. No hours.** The plan has none; phases 25 and 26 have them.
*Change:* add a section. Basis: the rows laz-1700 in `docs/hours.tsv` add up to about 6.1 h, over 5 hours of clock time, for a release of the same kind. My estimate [I]: 6 to 8 h plus 1 to 1.5 h for the lanes. One failure costs about: `core/` fix 3 h (both builds, both gates, staging, clones); host fix 2 h; Python fix 1.5 h (mostly the PC's full run).

## NIT
- **N1** :73-87 misses places that name lazpy.5 or 1.6.0: `docs/USING.md` (p26) :1771 and :1789 (they say lazpy.5 is the released core), :1662; `STATUS.md` :63, :282; `docs/map/runners.md`. Add them to the row of step 2 (:1410 is history and stays).
- **N2** :76 and :99 are out of date: commit 4d479379 fixed `test_abi.py` (11 is in the list, the text comes from the constant). Write "done on p25".
- **N3** :35 `tools/pushcheck.py` alone stops with a usage error: `--needles -` is required, with the private list on stdin. Write "through `runs/p27/push.sh`".
- **N4** :9 the bare `release_check.py` command has no needles and looks at the main checkout's `build-core/`. Write "through `runs/p27/pre.sh`".
- **N5** :41, :44 the folder is `runs/p27/win` in one place and like `attested` in the other. Use one name.
- **N6** :63 `gh attestation verify` has `--source-ref` and `--source-digest`. Add `--source-digest <P1's full id>`: then the command itself proves the commit, where "naming P1" is read by eye.
- **N7** :114 names `runs/p17/pc9b/clone.sh`; the one that uses `--no-build` is `runs/p17/pc13/clone.sh`.
- **N8** :122 Guy's second question should say what moves: "May I publish 1.8.0? `main` on GitHub then moves to it, and the branch is deleted." The table at :4 says rev 0, the brief says rev 1.

## Answers to the ten questions
1. **Order.** Nothing is public before its proof. Stop after the first word: a branch lies on GitHub, `main` and the tags are untouched. Stop before the second: the same. Between `publish go` and `push main` people on `main` still get 1.7.0 whole. This needs S7.
2. **Branch.** Works, by reading. `core-win64.yml:9` and `host-bin.yml:11` are both `workflow_dispatch:` with no condition on a branch; `core-win64.yml:55` checks `[ "$(git rev-parse HEAD)" = "$GITHUB_SHA" ]`, which holds on any branch; "on main" stands only in its comment (:2). `host-bin.yml:73`: "Built at repository commit $GITHUB_SHA": P1 is an ancestor of the tag, as `release_check.py:219` wants. The only branch filter is `test-windows-live.yml:15-16`, `push:` / `branches: [main]`. The clone check clones by name (`clone_check.sh:227`, `git clone --branch "$BRANCH" "$REPO"`), and `fetch.sh` knows only tags. Not tried: `gh attestation verify` for a build from a branch. The verify step in 7 shows it early enough.
3. **Carrying the Mac core.** Only a core built **after** the rewrite holds: before it, `head=` names a commit nobody can fetch. Phase 25 now: rewrite, lane N at 0 gaps (S1), then build, then keep everything of S6. The source archive is made fresh from the tag, so it holds if S3 and S4 pass.
4. **The Windows core.** It will differ from the PC's own build, as the plan says. One full PC run is enough (step 11), with step 8 as the short look before staging. Only the order (S2) and the host used (S10) must change.
5. **Versions.** The code is right on p25 and p26: 39 exports, 36 patches, lazpy.6, ABI 12, protocol 9. Each pair in section 6 has a real test. Gaps: N1, and `docs/HOST-API.md` still has no ABI 12 section (the plan has it).
6. **GPL.** `core/` with patches and `core/EXPORTS`, the scripts and the workflow are in the archive, and `release_check.py` compares it with a fresh one. Complete once S3 and S4 bind both binaries to it. The licence lines are open until lane N reports.
7. **Pass rules.** Wrong file passes today: S4 and S5. The planted faults of T1, T2 and S turn red by their design; add the two of S4.
8. **Size.** Cut: the fixture test in step 8, `test_p26_live.py` in the Mac clone, the run on the tag. Add: the source check (seconds), the restore commit in a scratch clone (seconds). The rest is needed. The two audits look at different things.
9. **Lanes.** No two lanes share a file, and phase 26 changes none of them so far. **Now:** N (first), T1. **Now, checked again later:** S, against `runs/p24/` when 1.7.0 is out. **After `p25-i` is merged:** T2. **After phase 26's texts:** D. If 1.7.0's staging needs a fix in `mkrelease.sh` or `release_check.py` on main, T1 will clash with it: merge main into p25 at that moment. The same holds for `docs/CI.md`, which 1.7.0's last texts change close to T2's line.
10. **Hours and way back.** S14, S8, S9. Before `publish go` every step can be undone with what is kept.

## Not checked
- No command, build, test or workflow was run, and nothing was asked of GitHub.
- The patches' licence lines (lane N's work) and the texts in `docs/research/` were not read line by line.
- `test_p26_live.py` does not exist yet; what S11 says about it follows `phase-26.md`.
- `runs/p24/` still changes; lane S must read it again.
