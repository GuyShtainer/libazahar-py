# Phase 10 (live sessions): as-built review

Reviewer: adversarial, read-only (opus), 2026-12-15, main at c3006b2 (code as of 835c27a; the later commits are records only).
Brief: `docs/briefs/p10-R.md`. Read: plan `docs/plans/phase-10.md` (rev 1, 1.1, 1.2), the six lane reports, every new
module (`live.py`, `_live_holder.py`, `_live_steps.py`, `_live_sd.py`, `_live_spawn.py`, `_live_win.py`, `_live_recipe.py`),
the diffs of `_cli.py`, `_slots.py`, `emulator.py`, `errors.py`, `__init__.py`, `inputs.py`, the live tests and the USING diff.
Checks run: none. The Mac was heavily loaded, so this review rests on reading the code and on the lane reports' counts
(fast tier on main 580 passed, 16 skipped, 122 deselected: not re-run here).

## Verdict: SHIP WITH CHANGES

I found no blocker. The design holds: the end order, cap, claim lock, double spawn, idle and ALONE paths are all
sound in the code. The section 6 end-to-end run must still happen before the gate is called met.
Three majors are about proof, and one is a real recipe bug:
- exactness across `do` boundaries is unproven;
- four exit-code paths have no test;
- the end-to-end run has not happened yet;
- a guest error or timeout drops its `do`'s inputs from the recipe.

## Findings

### Major

**M1. A fatal `do` leaves its frames out of the recipe** (`_live_holder.py:446-451`, `:495-507`).
- `result = self.emu.run(...)` raises GuestError or HostTimeout, so `result` stays None.
- The `finally` then calls `_after_run(None, ...)` with `frames = 0`. The recipe records no input of that `do` and
  writes the comment `do N frames 101..100`.
- The session then ends (`:378-383`), so this recipe is the one artifact the requester has for reproducing the crash.
- Failure: `live recipe` after a guest-error end prints a `run` that stops one `do` short. Its replay never reaches the
  error.
- Fix: in the `finally`, take `getattr(exc, "result", None)` for GuestError, which carries `.result`. For HostTimeout,
  record the compiled items up to the frame total the emulator reached. Add a FakeEmu `raise:` test that checks the
  recipe lines.

**M2. Exactness across `do` boundaries, save-state and load-state is unproven** (R3, R4; gate 6).
- `tests/python/test_live_recipe_live.py:24` and `:74-90`: case 1, the only case asserted equal, is a single `do`.
- Case 2 (`:93-109`) asserts only the frames before the drain. Case 3 (`:112-136`) only notes its result.
- Two input paths skip the batch and are never compared with a replay:
  - the trailing items that `set_input` applies after the batch (`_live_holder.py:460-463`);
  - a zero-frame `do "down A"` or `up`, which takes the same path (`_live_steps.py:215-216` put every item with frame > frames into `trailing`).
- The trailing record at session frame f+1 (`_live_holder.py:505-506`) and the next `do`'s first record on that frame
  are split by a `# do` comment, so `Recipe.record` (`:100-107`) does not fold them. Two lines with the same frame
  reach the recipe. `parse_script` takes the later one, which is probably right, but nothing checks it.
- The save-state drain was k=0 in every L3 run, so the drain-frames path (`:520-530`) has never run with k>0.
- Failure: a held button that crosses a `do` boundary, or a `down`/`up` with no wait, can replay one frame off. No test would see it.
- Fix: add a slow case of three `do`s: `hold A 10`, then `down B`, then `wait 5; up all; wait 3`. Assert the replay's
  log fields and final PNGs frame for frame. Add a fast test that a duplicate frame line in a recipe parses to the later state.

**M3. Four exit-code paths have no test** (Q2). A planted fault in any of them survives every tier.
- **3 boot-failed**: `_live_holder.py:197-198`, then `live.py:266-267`. No test.
- **12 timeout**: four sources, none tested:
  - the boot timeout, `live.py:295-301`;
  - `wait --timeout`, `live.py:443-444`;
  - `do --timeout`, `live.py:419-420`;
  - a HostTimeout in the middle of a `do`, `_live_holder.py:381-383`.

  `test_live_errors.py` tests HostTimeout on the plain Emulator only.
- **11 guest-error**: `_live_holder.py:378-380`. Only the fault and exit paths are tested (`test_live_session.py:181`, `:195`).
  FakeEmu's `raise:` hook (`tests/python/fakeemu.py:46`) is never used.
- **13 busy**: `live.py:404-405`. No test.
- **13 crashed from a generic exception**: only the slow killed-worker test covers it (`test_live_harden_live.py:73`).
- Fix: fast tests with FakeEmu `raise:` give 11, 12 and 13 crashed. A holder snippet that exits before ready gives 3.
  Holding `serve.lock` from the test gives 13 busy. A tiny `--timeout` against a FakeEmu that sleeps gives 12.

**M4. The section 6 end-to-end proof has not run, on either machine.** `runs/p10/` holds no `e2e-*.txt`, and the
HANDOFF puts it after this review. These gate items rest only on lane tests:
- the full run on each machine;
- the fault run;
- the idle run;
- the linked seed on the PC.

L2 also left 6 orphan fake-holder processes on the PC from its part 1 runs (`/tmp/libazahar-py-p10-pc-report.md`).
That is a counterexample to "no process left behind" (gate 5) until it is explained. It may be a test-harness leak, not a holder leak.
- Fix: run section 6 as planned. Afterwards, list the PC's python processes and put the result in the run file.

### Minor

- **m1. One stalled client blocks the holder** (`_live_holder.py:295-311`; the comment at `:57-62`).
  - `Listener.accept()` runs the authkey challenge with no timeout, on the single serving thread.
  - Any local client that connects and sends nothing stalls every later call until the idle watchdog ends the
    session. That client can be a same-user process on POSIX, or any user on Windows: pipe names can be listed and the
    pipe has the default DACL.
  - The comment's claim that "no other process can guess the name" is wrong on Windows.
  - Fix: run the challenge with a deadline (a thread, or a socket timeout of about 5 s), and fix the comment.
- **m2. The icacls window** (`live.py:132` mkdir, then `live.py:215` with `_live_win.py:56-72` protect).
  - Until `protect` runs, another account can create files in the session folder.
  - The live root, `slots/` and `.NAME.claim` are never protected, so another user can hold the slot lock files and
    fill the cap.
  - Fix: create the folder with the protective ACL already set, or check after `protect` that the folder holds only expected entries. Protect the live root once.
- **m3. The watchdog can hang the main loop** (`_live_holder.py:325-343`). If `_end` raises inside `_watch`, `serve_lock`
  is never released, so the main loop blocks forever and the session never ends.
  - Fix: `try/finally` around the `_end` call, releasing the lock in the `finally`.
- **m4. The sd-link guard runs only after a `do`** (`_live_holder.py:488-492`).
  - A guest write during a save-state drain or a load-state `wait 1` is caught only at the next `do`, or never if
    `stop` comes first.
  - `guard()` is also called twice (`:488`, `:489`).
  - The holder wiring of the guard is tested only by the Windows-only slow test (`test_live_windows.py:64-77`; the Mac
    uses clone mode). Deleting the `elif` branch survives both Mac tiers.
  - Fix: call it once, after every op that runs frames and in `_end`. Add a fast test that forces link mode.
- **m5. "Every verb prints one JSON object" has holes** (`live.py:98`, `live.py:728-733`).
  - `LAZ_LIVE_MAX=abc` raises ValueError, which is not caught there. The user gets a traceback and exit 1.
  - argparse errors (for example `--max 5`) print usage text and exit 2, not JSON.
  - Fix: catch ValueError where the variable is read. Give the live parser an `error()` override that prints the JSON error.
- **m6. The cap is checked before the name** (`live.py:208` `_check_cap` before `:212` `_claim`). Starting a name that is already running while the cap is full gives 13 "cap", not 2 "already running".
  - Fix: claim first, then check the cap (still before the spawn).
- **m7. Probes race with `start`** (`live.py:81-88`, `_slots.py` `probe_free`, `live.py:141`).
  - `list` and `clean` take each lock briefly to probe it. A `start` that hits that moment fails `try_lock(start.lock)`
    with a spurious "already running".
  - `clean` does not take the `.claim` lock.
  - Fix: retry `try_lock` a few times over about 200 ms. Make `clean` take `.claim`.
- **m8. The environment allowlist does not filter** (`_live_holder.py:719`).
  - The holder runs `os.environ.update(...)` over the environment it inherited. The POSIX holder and route a get the
    caller's full environment, so D16 limits only what is written to `session.json`.
  - The allowlist also passes the test seams `LAZ_LIVE_TESTING`, `LAZ_LIVE_HOLDER_SNIPPET` and `LAZ_LIVE_IDLE_S`.
  - Fix: build the child environment from the allowlist only. Drop the seams unless `LAZ_LIVE_TESTING=1` is set in the caller.
- **m9. `list`'s `idle_s` is not the holder's idle clock** (`live.py:546-547`). It comes from the mtime of
  `last.json`/`ready.json`. `status`, `copy-sd` and `stop` probes reset the holder's clock but not that mtime, so
  `list` can show 29 minutes idle for a session that has much longer left.
  - Fix: have the holder write its last-activity time to a file.
- **m10. `size_mb` counts hard links at full size** (`live.py:548`). A 1.5 GB linked game shows as 1.5 GB per session.
  - Fix: skip files with `st_nlink > 1`, or subtract `bytes_shared`.
- **m11. Recipe replay gaps** (`_live_recipe.py:72-90`, `live.py:684-691`).
  - `--elf` is not carried into the replay command.
  - The app's sha256 is written into the header but never checked at replay.
  - `copy-sd` and `last` cannot address `_ended/` names, though `recipe` can.
  - Fix: carry `--elf`, warn on a sha mismatch, and resolve `_ended/` names the same way in all three verbs.
- **m12. A symlink loop in the seed recurses with no end** (`_live_sd.py:149`, `os.walk(followlinks=True)`).
  - Fix: track the `(st_dev, st_ino)` pairs already seen.
- **m13. PowerShell argument passing** (`tools/live_remote.py:37-49`).
  - `ps_quote` is safe against injection.
  - But PowerShell 5.1 drops an empty-string argument to a native exe. An argument that has a space and ends in `\`
    gets an escaped closing quote, so a path such as `D:\x y\` is mangled.
  - Fix: refuse empty arguments and trailing backslashes in the client, or pass every argument through `--b64`.
- **m14. Windows-only code with no Windows test on the Mac.**
  - These run only in the L2 PC runs:
    - route b (`_live_spawn.py:99-115`);
    - `protect` and `check_ram` (`_live_win.py`);
    - the console guard (`_live_holder.py:205-208`);
    - hard-link mode.
  - `test_live_spawn_win.py` only mocks.
  - The planted `ROUTE_A_FLAGS=0` failed with a "console" line, not the expected "died after call 1", so the plant
    was caught for a different reason than the one designed.
  - Fix: none needed for ship. Re-run the PC slow tier in the section 6 run and record which plant line fired.

## The seven questions

**Q1. Gate lines** (plan section 1, both machines):

| Gate | Mac | PC | Evidence / gap |
|---|---|---|---|
| 1 session outlives caller | met (slow test) | met (35-min ssh check, route a) | `tests/live_ssh_check.py`, L2 report |
| 2 one `do` = exact inputs, PNGs, log | met for one `do` | met (one ssh call) | multi-`do` exactness unproven (M2) |
| 3 other verbs, fresh picture after states | met (fast + slow) | met (PC slow 8 passed) | `test_live_session_live.py:141-146` |
| 4 cap 2, `--max` 4, exit 13 before spawn | met | met | `test_live_cli.py:92`, `test_live_harden.py:77,88` |
| 5 clean end, no process left | met in tests | unproven | the 6 PC orphans (M4), guest-error end untested (M3) |
| 6 recipe replays segment 1 | met for one `do` | unproven | M1, M2; e2e not run (M4) |
| 7 no window, no console, C host unchanged | met | met (hidden conhost only) | `test_live_windows.py:44,81` |
| 8 big file in place | met (clone) | met (link) | guard wiring is Windows-only tested (m4) |
| Section 6 E2E | unproven | unproven | M4 |

**Q2. Exit codes.** All are documented in USING (`docs/USING.md:134-138` and `:200-201`). Reachability and the test that pins each:

| Code | Reachable at | Pinned by |
|---|---|---|
| 0 | all verbs | `test_live_cli.py:55` |
| 2 | `ArgumentError` (`_live_holder.py:372-373`) | `test_live_steps.py` and others |
| 3 | `live.py:266-267` | **none** (M3) |
| 10 | `_live_holder.py:484-486` | `test_live_session.py:195` |
| 11 fault | `_live_holder.py:475-483` | `test_live_session.py:181`, `test_live_harden.py:66` |
| 11 guest-error | `_live_holder.py:378-380` | **none** (M3) |
| 12 | `live.py:295-301`, `:419-420`, `:443-444`, `_live_holder.py:381-383` | **none** (M3) |
| 13 cap / ALONE / sd-link / crash | `live.py:208`, holder `:384-386`, `:488-492` | harden tests, `test_live_windows.py:77`, `test_live_harden_live.py:73` |
| 13 busy | `live.py:404-405` | **none** (M3) |
| 14 | `live.py:48`, `:597` | `test_live_cli.py:82,96`, `test_live_harden.py:197` |

**Q3. Exactness.**
- Inside one `do`: proven (CASE1).
- Across `do`s: unproven (M2).
- Inputs that skip the batch:
  - the trailing `set_input` items (`_live_holder.py:460-463`);
  - zero-frame `do`s.
- The recipe forces the held state at the start of segment 2 (`_live_holder.py:286-287`). That is right.
- A fatal `do` loses its inputs (M1).

**Q4. Process safety.**
- These hold up in the code:
  - stale socket cleanup;
  - the start lock and the claim (`live.py:117-146`);
  - the POSIX double spawn with `start_new_session` (`_live_spawn.py:40-43`);
  - the crashed record when the holder dies after taking the lock (`live.py:289-294`);
  - the ALONE_OK fix (`_live_holder.py:317-318`);
  - the live-slot CloseHandle on Windows (`:252-256`);
  - the idempotent `Slot.release`.
- Gaps:
  - the watchdog hang (m3);
  - the probe races (m7);
  - one stalled client holds the session (m1);
  - the PC orphans (M4).
- Racing `do`s get 13 busy, with no test (M3).

**Q5. Security.**
- The authkey is random per session, and the socket lives in the protected folder.
- `check_rel` (`_live_sd.py:54-72`) refuses:
  - absolute paths and drives;
  - `..` and NUL;
  - paths that resolve outside the SD, Windows device names included (they resolve to `\\.\CON`).
- NTFS alternate streams pass `check_rel`, which is harmless. `copy_out` checks the resolved path again.
- The holder snippet override needs `LAZ_LIVE_TESTING=1` (`_live_spawn.py:46-51`).
- Base64 steps are decoded strictly.
- On Windows, a load-state restore deletes each file before copying it (`host/plat/win_sdcopy.c`), so a hard-linked
  source is never written through.
- Gaps:
  - the pipe DoS (m1);
  - the icacls window and the unprotected root (m2);
  - the unfiltered environment (m8).

**Q6. Privacy.**
- I grepped the tracked files for IPv4 private ranges, ssh key names and user-profile paths. Only placeholders turned
  up: `test_pushcheck.py`, `release_check.py` plants, and `C:\Users\Some One` in `test_live_remote.py:19`.
- `tools/live_remote.py` reads the host and user from a config outside the repo.
- No private names appear in the fixtures. The requester is named only as "the requester".

**Q7. Planted faults that would survive.** Each of these survives every Mac tier:
- the 3, 12, 11 guest-error and 13 busy paths (M3);
- the recipe lines of a fatal `do` (M1);
- a one-frame shift of trailing items, or a lost `up` with no wait (M2);
- removing the holder's sd-link guard (m4).

Windows-only code with no run outside the PC is listed in m14.

## Plan review majors (rev 1 promises)

All 9 are closed in code:
1. Fault return values: `_live_holder.py:475-487`.
2. The start lock and claim: `live.py:117-146`.
3. The POSIX double spawn: `_live_spawn.py:40-43`.
4. Idle under `serve_lock`: `_live_holder.py:313-343`.
5. Cap 2 checked before the spawn: `live.py:208`.
6. A shot before any frame is exit 2: `_live_holder.py:436`, `:518`.
7. Load-state shows a frame: `:551-556`.
8. The trimmed recipe: `_live_recipe.py`.
9. The D9 end order with the shot kept: `_live_holder.py:622-650`.

Items 6 and 7 are tested. Item 9's end order is tested only for fault and stop, not for guest-error or timeout (M3).
