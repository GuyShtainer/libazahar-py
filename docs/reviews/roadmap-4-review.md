# Review of roadmap 4 (rev 0), 2026-12-26

**Verdict: GO WITH CHANGES.** 5 BLOCKER, 12 SHOULD, 6 NIT. The needs are real and the split in one building phase and one release is right.
The blockers are all in 4.3, 4.4 and 4.8: each one lets a state or a held button go wrong without a word. All five can be cured in Python, without the host.

How: reading and grep only; nothing was built, run or timed. "plan N" is a line of `roadmap-4.md`. Paths without a project name are in this repo.

## BLOCKER

**B1. 1.10.0 can be made to refuse a state with files left out (plan 163, 191).** "We cannot make it refuse" is wrong. `host/state.c:444-455` refuses, before anything
changes, a state with no `.meta` ("not a complete state"). 1.11.0 builds a private copy before each such load anyway, so the stored state does not need a normal `.meta`.
*Change:* a state with files left out has no `<path>.meta`; its text is kept inside `<path>.links`, and the loader writes `.meta` into the private copy only.
Order of the save: host save, write `.links` (with the meta text) under a temporary name and rename it, remove `.meta`, then delete the left-out files. A cut at any point leaves a full state, or one that old versions refuse.
Rewrite plan 163 and row 191 ("refused: not a complete state"), and prove it once in phase 35: one load with the 1.10.0 install that is there anyway.
Say in the guide that tools which copy `<path>.meta` by name must copy `.links` too (`BW2-3DS/tools/pc_job.py` and `3DS-MCP/tools/emu_states.py` name the `.meta` file).

**B2. A stale `.links` puts an old game file into a new state (plan 93-96).** The host's save knows nothing of `.links` (`host/state.c:380-392` writes only the buffer, `.sd` and `.meta`).
A later plain `save_state(path)`, or any save by 1.10.0, leaves the old `.links` there; the next load would then overwrite the new state's file with the old source.
*Change:* `.links` counts only when `.meta` is absent (this follows from B1); when both are there, `.meta` wins. Every 1.11.0 save removes an old `.links` first.
Add a row on the fake host: save with files left out, save plainly to the same path, load: the plain state is used.

**B3. On Windows the private copy would let the guest write into the library (plan 95-96).** `host/plat/win_sdcopy.c:73-100` hard-links every file that has more than one link when it copies `.sd` into the running SD.
If the private copy is made "out of links", then the state's small files (saves, settings) have two links, the host links them again, and the guest writes into the library's own files.
"The library folder itself is never written" is then false.
*Change:* on Windows only the left-out files may be links; every other file of `.sd` is a real copy. (On the Mac clones are safe.) The core's buffer may be a link, the host only reads it.
Test B2 compares the folder "after the load", which cannot see this: after the load let the guest write a small file **that was already in the state** (`testapp-sdopen` appends to `sd530/log.txt` at every press), then compare. Red: small files linked.

**B4. On the Mac a file the guest changed is thrown away (plan 91, 93).** `guard` looks at the *source* of hard links only (`python/libazahar/_live_sd.py:99`, `:176-187`): `report.linked` is not filled for a clone, nor for the copy that `_place` falls back to.
There the guest's write changes the SD's own file and not the source. `leave_links_out=True` deletes that changed file and the next load puts the original back.
*Change:* record size and mtime of the **placed** file too, for all three modes. Before leaving a file out, compare; if it differs, `StateError` with the file's name ("the app wrote to it; save without leave_links_out"). One test row with small files on the fake host.

**B5. The rule for the kept release is not what the live session does, and it leaves a button stuck (plan 83-85, row A2 at 142).** The live session **sends** the release before a save, a load and a reset
(`_flush_pending`, `python/libazahar/_live_holder.py:1063-1072`, called at 1461, 1481, 1520). Only `back` drops it. If `Emulator` drops it, the button stays down: `load_state` and `reset` do not change the held input
(`emulator.py:1344-1356`, `:1386-1399`; `docs/USING.md` 10a, row "Held input across `load_state`").
`save_state` is not in the rule at all, though its drain runs guest frames: a save after `hold A 5` would hold A in those frames.
*Change:* one helper sends the kept release (a plain `set_input`) before every call that runs guest frames or replaces the guest and is not `run`/`do`: `save_state`, `load_state`, raw save and load, `reset`, `step`, `back`, `record`/stems, joining a link, and also before the caller's own `set_input`.
`run` and `do` put it at frame 1 with the caller's items winning. A2 then expects "sent before the load", plus one row for the save.

## SHOULD

**S1. The recipe sample does not parse as written (plan 107-118).** It has comments behind values and uses `;` both for comments and between steps. Python's `configparser` takes no comments behind values by default, so the comment becomes part of the seed's path;
with `;` switched on for that, `press X 2; wait 150` loses its second step without a word.
*Change:* comments on their own line only, `interpolation=None`, unknown keys and double sections refused. Correct the sample; one test row that reads the guide's sample.

**S2. Leave the seed copy as it is (plan 90-91).** Turning big seed files into clones answers no need of section 1 and changes a path nobody asked to change (rule 1). It can also hurt: `BW2-3DS/tools/gamecopy.py:81-107` works by replacing `shutil` in `libazahar.emulator`;
with another copy call there, its cure stops silently and each PC run copies the whole game file again. Other projects run from this tree (rule 3).
*Change:* drop the sentence; `_boot` keeps `shutil.copytree`. Its replacement `save_state` takes only `path` (`gamecopy.py:104-105`), so `leave_links_out=True` or `StateLibrary` in a tool that imports it is a `TypeError`: say in the guide "remove the helper first".

**S3. The moved source does not reach `live` and `run` (plan 95, 98).** Both place `--sd-link` files *after* `Emulator(state=)` has booted and do not hand them to it (`_live_holder.py:371-373`, `_cli.py:461-464`). `--state S --sd-link NEW=REL` would fail with "source missing" although the new source is given.
*Change:* pass the pairs to `Emulator(state=, sd_links=)` in both, add `_live_holder.py` to lane B's files, one fake-host row. Also state what `sd_links=` does with a place the state did not leave out (placed after the boot, as today). If the holder is not to be touched, say that limit in the guide.

**S4. Say who owns the links after a load (plan 93-98).** Part 3 loads a parent and saves its child with `leave_links_out=True`; that works only if the loaded `.links` becomes the emulator's own list. *Change:* write it down: a load replaces the list by the state's (empty for a plain state). C2 proves it.

**S5. Step 0 as planned does not separate the causes; reading already names the likely one (plan 53-63).** One folder with `fresh_sd` also keeps NAND files, config and shader cache, so "one folder repeats" does not point to the ids.
The game's code does [R], all under `BW2-3DS/upstream/e9068324/`: `src/gfl/gf_standard.c:117-137` builds the random seed from `OS_GetLowEntropyData`, which mixes in the MAC (`lib/nitro/src/os/os_entropy.c:10-14`);
the app makes that MAC from the 3DS's console id (`port/game/app/start.c:58-64`, `port/nitro/src/platform/3ds.c:292-311`). A fresh folder draws a new id, so its seed differs. Ticks, clock and left-over stack bytes are in the seed too, so the ids may not be the only cause.
Two more reports in that project say the emulator does not repeat (`docs/reports/WALK3.md:7`, `CF2.md:33`), so N4 is worth more than one skipped state.
*Change:* test the cure itself: two fresh folders with the same ids (written with `_write_address` and `_cfg.set_console_ids`) against two without. Compare the app's log line with the MAC and a memory range or the frame where the battle starts, not only the fight picture: two random encounters can match by chance.
Same ids repeat and random ids differ: build part 4. Same ids still differ: drop it. All four repeat: once more on the PC, then drop. Each boot makes the parent state again; a loaded parent brings its old ids along (`docs/USING.md:1092`). Lanes A and B need not wait for this.

**S6. The library's freshness has holes (plan 121, 126).** (a) The linked game file is not in the sum: with another game file an old state would be called fresh. (b) `row.json` in `D/<app sha>/<name>/` is renamed into place, but after a change of core or recipe that folder exists already, and a rename onto a full folder fails on both systems; "nothing is ever deleted" says nothing about it.
*Change:* add the linked files' sums to the key and to `row.json`; say what happens to the old folder (moved aside to `<name>.old-<date>`, or replaced). One row each in C1 and C3.

**S7. Part 3 has one sure user, not two (plan 20, 30-32, 130).** `Gen3D/tools/emutest/lazbackend.py:104-125` is not a library of states: it is a check of one sidecar file, and the only save there is a checkpoint at a log line (`:211-226`). There are three state libraries, and by the plan's own words two of them will not switch. That leaves BW2-3DS and later projects.
*Change:* correct N3 and line 32. Do the paper test (15 rows) in main **before** lane C is started, not inside it, and write Gen3D's checkpoint as a recipe too. If either needs more than one function, cut part 3 from 1.11.0. Parts 1 and 2 give the bigger gain and stand alone.

**S8. Two lanes write the same files (plan 48, 68-75, 134).** Rule 4 says "no file has two writers"; A and B both write `emulator.py` and `_cli.py`, C may write `_cli.py`, and both A and B change what `save_state` and `load_state` do first (B5 above). The `_abi.py:272` message has no lane at all.
*Change:* run A first (0.2-0.4 h), then B on top of it; name `_cli.py` for C as "after the join"; give `_abi.py` to B.

**S9. The hard-link sentence is not true for `run` (plan 164).** `guard` is called by the live holder (`_live_holder.py:978-987`) but nowhere in `_cli.py`, so `run --sd-link` has no check today. On Windows an app that opens the game file for writing changes the owner's original; the check only tells it afterwards.
*Change:* correct the sentence; let `run` check at its end through the new `Emulator` code; put the warning in the docstring of `sd_links`, not only in the guide. Hard links need no special right on Windows but the same volume; the fallback is a full copy, noted only in the report (`_live_sd.py:105-108`), so `Emulator` must warn when it copied. Row B1 on the PC keeps its link count check.

**S10. A2 and A4 name a fake that cannot show the behaviour (plan 142, 144).** `tests/python/fakeemu.py:164` (`FakeEmu`) *replaces* `Emulator`, with its own `run`; `Emulator.do` never runs on it.
*Change:* use the real `Emulator` with a fake client that records requests, as `tests/python/test_p20_gate.py:29-57` does. The same for "fake host" in B4.

**S11. The list for the carried core is short (plan 170).** The claim is true: `tools/mkrelease.sh:230-281` and `:440`, sum at `:46` (not 45), 28 lines in `release_check.py`. Also to change: `mkrelease.sh:27-33`, `:55`, `:71`, `:283`; in `release_check.py` `CARRY_TAG` and the sum (1358-1359), `CARRY_DIFF_SKIP` (1360, not needed any more), and the self-test's stand-in tag `v1.7.0` (2144-2248), which is older than v1.10.0.
Checked and fine: v1.10.0 has the same ten kinds of files, its `SOURCE.md` has the `testapp.3dsx` section with the wording the check wants, and no core, notice or build file differs between the tag and HEAD.
*Change:* name these places in the plan, and take one variable for tag and sum in each tool, so the next release changes two lines.

**S12. Repeats in the release (plan 173).** The Mac runs the new live files again although they passed on the joined tree in phase 34. The house rule is one run per code. *Change:* only `test_state.py` and `test_live_session_live.py` there; the new files again only if the tree changed after phase 34. Row B3 (two emulators, one state) needs no second emulator: what makes it safe is that nothing is written into the library, which B2's folder comparison proves. Cut it.

## NIT

1. Plan 80: `run` without `--frames` and without `--steps` must stay exit 2; `--frames` is `required=True` today (`_cli.py:794`). Say what both together mean.
2. Plan 122-123: give exit codes for `states list` (0 even when something is old?) and for a recipe file that does not parse.
3. Plan 93: `.links` holds the full path of the source, so the owner's folder names travel with a state that is shared. One sentence in the guide.
4. Plan 101: refuse `fixed_ids=True` together with a wireless group, whose copy 0 has the same ids; and say that the ids stay in a reused folder after the option is dropped.
5. Plan 156: "a normal live start's room" is not a number. Name the free RAM and commit the job waits for, as `runs/p32/clone-pc.sh:12` does.
6. Plan 200: "one household's rules" reads oddly in public; "the rules of one test machine" says it. When the plan moves into `docs/`, run the push check with the private word list over it: the sibling names are in tracked files already, but the check decides.

## Checked and right

N1 (at least 10 tools with their own press helpers), N2 (11 importers, `gamecopy.py:98-109`), N5 to N8, the C-stick step, the "ABI mismatch" quote, `gamecopy.py:63-70` writing into the shared state, the order in `restore_core`, the existing code for the ids, 15 rows in `state_remake.py`, `testapp-sdopen` as a base for B1 and B2,
the v1.10.0 fixtures, 1.11.0 and not 1.10.1, no change to core, host or protocol.
**Not checked:** `GYM3.md`, the hour figures row by row, and `docs/plans/phase-32.md` line by line.
