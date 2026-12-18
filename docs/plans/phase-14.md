# Phase 14 plan: release v1.5.0 (phases 10 to 13 published)

| Rev | Date | By | What |
|---|---|---|---|
| 0 | 2026-12-18 | opus planner (laz-1400) | First draft from the v1.4.0 route (items 911, 912; phase-9.md sections 3-6) and a desk read of main 0ae6332. |

Item: laz-1400. Guy approved publishing v1.5.0 on 2026-12-18 ("i recall saying yes", after "You can push to github").
The only thing that would go back to him is a legal call from the audit. Not covered here: editing v1.4.0's release page
notes, laz-845 N5, the GitHub Support purge request, `brew unpin openssl@3` (the main loop gives Guy that command).

## 1. Goal and exit gate

Goal: v1.5.0 on GitHub with both lazpy.4 cores (an attested Windows DLL from CI and a fresh Mac dylib), both host zips
from host-bin (host ABI 10), the four v1.0.0 assets carried over byte for byte, notes that cover phases 10 to 13, and
the users moved over to it.

Exit gate (all of these, each recorded in laz-1400's Evidence):
1. `release_check.py --inherit v1.0.0 --pre-push` on the staged folder: every check PASS except check 12, and check 12
   fails only on the 37 history hits accepted since v1.2.0. Check 13 must PASS with 0 hits.
2. Fresh-clone runs pass on both machines: Mac clone_check rc 0 with 0 failed; PC clone_check rc 0 with
   `skips_check --list w7` reporting 0 problems.
3. release-legal-audit says SHIPPABLE, and every should-fix it raises is fixed or written down.
4. The release is published with every staged file. Each downloaded file matches the staged SHA256SUMS, and the
   SHA256SUMS file itself is byte-identical to the staged one.
5. After publishing: test-windows-live (dispatched) prints `RESULT: PASS`; macos-live with `host: release` has a pytest
   summary line with 0 failed and 0 errors; the PC no-compiler clone from GitHub passes.

## 2. Decisions (each says how to flip it)

- **D1 New Windows CI run: yes.** The newest core-win64 run is 47047057862 (2026-12-03, branch p9, lazpy.3). Phase 13
  made no CI DLL (phase-13.md D9). How to check: `gh run list -R GuyShtainer/libazahar-py --workflow core-win64.yml -L 3`
  shows no run after 12-03, and that run's `gate_f2.txt` names lazpy.3. The workflow already lists the 12 lazpy_
  exports (core-win64.yml:281), so it needs no change.
- **D2 Fresh Mac release core: yes.** The current `build-core/azahar_lazpy_libretro.dylib` (sha 7edec3b9..., 12-17
  00:06) was built from today's core/: every patch line and the PIN-nokeys line in its build.inputs match the files
  (checked 2026-12-18). But its `head=4702af6` is a commit id from before the rewrite (now ff215b6). That is the same
  problem v1.4.0's audit raised as S1. It was also a quick build on top of B's tree. A full
  `build-core.sh --build` (LTO on) at the release-prep commit names a public commit and costs about 30 to 55 minutes
  with nobody watching. Flip: ship 7edec3b9, and add the g13 line in SOURCE.md and release_check's NOTE.
- **D3 Test app: keep v1.0.0's `testapp.3dsx` in the release** (the proven inherit route: release_check and mkrelease
  keep it byte for byte). The source app in the repo has changed since then (build/testapp.3dsx is f076f4a2..., the
  pin is ba106998...): it gained the phase 11-13 hooks and the symbols the ELF tests read. Tests that need the source
  app (`build/testapp.elf`, or a hook in `hooks=`) get one named optional input, `source_app`. The Mac clone builds the
  app (devkitARM). The PC clone gets it through a new clone_check deviation, `--app-dir`. CI lists `source_app` in
  LAZ_OPTIONAL_INPUTS. Flip: ship the new app plus its ELF as release assets. That means changing mkrelease's
  inherited four, release_check's inherit model and fetch.sh's TESTAPP pin/fallback, and adding a strings check for
  home paths in the ELF: about 2 more lane hours, and the audit has more to read.
- **D4 The live CI jobs cannot run before publishing.** fetch.sh pins the release that is being made, so on a
  candidate commit `--lazpy-core` fails or brings the old lazpy.3 core. In their place, a **runner simulation on the
  PC** (step 7) runs the live job's exact pytest line before the tag: release app with no ELF, `LAZ_LIVE_ROUTE=b`, the
  same LAZ_OPTIONAL_INPUTS. The real dispatches come after publishing (step 13). If one is red there, the fix is a
  CI-only commit, not a new release (the 912 precedent).
- **D5 Pushes go straight to main** (main is public; there is no p9-style side branch): P1 is release prep (needed
  before the core-win64 and host-bin dispatches can run on it), P2 is the release commit (the tag goes on it), P3 is
  the docs after publishing. Every push is preceded by `tools/pushcheck.py`, with the needles on stdin from the main
  loop.

## 3. Where each core comes from

- **Mac dylib:** `build-core/azahar_lazpy_libretro.dylib` from step 4c (main checkout, Mac lock, LTO on, `openssl@3`
  3.6.5 still brew-pinned: confirmed pinned 2026-12-18). The unstripped one stays in `build-core/build/` for mknotices.
- **Windows DLL:** the `core-win64` artifact of step 4a (`azahar_lazpy_libretro.dll`, build.inputs,
  NOTICES-windows-x64.md, gate_f2.txt, mingw-w64-runtime-source.tar). Download it with
  `gh run download <id> -n core-win64 -D runs/p14/attested`, then run
  `gh attestation verify runs/p14/attested/azahar_lazpy_libretro.dll -R GuyShtainer/libazahar-py`.
- **Same inputs on both:** the `tarball= pin= patch ... drop=` lines of the two build.inputs must be equal
  (`diff <(grep -E '^(tarball|pin|patch |drop)' A) <(grep ... B)` prints nothing). These lines are also lazfp's keys,
  which is why the PC py route's fingerprint does not change when the Mac is rebuilt. check: lazpy-py's
  stamp_mismatch compares only those keys (deploy_py.py KEEP says so).
- Any change under `core/` after step 4 (an audit wording fix, say) means both cores are built again and steps 5 to 9
  run again (phase-9.md section 3). Budget for that: +1.5 h.

## 4. Steps, in order

Times come from v1.4.0 (items 911, 912) unless noted. "Main" means the main loop on the Mac. A lane is a cheap sonnet
agent in `.claude/worktrees/<lane>`, built from `docs/briefs/TEMPLATE.md`, that commits only in its own lane. PC work
goes over ssh through `runs/p8/bin/pc`, under `D:/lazpy/p8/pc.lock`, in `D:\lazpy\p14\<step>\`. Mac emulator or build
work takes `sh tools/maclock.sh take|wait <lane>`.

| # | What | Machine, who | Tool / command | Min | Gate line |
|---|---|---|---|---|---|
| 1 | Preflight. Step items 1401-1414 made from `docs/status/templates/item.md`. `runs/p14/` rows go in `docs/storage/in-use.tsv`. Check the PC (reachable, lock free, free RAM >= 3.2 GB, r67.1 at C:\devkitPro-r67.1, stock core C:/lazpy/probe/azahar_libretro.dll, lazpy.2 core D:\lazpy\p7\w10\repo\dl\lazpy-core\, the PC fixtures v1.0.0 and v1.4.0: check: the path is runs/p9/911/fixture-win on the Mac or a folder on the PC). Check the Mac (lock free, `brew list --pinned` shows openssl@3, runs/p9/core-lazpy2/ and build/testapp-probe.3dsx+.elf there). Then `pushcheck` on origin/main..main as a trial | Mac + PC, main | ls / ssh / `pushcheck.py --needles -` | 15 | runs/p14/preflight.txt, one line per check; anything missing is named with its fallback |
| 2 | Lane `rel15`: release tooling and CI (section 5 L1) | Mac, sonnet lane | brief docs/briefs/p14-rel15.md | 45 | fast suite 0 failed; `release_check.py --self-test` all pass; `skips_check.py --self-test` all pass; each planted fault RED |
| 3 | Lane `docs15`, beside 2: version and release docs (section 5 L2) | Mac, sonnet lane | brief docs/briefs/p14-docs15.md | 40 | `docs_check.py` rc 0; `git grep -n '1\.4\.0'` hits only history lines; fast suite 0 failed |
| 3m | Merge 2 then 3 on main. Checks line, `make check && make && make test-version && make test-host`, Mac fast suite. Push check, **P1** (push main). test-windows runs on the push | Mac, main | git, pushcheck | 30 + CI 20 | test-windows green on P1, both Pythons; `test-host: N checks, 0 failed` |
| 4a | `gh workflow run core-win64.yml --ref main` at P1. Download the artifact, verify the attestation, read gate_f2.txt | CI, main | gh | 26 | run green (build, load-test, leak-check, attest); gate_f2.txt names lazpy.4 and the 12 exports; attestation verified |
| 4b | `gh workflow run host-bin.yml --ref main` at P1. Download both zips to runs/p14/host-{win,mac} | CI, main | gh | 2 | both zips named `libazahar-py-host-1.5.0-*`; SOURCE.md names P1; the Windows SOURCE.md lists the MSYS2 packages |
| 4c | Mac release core (D2), beside 4a/4b, under the Mac lock: `nice -n 10 tools/build-core.sh --build --detach` | Mac, main (unattended) | build-core.sh | 30-55 | `build-core/build.exit` 0; core reports `2126.2-lazpy.4`; build.inputs `head=` is P1; inputs lines equal the CI build.inputs (section 3) |
| 4d | N1: `mknotices.py ... > NOTICES.md` (runners.md line, `--link` from 4c's link line) so its patch list runs 0000-0020. Commit (NOTICES.md only, so the host zip's commit rule still holds) | Mac, main | mknotices.py | 10 | NOTICES.md lists 21 patch sha256 values equal to core/patches; `git diff --stat` shows NOTICES.md only |
| 5 | Mac gates on the 4c dylib, Mac lock, load under 10: `gate_f2.py --ours build-core/... --stock "$LAZ_STOCK_CORE"`; `test_release_fixture.py`; `tests/p11_e2e.py --phase 13`; then `mkfixture.py v1.5.0` and the fixture test again | Mac, main | gate_f2, pytest, p11_e2e, mkfixture | 25 | gate_f2 no FAIL; fixtures `2 passed`; `E2E: 31/32 PASS, 1 SKIP, 0 FAIL` + `E2E golden: equal (8 entries)`; mkfixture rc 0 (darwin, 2126.2-lazpy.4); fixtures `3 passed` |
| 6 | PC gates on the attested DLL (lane `pc15`, sonnet, PC lock), clone of the 4d commit: `make check` (llvm-mingw), gcc `make && make test-version && make test-host`; release fixtures; `p11_e2e.py --phase 13`; `mkfixture.py v1.5.0` (win32), copy it back to runs/p14/fixture-win/v1.5.0 | PC, sonnet lane | runs/p8/bin/pc, cenv.sh | 40 | `test-host ... 0 failed`; fixtures `2 passed` then `3 passed`; `E2E: 31/32 PASS, 1 SKIP, 0 FAIL`, golden equal; mkfixture rc 0 |
| 7 | Runner simulation (D4), same lane as 6: the live job's pytest line from test-windows-live.yml, with `fetch.sh --testapp` (v1.0.0 app, no ELF), `LAZ_LIVE_ROUTE=b`, `LAZ_REQUIRE_EMULATOR=1`, `LAZ_OPTIONAL_INPUTS="probe_app old_core source_app"`, a junit file, then `skips_check.py --list winlive` | PC, sonnet lane | pytest, skips_check | 25 | 0 failed, 0 errors; skips_check 0 problems; route-a tests ran (the PC allows breakaway) |
| 8 | Stage: `tools/mkrelease.sh --inherit v1.0.0 --win-artifact runs/p14/attested --host-artifact-win runs/p14/host-win --host-artifact-mac runs/p14/host-mac --out runs/release/v1.5.0`. Pins into fetch.sh (section 6). Commit. Restage | Mac, main | mkrelease.sh | 10 | 14 files; both core zips `-lazpy.4-`; the restage SHA256SUMS differs from the first only on the build-files line |
| 9a | Mac fresh clone (quiet Mac, load under 10; 911.4 Mac run 2 failed time bounds at load 53): `clone_check.sh --repo <bundle of main> --branch main --out runs/p14/clone-mac --release-base file://$PWD/runs/release/v1.5.0 --old-core runs/p9/core-lazpy2/azahar_lazpy_libretro.dylib --probe-app build --fixture runs/release-fixtures/v1.5.0` | Mac, main | clone_check.sh | 15-25 (373 s at 550 tests; the suite is about 2x now) | rc 0; 0 failed |
| 9b | PC fresh clone (lane `pc15`), the bundle shipped over: same flags, plus `--stock-core C:/lazpy/probe/azahar_libretro.dll`, the PC lazpy.2 core, `--app-dir` (a `make clean` r67.1 build of the source app), the PC fixture | PC, sonnet lane | clone_check.sh | 20-30 (566 s at 559 tests) | rc 0; `skips_check --list w7` 0 problems; `clone ok` |
| 10 | Pre-push release check: copy runs/p9/911/pre2.sh to runs/p14/pre.sh with v1.5.0 and runs/p14/attested/gate_f2.txt; `printf needles | sh runs/p14/pre.sh runs/p14/pre1` | Mac, main | release_check --pre-push | 5 | as exit line 1 |
| 11 | release-legal-audit (section 7). Fix outside core/, restage, compare SHA256SUMS. Pins committed if a zip moved. Then the final pre-push (step 10 again, pre2); no commit after it before the tag | Mac, opus agent + main | Agent release-legal-audit | 15 + fixes | SHIPPABLE; final pre-push as exit line 1 |
| 12 | Publish: pushcheck, **P2**, test-windows green, `git tag -a v1.5.0 -m "libazahar-py 1.5.0"` on P2, push the tag, `gh release create v1.5.0 --title "libazahar-py 1.5.0" --notes-file docs/release-notes/v1.5.0.md runs/release/v1.5.0/*`, then `gh release download v1.5.0` into runs/p14/dl and compare | Mac, main | git, gh | 30 (912: 10:09-10:14 plus CI) | exit line 4; `gh release view v1.5.0 --json name,isDraft,isPrerelease,assets` shows not draft, not prerelease, 14 assets |
| 13 | After publishing: dispatch `test-windows-live` and `macos-live` (`host: release`, then `host: build`); PC `clone_check --no-build` from GitHub at v1.5.0; docs say published (STATUS, README, notes, `examples/ci/macos.yml` to v1.5.0, CI.md); pushcheck, **P3** | CI + PC + Mac, main | gh, clone_check | 45 (912: 10:14-10:49) | exit line 5, read from the summary lines (not the run conclusion; 912 lesson) |
| 14 | Users (section 8), then close: hours rows, items to 5-done, ClearCache (own project: runs/p14 scratch, PC D:\lazpy\p14), handoff, progress page, `brew unpin openssl@3` command for Guy | Mac + PC, main | deploy_win.py, deploy_py.py | 40 | lazfp Mac = PC; `GATE lane-pc PC PASS`; each user told with its new deploy ids |

Wall time: about 6 to 7 hours with lanes and CI running side by side (v1.4.0: 911 took 4.0 h of main time plus 0.3 for
the audit, 912 took 1.5 h). Agent time: about 2.5 h.

## 5. The two lanes

**L1 `rel15` (step 2)**, files: `.github/workflows/test-windows-live.yml`, `macos-live.yml`, `tests/python/conftest.py`,
`tests/python/test_live_windows.py`, the tests that need the source app, `tests/data/allowed-skips/winlive.txt` (new),
`tools/skips_check.py` (the list name), `tools/release_check.py`, `tools/mkrelease.sh`, `tools/clone_check.sh`, their tests.
- Live job: `LAZ_LIVE_ROUTE: "b"` in the pytest step's env. `--junitxml live.xml`, then a step running
  `python -I tools/skips_check.py live.xml --list winlive`. The result step requires both the summary line and that
  step to pass. LAZ_OPTIONAL_INPUTS becomes `"probe_app old_core source_app"` in both live workflows.
- `test_live_windows.py`: the route-a tests (`test_a_route_a_holder_shows_no_window_and_no_console`, :44, and any
  other test that asserts `win-a-breakaway`) take the `route_a` fixture (conftest.py:272, skip text "no breakaway:").
  A fast unit test turns `_breakaway_ok` to False and expects that skip. Planted fault: the fixture removed makes it RED.
- `source_app`: one helper in conftest. When `build/testapp.elf` is missing, or the app's start line lacks a needed
  hook, it goes through `_missing(..., "source_app")`: a named skip when listed, a failure under
  LAZ_REQUIRE_EMULATOR=1 otherwise. Known callers: test_p13_debug_live.py:36 (today a hard `pytest.fail`),
  test_p13_live_live.py:40, test_threads_live.py:163, test_p11_mem_live.py:67. The lane greps for every other
  `testapp.elf` / `hooks=` / `g_cheat_word` reader. Planted fault: helper bypassed means the PC runner simulation goes
  RED (checked in step 7, not in the lane).
- winlive.txt: one line per allowed skip with its regex, built from the step-7 run's skips (the lane writes the
  expected lines; step 7 confirms or corrects them). w7.txt gains nothing (the PC clone has the source app).
- release_check: `RELEASE_REV = "4"` (:75, N2), its self-test stand-ins lazpy.4, the comments; the NOTE line at :290
  and mkrelease.sh:291's SOURCE.md sentence also name `docs/commit-map-g13.tsv`. build-core-win64.sh's count is
  already 12.
- clone_check `--app-dir DIR`: copies DIR's testapp.3dsx and testapp.elf to the clone's build/ after fetch.sh; the log
  names it as a deviation; the usage header grows a line, as `--probe-app` did. A dry-run test.

**L2 `docs15` (step 3)**, files: `pyproject.toml:7`, `python/libazahar/__init__.py:11`, `docs/release-notes/v1.5.0.md`,
`README.md`, `STATUS.md`, `docs/USING.md`, `docs/HOST-API.md`, `docs/CI.md`.
- Notes: rewrite the phase 10 draft to cover phases 10 to 13. Live sessions (protocol 6). Phase 11 parity. Phase 12:
  HOME, right eye, mic WAV, ABI 9. Phase 13: registers, step, breakpoints, exact watchpoints, gyro pin, mic read 1024,
  stereo touch, ABI 10, core 2126.2-lazpy.4. The measured numbers come from USING 12d and items 1000-1300. Also:
  Upgrading (ABI 6 to 10; v1.4.0 Python refuses a lazpy.4 core; states from v1.0.0 and v1.4.0 load), the Windows
  live-route note (route b on CI runners), the source-app note (D3). The Assets, Licence and source, Homebrew only and
  Install sections keep v1.4.0's sentences word for word where release_check check 16 reads them (911.3: a split
  sentence failed it). One line on history: the phase 10-13 commits were rewritten before their first push, old ids
  resolve through docs/commit-map-g13.tsv, no published commit changed. Claims that need the published release say
  "after publishing" and are not written as run (the "Not yet run" text that 912 could not fix).
- README v1.5.0 sentence and feature line; STATUS "New in 1.5.0" lines, each with its proving item; USING "from
  1.5.0" promises and lazpy.4 wording; HOST-API ABI 10; CI.md. `examples/ci/macos.yml:27` stays v1.4.0 until step 13.
- Gate: `python3 -I tools/docs_check.py` rc 0 and the fast suite. The brief writes repo paths relative (the 12-17
  home-path lesson).

## 6. Every place a version, sha or pin moves

| Where | From | To | Step |
|---|---|---|---|
| pyproject.toml:7, python/libazahar/__init__.py:11 | 1.4.0 | 1.5.0 | 3 |
| tools/fetch.sh:58 REL_TAG | v1.4.0 | v1.5.0 (REL_TAG_PREV stays v1.0.0: the test app falls back there) | 8 |
| fetch.sh:66-67 LAZPY_CORE_ZIP/SHA (mac), :72-73 _WIN | lazpy.3 names, 6092d50c / 5c90d56b | lazpy.4 names, the staged sums | 8 |
| fetch.sh:75-76 LAZPY_HOST_SHA_WIN/MAC | c380ff68 / 7017b941 | the staged host zip sums | 8 |
| fetch.sh comments :27, :30, :68 | "v1.4.0 carries..." | v1.5.0 | 8 |
| release_check.py:75 RELEASE_REV, self-test stand-ins, :290 NOTE | "3" | "4", g13 map named | 2 |
| mkrelease.sh:291 SOURCE.md commit-map sentence | g8..g9 | + g13 | 2 |
| NOTICES.md patch list (N1) | 0000-0015 | 0000-0020 | 4d |
| README.md:10-13, :87; STATUS.md:3 and New-in lines; USING.md:15 and lazpy.3 wording; HOST-API.md:121; CI.md | 1.4.0 / lazpy.3 | 1.5.0 / lazpy.4 | 3 (published wording at 13) |
| docs/release-notes/v1.5.0.md | phase 10 draft | full | 3, 11, 13 |
| examples/ci/macos.yml:27 | v1.4.0 | v1.5.0 | 13 |
| core/PIN LAZPY_REV, 0005 suffix, build-core-win64.sh count, core-win64.yml exports, gate_f2.py | already 4 / lazpy.4 / 12 | none | - |
| PC STAMP (native deploy-win, py route) | deploy-win-7e660cc307 (check: the native stanza today), deploy-py-cd85362898 | new ids from step 14 | 14 |

## 7. Legal audit (step 11)

Run the `release-legal-audit` agent (opus), read-only, with its report going to
`runs/reviews/release-legal-audit-v1.5.0.md` (private, outside git). Inputs to give it: the candidate commit; a bundle
clone of main and the tags with origin removed (the main checkout keeps refs/backup/* and old branches); the staged
`runs/release/v1.5.0/` and its SHA256SUMS; the v1.4.0 report (runs/reviews/release-legal-audit-v1.4.0.md) and its notes
N1-N7; what is new since v1.4.0: patches 0016-0020 (HOME option touching APT's home-menu path, gyro pin, mic read,
stereo touch, the debug patch with breakpoints, watchpoints and registers; framing it as "a debugger-class observer:
it gates and decrypts nothing", 911.7 N1), the test-app hooks (stereo, mic, home, bp, watch), examples/debug_break.py,
tests/data/p1[123]-golden.json, docs/commit-map-g13.tsv (home paths replaced by `<user>`), the release notes'
claims. Fixes that fall outside core/ get folded in; one inside core/ restarts at step 4 (section 3). A legal call goes
to Guy (AskUserQuestion). The audit runs **before** P2.

## 8. Users to tell (step 14)

Order (912): build the new PC folders, tell each user the new deploy ids, then switch the STAMP. The PC py route already
runs a phase 13 core (deploy-py-cd85362898: dev DLL 42cde0de, code 7d210438a0), so nobody is blocked meanwhile.
- `deploy_win.py` with CORE_DLL = the attested DLL, AZHOST_EXE/HOST_DLL from the v1.5.0 Windows host zip,
  BUILD_INPUTS = runs/p14/attested/build.inputs → `deploy-win-<sha10>`. `deploy_py.py` from a PC clone of tag v1.5.0
  (BASE = the tag commit, CORE_FROM that folder, INPUTS the same build.inputs) → `deploy-py-<sha10>`. Gate: lazfp Mac
  = PC, py stamp_mismatch empty, `GATE lane-pc PC PASS`.
- Tell 3DS-MCP (pyjobs: the py id), 3DP (boot jobs use a deploy-win-* name; one normal job on the new folder, as 911.6),
  Gen3D (lazpy.4; the v1.0.0 and v1.4.0 fixtures load on lazpy.4, so its states should load; check: Gen3D's own
  states). Message only running sessions and skip the sessions Guy left out; if a session is not running, note it in
  the handoff.
- Optional before the tag: if a 3DP session is running, one job on DRY=1 opt-in folders built from the candidate
  (911.6 route). Skip it if none is running.

## 9. Test plan

| Behaviour to prove | Exact input | Tool, and what a pass looks like |
|---|---|---|
| Both release cores are lazpy.4 and carry the 12 lazpy_ exports | 4c dylib; 4a artifact | gate_f2 symbols PASS (Mac); CI gate_f2.txt + load-test job (Windows); release_check exports row PASS |
| Both cores come from the same core/ | both build.inputs | the inputs-line diff prints nothing |
| No key material in cores, assets or history | staged folder; history | CI key search job; release_check keyblob + check 13 PASS, 0 hits |
| States from older releases still load | runs/release-fixtures/v1.0.0, v1.4.0 (Mac); the PC copies | test_release_fixture `2 passed` on each machine's release core |
| This release's fixture exists for later releases | build/testapp.3dsx, 600 frames | mkfixture v1.5.0 rc 0 on darwin and win32, then `3 passed` |
| Phase 10-13 behaviour on the shipped cores (debug, HOME, mic, stereo, gyro, live) | source app build/testapp.3dsx + .elf, tests/data/p13-golden.json | `p11_e2e.py --phase 13`: `31/32 PASS, 1 SKIP` (18 bp_it, no IT block in the ARMv6K app), golden equal; Mac 4c dylib and PC attested DLL |
| A fresh clone follows the README and the full suite passes | bundle of main + staged release via --release-base | clone_check rc 0 (Mac: 0 failed; PC: w7 0 problems) |
| CI live config works on a runner-like setup | v1.0.0 release app (no ELF), route b, optional inputs | step 7: 0 failed, winlive 0 problems |
| The route-a skip fires where breakaway is refused | `_breakaway_ok` turned False | L1 unit test skips with "no breakaway:"; plant RED |
| Release folder is right (inherit model, pins, notices, host zips, sentences) | runs/release/v1.5.0 | release_check --pre-push (exit line 1); `--self-test` and `--plant-red` pass after L1 |
| Push carries nothing private | origin/main..main | pushcheck parts 1, 3, 4, 5 PASS; empty stdin FAILs by design |
| Published equals staged | gh release download | 13 digests match, SHA256SUMS equal |
| No-compiler route from GitHub | tag v1.5.0 | PC `clone_check --no-build` pass; macos-live host: release 0 failed/errors |
| Users' routes run the release | new deploy folders | lazfp equal, lane-pc smoke PASS, 3DP one job PASS |

Sizing. Not too narrow: every shipped binary (two cores, two host zips) gets one run on its own system, and the debug
features get the 32-check E2E on the attested DLL. The PC phase 13 E2E has so far run only on dev DLLs (r4, r5),
which are not the bytes that ship. Not overkill: `--phase 13` already includes phase 11's and 12's checks, so those
phases get no separate runs. gate_c and the G gate are left out because the clone's full suite covers their code
paths. The live features are proved once through the clone suites and once through the runner simulation (that run
proves different inputs: release app, route b). Each fixture runs once per machine. Not edge-heavy: the only edge
cases are the two that bit v1.4.0 and phase 13 (inputs a runner cannot make, refused breakaway). The rest is the
common path a user takes: fetch, boot, run the suite.

## 10. Risks

| Risk | Sign | Answer |
|---|---|---|
| Release app lacks ELF/hooks and more tests depend on it than L1 found | step 7 or 9b fails at setup | add the caller to `source_app`; D3's flip if it is more than a handful |
| Mac load breaks time bounds (state boot 2.5 s, crash 1.0 s) | 9a or gate_f2 r2 FAIL on timing only | rerun at load under 10 (911.4 lesson); never loosen a bound for the release |
| core-win64 red, or its inputs differ from the Mac's | 4a fails / inputs diff | one fix round (+1.5 h); a second goes to the handoff |
| Live dispatches red after publishing | step 13 summary line | CI-only fix commit, P4 under the same grant; not a re-release |
| Push check finds home paths in briefs | pushcheck part 3 | step 1 runs it early; write briefs with relative paths |
| The 37 accepted history hits change | check 12 count is not 37 | read the new hits; a new one is fixed before P2 |
| Audit wording fix lands inside core/ | audit report | both cores rebuilt, steps 4-11 again |
| openssl@3 unpinned too early | release_check OpenSSL keg row | stays pinned until the final pre-push; Guy runs the unpin |
