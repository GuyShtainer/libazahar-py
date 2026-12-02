# Phase 9 plan: exact-frame inputs, the Windows load leak, what the sibling projects keep rebuilding, and v1.4.0

Revision 0, 2026-12-03, opus planner (laz-900). Plan only: nothing here has been built or run. Next: one opus review
loop, its revision, then building (approved by Guy after that revision); push, tag and publish still need his word.
The plan ends at a **staged** v1.4.0 that passed every pre-push check, the legal audit included.

## 0. Reading this plan

Inputs: the parked step `docs/status/lazpy/6-parked/833-c3-exact-inputs.md` (laz-833), the leak
`docs/status/lazpy/5-done/829-b9-load-handle-leak.md` (laz-829), the asks in laz-500, a read-only sweep of the three
projects that use this library (Gen3D, 3DP, 3DS-MCP), `docs/plans/phase-8.md` (structure, release list C6),
the pinned Azahar source (commit 219d743a, read in our own unpacked copy under `dl/`), the learn skill's
headless-host playbook (method step 9 and its gotchas). Hours book to `phase-9`; evidence under `runs/p9/<step>/`
(gitignored), named on each item's Evidence line. Items: laz-900 (phase), 901-912 (one file per step, section 4).

**Where things run** (Guy 2026-12-01 "move work to mac"; 2026-12-03 the PC is on again, "check that its perfect on it
as well (windows 10)"):
- **Mac**: every emulator, make and pytest job, one at a time under the Mac lock: a `mkdir` lock at
  `$(git rev-parse --git-common-dir)/../runs/p9/mac.lock` (one path for every worktree), holding an `owner` file
  (lane, pid, start time from `date`). Before each emulator start: free RAM >= 2 GB + 0.6 GB per copy, at most 2
  copies. Other projects' Mac jobs (3DP's own lock) are never touched; other work comes first if it asks for the Mac.
  Our runs call the library directly; the toolkit's `EMU_HOST` routing flags are not ours and stay as they are.
- **PC** (Windows 10 Pro): one job at a time under the PC lock `D:/lazpy/p8/pc.lock`, lanes under `D:\lazpy\p9\<step>`,
  scripts shipped by tar through `runs/p8/bin/pc` (runners.md, PC section), devkitARM r67.1, free-RAM rule as above.
- **CI** (hosted runners) is extra evidence, never a replacement for a PC or Mac gate. It is also the only route that
  builds the **release** Windows core (`core-win64.yml`, attested) and the prebuilt host zips (`host-bin.yml`); both
  need the commit on GitHub, so both wait for Q1 (a branch push).
- Every step that changes behaviour passes on **both** machines: the Mac gate and the PC (Windows 10) gate.

**The full gate** (G), per machine, in a fresh tree, once per batch (Guy's large-batch rule): `make check && make &&
make test-host && make test-version`; `LAZ_REQUIRE_EMULATOR=1 python -m pytest -q -rs --junitxml runs/p9/<step>/full.xml
tests/python`; `python3 -I tools/skips_check.py runs/p9/<step>/full.xml --list w7` (each new live test adds its allowed
skips there); `python3 -I tools/docs_check.py`. Expect "N passed" with only the listed skips and **no xfail left for
laz-829** if the leak is fixed.

**Fixed points.** The 1.x promise (keyword-only, nothing removed or renamed; every new name below joins the promise
at v1.4.0). The release-state fixtures under `runs/release-fixtures/` must load on the new core on their own system
(`test_release_fixture.py`), so **no patch may change the savestate archive**; a fix that would is a stop and a
question for Guy. No speed claims (rule 7); exact inputs claim frames, not speed. Privacy and legal: `rules.md` 1-4.

## 1. What phase 9 delivers

| ID | What | For whom (source) | Benefit | Cost |
|---|---|---|---|---|
| X1 | `run(..., exact_inputs=True)`: every scripted input reaches the guest on its scripted frame, zero jitter, repeatable, same frames on macOS and Windows | Gen3D, 3DS-MCP (theirs, quoted: Gen3D's movie port "not ported ... `movie path: azahar only`"; all three play input scripts from the SD as a workaround) | high, recurring | core patch + host + Python |
| X2 | `CStick(x, y)` input item (libretro right analog, which our core maps to the C-stick) | 3DS-MCP (our inference: its backend refuses sticks) | low | tiny, inside X1 |
| L1 | The Windows state-load leak (about 2.2 semaphore handles per `load_state`) fixed in the core | us (laz-829), Gen3D (its Windows restore boots) | medium | unknown: a locate-then-fix ladder, timeboxed |
| L2 | Gen3D's Windows restore-boot crash probed: "`azh_boot` OSError 0xc000001d (Windows illegal instruction) on restore boots in 2 of 3 side-by-side jobs" (theirs, quoted; they retry 3 times) | Gen3D | medium | probe only; fixed here only if L1's fix or one small patch covers it |
| E1 | `stop_on_fault=True`: an unmapped guest read or write stops the batch with the address, the PC and the kind (`RunResult.fault`) | 3DP (theirs, quoted: "Azahar ignores unmapped writes"; two console crashes in a day were caught only on the console) | high for them | small core patch at the single `MemorySystem::UnmappedAccess` choke point (pinned `src/core/memory.cpp:569`) |
| E2 | svc 0x11 `GetCurrentProcessorNumber` implemented (it is `nullptr` in the pinned `svc.cpp:2258`) | 3DP (theirs, quoted: not implemented, "so boot stalled") | medium | tiny core patch |
| E3 | Watch rows read once more at a guest exit (the last `WatchRow` of the batch) | 3DP (theirs, quoted: "after a guest exit the Emulator is closed, so the read comes back as null"), 3DS-MCP ("Unproven: the ring read when ... closes the app") | medium | host C, in ABI 6 |
| E4 | `libazahar.elf.symbols(path)`: a pure-Python ELF32 symbol reader (name to address and size); `watch`, `memory.read` and the CLI accept names through it | all three (our inference: 3DP calls `nm` up to four times per run; Gen3D parses `.nm` files because "the PC has no devkitARM nm") | high, recurring | Python only |
| E5 | `libazahar.images.stats(screen_or_png)` with no numpy: distinct colours, mean luma, digest | 3DP (theirs, quoted: without numpy "all five runs show 0 vblanks (a false run)"), Gen3D (our inference: it wrote its own PNG decoder) | medium | Python only, reuses the host-PNG reader |
| E6 | `python -m libazahar run` gains `--sd-seed`, `--watch NAME_OR_ADDR:WORDS` and `--elf`, so a sibling wrapper becomes one CLI call | all three (our inference: each rebuilt a subprocess-and-JSON wrapper) | medium | Python only |
| R | v1.4.0 staged: both cores rebuilt (`lazpy.3`), the release tooling's new layout, the audit's follow-ups (laz-845), the legal audit | everyone | - | the release list (step 911) |

**Considered and left out** (each with its reason): a step-wise remote `Emulator` over ssh (3DS-MCP rated it M-L;
every project already has a batch route; next phase if they ask); faults on writes to read-only code pages (the JIT
writes through the page table with no permission check: a fastmem change, risky for speed and correctness); a
free-RAM admission in the slot pool (no direct ask; each project's cap is its own policy); app argv and relaunch
inside one `Emulator` (rare; argv needs the 3dsx loader); HOME, motion and the 3D slider (HOME needs system data,
rule 1); state metadata and a "keep going through `svcBreak`" option (minor; one-line workarounds); guest dynarec
(a future Gen3D study, no repro yet). The errors complaint is already met: every library error derives from
`LibAzaharError` and `ArgumentError` is also a `ValueError`.

## 2. Design decisions to settle first (step 902, desk only)

**X1, why inputs jitter today and what the patch does.** Today's input path: `retro_run` polls once, and the HID pad
callback (about 234 Hz, `hid.cpp:320`) and the IR_RST callback (a period the guest chooses, `ir_rst.cpp:144`) read the
frontend's held state when they fire. A typical app reads shared memory just after VBlank. A change applied at the
`retro_run` boundary is in shared memory only after the next poll, which lands before or after the app's read
depending on the poll's phase: 0 or 1 frame late (phase 2's one-frame allowance). The stock movie route cannot fix
this: it is consumed in stream order across record types, and the IR_RST timer starts when the guest says (laz-833).
Two candidates, the design note picks one with evidence from the source:
- **(b) recommended: frame-keyed lookup in the pollers.** Patch 0012 adds `lazpy_exact_inputs(table, n, first_frame)`.
  While a table is set, each poller (pad, touch, IR_RST, C-stick) takes the scripted state of **the frame whose VBlank
  is the first after now + its own poll period**, so the last poll before VBlank N always carries frame N's state,
  whatever the poll phase and whatever period the guest chose. No stream, no cursor, nothing serialized; it works on
  any batch, after `load_state` too. Circle-pad averaging (`hid.cpp:232`) stays as the console does it; the note
  computes the frame each circle value becomes visible, and the gate expects that frame.
- **(a) fallback: the parked route.** One cursor per record type in `Movie::Play` (`movie.cpp:237-346`), Python writing
  a `.ctm` per poll from the poll schedule, playable only from boot; it restores commit 1ad80b8's host code (host
  `movie.c`, `azh_movie_play`, the worker's movie argument) in the same ABI bump. Its cursors must not enter the
  archive (`movie.cpp:154` already serializes `current_byte`).
Decision rule: (b) unless the source read finds a poller that cannot know the next VBlank tick; then (a), and the
API becomes "first batch after boot only" (an `ArgumentError` otherwise). Patch 0006 (`lazpy_movie_play`) stays
exported either way.

**ABI 6** (one bump for everything; `AZH_STATE_META_ABI` stays 3): a batch flag `exact` that hands the batch's input
table to the core; the C-stick in the input record; `stop_on_fault` and a fault record (address, PC, read or write,
frame); the exit-time watch row. Python: `run(..., exact_inputs=False, stop_on_fault=False)`, `CStick`,
`RunResult.fault` (None or `MemoryFault(addr, pc, write, frame)`), `libazahar.elf`, `images.stats`. On a core older
than `lazpy.3`, or the stock core, `exact_inputs` and `stop_on_fault` raise `NeedsLazpyCore` naming `lazpy.3`.

**L1, the ladder** (each rung only if the last did not name the owner; timebox 3 h of agent and main time in all):
(1) read `System::LoadState` and the objects it recreates for anything that owns a condition variable or semaphore and
is replaced without being destroyed (the laz-829 shape: winpthreads, two semaphores per condition variable); (2) Mac:
an unstripped dev build of the lazpy.3 core, 20 loads under `MallocStackLogging=1` and `leaks` (a shared_ptr cycle
shows as a root cycle with its allocation stack); (3) PC: a scratch host (never merged) that patches the core DLL's
import of `CreateSemaphoreW`/`CreateSemaphoreExW` to log `RtlCaptureStackBackTrace` RVAs, symbolised with the dev
DLL's map. Not found in the box: v1.4.0 ships without L1, the strict xfail stays, and the reason is written (Q3).

## 3. Lanes and builders

Sonnet builders in worktrees `.claude/worktrees/<lane>` on branches from main, each from a brief filled from
`docs/briefs/TEMPLATE.md` (steps with `file:~line` anchors, a planted fault per step that must go RED, one gate,
the hand-back of about 15 lines plus `/tmp/libazahar-py-<lane>-report.md`). The main loop makes worktrees, merges and
commits on main; builders commit only in their lane. Lanes without machine work run in parallel; machine jobs queue
on the Mac lock and the PC lock.

| Lane | Item | Builds | Machine |
|---|---|---|---|
| `extras` | 907 | E4, E5, E6 (Python, tests, USING) | Mac (fast tests only) |
| `core9` | 903 | patches 0012 (X1), 0014 (E1), 0015 (E2), 0005's suffix to `lazpy.3`, `LAZPY_REV=3`; the Mac core build | Mac |
| `probeapp` | 905 | `testapp-probe/`: a third small app (GPLv3, like `testapp-tone/`): an unmapped write at a set frame, svc 0x11's value, C-stick readings, all logged per frame. The main test app and its fixtures stay as they are | Mac (devkitARM r67.1 if present, else the PC) |
| `host9` | 904 | ABI 6, X1's host and Python side, X2, E1's stop, E3, the live tests | Mac, then PC |
| `leak9` | 906 | L1's ladder and patch 0013; L2's probe | Mac, PC |
| `rel9` | 910 | release tooling for a release with two new cores; laz-845's follow-ups merged in | Mac (self-tests) |

## 4. Steps

| Step | What | Hours | Gate (where) |
|---|---|---|---|
| 901 Preflight | Items 901-912 made; `runs/p9/` and the Mac lock helper (a 20-line script in `tools/`, mapped); Mac: Homebrew `openssl@3` is still 3.6.5 (it is today; no `brew upgrade` until the core build is done), devkitARM r67.1 present or not, Docker present (it is) and the pinned ubuntu image pullable by digest (Q2); PC: reachable, the PC lock free, free RAM and disk; both machines hold the release fixtures; runners.md gains a Mac section (lock, RAM rule) and a p9 PC line, then `mkmap`, `map_check` | main 0.5 | a preflight record in `runs/p9/901/` with each check's line; any missing piece is named with its fallback |
| 902 Design | Opus, desk only, in the pinned source: X1's note (section 2: the jitter cause confirmed or refuted; (a) or (b); the frame each kind becomes visible, circle averaging included; the C-stick path); ABI 6's exact table; E1's fault hook and what a guest sees after it (the access still behaves as stock); E3: whether guest memory is still mapped when the exit stop arrives; L1 rung 1. Written to `docs/research/p9-design.md` | opus 0.5 | the note answers each question with `file:line` in the pinned source; the main loop checks the API names against USING's promise before briefs go out |
| 903 core9 | Patches 0012, 0014, 0015, the rev bump; `tools/build-core.sh --detach` on the Mac (nice'd, unattended about 1-2 h); `build.inputs` recorded; `gate_f2` keyblob and symbol checks | sonnet 0.5; machine 1-2 h | Mac: the build's exit 0; `gate_f2 --only keyblob,symbols` PASS; `tests/gate_c.py` "28 passed, 0 failed" on lazpy.3; every release fixture loads (`test_release_fixture.py`); planted: an archive change in a patch makes the fixture test RED |
| 904 host9 | ABI 6 (host, `_abi.py`, `HOST-API.md`); the exact table and flag; `CStick`; `stop_on_fault` and `RunResult.fault`; the exit watch row; `NeedsLazpyCore` on old cores; USING sections 4, 7, 10a ("What repeats" gains exact inputs), 12a. Tests: fake-worker tests for every new argument and refusal (CI fast); `test_exact_inputs_live.py`; `test_fault_live.py`; `test_exit_watch_live.py` | sonnet 0.7 | Mac G on lazpy.3; then the PC G on the dev Windows core (908a). X1's gate: buttons, ZL/ZR, circle pad, C-stick and touch, 30 changes each, 3 repeats: every change seen on the frame 902 predicts (0 for buttons, ZL/ZR and touch), zero jitter, the same frames on both machines, and the same again on a batch started after `load_state`; planted: the flag dropped in the host makes it RED. E1: the probe app's write stops on its frame with its address. E3: the probe app's last row read at exit |
| 905 probeapp | `testapp-probe/` and `make testapp-probe`; `make clean` first and `strings -a` holds no home path (playbook gotcha) | sonnet 0.2, main 0.2 | builds; its per-frame log parses in a host test |
| 906 leak9 | L1's ladder (section 2), then patch 0013 with the owner named in its header; `test_handles_live.py`'s strict xfail removed when it XPASSes. L2: on the PC, 3 rounds of 2 side-by-side restore boots on v1.3.0's core, then on lazpy.3; a repro gets one look (CPU-feature or JIT cause), a fix only if it is one small patch; else the finding goes to Gen3D through Guy | sonnet 0.5, main 0.8 (PC waits included) | PC: 60 loads within the 5 % bound on the dev Windows core with 0013, XPASS turned pass; Mac: the descriptor variant passes; the fixtures still load (no archive change). Not found in 3 h: the xfail stays (Q3) |
| 907 extras | E4 (ELF32 little-endian, `.symtab` and `.dynsym`, refuses anything else with a clear error; the test app's `.elf` as the fixture; names through `watch`, `memory.read` and the CLI); E5 (stdlib only, the host's own PNG format); E6; USING and the examples | sonnet 0.35 | Mac fast tests, CI fast on the branch; planted: a wrong section offset goes RED; one live CLI run on each machine |
| 908 Windows core | (a) **dev**: `tools/build-core-win64.sh --build` in Docker on the Mac, in the pinned `ubuntu:26.04` image by digest, timeboxed 1 h to a first DLL (Q2); it feeds 904 and 906's PC gates. (b) **release**: one `core-win64.yml` dispatch on branch `p9` after 903 and 906 merge (Q1): build, key search, clean-runner load test, leak check, attestation; at most one fix round | main 1.2 (CI unattended about 2 h) | the attested artifact; its exports include `lazpy_exact_inputs`; then the PC G on that DLL (step 909) |
| 909 Merge and as-built | Lanes merged in order extras, core9, probeapp, leak9, host9. Opus as-built review of the whole diff (names and arguments against the promise, ABI 6, the patches against the pinned source, archive untouched), sonnet fixes. Then G on the Mac and G on the PC (the release Windows core from 908b), and `test-windows.yml` on the branch as extra evidence | opus 0.3, sonnet 0.2, main 1.5 | both G pass; `test-windows.yml` green; the review's findings closed |
| 910 rel9 | Release tooling for a release whose **macOS core is new for the first time since v1.0.0**: `release_check.py`'s inherited-asset model (`inherited_names`, today seven assets re-uploaded from v1.0.0) becomes "both cores, both notices, the build tarball and `SOURCE.md` are this release's; the source, OpenSSL and system-archive tarballs and `testapp.3dsx` stay byte-identical to v1.0.0's"; `mkrelease.sh` and `fetch.sh` (`lazpy.3` zip names and pins, `REL_TAG`); `mknotices` from the new link line; laz-845's N6 and N4 merged from `audit-fu` (N5 waits for Guy). Self-tests with a planted red per new check | sonnet 0.4, main 0.4 | `release_check.py --self-test` all pass, each new check RED on its planted fault |
| 911 Stage v1.4.0 | Section 5's list, up to the staged, audited candidate | main 3.5, audit 0.3 | `release_check.py --pre-push` PASS; both fresh-clone runs pass; the audit says shippable |
| 912 After Guy's word | push main, CI green, tag, publish; the post-publish checks (the no-compiler route from GitHub on both machines; `macos-live` with `host: release`); STATUS and notes updated from "not yet run"; tell Gen3D, 3DP and 3DS-MCP the new deploy ids **before** any shared deploy (Gen3D remakes its state checkpoints after it) | main 1.5 | as phase 8's D5; not part of this plan's exit |

## 5. Staging v1.4.0 (step 911, in this order; the playbook's step 9 order)

1. Version 1.4.0 and docs: README, STATUS (each new row names its item), USING, HOST-API, release notes; every claim
   that needs the published release (the no-compiler route) written as "not yet run".
2. Fixtures: every older fixture loads on lazpy.3 on its own system (Mac and PC); make the v1.4.0 fixtures with
   `tools/mkfixture.py` on both.
3. Candidate: `tools/mkrelease.sh v1.4.0` on the Mac with the Mac core (`build-core/`) and the attested Windows core
   artifact (908b); host zips from one `host-bin.yml` dispatch on the candidate commit (Q1); `make clean` app builds.
4. Fresh-clone runs from a local bundle on **both** machines (`tools/clone_check.sh`, full suite, emulator
   required, `--list w7`): the final behaviour check before staging.
5. `release_check.py --pre-push` on the staged folder. Check 13 (the key-bytes history scan) runs on the Mac, which
   is open to this work again, so it must say PASS, not SKIP or PEND.
6. A private side test with the sibling projects' own scripts on the candidate core, details outside the repo (S12):
   Gen3D and 3DP asked first, through Guy, with the candidate's path; their verdicts recorded privately.
7. **release-legal-audit** on the tree, the full history and every staged asset (mandatory), then its wording fixes,
   a restage (the build tarball and `SHA256SUMS` move: compare the old and new sums), pins committed, the pre-push
   check last, no commit between it and the future tag.
8. Stop. Report the staged folder, the sums and the audit to Guy. Push, tag and publish are step 912, on his word.

## 6. Hours

Grounded in `docs/hours.tsv`: phase 8's C (two releases and the Windows core) took 9.2 h, D (v1.3.0) 4.9 h; a sonnet
build step 0.03-0.47 h; an opus review 0.10-0.30 h; a release with its audit 3.7-6.4 h of main loop; a new CI build
route 4.9 h (W5, ten rounds), one round of an existing route about 1.5 h.

| Part | Sonnet | Opus | Main | Total | Range |
|---|---|---|---|---|---|
| 901-902 preflight and design | 0 | 0.5 | 0.5 | **1.0** | 0.8-1.5 |
| 903-907 lanes (machine waits included) | 2.25 | 0 | 1.0 | **3.25** | 2.5-5 |
| 906's ladder beyond rung 1 | (in above) | 0 | 0.8 | **0.8** | 0.3-2.5 (boxed at 3) |
| 908 Windows core (dev and release) | 0 | 0 | 1.2 | **1.2** | 0.8-3 |
| 909 merge, review, both full gates | 0.2 | 0.3 | 1.5 | **2.0** | 1.5-3 |
| 910-911 tooling, staging, audit | 0.4 | 0.3 | 3.9 | **4.6** | 3.5-7 |
| **Phase 9 to a staged v1.4.0** | 2.85 | 1.1 | 8.9 | **12.9** | 9.4-22 |
| 912 after Guy's word (not in the total) | 0 | 0 | 1.5 | 1.5 | 1-2.5 |

Unattended machine time apart: the Mac core build (1-2 h), CI core build (about 2 h), host-bin (about 0.5 h).
Hour-saving choices taken: one ABI bump and one core rev for all five core-touching items; one full gate per machine
per batch; the Docker dev route instead of CI rounds for every Windows iteration; the probe app instead of touching the
main test app (no fixture rebuild); the extras lane runs first, with no core dependency.

## 7. Risks

| # | Risk | Guard |
|---|---|---|
| 1 | X1's frame-keyed lookup assumes each poller can know the next VBlank's tick; if not, only the boot-only movie route remains | 902 decides with `file:line` evidence before any brief; (a) is written as the fallback |
| 2 | A patch changes the savestate archive and old states stop loading (Gen3D's checkpoints, the release fixtures) | the fixture test on both machines in 903, 906 and 909, with a planted archive change; a needed archive change stops for Guy |
| 3 | The leak is not found without a debugger | the three-rung ladder, boxed at 3 h; shipping without it keeps today's harmless rate (about 2 handles per load) and the strict xfail |
| 4 | The Docker dev DLL differs from the attested CI DLL | dev DLLs only feed lane gates; the PC full gate (909) and the fresh clone (911) run on the attested DLL |
| 5 | The Mac is shared (other, 3DP's jobs) and a long core build competes for it | nice'd, one job under our lock, the free-RAM rule; other first |
| 6 | Branch pushes for CI need Guy's word, and a red run mails him | Q1 asks once for one branch; each workflow runs only after the same steps pass on the PC or the Mac |
| 7 | New public names freeze at v1.4.0 | 902 and 909 check every name and argument against USING's promise |
| 8 | Hosted macOS runners often never start | they are extra evidence only; the Mac gate is the proof |
| 9 | The core's unmapped-access log runs on hot paths a buggy app hits often | the hook counts and keeps the first record only; no per-access allocation |

## 8. Open questions for Guy

| Q | Question | Recommended |
|---|---|---|
| Q1 | May we push a branch `p9` (not main, no tag) to GitHub so `core-win64.yml` and `host-bin.yml` can build the release Windows core and the host zips? Each run only after the same steps pass locally | yes: these builds exist only in CI; at most two core-win64 rounds |
| Q2 | A Docker dev route on the Mac for Windows core builds during the phase (the image already pinned in `core-win64.yml`, pulled by digest; nothing from it ships)? | yes, boxed at 1 h; else each Windows iteration costs a CI round |
| Q3 | If the leak's owner is not found within 3 h, ship v1.4.0 without the fix (the strict xfail stays)? | yes; the rate is harmless and exact inputs should not wait |
| Q4 | The sibling extras: E1-E6 in, the remote `Emulator`, read-only code faults and RAM admission out (section 1)? | yes as listed |
| Q5 | Ask Gen3D and 3DP to run their own scripts on the v1.4.0 candidate before the push (step 911.6)? | yes; their first smoke found a crash at 1.0 |
