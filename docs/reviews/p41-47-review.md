# Review of roadmap 6 and phases 41, 42, 43, 45, 46, 47 (2026-12-29)

Read only: no build, no emulator run. `41:20` = `phase-41.md` line 20, `R:` = `roadmap-6.md`. Facts were checked in the code or on the page named; what I could not check is in the last section.

| Plan | Verdict | In short |
|---|---|---|
| Roadmap | GO WITH CHANGES | follows the gate changes below; "three ideas need a new core" is overstated |
| 41 explorer | GO WITH CHANGES | two blockers: the gate's count favours the explorer; the map file cannot be right as designed |
| 42 compare | **BLOCK** until 42-1 to 42-3 are worked in | the difference rule cannot see small changes, the confirm run confirms nothing, the quiet gate passes by luck |
| 43 pip | GO WITH CHANGES | one blocker: the TestPyPI upload comes before the legal audit |
| 45 which code ran | GO WITH CHANGES | one blocker: after any rebuild it always answers "run all" |
| 46 speed watch | GO WITH CHANGES | the patch is sound; the test input it names does something else |
| 47 Linux | GO WITH CHANGES | its starting picture is old; part of it can ship sooner |

No idea is dropped quietly. All fallbacks have real worth.

## Blockers

**41-1. G1 is tilted towards the explorer (41:20 with 41:34).** Both arms count by "the same rule (4.1)", and 4.1 ends with "at most 12 new screens per parent". In the plain arm all 12 sessions have
one parent, so plain play can never count more than 12; the explorer has many parents. It can reach 1.5 times by the cap alone.
*Change:* in 41:20 write "the 12-per-parent cap is never applied to the G1 count, in either arm"; the cap only limits what the product keeps.

**41-2. `exact_inputs` cannot be a `[library]` key (41:41-43).** A `parent` must be a section of the same file (`library.py:208-210`), so `map.ini` must hold copies of the user's start states. A file-wide key
makes those with exact inputs too, unlike the states the explorer started from. The first link of every chain then starts from another moment.
*Change:* make it a key of one state (`_STATE_KEYS`, `library.py:44`), default no, written only on explorer screens. `_yes_no` answers "yes" when a key is missing (`library.py:154-158`), so it needs a default
argument. Say how the start states, `seed`, `links`, `fixed_ids`, `stop_on_fault` and their relative paths are copied, and what happens when a user's state is already called `screen12`.

**42-1. The 10 % cell rule cannot see what compare is for (42:24-26, 42:35-36, C2 at 42:57).** There are 432 cells; 10 % is 43. A text line moved by 20 pixels touches at most two rows of cells: 40 of 432 on
the top screen, 32 on the bottom one. So it is "same screen" by rule, even in the worst case, and a wrong icon or number is far below that. G2 Loud and C2 fail by design.
*Change:* use the 10 % rule only to find the start place and the shift (42:23). For the verdict: cells that hold still in both builds must match, with a tolerance of a few cells at most, set on the quiet
pairs. The report gives the number and place of the cells that differ.

**42-2. The confirm run proves nothing (42:27).** With `exact_inputs` the same steps on the same machine repeat exactly (`docs/USING.md` 10a), so a drifted piece differs again every time, and "came and went" can
never come out of it. The risk row at 42:65 leans on it.
*Change:* confirm with all presses moved by +1, +2 and +3 frames, on both builds; report only when the difference is there every time. C1's "came and went" case uses such scenes.

**42-3. "0 of 60" passes by luck (42:33, R:72).** The method that failed drifted in 1 of 12 sessions of 12 looks, about 1 in 144 pieces of 300 frames. At that same rate 60 pieces show nothing in 66 % of tries.
And what 0 of 60 still allows, 5 % per piece, is a false report in 46 % of runs of the default command (12 pieces, one state).
*Change:* 430 pieces over both pairs, 0 reported after the new confirm run (rules out more than 0.7 % per piece, 8 % per default run and state). Cost: 258,000 frames, 16-30 minutes at the trial's speed. Write the
measured false rate **per run** into the guide.

**43-1. TestPyPI comes before the legal audit (43:53-54, 43:36, R:85).** Step D uploads the wheel to test.pypi.org, a public place, and step E is the audit. The rule is that nothing is published before it
(`docs/map/rules.md:24`). Step D also waits only for the owner's steps 1-3, so their word (step 4) is not asked for this first public upload.
*Change:* audit wheel, sdist, page text and download path first, then TestPyPI. The word in 43:44 and R:85 covers both places by name. If the release build differs from the audited one in more than version
and pins, audit again.

**45-1. "Run all" would be the answer after every rebuild (45:34).** One reason for "run all" is "the table is from another app than the last full run". Whoever changed a source file has rebuilt the app, so
that is always true; and once only the picked tests are recorded again, the table holds several app sums.
*Change:* each entry keeps the sum of the app it was recorded with. A full run is marked on purpose (`cover.full_run("tests.json")`) and stores the list of tests and source files. `--files` picks from each
test's newest entry; "run all" only when a test has no entry, a changed file is not in the marked run, or the file is a header, assembly or data. Give R1 one row for "rebuilt app, entries of two sums".

## Should-fix

### Phase 41
1. **41:23-24, "20 random pairs, 16 really different".** Two random screens nearly always differ, even in a map full of near-copies. *Change:* 20 new screens of the explorer arm, each beside its **nearest** known
   screen; 16 of 20 really different.
2. **41:20 and 41:41, looks fall inside moves.** `make_events` (`hunt.py:83`) ends on a round number only at the end of a session; frame 300 is usually mid-move. A look lets go of the input, waits 40 frames for its three
   pictures and 60 more for a new screen, so the kept state cannot be made again from "one event per line". *Change:* make the moves in segments of 300 frames; look only between segments; write each look's waiting
   frames into `steps` as `wait` lines. Both arms pay the same looks.
3. **41:40, disk has no floor.** 1,024 MB holds 15 to 75 states, while `--max-screens` is 200, and "the most bursts and no children" may match nothing. *Change:* when no childless state is left, drop the one with the
   most bursts that is no user's start state. Say that the workers' own folders and the states made by `states make --library map.ini` are outside the cap.
4. **41:46-47, cost after a rebuild.** The library opens one emulator per state, one after the other (`library.py:755`), and saves, loads and runs 60 more frames each time. "At most 600 frames per screen" leaves out
   the boot, save, load and picture. *Change:* replay along the tree in one emulator per branch, or print the expected time first.
5. **41:13, 41:41, are kept states usable by `states` and `compare`?** A state counts as fresh only with a `record.json` that fits (`_check_fresh`, `library.py:532`). *Change:* say that the explorer writes that record, or
   that both commands make its states again.
6. **E2 (41:61), the fault can pass.** testapp-probe draws nothing (its loop only reads input and swaps, `testapp-probe/source/main.c:153-162`) and exists to measure input times. A 600-frame burst from the root can also
   press both buttons and reach room 3 with the fault in. *Change:* put `rooms=` in testapp, which draws; a door opens only 400 frames after entering its room, so one burst passes one door.
7. **41:52 against R:38 and 42:48.** The roadmap and phase 42 take `_screens.py` from "41 step A", but step A is a script with no product code. *Change:* step A ends by moving the tuned rule into `_screens.py` with its
   part of E1; phase 42 A waits for that.
8. **41:78.** The `.links` files of the states hold full paths of the user's machine (`docs/USING.md` 10, "Never do this"). *Change:* the guide says to share only `map.png`, `map.md` and `map.ini`, and the last one without
   absolute paths.

### Phase 42
9. **42:23, shift in one direction only.** Only the new build is moved, by 0-30 frames; it may as well be the earlier one. *Change:* search -30 to +30.
10. **42:35-36, the test builds do not fit the app.** testapp's bottom screen has four 8x8 markers and no text in the 2D scene (`testapp/source/main.c:264-265`). A 3 ms sleep in an app that waits for the screen refresh skips no
   frame, so SHIFT may prove nothing. *Change:* CHANGED moves one drawn item the test names; SHIFT must really move the app's frames (a longer start, or one skipped frame in 50), and the test first asserts that the two
   builds' frame counts differ. Use `draw=3d`: the 2D scene is drawn by the processor, so its draw counters are equal because they are empty.
11. **42:32, second pair [A].** Only the port's older builds are certain. *Change:* step B first checks that the pair exists and its app files are on disk; without it, two pairs of the port, and the result says "one app".
12. **42:57, "4 boots".** Old, SHIFT and CHANGED, their states, and three shifted confirm plays do not fit in 4 boots unless states load in place. Count again after 42-2.

### Phase 43
13. **43:34, Windows on GitHub has no Vulkan.** `test-windows-live.yml:2` says so; its live job works only with `tools/fetch-mesa.sh`, a registry entry, `LAZ_MVK` and `PATH` (:52-71). "No checkout" rules that out. The doubt about
   macOS is the wrong way round: the hosted macOS job has passed the emulator suite (STATUS.md:356, 432 passed). *Change:* macOS picture on GitHub's machine; Windows picture on the PC in an empty environment, GitHub's
   Windows machine only installs, fetches and imports.
14. **43:34 and P3 (43:61), `doctor` can say "fine" without starting anything.** `_check_boot` looks for `<root>/build/testapp.3dsx`; when missing it prints "skipped" and counts as good (`_cli.py:756-758`). From a wheel that is
   always so. *Change:* `doctor` finds the app that `fetch --testapp` stored, and P3 passes only on a real 60-frame boot. The two-command promise then reads `fetch --testapp`.
15. **43:27, licences.** The macOS host zip has no `NOTICES.md`, only `LICENSE` and `SOURCE.md` (`fetch.sh:258`), and MoltenVK comes as its maker's whole archive (:45, Apache-2.0). *Change:* keep `LICENSE` of every zip, and copy
   MoltenVK's own `LICENSE` beside its library. P1 checks these names per system.
16. **43:23, error texts.** `_abi.py:202` and `emulator.py:810` tell the user to run `make` or `tools/fetch.sh`, which a wheel does not have. *Change:* outside a checkout they name `python -m libazahar fetch`. One assertion in P1.
17. **43:29, the pins must say which release holds each file.** 1.14.0 carries the older core, and `fetch.sh` falls back to a previous release page (`REL_TAG_PREV`). *Change:* `pins.json` holds the full URL, size and sum per file.
18. **43:40-44, the owner's list is not complete.** Add: a verified mail address and stored recovery codes; the account name is shown publicly on the project page, so choose it with that in mind; leave "prevent
   self-review" **off** in the `pypi` environment, or the only reviewer cannot approve a run started under their own account (GitHub docs, deployments and environments).
19. **43:29-32, workflow.** The publishing action runs only in Linux jobs and not from a reusable workflow (its README), and a workflow started by hand must first be on the default branch. *Change:* write the three limits into step B.

### Phase 45
20. **45:26, "`ir.block` [A: public]" is not enough.** The hook in `arm_dynarmic.cpp:54` sees the emitter only as a named type; the headers of dynarmic's inner parts are not on that target's path. Patch 0020 solved this
   with a helper inside the dynarmic target. *Change:* patch 0043 adds the same kind of helper that returns the block's start.
21. **45:17, G3a can fail or pass for the wrong reason.** A breakpoint sits on a function's first instruction; "a marked block starts inside it" is also true for a function already running at `start()`. Few of the probe's
   344 functions run at all, so two nearly empty sets can agree. *Change:* start before the first frame of a fresh boot; compare the bit of the **entry address** only; demand at least 20 reached and 20 not reached.
22. **45:29 and 45:34-35, inlined code from another file is missed.** The names and the file of the block's start do not show it. That breaks "err to the safe side". *Change:* a function's files are **all** files in the
   debug lines over its whole address range. R1 gets one function with lines of two files.
23. **R2 (45:54), wrong app.** testapp-probe has no thumb function (0 of 344, read from its `.elf`); testapp has three (`bp_thumb` and two more). `probe_fault_here` also ends in a fault, a poor thing to call twice. *Change:*
   use testapp's `bp=` functions.
24. **45:25, 45:45, the list of places for a new core is short.** `host/pins.h:13-14` lists the core names the host accepts and stops at lazpy.8. *Change:* name `host/pins.h`, `core/PIN*` (`LAZPY_REV`), patch 0005 and the
   Windows export list (0026) in step B, and say that every library state becomes "the core changed" once.
25. **45:16, the development tree may be deleted.** `docs/storage/in-use.tsv:59` frees `runs/p30` once "1.11.0 is public", which is past. *Change now:* set it to "1.15.0 is public". The `runs/p41` row (:71) also ends too
   early: it frees the folder when the plans are moved, but the trials of 41 and 42 are written there.
26. **45:18.** `tools/speed_table.py` takes an app and no saved state, and calls the test app "a light scene". *Change:* name the scene, and add a state option or a small script.

### Phase 46
27. **46:38 and S2 (46:59), `busy=` is not a computing thread.** It starts a thread that *sleeps* 0.1 ms over and over (`testapp/source/hooks.c:196-201`); its number is the frame at which it starts, not a load; and it acts only
   beside `home`, `bp`, `watch` or `sys`. "Two loads, added ticks double" cannot be measured with it. *Change:* a new testapp key `load=N` (N thousand rounds of plain arithmetic per frame) in step A.
28. **46:31, the noise rule can blind the tool.** The spread of five parts of one run is the scene's own rhythm. A scene that swings by 8 % is then warned about only above 24 %. *Change:* noise = spread of three plays whose
   start is 0, 7 and 13 frames later; the report prints the limit used for each scene. G4 no. 4 runs on a swinging scene.
29. **46:32, worst frame.** The core's clock adds up in slices, so a reading between frames misses the unfinished one; harmless over 600 frames, not for one. *Change:* show the worst group of 5 frames, or name the error.

### Phase 47
30. **47:6, the starting picture is old.** The last `test-linux` run is from 2026-12-25 09:17 UTC (51761587694), with core lazpy.6. The 14 were setup errors, and a fix merged later that day turned them into skips (item 2900:
   "14 errors before, 22 skipped, 0 errors after"). So the job may be green now, and lazpy.7 and .8 have never run there. *Change:* step A starts with one run of today's `main`; the aim is that the tests **run**. Correct
   `docs/status/README.md:13` from it. G5 counts all tests under `source_app`, `probe_app`, `camnfc_app`, `uds_app`, `sdopen_app`, `files_app` and tone, not "the 14".
31. **47:27-28, the hand-over is more than `.3dsx` files.** The tests also need the `.elf` files, `testapp-files` as `.cia`, tone and sdopen; and L1 turns red only after the matching rows are taken out of
   `linuxlive.txt` and `LAZ_OPTIONAL_INPUTS`. *Change:* list the files, and remove the rows in the same commit.
32. **47:28, hand-over files are public.** Anyone signed in can download a public repository's job files, and only testapp.3dsx has been through an audit as a binary. *Change:* one day of storage, `LICENSE` in the bundle, and one
   line for the auditor before step A is pushed.
33. **47:15, 47:21, Fedora 40 ended on 2025-05-13;** 43 ended this month. *Change:* Fedora 44 or 45. Debian 13 stays.

### Roadmap and order
34. **R:14-18, R:20, "three ideas need a new core".** Only phase 45 and the busy ticks of 46 do. Draws, drawn frames and loading time work today (46:12-14). *Change:* ship `speed` without busy ticks in 1.14.0; it is
   little more than the scene player plus a file, and it is phase 46's own fallback, so nothing is thrown away.
35. **R:18, Linux waits without need.** If 47 A and B are green with lazpy.8, its Linux files can go out with 1.14.0, and `pip install` works on three systems from its first day. The cost is one more file to audit,
   and the same job then builds lazpy.9. *Change:* decide after 47 A; Linux never holds 1.14.0 back.
36. **R:15, pip hangs on two uncertain ideas.** 41 and 42 have gates that may send them back. *Change:* if G1 or G2 is still open when 43 is audited, 1.14.0 goes out with what is ready.
37. **R:71-72, R:76, R:95** repeat old numbers: update them with 41-1, 41 no. 1, 42-3 and no. 30. R:95 says the `runs/p39` row frees too early; it is already corrected. The row to fix is `runs/p30`.
38. **R:61-63, side by side.** Within the limit, but `docs/USING.md`, `_cli.py` and testapp now have three users (41, 42, 46). *Change:* make all testapp keys (`rooms`, `load`, CHANGED, SHIFT) in one commit before round 2.

## Small
- 41:29-32: `emu.screens()` gives the left eye only. Say that depth is not looked at, in the guides of 41 and 42.
- 42:11: a `map.ini` with 200 screens means 1.4 million frames at the default. Print the count first, or cap the places at 20.
- 43:51: relative links in `README.md` break on the PyPI page. Use full links for what a stranger needs first.
- 43:40: two-factor sign-in is required on pypi.org for all accounts (docs.pypi.org); 43:37: a file name cannot be used again, also after deletion. Both [A] can become [C].
- 47:27: note which compiler the image holds; the PC's builds use r67.1 and the Mac r68.

## Tests: cut or merge
| Test | Do |
|---|---|
| E3 | merge into E2: same test, one more boot |
| L3 | not a test of its own: a row of P1 |
| P2 | drop as a test: the allow-list check in job 1 is it; keep "pins equal" as the fast `--check` |
| R3 | it is G3a kept: list it only in the core's gate, once per system |
| S2, second part | "second run of the first build: exit 0" repeats G4 no. 1. Keep the loud half and the refused file |
| L2 | two containers (Debian, Fedora); Ubuntu is L1's machine, and there one `fetch` plus `doctor` is enough |

That leaves E1, E2, C1, C2, P1, P3, R1, R2, S1, S2, L1 and L2. **Real paths left unproven:** (a) a start state copied into `map.ini` with links and seed gives the same screen as the original (add to E2);
(b) a rebuilt app in `reached` (R1, see 45-1); (c) `doctor` from a wheel really boots (P3, no. 14); (d) a live session started from a wheel, one call in P3.

## Checked and right
Breakpoints: 64 at most, each change clears the code. Blocks are translated only when reached, in both back ends. Patch 0044's place in `core_timing.cpp` is right. The hours quoted from `docs/hours.tsv` add up.
The names are free on both indexes today (404); a pending publisher does not hold a name; `py3-none-any` and `manylinux` as described; signed proofs of origin by default since v1.11.0; building in the publishing job is
unsupported; the devkitPro image tag 20260610 exists. No private project name stands in the plans.

## Not checked
Whether two-factor sign-in is also forced on test.pypi.org; the compiler version in the devkitPro image; whether a second quiet pair of a first app exists; whether the core's Linux file runs on Debian or Fedora.
