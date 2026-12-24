# Phase 23 as-built review: game patches, replaced files, `.cia` files

Change: branch `p23` at 82fb6c1b (40c3e5fe, merged in later, changes one line of `test_state.py` only). Read only; no
emulator, no build, nothing on the PC. "Reproduced" means a snippet run against the real modules, with files made or
damaged from our own packs. "Read" means from the code only. Paths are under `python/libazahar/` unless they say more.

## Verdict: merge with fixes

No blocker. The parsers held: 31,723 damaged files gave only our own errors. Encrypted files are refused on every way
that boots, and the ticket is never parsed. The faults are around the copy: how much is written before a limit is looked
at, what stays after a kill, one check that looks at the wrong file, and tests that never pass `mods=` through `Emulator`.

## BLOCKER

None.

## SHOULD

**S1. A small damaged file can fill the disk.** `_romfs.py:121-127` and `:306-337`, limit at `_ncch.py:289`.
- Fails: many RomFS entries may point at the same data, and `build` writes each in full to a scratch file before
  `Ncch.write` looks at 4 GiB. A 1.1 MB `.cxi` (1000 entries of 1 MiB) plus one file in `mods=` wrote 1,049,672,192
  bytes of scratch and a copy of the same size. Reproduced. By arithmetic, a 9.3 MB file (20,000 entries of 8 MiB)
  asks for about 0.15 TiB before any refusal. Honest `mods=` files over 4 GiB are also written first and refused after.
- Change: in `build`, after `_metadata` and before `out` is opened, raise the "would reach 4 GiB" `ArgumentError` when
  `_LEAD + len(head)` + the end of the last file is at or over the limit. That bounds it; shared data can stay legal.

**S2. The check for the core's own replaced files looks at the wrong title id.** `emulator.py:522-530`,
`_appfile.py:227-245`.
- Fails (a): the id is read from the file the caller named, but the core uses the id of the copy. A BPS that changes the
  id at 0x118 passes with `sys/Azahar/load/mods/<new id>/` present; the unpatched control is refused. Reproduced.
- Fails (b): for an update-type id (`0004000E...`) the core looks in the folder of the base id (`GetModId`,
  `ncch_container.cpp:28-34`), and we look only at the exact id. That folder passes our check. Reproduced; that the core
  then uses it is read.
- The result is what the check exists to stop: files a state cannot see. Section 12m says they "are refused".
- Change: after `prepare`, run the check again with the id of the copy, before anything boots; for `load/mods` also
  look at `id & ~0x0000000E00000000` when `id & 0xFF00000000 == 0x0E00000000`.

**S3. A killed start leaves its scratch folder for ever.** `_appfile.py:178`.
- Fails: `libazahar-romfs-<random>/romfs` (up to 4 GiB) stays in the workdir when the process is killed inside `_make`,
  and the next good boot does not remove it. Reproduced with `os._exit`. The three fixed names are cleaned; this is not.
  The plan and 12m do not mention the folder.
- Change: one fixed name in the workdir (`libazahar-romfs`), removed (never through a link) before use.

**S4. A typo in `patch=` empties the SD card first and gives the wrong error.** `emulator.py:467`, `:480-488`.
- Fails: with `fresh_sd=True` and a `patch=` that does not exist, the SD folder is emptied, then `HostError: cannot
  prepare <app>: <patch>: No such file or directory`. A missing `elf=` is an `ArgumentError` and the SD folder is still
  whole. Reproduced, with that control.
- Change: beside line 467 raise `ArgumentError` when `patch` is not a file or `mods` is not a folder.

**S5. A failed start deletes the copy that was there before.** `_appfile.py:152-155`.
- Fails: `final` is removed on any error, also when only `.part` files were written. A typo in `patch=` emptied a good
  `libazahar-boot/`. Reproduced. It hurts when an emulator is still open on that workdir: its `reset()` needs that path
  (read). In the same way a second good start on one workdir replaces the file the first one resets from.
- Change: remove only the two parts, and `final` only once this call has replaced it; change the docstring and the
  plan's sentence with it. Say in 12m: one open emulator per workdir when a copy boots.

**S6. A live session buries the refusal of an encrypted file.** `live.py:251`.
- Fails: exit code 3 is right, but the text is "session NAME ended during boot: boot-failed (BootError: ...)" and then
  the tail of `holder.log` with a Python traceback. The plan and the legal note want the sentence with nothing after it.
  Reproduced. `run` is right (its `workdir:` line follows, as for every error).
- Change: call `_appfile.check_plain(app_path)` in `live.start` just after the `is_file` check, before a holder starts.

**S7. The tests pass with central parts broken.** I planted 23 faults one at a time in a copy and ran the five phase 23
test files and `test_title.py`: 9 caught, 14 not. Reproduced. The ones that matter:
- `emulator.py:530`: `mods` not handed to `prepare` at all. No test here gives `mods=` to `Emulator`; only the live rows
  (lane L) can catch it.
- `emulator.py:718`, `:557`, `:605`: `save_dir`, the cheat file's name and the symbols taken from the named file and not
  from the copy.
- `emulator.py:529`, `_appfile.py:234`: the seed not passed to the check; `luma` on the SD card itself not looked at.
- `_appfile.py:174`: a link at a `.part` name written through (the code is right: my own try kept the target whole).
- `_appfile.py:145`: a patch or mods file inside `libazahar-boot/` not refused.
- Change, kept small: (1) one test with the fake host, `Emulator(app, patch=<BPS that changes the title id>, mods=...)`,
  that asserts the replaced file in the copy, `save_dir`, the cheat file's name and the refusal of S2; (2) one row for an
  `.elf` with `patch=` and its symbols; (3) one row each for `luma` on the SD card, a patch inside the boot folder, and
  the limit of S1 (lower the constant in the test).
- Leave without a test: the RomFS overlap check, `_MAX_TABLE`, a file that grows, "given twice", "both a file and a
  folder". They are cheap guards.
- To remove: nothing. No two tests prove the same path, and the set runs in 0.6 s (28 passed, 1 skipped).

**S8. The error table of the guide has no phase 23 rows.** `docs/USING.md:1525` onward.
- Missing: "is encrypted" (`BootError`), "is damaged", "is neither an IPS nor a BPS file", "This patch was made for a
  different file", "needs a .cxi or .cia", "would add files to the app that a state cannot see" (all `ArgumentError`),
  "cannot prepare" (`HostError`). Read.
- Change: about five rows, each with what to do.

## NIT

- **N1. Adding many new files is slow.** `_romfs.py:182-187`, `:204-205`: each new name is compared with every name in
  its folder. 1000 / 2000 / 4000 new files in one folder took 0.3 / 2.4 / 9.3 s, at every boot. Reproduced. Keep one dict
  of folded names per folder. Related: a 9.3 MB app with 200,000 empty files took 22 s for one replaced file.
- **N2. Empty folders.** 12m says an empty folder is an `ArgumentError`. Only a `mods` folder without any file is; an
  empty `romfs/sub/` or `exefs/` beside a real file is ignored. Reproduced. Write "a folder without any file".
- **N3. Memory for a patch.** A 29-byte BPS that makes 64 MiB peaked at 160 MiB, so the 1 GiB limit can mean about
  2.5 GiB (extrapolated). Say so in 12m, or lower the limit.
- **N4. 12m does not say:** the files beside the app (`app.cxi.romfs` and so on) are not used once a copy boots; no input
  may lie in `libazahar-boot/`; the copy stays after close, also when the next boot needs none. Read; the last one
  reproduced.
- **N5. State of another patch.** `host/state.c:423` says "state is for another app" and names the copy in
  `libazahar-boot`, not the caller's file, with no hint of `patch=` or `mods=`. One sentence in 12m is enough for now.
- **N6. `info` on an encrypted `.cia`** exits 0 with the ids and no names. That is the plan (`title.py:5`), but 12m says
  "Encrypted files are refused" without that exception. Reproduced. Add half a sentence.
- **N7. A stranger's file in our folder**, such as `libazahar-boot/app.cxi.romfs`, would be applied by the core unseen.
  Read. Refuse when `<copy name>.romfs`, `.exefs`, `.exheader` or `.exefsdir` exists there.
- **N8.** `Thumbs.db` and `desktop.ini` are refused at the top of `mods` but silently added to the app inside `romfs/`.
  Read. Skip both like hidden files.
- **N9.** `title.py:156` is over the line length. Read.
- **N10. Release notes and `STATUS.md`** claim nothing untrue, but say nothing of how phase 23 was tested. Fill in after
  lane L, naming the machines and the rows that ran.

## Checked and found right

- **Damaged input.** 31,723 randomly damaged `.cxi`, `.cia`, `.ips`, `.bps` and packed-code files through `title_info` and
  `prepare`: only `ArgumentError` (with its subclasses) and `BootError`; no bare exception, no hang (slowest 0.58 s), no
  input changed, no `.part` or scratch left, no message naming our copy. Loops in the RomFS tables are refused.
- **Encryption.** Flag bytes 0, 1, 2, 3 and 0x20 are refused, 4, 5, 7 and 0x24 pass: the same bit as the core. The flag is
  looked at again after the patch. No evidence text follows the refusal from `Emulator`. The two core sentences we map
  match its source.
- **Ticket and keys.** The ticket is stepped over by its length (`_ncch.py:352`); there is no key code. With `patch=` on a
  `.cia` its bytes pass through a temporary `.part` with the rest of the file, unread.
- **Real packs.** The copy made from the `.cia` is byte-equal to the `.cxi`. Packed code unpacks to the right bytes; the
  rewritten copy gives the same code, icon and RomFS; replaced and new files read back; data is 16-byte aligned; the same
  inputs give the same bytes. Content size, header sizes and offsets that the core reads are right.
- **A write that fails.** With a file size limit of 50, 200 and 350 kB as a stand-in for a full disk: `HostError`, nothing
  left behind. Links at both `.part` names are replaced, not followed.
- **The caller's files** are only opened for reading. `emu.app` and `emu.title` stay the caller's; symbols, cheats and
  `save_dir` follow the copy; `save_dir` matches the core's own path. The state check uses the hash of what booted.
  `Pool` and `Wireless.open` pass both arguments on, with a workdir for each copy. Read.
- **Patches.** IPS with growth and with the cut at the end, BPS numbers, all four actions, overlap and the three checksums.
- **Words.** The help of `run` and `live start` fits the code, and the gap of `azhost run` is written down.

## Not checked

- No boot: that the core takes the rewritten copy, and `reset()`, states and wireless on it, rests on lane L.
- Windows: junctions as links, replacing a file another process has open, reserved names.
- A really full disk, and real files near 1 GiB or 4 GiB.
