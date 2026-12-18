# Phase 14 plan: release v1.5.0 (phases 10 to 13 published)

| Rev | Date | By | What |
|---|---|---|---|
| 0 | 2026-12-18 | opus planner (laz-1400) | First draft from the v1.4.0 route (items 911, 912; phase-9.md sections 3-6) and a desk read of main 0ae6332. |
| 1 | 2026-12-18 | opus planner (laz-1400) | Takes docs/reviews/p14-review.md (go after fixes: 3 B, 9 S, 9 N) and Guy's two answers. The only revision; execute after it. |

## Revision 1: what changed

- B1: `unzip` added to the msys2 install lists of test-windows-live.yml and host-bin.yml's Windows job (L1). Proof:
  P1's push-time live log gets past the fetch step.
- B2: step 4c becomes `sh tools/build-core.sh --detach` (it reads only `$1`; --detach adds nice and nohup), then a wait
  on build-core/build.pid with `kill -0`.
- B3: w7.txt gets the Windows skips fast.txt got in 817b22b (Mac-side tool, APFS clone), plus any others L1 finds.
- S1: the route-a tests in test_live_windows.py set `LAZ_LIVE_ROUTE=a` themselves, besides the route_a fixture.
- S2: winlive.txt is seeded from run 47067692972's `-rs` lines plus the no-breakaway lines, not from the PC.
- S3: the PC gets the Mac's source app (build/testapp.3dsx + .elf, f076f4a2) for steps 6 and 9b; no r67.1 rebuild.
- S4: mkfixture gains `--app PATH`. Both v1.5.0 fixtures are made with the v1.0.0 release app ba106998, as in v1.4.0.
- S5: step 13's PC no-compiler clone passes the same deviations as 9b. `--app-dir` works on the `--no-build` path too.
- S6: new step 9c, a Mac runner simulation in 9a's clone.
- S7: new step 3a, the legal audit's source half, right after P1 and beside the core builds.
- S8: Guy answered 2026-12-18: switch the PC shared install after publishing, telling users first = yes; CI-only fix
  pushes after publishing = yes. Anything that touches released code or files asks him. Publishing is approved.
- S9: a stated fallback for a Mac that stays loaded (section 4, step 9a).
- Nits: N1 exit line 1 names `--gate-f2`; N2 fetch.sh:216 comment; N3 PC staged copy and file:// path; N4 the helper
  builds on testapp_log.hook_skip_reason, plus the full caller list; N5 risk row; N6 notes on debug_break.py; N7
  push-time live runs are not results; N8 step-7 fixes ride in the step-8 commit; N9 cost 8-10 h, L1 75 min.
- Test plan: two rows added (runner fetch step, Mac runner simulation).

Item: laz-1400. Not covered here: editing v1.4.0's release page notes, laz-845 N5, the GitHub Support purge,
`brew unpin openssl@3` (the main loop gives Guy that command).

## 1. Goal and exit gate

Goal: v1.5.0 on GitHub with both lazpy.4 cores (an attested Windows DLL from CI and a fresh Mac dylib), both host zips
from host-bin (host ABI 10), the four v1.0.0 assets carried over byte for byte, notes that cover phases 10 to 13, and
the users moved over to it.

Exit gate (each line recorded in laz-1400's Evidence):
1. `release_check.py runs/release/v1.5.0 --inherit v1.0.0 --gate-f2 runs/p14/attested/gate_f2.txt --pre-push`: every
   check PASS except check 12, and check 12 fails only on the 37 history hits accepted since v1.2.0. Check 13 must
   PASS with 0 hits.
2. Fresh-clone runs pass: PC clone_check rc 0 with `skips_check --list w7` reporting 0 problems; Mac clone_check rc 0
   with 0 failed (or the S9 fallback in step 9a).
3. release-legal-audit says SHIPPABLE, on both halves (step 3a and step 11). Every should-fix it raises is fixed or
   written down.
4. The release is published with every staged file. Each downloaded file matches the staged SHA256SUMS, and the
   SHA256SUMS file itself is byte-identical to the staged one.
5. After publishing: test-windows-live (dispatched) prints `RESULT: PASS`; macos-live `host: release` has a pytest
   summary line with 0 failed and 0 errors; the PC no-compiler clone from GitHub passes.

## 2. Decisions (each says how to flip it)

- **D1 New Windows CI run: yes.** The newest core-win64 run is 47047057862 (12-03, p9, lazpy.3), and phase 13 made no CI
  DLL. core-win64.yml:280-281 already lists the 12 exports.
- **D2 Fresh Mac release core: yes.** The current dylib 7edec3b9 matches today's core/, but its build.inputs `head=` is
  4702af6, a commit id from before the rewrite (v1.4.0's audit S1 problem). A full build names a public commit.
  Flip: ship 7edec3b9 and add the g13 line.
- **D3 Test app: keep v1.0.0's `testapp.3dsx` in the release** (inherit route; mkrelease.sh:142 sets APP_SRC_TAG
  v1.0.0 by itself). Tests that need the source app (`build/testapp.elf`, or a hook in `hooks=`) get the named
  optional input `source_app`. Cost to users, which the notes and USING must say: examples/debug_break.py and the
  phase 11-13 hook tests need `make testapp` (devkitARM), so they do not run on the no-compiler or Windows routes.
  Flip: ship the new app plus its ELF (+2 h of tooling, more for the audit to read).
- **D4 The live CI jobs cannot run before publishing** (fetch.sh pins the release being made). Push-time live runs on
  P1 (lazpy.3 core under lazpy.4 tests) and P2 (404 on assets not yet published) say NOT A PASS by construction. Read
  them only for the fetch step (B1). PC and Mac runner simulations (steps 7, 9c) stand in before the tag; the real
  dispatches come at step 13.
- **D5 Pushes go straight to main.** P1 is release prep (needed before the dispatches), P2 is the release commit (the
  tag goes on it), P3 is the docs after publishing. P4 and later are CI-only fixes after publishing (Guy: yes, no ask).
  Each push is preceded by `tools/pushcheck.py --needles -`, with the needles on stdin from the main loop.

## 3. Where each core comes from

- **Mac dylib:** `build-core/azahar_lazpy_libretro.dylib` from step 4c (main checkout, Mac lock, LTO on, `openssl@3`
  3.6.5 still brew-pinned: confirmed 12-18). The unstripped copy in `build-core/build/` feeds mknotices.
- **Windows DLL:** the `core-win64` artifact of step 4a. Download it with
  `gh run download <id> -n core-win64 -D runs/p14/attested`, then run
  `gh attestation verify runs/p14/attested/azahar_lazpy_libretro.dll -R GuyShtainer/libazahar-py`.
- **Same inputs on both:** the `tarball= pin= patch ... drop=` lines of the two build.inputs must be equal (the diff
  prints nothing). These are also lazfp's keys (deploy_py.py KEEP).
- Any change under `core/` after step 4 means both cores are built again and steps 5-11 run again (+1.5 h).

## 4. Steps, in order

Times come from v1.4.0 (911, 912). "Main" means the main loop on the Mac. A lane is a sonnet agent in
`.claude/worktrees/<lane>`, briefed from `docs/briefs/TEMPLATE.md`, that commits only in its own lane. PC work goes
through `runs/p8/bin/pc`, under `D:/lazpy/p8/pc.lock`, in `D:\lazpy\p14\<step>\`. Mac emulator or build work takes
`sh tools/maclock.sh take|wait <lane>`. Waits use `kill -0 <pid>` or Monitor, never sleep-polling.
SRC_APP = the Mac's build/testapp.3dsx + .elf (f076f4a2...). REL_APP = runs/release/v1.0.0/testapp.3dsx (check that
its sha is ba106998... first).

| # | What | Machine, who | Tool / command | Min | Gate line |
|---|---|---|---|---|---|
| 1 | Preflight. Step items 1401-1415 from the template; storage rows for runs/p14. PC: reachable, lock free, RAM >= 3.2 GB, stock core C:/lazpy/probe/azahar_libretro.dll, lazpy.2 core D:\lazpy\p7\w10\repo\dl\lazpy-core\, the PC copies of the v1.0.0 and v1.4.0 fixtures (check: runs/p9/911/fixture-win on the Mac, or a PC folder). Mac: lock free, `brew list --pinned` shows openssl@3, runs/p9/core-lazpy2/, build/testapp-probe.3dsx+.elf. Trial pushcheck on origin/main..main | Mac + PC, main | ls / ssh / pushcheck | 15 | runs/p14/preflight.txt, one line per check |
| 2 | Lane `rel15`: tooling and CI (section 5 L1) | Mac, sonnet | docs/briefs/p14-rel15.md | 75 | fast suite 0 failed; release_check and skips_check `--self-test` pass; planted faults RED |
| 3 | Lane `docs15`, beside 2: version and docs (section 5 L2) | Mac, sonnet | docs/briefs/p14-docs15.md | 40 | docs_check rc 0; fast suite 0 failed |
| 3m | Merge 2 then 3. Checks line; `make check && make && make test-version && make test-host`; Mac fast suite; pushcheck; **P1** | Mac, main | git | 30 + CI 20 | test-windows green on P1; P1's test-windows-live log passes `fetch.sh --lazpy-core --testapp` (B1; the rest is NOT A PASS by D4) |
| 3a | Legal audit, source half (S7), beside step 4: patches 0016-0020, the app hooks, examples/debug_break.py, the notes draft (section 7) | Mac, opus agent | release-legal-audit | 15 | no blocker; any finding inside core/ fixed before 4c starts or as a 4c rerun |
| 4a | `gh workflow run core-win64.yml --ref main` at P1; download, verify the attestation, read gate_f2.txt | CI, main | gh | 26 | green (build, load-test, leak-check, attest); lazpy.4 and the 12 exports; attestation verified |
| 4b | `gh workflow run host-bin.yml --ref main` at P1; zips to runs/p14/host-win, runs/p14/host-mac | CI, main | gh | 2 | `libazahar-py-host-1.5.0-*` zips; SOURCE.md names P1; the Windows one lists the MSYS2 packages |
| 4c | Mac release core (B2): `sh tools/build-core.sh --detach` under the Mac lock, wait on build-core/build.pid with `kill -0`, release the lock | Mac, main (unattended) | build-core.sh | 30-55 | build.exit 0; version `2126.2-lazpy.4`; `head=` is P1; inputs lines equal the CI build.inputs |
| 4d | N1: `mknotices.py ... > NOTICES.md` (runners.md, `--link` from 4c) so it lists 0000-0020; commit NOTICES.md only | Mac, main | mknotices.py | 10 | 21 patch sums equal core/patches; diff touches NOTICES.md only |
| 5 | Mac gates on the 4c dylib, Mac lock, load under 10: `gate_f2.py --ours ... --stock "$LAZ_STOCK_CORE"`; test_release_fixture; `tests/p11_e2e.py --phase 13` on SRC_APP; `mkfixture.py v1.5.0 --app REL_APP`; fixtures again | Mac, main | gate_f2, pytest, p11_e2e, mkfixture | 25 | gate_f2 no FAIL; `2 passed`; `E2E: 31/32 PASS, 1 SKIP, 0 FAIL` + golden equal (8 entries); mkfixture rc 0 (darwin, lazpy.4, app ba106998); `3 passed` |
| 6 | Lane `pc15` (sonnet, PC lock), clone of the 4d commit with the attested DLL and SRC_APP shipped in (S3): make check (llvm-mingw), gcc `make && make test-version && make test-host`; fixtures; `p11_e2e.py --phase 13`; `mkfixture.py v1.5.0 --app REL_APP` (win32), copied back to runs/p14/fixture-win/v1.5.0 | PC, sonnet | runs/p8/bin/pc, cenv.sh | 45 | `test-host ... 0 failed`; `2 passed` then `3 passed`; E2E 31/32 + 1 skip, golden equal; mkfixture rc 0 |
| 7 | PC runner simulation, same lane: the live job's pytest line from test-windows-live.yml with REL_APP in build/ and no ELF, `LAZ_LIVE_ROUTE=b`, `LAZ_REQUIRE_EMULATOR=1`, `LAZ_OPTIONAL_INPUTS="probe_app old_core source_app"`, a junit file, `skips_check.py --list winlive`. Fixes ride in the step-8 commit (N8: tests and workflows only) | PC, sonnet | pytest, skips_check | 25 | 0 failed, 0 errors; winlive 0 problems (lines it never sees do no harm) |
| 8 | Stage: `tools/mkrelease.sh --inherit v1.0.0 --win-artifact runs/p14/attested --host-artifact-win runs/p14/host-win --host-artifact-mac runs/p14/host-mac --out runs/release/v1.5.0`; pins into fetch.sh (section 6, with :216); commit; restage | Mac, main | mkrelease.sh | 10 | 14 files; both core zips `-lazpy.4-`; the restage differs only on the build-files line |
| 9a | Mac fresh clone, load under 10: `clone_check.sh --repo <bundle of main> --branch main --out runs/p14/clone-mac --release-base file://$PWD/runs/release/v1.5.0 --old-core runs/p9/core-lazpy2/azahar_lazpy_libretro.dylib --probe-app build --fixture runs/release-fixtures/v1.5.0`. **S9 fallback:** if the Mac load stays high after about 2 h of tries, and the only failures are the timing tests listed in clone_check's TIMED, publish on the PC clone, the Mac pre-push and the Mac gates of step 5. Rerun later from a bundle of the tag, as 911 did on 12-15 | Mac, main | clone_check.sh | 15-25 | rc 0, 0 failed (or the fallback, recorded) |
| 9b | PC fresh clone (lane `pc15`): ship the bundle and runs/release/v1.5.0 to D:\lazpy\p14\stage; `--release-base file:///D:/lazpy/p14/stage/v1.5.0` (N3), `--stock-core C:/lazpy/probe/azahar_libretro.dll`, the PC lazpy.2 core, `--probe-app`, `--app-dir` with SRC_APP, the PC v1.5.0 fixture | PC, sonnet | clone_check.sh | 20-30 (911.4 took 5 runs) | rc 0; `skips_check --list w7` 0 problems; `clone ok` |
| 9c | Mac runner simulation (S6), in 9a's clone: `LAZ_RELEASE_BASE=file://... sh tools/fetch.sh --testapp --force`, `rm build/testapp.elf`, then macos-live's pytest line with `LAZ_OPTIONAL_INPUTS="probe_app old_core source_app"` | Mac, main | pytest | 15 | 0 failed, 0 errors; every skip names an optional input or a platform reason |
| 10 | Pre-push: runs/p9/911/pre2.sh copied to runs/p14/pre.sh with v1.5.0 and runs/p14/attested/gate_f2.txt; `printf needles \| sh runs/p14/pre.sh runs/p14/pre1` | Mac, main | release_check --pre-push | 5 | exit line 1 |
| 11 | Legal audit, staged-assets half (section 7). Fixes outside core/, restage, compare sums, pins committed if a zip moved. Final pre-push (pre2); no commit after it before the tag | Mac, opus + main | release-legal-audit | 15 + fixes | SHIPPABLE; final pre-push = exit line 1 |
| 12 | Publish: pushcheck, **P2**, test-windows green, `git tag -a v1.5.0 -m "libazahar-py 1.5.0"` on P2, push the tag, `gh release create v1.5.0 --title "libazahar-py 1.5.0" --notes-file docs/release-notes/v1.5.0.md runs/release/v1.5.0/*`, `gh release download v1.5.0 -D runs/p14/dl`, compare | Mac, main | git, gh | 30 | exit line 4; `gh release view v1.5.0 --json name,isDraft,isPrerelease,assets` shows not a draft, not a prerelease, 14 assets |
| 13 | After publishing: dispatch test-windows-live and macos-live (`host: release`, then `host: build`); PC `clone_check --no-build` from GitHub at v1.5.0 with 9b's deviations (S5); docs say published (STATUS, README, notes, `examples/ci/macos.yml` v1.5.0, CI.md); pushcheck, **P3**. A red CI run gets a CI-only fix as P4 (Guy: yes); a fix that touches released code or files asks Guy | CI + PC + Mac, main | gh, clone_check | 45-60 | exit line 5, read from the summary lines, not the run's conclusion |
| 14 | Users (section 8), then close: hours, items to 5-done, ClearCache (own project only: runs/p14 scratch, PC D:\lazpy\p14), handoff, progress page, the `brew unpin openssl@3` command for Guy | Mac + PC, main | deploy_win.py, deploy_py.py | 40 | lazfp Mac = PC; `GATE lane-pc PC PASS`; each user told its new deploy ids before the switch |

Cost (N9): **8 to 10 hours of wall time.** Every v1.4.0 gate ran at least twice, and the suite has doubled to 1223
tests on the Mac. Agent time is about 3.5 h. The Mac load (S9) is the main thing that can stretch it.

## 5. The two lanes (briefs: docs/briefs/p14-rel15.md, p14-docs15.md)

**L1 `rel15`**, files: `.github/workflows/test-windows-live.yml`, `macos-live.yml`, `host-bin.yml`,
`tests/python/conftest.py`, `tests/testapp_log.py`, `tests/python/test_live_windows.py`, the source-app callers,
`tests/data/allowed-skips/{w7,winlive}.txt`, `tools/skips_check.py`, `tools/release_check.py`, `tools/mkrelease.sh`,
`tools/clone_check.sh`, `tools/mkfixture.py`, and their tests.
- B1: `unzip` in the msys2 `install:` list of test-windows-live.yml and of host-bin.yml's Windows job.
- Live job: `LAZ_LIVE_ROUTE: "b"`, `--junitxml live.xml`, a skips_check `--list winlive` step that the result step
  requires. LAZ_OPTIONAL_INPUTS becomes `"probe_app old_core source_app"` in both live workflows. skips_check's
  `--list` choices (:166) gain `winlive`.
- S1: the route-a tests in test_live_windows.py (:44 and any other that asserts `win-a-breakaway`) take `route_a` and
  `monkeypatch.setenv("LAZ_LIVE_ROUTE", "a")` (as test_live_exits.py:330 does). A fast test turns `_breakaway_ok`
  False and expects the "no breakaway:" skip.
- S2: winlive.txt is seeded from run 47067692972's `-rs` skip lines (`gh run view 47067692972 --log`, read-only) plus
  the no-breakaway lines (fast.txt:20-24 and test_live_windows).
- B3: w7.txt gains fast.txt's Mac-side-tool and APFS-clone lines (test_live_remote, test_stage_live, test_live_sd).
  It also gains any other win32 skip added in phases 10-13 (grep test_live_session, test_live_teardown,
  test_p12_mic_host, test_cli).
- N4: `source_app` is one conftest helper built on `testapp_log.hook_skip_reason`. When build/testapp.elf is missing or
  a needed hook is not listed, it calls `_missing(..., "source_app")`. Callers: test_p13_debug_live:36,
  test_p13_live_live:40, test_threads_live:163, test_p11_mem_live:67, test_p12_mic_py_live, test_p12_stereo_py_live,
  test_p12_live_live:41, test_cli.py:507, test_live_peek_live:53, test_p11_app_live, test_p11_live2a_live,
  test_p11_live2b_live, plus any the grep finds.
- release_check `RELEASE_REV = "4"` (:75), its self-test stand-ins, the :290 NOTE and mkrelease.sh:291 name
  `docs/commit-map-g13.tsv`.
- clone_check `--app-dir DIR` on both the build route and `--no-build` (S5). mkfixture `--app PATH` (S4).

**L2 `docs15`**: version 1.5.0 (pyproject.toml:7, python/libazahar/__init__.py:11). Notes covering phases 10-13,
keeping v1.4.0's check-16 sentences word for word. README, STATUS, USING, HOST-API, CI.md. D3's cost note (N6).
examples/ci/macos.yml stays v1.4.0 until step 13.

## 6. Every place a version, sha or pin moves

| Where | From | To | Step |
|---|---|---|---|
| pyproject.toml:7, python/libazahar/__init__.py:11 | 1.4.0 | 1.5.0 | 3 |
| tools/fetch.sh:58 REL_TAG | v1.4.0 | v1.5.0 (REL_TAG_PREV stays v1.0.0: the test app falls back there) | 8 |
| fetch.sh:66-67 LAZPY_CORE_ZIP/SHA (mac), :72-73 _WIN | lazpy.3 names, 6092d50c / 5c90d56b | lazpy.4 names, staged sums | 8 |
| fetch.sh:75-76 LAZPY_HOST_SHA_WIN/MAC | c380ff68 / 7017b941 | staged host zip sums | 8 |
| fetch.sh comments :27, :30, :68, :216 | v1.4.0 / lazpy.3 | v1.5.0 / lazpy.4 | 8 |
| release_check.py:75, self-test stand-ins, :290 NOTE; mkrelease.sh:291 | "3"; g8..g9 | "4"; + g13 | 2 |
| NOTICES.md patch list (N1) | 0000-0015 | 0000-0020 | 4d |
| README.md:10-13, :87; STATUS.md:3 + New-in lines; USING.md:15 + lazpy.3 wording; HOST-API.md:121; CI.md | 1.4.0 / lazpy.3 | 1.5.0 / lazpy.4 | 3, 13 |
| docs/release-notes/v1.5.0.md | phase 10 draft | full | 3, 11, 13 |
| examples/ci/macos.yml:27 | v1.4.0 | v1.5.0 | 13 |
| core/PIN, 0005, build-core-win64.sh count, core-win64.yml, gate_f2.py | already lazpy.4 / 12 | none | - |
| PC STAMP (native deploy-win, py) | check: the native stanza today; deploy-py-cd85362898 | new ids | 14 |

## 7. Legal audit (steps 3a and 11)

The `release-legal-audit` agent (opus, read-only) writes its report to runs/reviews/release-legal-audit-v1.5.0.md
(private, outside git).
- Source half (3a): patches 0016-0020. These cover the HOME option (APT's home-menu path), the gyro pin, the mic
  read, stereo touch, and the debug patch (breakpoints, watchpoints, registers), framed as "a debugger-class
  observer: it gates and decrypts nothing" (911.7 N1). Also the test-app hooks, examples/debug_break.py,
  tests/data/p1[123]-golden.json, docs/commit-map-g13.tsv, and the notes draft.
- Assets half (11): the candidate commit; a bundle clone of main and the tags with origin removed; runs/release/v1.5.0
  and its SHA256SUMS; the v1.4.0 report and its N1-N7.
A fix inside core/ restarts step 4. A legal call goes to Guy (AskUserQuestion).

## 8. Users (step 14; Guy 2026-12-18: switch and tell them = yes)

Order: build the new PC folders, tell each user, then switch the STAMP. Meanwhile the py route already runs a phase 13
core (deploy-py-cd85362898), so nobody is blocked.
- Native folder: `deploy_win.py` with CORE_DLL = the attested DLL, AZHOST_EXE/HOST_DLL from the v1.5.0 Windows host
  zip, BUILD_INPUTS = runs/p14/attested/build.inputs. This gives `deploy-win-<sha10>`.
- Py folder: `deploy_py.py` from a PC clone of tag v1.5.0 (BASE = the tag commit, CORE_FROM that folder, INPUTS the
  same file). This gives `deploy-py-<sha10>`.
- Gate: lazfp Mac = PC, py stamp_mismatch empty, `GATE lane-pc PC PASS`.
- Tell, running sessions only, only the users below:
  - 3DS-MCP: the py id.
  - 3DP: the deploy-win id, plus one normal job on it (911.6).
  - Gen3D: lazpy.4. The v1.0.0 and v1.4.0 fixtures load on lazpy.4; check: Gen3D's own states.
- A session that is not running goes in the handoff.

## 9. Test plan

| Behaviour to prove | Exact input | Tool, and what a pass looks like |
|---|---|---|
| Both release cores are lazpy.4 with the 12 exports | 4c dylib; 4a artifact | gate_f2 symbols PASS; CI gate_f2.txt + load-test; release_check exports PASS |
| Both cores come from the same core/ | both build.inputs | the inputs-line diff is empty |
| No key material in cores, assets or history | staged folder; history | CI key search; keyblob + check 13 PASS, 0 hits |
| Older states still load | v1.0.0, v1.4.0 fixtures (Mac; PC copies) | test_release_fixture `2 passed` on each release core |
| This release's fixture exists | REL_APP, 600 frames | mkfixture v1.5.0 `--app` rc 0 on darwin and win32, then `3 passed` |
| Phase 10-13 behaviour on the shipped cores | SRC_APP, tests/data/p13-golden.json | `p11_e2e.py --phase 13` 31/32 + 1 skip (18 bp_it), golden equal; Mac dylib and attested DLL |
| A fresh clone follows the README and the suite passes | bundle + staged release via --release-base | clone_check rc 0 (Mac 0 failed; PC w7 0 problems) |
| The live job's fetch step works on a real runner (B1) | P1 push | test-windows-live log passes fetch.sh |
| The Windows live CI config works runner-style | REL_APP without ELF, route b | step 7: 0 failed, winlive 0 problems |
| The macOS live CI config works runner-style | REL_APP without ELF in 9a's clone | step 9c: 0 failed, 0 errors |
| The route-a skip fires where breakaway is refused | `_breakaway_ok` turned False | L1 unit test skips "no breakaway:"; plant RED |
| The release folder is right | runs/release/v1.5.0 | exit line 1; `--self-test` and `--plant-red` pass after L1 |
| A push carries nothing private | origin/main..main | pushcheck parts 1, 3, 4, 5 PASS |
| Published equals staged | gh release download | 13 digests match; SHA256SUMS equal |
| The no-compiler route works from GitHub | tag v1.5.0 | PC `--no-build` clone pass; macos-live release 0 failed/errors |
| The users' routes run the release | new deploy folders | lazfp equal; lane-pc PASS; 3DP job PASS |

Sizing. Not too narrow: each shipped binary gets one run on its own system. The debug features get the 32-check E2E
on the attested DLL; phase 13 ran the PC E2E only on dev DLLs. Each live CI config gets a runner-style run before
the tag, and the runner itself is read once at P1 for the fetch step (the defect that exists today). Not overkill:
`--phase 13` includes phases 11 and 12; gate_c and G are covered by the clone suites; each fixture runs once per
machine. Not edge-heavy: the only edge cases are the two that bit before (inputs a runner cannot make, refused
breakaway). The rest is the user's common path: fetch, boot, run the suite.

## 10. Risks

| Risk | Sign | Answer |
|---|---|---|
| More tests depend on the source app than L1 found | step 7, 9b or 9c fails at setup | add the caller to `source_app`; D3's flip if it is more than a handful |
| The Mac stays loaded (state boot 2.5 s, crash 1.0 s bounds) | timing-only fails in 9a or the gate_f2 r2 row | the S9 fallback; never loosen a bound |
| core-win64 red, or inputs differ | 4a red / inputs diff | one fix round (+1.5 h); a second goes to the handoff |
| Live dispatches red after publishing | step 13 summary line | CI-only fix as P4 (Guy: yes); released files touched → ask |
| Push check finds home paths in briefs | pushcheck part 3 | the trial in step 1; briefs use relative paths |
| A new check-12 hit (N5) | count is not 37 | in unpushed commits: fix before P2; in commits public since 12-17: only a force push, Guy's call |
| An audit fix inside core/ | 3a or 11 report | both cores rebuilt, steps 4-11 again (3a makes this early) |
| openssl@3 unpinned too early | release_check OpenSSL keg row | stays pinned until the final pre-push |
