# Phase 9 plan: exact-frame inputs, the Windows load leak, what the sibling projects keep rebuilding, and v1.4.0

Revision 1, 2026-12-03, opus reviser (laz-900). Applies the one review (`docs/reviews/phase-9-plan-review.md`, BLOCK;
table at the end) and Guy's answers; goes to the builders with no second review. Nothing here is built or run yet. It
ends at a **staged** v1.4.0 that passed every pre-push check and the legal audit; main, tag and publish need Guy's word.

## 0. Reading this plan

Inputs: laz-833 (parked, exact inputs), laz-829 (the leak), laz-500's asks, a read-only sweep of Gen3D, 3DP and
3DS-MCP, `docs/plans/phase-8.md`, the pinned Azahar source (commit 219d743a, unpacked under `dl/`), the headless-host
playbook. Hours book to `phase-9`; evidence under `runs/p9/<step>/` (ignored). Items: laz-900, 901-912 (one file each).

**Guy's answers (2026-12-03, word for word in laz-900's notes), binding:**
- Branch `p9` may be pushed for the CI builds: not main, no tag, nothing published, expected-green pushes only.
- No Docker on the Mac. Windows test builds run on the Windows 10 PC (MSYS2) or in CI on `p9`.
- **Hold the release until the Windows load leak is fixed.** The leak fix is an exit condition of v1.4.0.
- The scope stays as planned (section 1). Gen3D and 3DP run their own scripts on the candidate (taken as yes).
- "Perfect on the Windows 10 PC as well": every step that changes behaviour has a Mac gate **and** a PC gate.

**Where things run:**
- **Mac**: emulator, make and pytest jobs one at a time under the Mac lock (`mkdir` lock at
  `$(git rev-parse --git-common-dir)/../runs/p9/mac.lock`, one path for every worktree, an `owner` file: lane, pid,
  start time from `date`); a detached core build releases it in its exit trap (M4). Free RAM >= 2 GB + 0.6 GB per
  copy, at most 2 copies. Other projects' jobs are never touched; other work on the Mac comes first if it asks.
- **PC** (Windows 10, MSYS2): one job at a time under the PC lock, lanes and helper as in runners.md's PC section,
  devkitARM r67.1, the same RAM rule.
- **CI**: extra evidence only, and the only route to the **release** Windows core (`core-win64.yml`, attested) and
  the host zips (`host-bin.yml`); both need a `p9` push.

**The full gate** (G), per machine, in a fresh tree, once per batch: `make check && make && make test-host &&
make test-version`; `LAZ_REQUIRE_EMULATOR=1 python -m pytest -q -rs --junitxml runs/p9/<step>/full.xml tests/python`;
`python3 -I tools/skips_check.py runs/p9/<step>/full.xml --list w7` (each new live test adds its allowed skips there,
each naming the lane evidence that ran it); `python3 -I tools/docs_check.py`. Expect "N passed", only the listed
skips, and **no xfail for laz-829** (the leak fix is in).

**Fixed points.** The 1.x promise (keyword-only, nothing removed or renamed; new names join it at v1.4.0). No patch
may change the savestate archive; any rebuild that refuses an older fixture on its own system is a stop and a question
for Guy (m8), and Gen3D remakes its states either way. No speed claims (rule 7). Privacy and legal: `rules.md` 1-4.

## 1. What phase 9 delivers

| ID | What | For whom (source) | Benefit | Cost |
|---|---|---|---|---|
| X1 | `run(..., exact_inputs=True)`: every scripted input is what every guest read sees during its scripted frame, whatever the read time and the guest's IR_RST period; repeatable; same frames on macOS and Windows | Gen3D, 3DS-MCP (theirs: Gen3D's movie port "not ported ... `movie path: azahar only`"; all three play input scripts from the SD as a workaround) | high, recurring | core patch + host + Python |
| X2 | `CStick(x, y)` input item (libretro right analog, the C-stick) | 3DS-MCP (our inference: its backend refuses sticks) | low | tiny, inside X1 |
| L1 | The Windows state-load leak (about 2.2 semaphore handles per `load_state`) fixed in the core. **Release exit condition** | us (laz-829), Gen3D (its Windows restore boots) | medium | unknown: a search ladder with a checkpoint for Guy at 4 h |
| L2 | Gen3D's Windows restore-boot crash probed (theirs: an illegal-instruction `OSError` on restore boots in 2 of 3 side-by-side jobs; they retry) | Gen3D | medium | probe only; fixed here only if L1's fix or one small patch covers it |
| E1 | `stop_on_fault=True`: an unmapped **CPU load or store** stops the batch (`RunResult.fault`: address, approximate PC, kind, frame) | 3DP (theirs: "Azahar ignores unmapped writes"; crashes seen only on the console) | high for them | small core patch at `MemorySystem::UnmappedAccess` (`memory.cpp:569`) |
| E2 | svc 0x11 `GetCurrentProcessorNumber` implemented (`nullptr` in `svc.cpp:2258`) | 3DP (theirs: not implemented, "so boot stalled") | medium | tiny core patch |
| E3 | Watch rows read once more at a guest exit (the last `WatchRow` of the batch) | 3DP (theirs: "after a guest exit ... the read comes back as null"), 3DS-MCP | medium | host C, in ABI 6 |
| E4 | `libazahar.elf.symbols(path)`: a pure-Python ELF32 symbol reader; `watch`, `memory.read` and the CLI accept names through it (shapes fixed in 902a) | all three (our inference: `nm` calls; Gen3D parses `.nm` files) | high, recurring | Python only |
| E5 | `libazahar.images.stats(screen_or_png)` with no numpy: distinct colours, mean luma, digest | 3DP (theirs: without numpy "0 vblanks (a false run)"), Gen3D | medium | Python only; a stdlib PNG decode split out of `_read_png` (m2) |
| E6 | `python -m libazahar run` gains `--watch NAME_OR_ADDR:WORDS` and `--elf` (`--sd-seed` exists already, m1) | all three (our inference: each rebuilt a wrapper) | medium | Python only |
| R | v1.4.0 staged: both cores rebuilt (`lazpy.3`) from one frozen patch set, the release tooling's new layout, laz-845's follow-ups, the legal audit | everyone | - | section 5 |

**Left out** (rev 0's reasons; Guy kept the scope): a remote `Emulator`, read-only code faults, RAM admission, argv
and relaunch, HOME/motion/3D slider, state metadata, `svcBreak` pass-through, guest dynarec. E1 on HLE block copies
(`memory.cpp:191, 250, 856, 1170, 1229`) is out unless 902b finds it cheap; USING says so either way (M5).

## 2. Design decisions (step 902, desk only; the review's evidence is the starting point)

**902a, the public shapes (M8), first, so the extras lane can start.** Exact signatures, defaults and errors for:
E4 (where the ELF comes from: an `Emulator(elf=...)` argument, a `symbols=` mapping, or a `(name, words)` watch
entry; one choice), E5 (`stats` argument types and its result type), E6 (`--elf`, `--watch` syntax and errors), and
the core-side names: `run(exact_inputs=, stop_on_fault=)`, `CStick`, `RunResult.fault`, `MemoryFault` fields,
`NeedsLazpyCore`. Written to `docs/research/p9-api.md`. The main loop checks every name against USING's promise
(`docs/USING.md:8-13`) before any brief that uses them goes out.

**902b, X1: the rule (B1).** Frame N is [V(N), V(N+1)) between VBlank ticks. Today a change reaches shared memory at
the next poll (HID about every 4.27 ms, `hid.h:342`; IR_RST at the guest's period, `ir_rst.cpp:144, 156`): 0 or 1
frame late. Rev 0's "first VBlank after now + P" rule let a late reader jitter and could drop a one-frame IR_RST
change at periods >= 16.7 ms. Rev 1's rule:
- **(b') recommended.** The table lives in the libretro frontend, not in a service or `MemorySystem`, so it survives
  `load_state`'s `Shutdown(true)` + `Init` (`core.cpp:958-965, 786-803`; m3). Each poller (pad and touch, IR_RST with
  ZL/ZR and the C-stick) takes the state of **the frame of the last VBlank at or before now**. A hook at the VBlank
  tick, ordered **before** the PDC0 signal (`GPU::VBlankCallback`, `gpu.cpp:488-497`, or an event at the same tick
  scheduled first), writes one pad/touch entry and, once the guest has started IR_RST, one IR_RST entry with frame N's
  state. Every read in (V(N), V(N+1)) then sees frame N, any read time, any IR_RST period.
- The note covers: what the extra entry does to the ring index and `index_reset_ticks` (`hid.cpp:276-279, 309-312`)
  and to circle-pad averaging (`hid.cpp:232`; the frame each circle value becomes visible); that `exact_inputs=True`
  and `False` give the guest the same values for the same script apart from timing (deadzone
  `options-default.txt:30`, touch truncation, circle rounding `hid.cpp:227-228`, `citra_analog_function`
  `core_settings.cpp:1197-1205`; m3).
- **Decision rule.** (b') unless the VBlank-tick write cannot be ordered before PDC0; then the poll rule alone, and
  the promise names the read window ("reads at least N ms after VBlank", N from the note), not "every read". (a) only
  if neither holds: the parked boot-only movie route (per-type cursors in `Movie::Play`, `movie.cpp:237-346`, kept out
  of the archive, `:154`; host code from a4bc544), `ArgumentError` after the first batch. Patch 0006 stays exported.

**902b, the rest**, to `docs/research/p9-design.md`, each answer with `file:line`. (1) **Every new `lazpy_*` export**
and every list of them: `tests/gate_f2.py:255`, `tools/release_check.py:69`, `core-win64.yml:280`, `libretro.osx.def`
(via the patch), runners.md's Windows export line, `tests/gate_f2_pe.py` if it lists names (M2). (2) ABI 6's table
(`AZH_STATE_META_ABI` stays 3): flag `exact` and its table, the C-stick, `stop_on_fault` and the fault record, the
exit watch row. (3) E1: the hook at `UnmappedAccess` (callers `memory.cpp:626, 721, 776`), state in the frontend (m3),
access behaves as stock, one counter and the first record, no allocation; `pc` is "the JIT block's PC, approximate"
(`arm_dynarmic.cpp:214-215`); the HLE block paths' cost (M5). (4) E2's value: `system.GetRunningCore()`'s id, 0 for
the app core (M6). (5) E3: memory still mapped at the exit stop; no lock, no allocation, writes only to the `host.map`
ring (`host/env.c:43-64`; m6). (6) L1 rung 1.

**L1, the search ladder** (each rung only if the last did not name the owner):
1. Desk (902b): what `Init` makes that `Shutdown(true)` leaves alive or cycles through a `shared_ptr` (`core.cpp:777-784`
   skips `app_loader`, `perf_stats`, `lle_modules`): `Common::Event`, `ThreadWorker`, renderer and scheduler threads,
   the DSP HLE (m9); anything owning a condition variable (winpthreads: two semaphores each).
2. Mac: the unstripped dev core (section 3), 20 loads under `MallocStackLogging=1` and `leaks`.
3. PC: a scratch host (never merged) hooking the dev DLL's `CreateSemaphoreW`/`ExW` import to log
   `RtlCaptureStackBackTrace` RVAs, symbolised with the dev DLL's link map.
4. A candidate patch 0013 per named owner, on the PC dev DLL (incremental), 60 loads each.

**Checkpoint for Guy (B2):** at 4 h booked to 906 (agent and main), the main loop asks Guy at once: rungs run, what
each ruled out, the next rung's cost. The release stays held whatever he picks.

## 3. Dev cores and release cores (M1, M4)

- **Dev cores feed the lanes; release cores are built once, after the freeze.** Nothing a lane builds ships.
- **Mac dev tree:** `LAZ_ROOT=runs/p9/devcore-mac` in the main checkout (own `dl/` copy), one `tools/build-core.sh
  --build` with `LAZ_CORE_LTO=OFF` on patches 0000-0011, the unstripped dylib kept; then edits in its tree, incremental
  `cmake --build`, patch files made from its diff. One owner at a time; never the release tree or `mknotices`' input.
- **PC dev tree (908a):** a native MSYS2 MINGW64 build (gcc with winpthreads, the CI build's thread model), LTO off,
  unstripped, `-Wl,-Map`; a scratch script outside git derived from `build-core-win64.sh` (which is Debian-only);
  MSYS2's own OpenSSL is fine because a dev DLL never ships. Boxed at 3 h to a first DLL that loads in our host **and
  reproduces the leak baseline** (about 2 handles per load). Box missed or no baseline: the CI fallback below.
- **CI fallback:** `core-win64.yml` gains a `debug` dispatch input that also uploads the unstripped DLL and its map
  (release path unchanged). Each round is a `p9` push, about 1.5 h main and 2 h unattended (M3).
- **Freeze (909):** after the patches' as-built review and ip-legal's read of the new patch headers, `core/` is
  frozen; then once each: the Mac release core in the main tree (LTO on) and one `core-win64.yml` release dispatch on
  `p9`. Any later change under `core/` (an audit wording fix included) rebuilds both and reruns 909b's gates.

## 4. Lanes, order and the `p9` pushes

Sonnet builders work in `.claude/worktrees/<lane>`, from briefs filled from `docs/briefs/TEMPLATE.md` (anchors, a
planted RED per step, one gate, the short hand-back), and commit only in their lane; the main loop merges and commits
on main. Dev trees are reached by the main checkout's path. Code writing runs in parallel; machine jobs queue on the
locks. **First**, 901's item files and Mac lock helper (main, about 20 minutes), so every lane has its item in
1-in-progress; then wave 0 at once.

| Wave | Lane (item) | Model, worktree | Starts | Waits for | Machine |
|---|---|---|---|---|---|
| 0 | `design-api` (902a) | opus, writes one file | now | - | desk |
| 0 | `design-core` (902b) | opus, writes one file | now, beside 902a | - | desk |
| 0 | `probeapp` (905) | sonnet, `probeapp` | now (its spec is in this plan) | - | Mac source; PC build |
| 0 | `leak9` part 1 (906) | sonnet, `leak9` | now | - | PC: baseline, L2 probe |
| 0 | `wincore` (908a) | sonnet, `wincore` | now; its PC jobs queue after leak9's | - | PC |
| 0 | Mac dev tree base build (903 part 0) | main loop, detached | now | - | Mac (about 1 h, LTO off) |
| 1 | `extras` (907) | sonnet, `extras` | when 902a passes the USING check | 902a | Mac fast; one CLI run each machine |
| 1 | `rel9` (910) | sonnet, `rel9` | when 902a passes | 902a (names) | Mac self-tests |
| 1 | `core9` (903) | sonnet, `core9` | when 902b lands | 902b, the Mac base build | Mac dev tree |
| 1 | `leak9` part 2 (906) | sonnet, same worktree | when 902b's rung 1 lands | 902b, both dev trees | Mac, PC |
| 2 | `host9` (904) | sonnet, `host9` | when its inputs exist | 902b; 903's dev core; 905's binary; 908a's DLL with 0012-0015 | Mac, then PC |
| 3 | 909 merge, review, freeze; 909b release cores | main, opus, sonnet fixes | when 903-907 merge **and** 906 has its fix | all lanes | Mac, PC, CI |

Wave 0 runs up to five agents at once (two opus desk, three sonnet); wave 1 up to four sonnet lanes. 905's spec (B1):
reads of HID and IR_RST at about 0, 8 and 15 ms after VBlank (busy-waiting on `svcGetSystemTick`), the IR_RST period
set per run (one run at 20 ms), an unmapped write inside one named function at a set frame, svc 0x11's value, C-stick
readings, all logged per frame. If 902b picks the fallback, 905 changes only its log, not its reads.

**The `p9` pushes (M7, m10).** Local `p9` is fast-forwarded to main and pushed with `git push origin p9`; never
main, never a tag, never a rebase or squash after a CI build (`release_check.py:203`). Before **every** push the main
loop records in `runs/p9/push-<n>.txt`: (1) `git ls-files` against rules.md 1's stop list; (2) `release_check.py`
check 13 (key-bytes history scan) on the Mac, run alone; (3) a grep of the commits to push for home paths, emails but
the no-reply, console identifiers and a private word list kept outside the repo; (4) every new commit's author and
committer are the no-reply; (5) `status_check.py --strict-handoff`; (6) the commit passed `make check` and the fast
tests on the PC, so `test-windows.yml` (runs on every push) is expected green. Planned: **P1** at 909b (release core)
and **P2** at 911.3 (host-bin). Fallback rounds add one push each, at most three before a line to Guy.

## 5. Steps

| Step | What | Hours | Gate (where) |
|---|---|---|---|
| 901 Preflight | Items 901-912 made; `runs/p9/`; the Mac lock helper (a short script in `tools/`, mapped); the push check of section 4 as a script (its private word list outside the repo); Mac: `openssl@3` 3.6.5 brew-pinned **until 911.7's last pre-push check**, the pin recorded (m5); Mac devkitARM version recorded (the probe app builds on the PC, m4); PC: reachable, lock free, RAM and disk, MSYS2 packages for 908a listed; the release fixtures **listed on each machine** (m8); runners.md gains a Mac section and a p9 PC line, then `mkmap`, `map_check` | sonnet 0.1, main 0.6 | a preflight record in `runs/p9/901/`, a line per check; a missing piece named with its fallback |
| 902a API | Section 2, 902a | opus 0.2, main 0.2 | every shape has a signature, a default and its errors; the main loop's USING check recorded |
| 902b Design | Section 2, 902b and L1 rung 1 | opus 0.6, main 0.1 | each question answered with `file:line`; the export list complete; the X1 rule and its decision stated |
| 903 core9 | In the Mac dev tree: patches 0012 (X1), 0014 (E1), 0015 (E2), 0005's suffix to `lazpy.3`, `LAZPY_REV=3`; the new exports in every place 902b lists (M2) | sonnet 0.8, main 0.4 | Mac, dev core: `gate_f2 --only keyblob,symbols` PASS with the new names; planted: a missing `.def` line makes `symbols.ours` RED; `tests/gate_c.py` "28 passed, 0 failed"; every listed fixture loads; planted (m7): a fixture copy with one archive byte flipped after the zstd header is refused |
| 904 host9 | ABI 6 (host, `_abi.py`, `HOST-API.md`); the exact table and flag; `CStick`; `stop_on_fault`, `RunResult.fault`; the exit watch row; `NeedsLazpyCore`; USING 4, 7, 10a, 12a (E1 worded "CPU loads and stores", the `pc` as approximate). Tests: fake-worker tests for every new argument and refusal; `test_exact_inputs_live.py`, `test_fault_live.py`, `test_svc11_live.py`, `test_exit_watch_live.py`; a live `NeedsLazpyCore` refusal on a real lazpy.2 core (`LAZ_CORE_OLD`, both machines; m4) | sonnet 1.0, main 0.8 | **Mac G** on the dev lazpy.3 core, then **PC G** on 908a's DLL. X1: buttons, ZL/ZR, circle pad, C-stick, touch, 30 changes each, 3 repeats, read at 0, 8 and 15 ms and with IR_RST at 20 ms: every change seen on the frame 902b predicts at every offset, the same frames on both machines and after `load_state` with each flag; planted: the rule moved back to "now + P" makes the 15 ms offset RED; the flag dropped in the host makes it RED. E1: the probe's write stops on its frame with its address and a `pc` inside the probe function's range (from E4 on its `.elf`); negative control: the main test app, 600 frames with `stop_on_fault=True`, no fault, the same log as without; planted: the hook disabled makes the probe test RED. E2: svc 0x11 returns 902b's value; planted: the handler returns 7, RED. E3: the probe's last row read at exit, also with a watch read due at the exit; the same with each flag after `load_state` (m3) |
| 905 probeapp | `testapp-probe/` (GPLv3, like `testapp-tone/`) to section 4's spec; `make testapp-probe`; built **once on the PC with r67.1**, `make clean` first, `strings -a` holds no home path; the same `.3dsx` copied to the Mac under `runs/p9/905/`; the w7 list gains the probe tests' skips, each naming the lane evidence (m4) | sonnet 0.3, main 0.2 | builds on the PC; its per-frame log parses in a host test; both machines hold the same sha256 |
| 906 leak9 | Part 1 (now, PC): the baseline handles per load on v1.3.0's core; L2: 3 rounds of 2 side-by-side restore boots on v1.3.0's core, later on lazpy.3; a repro gets one look (CPU feature or JIT), a fix only if one small patch, else the finding goes to Gen3D through Guy. Part 2: rungs 2-4 (section 2); patch 0013 with the owner in its header; `test_handles_live.py`'s strict xfail removed when it XPASSes | sonnet 1.0, main 2.0 to the checkpoint | PC: 60 loads within the 5 % bound on the dev DLL with 0013, XPASS turned pass; Mac: the descriptor variant passes; every fixture still loads. Checkpoint at 4 h (section 2). Final proof on the attested DLL in 909b |
| 907 extras | E4 (ELF32 little-endian, `.symtab` and `.dynsym`, a clear refusal of anything else; the test app's `.elf` as the fixture), E5 (a stdlib PNG decode split out of `_read_png`, `compare` unchanged; m2), E6 (no `--sd-seed`; m1), all to 902a's shapes; USING and the examples | sonnet 0.5, main 0.3 | Mac fast tests; planted: a wrong section offset goes RED; `stats` passes with numpy blocked from import; one live CLI run on each machine |
| 908a wincore | Section 3's PC dev tree, first on patches 0000-0011 (feeds 906 rungs 3-4), then with 0012-0015 (feeds 904's PC gate), incremental | sonnet 0.5, main 1.0 (box 3 h) | the dev DLL loads in our host on the PC, `make test-version` passes, the leak baseline is reproduced; else the CI fallback (main 1.5 per round) |
| 909 Merge, review, freeze | Lanes merged in order extras, probeapp, rel9, core9, leak9, host9. Opus as-built review of the whole diff, **the patches first** (archive untouched, ABI 6, names against the promise); ip-legal reads the new patch headers (rules.md 3); sonnet fixes; then `core/` is frozen | opus 0.4, sonnet 0.3, main 1.0 | the review's findings closed; the freeze commit named |
| 909b Release cores | The Mac release core in the main tree; push check, **P1**, one `core-win64.yml` release dispatch (build, key search, clean-runner load test, leak check, attestation; its export tuple has the new names); at most one fix round. Then **Mac G** on the release dylib and **PC G** on the attested DLL; `test-windows.yml` from P1 as extra evidence | main 1.5 (unattended 1-2 h Mac, about 2 h CI) | both G pass with no laz-829 xfail; the attested artifact's exports include every new name |
| 910 rel9 | Release tooling for a release whose **macOS core is new for the first time since v1.0.0**: `release_check.py`'s inherited-asset model becomes "both cores, both notices, the build tarball and `SOURCE.md` are this release's; the source, OpenSSL and system-archive tarballs and `testapp.3dsx` stay byte-identical to v1.0.0's"; `mkrelease.sh`, `fetch.sh` (`lazpy.3` names and pins, `REL_TAG`); `mknotices` from the new link line; laz-845's N6 and N4 merged from `audit-fu` (N5 waits for Guy) | sonnet 0.5, main 0.4 | `release_check.py --self-test` all pass, each new check RED on its planted fault |
| 911 Stage v1.4.0 | Section 6's list, up to the staged, audited candidate; **P2** for host-bin | main 4.0, audit 0.3 | `release_check.py --pre-push` PASS (check 13 PASS on the Mac); both fresh-clone runs pass; the audit says shippable |
| 912 After Guy's word | Push main, CI green, tag, publish; post-publish checks (the no-compiler route on both machines; `macos-live` with `host: release`); STATUS and notes updated from "not yet run"; tell Gen3D, 3DP and 3DS-MCP the new deploy ids **before** any shared deploy (Gen3D remakes its states) | main 1.5 | as phase 8's D5; not part of this plan's exit |

## 6. Staging v1.4.0 (step 911, in this order)

1. Version 1.4.0; README, STATUS, USING, HOST-API, release notes; claims needing the published release "not yet run".
2. Fixtures: every listed older fixture loads on the release lazpy.3 cores on its own system (Mac and PC; a refusal
   is a stop for Guy, m8); the v1.4.0 fixtures made with `tools/mkfixture.py` on both.
3. Candidate: `tools/mkrelease.sh v1.4.0` on the Mac with the release cores of 909b; push check, **P2**, one
   `host-bin.yml` dispatch on the candidate commit; `make clean` app builds.
4. Fresh-clone runs from a local bundle on **both** machines (`tools/clone_check.sh`, full suite, emulator required,
   `--list w7`): the last behaviour check.
5. `release_check.py --pre-push` on the staged folder; check 13 must say PASS.
6. Gen3D and 3DP run their own scripts on the candidate (asked through Guy); details and verdicts kept privately.
7. **release-legal-audit** on the tree, the full history and every staged asset; its wording fixes **outside
   `core/`** (a fix inside `core/` means both cores rebuilt, section 3); a restage (compare the old and new
   `SHA256SUMS`); pins committed; the pre-push check last, no commit between it and the future tag.
8. Stop. Report the staged folder, the sums and the audit to Guy. Push, tag and publish are step 912.

## 7. Hours (re-estimated, M3)

Grounded in `docs/hours.tsv`: phase 7 took 15.8 h (main loop estimated 4.2 h, took 13.1 h); phase 8 took 18.7 h
(8, 8a-8d); a release with its audit 3.7-6.4 h of main loop; one CI round about 1.5 h. Rev 0's 12.9 h left out the PC
gates, the native Windows dev route, the leak search's real cost and the push checks.

| Part | Sonnet | Opus | Main | Total | Range |
|---|---|---|---|---|---|
| 901 preflight, push check | 0.1 | 0 | 0.6 | **0.7** | 0.5-1 |
| 902a-902b design | 0 | 0.8 | 0.3 | **1.1** | 0.8-1.5 |
| 903, 904, 905, 907 lanes (both machines) | 2.6 | 0 | 1.7 | **4.3** | 3.5-6.5 |
| 906 leak search, to the checkpoint | 1.0 | 0 | 2.0 | **3.0** | 1.5-4 (then Guy) |
| 908a native PC dev route | 0.5 | 0 | 1.0 | **1.5** | 1-3 |
| CI fallback rounds (one expected) | 0 | 0 | 1.5 | **1.5** | 0-4.5 |
| 909-909b merge, review, freeze, release cores, both G | 0.3 | 0.4 | 2.5 | **3.2** | 2.5-5 |
| 910-911 tooling, staging, audit | 0.5 | 0.3 | 4.4 | **5.2** | 4-7 |
| `p9` push checks (2 planned, up to 5) | 0 | 0 | 0.6 | **0.6** | 0.4-1.2 |
| **Phase 9 to a staged v1.4.0** | 5.0 | 1.5 | 14.6 | **21.1** | 17-30 |
| 912 after Guy's word (not in the total) | 0 | 0 | 1.5 | 1.5 | 1-2.5 |

Not in the total: the leak search past Guy's checkpoint, and unattended machine time (Mac dev build about 1 h, Mac
release build 1-2 h, PC dev builds 2-3 h, a CI core round about 2 h, host-bin about 0.5 h). Savings: one ABI bump and
one core rev; dev trees incremental; one G per machine per batch; the probe app spares the main test app's fixtures.

## 8. Risks

| # | Risk | Guard |
|---|---|---|
| 1 | The VBlank-tick entry cannot be ordered before PDC0, or it disturbs the HID ring or the circle average | 902b decides with `file:line`; the poll rule plus a named read window, then the boot-only route, are written fallbacks; the late-reader gate proves whichever ships |
| 2 | A patch or rebuild stops old states loading | the fixture test on both machines in 903, 906 and 909b; the flipped-byte plant; any refusal stops for Guy |
| 3 | The leak is not found, and the release is held | the four-rung ladder; Guy's checkpoint at 4 h; everything else proceeds, so only the freeze waits |
| 4 | The MSYS2 dev DLL differs from the attested CI DLL (gcc, winpthreads versions) | it must reproduce the leak baseline before it serves 906; the fix and both G are proven on the attested DLL in 909b |
| 5 | A `p9` push publishes something private, or goes red and mails Guy | the six-part push check before every push; only expected-green pushes; at most five |
| 6 | Two lanes collide on a core tree, or a build wipes another's tree | one dev tree per machine, one owner, under the machine lock; the release core only in the main tree after the freeze |
| 7 | New public names freeze at v1.4.0 | 902a fixes them first; the main loop checks them against USING; 909's review checks them again |
| 8 | Hosted macOS runners often never start | they are extra evidence only; the Mac gate is the proof |
| 9 | E1's hook runs on hot paths a buggy app hits often | one counter and the first record only; no allocation; the negative control |

## 9. Open questions for Guy

None now. Answered on 2026-12-03: Q1 (branch `p9`: yes, only), Q2 (Docker: no; PC or CI), Q3 (hold the release),
Q4 (scope as planned); Q5 taken as yes. One planned question: the leak checkpoint at 4 h (section 2).

## 10. Review response (rev 0 review, `docs/reviews/phase-9-plan-review.md`)

| Finding | Applied? | Where |
|---|---|---|
| B1 zero jitter, ungated | applied | section 2, 902b rule (b') and its decision rule; 905's late reader (section 4); 904's X1 gate and plant |
| B2 Guy's answers | applied | section 0 answers; no Docker (section 3, 908a native MSYS2 route, CI fallback); L1 an exit condition with a 4 h checkpoint; section 9 |
| M1 cores before the patch set is final | applied | section 3 (dev vs release, the freeze); 909, 909b; 911.7 |
| M2 exports missing from lists | applied | 902b (1); 903's gate and its `.def` plant |
| M3 Windows iteration cost, hours | applied | section 3 (native route, CI fallback with a `debug` artifact for rung 3); section 7 (21.1 h, 17-30) |
| M4 core builds collide | applied | section 3 (one dev tree per machine, LTO off, incremental, one owner, lock released by the build) |
| M5 E1 claims and gate | applied | E1 row ("CPU loads and stores"); 902b (3); 904's E1 gate, negative control and plant |
| M6 E2 has no gate | applied | 902b (4); 904's E2 gate and plant |
| M7 pushes before any check | applied | section 4, the six-part push check, no rebase, push budget |
| M8 E4-E6 API not settled | applied | 902a first; the USING check before the extras brief; wave 1 waits for it |
| m1 `--sd-seed` exists | applied | E6 row, 907 |
| m2 PNG reader needs numpy | applied | E5 row; 907's split and numpy-blocked test |
| m3 values and `load_state` | applied | 902b X1 note and (3); 904's E3 and X1 runs after `load_state` with each flag |
| m4 probe coverage, one binary | applied | 905 (r67.1 on the PC, one binary, w7 skips); 904's live `NeedsLazpyCore` on lazpy.2 |
| m5 OpenSSL pin until pre-push | applied | 901 (pinned until 911.7's last pre-push check) |
| m6 E3 exit path | applied | 902b (5); 904's E3 gate |
| m7 archive plant | applied | 903's flipped-byte fixture plant |
| m8 fixtures stricter than the promise | applied | section 0 fixed points; 901's list; 911.2 |
| m9 first leak suspect | applied | section 2, L1 rung 1 |
| m10 unmarked pushes | applied | section 4 (P1 at 909b, P2 at 911.3); both steps name them |
| m11 privacy wording | applied | section 0 ("other work on the Mac comes first"); private paths and other projects' details removed |
