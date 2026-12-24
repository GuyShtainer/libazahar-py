# laz-1800 planner report (2026-12-24)

Written: docs/research/feature-gap-2.md, docs/plans/roadmap-2.md (about 288 lines, over the 250 aim). Read-only otherwise: nothing built, run or committed.

## Recount
72 rows were partial, missing or not possible: 27 closed, 45 open (21 partial, 20 missing, 4 "not possible"). Of those four: cheats is no longer a
limit (own export, phase 25); keys, HOME Menu and online stay out, two by the project's own rule and system files, one by the build and accounts.

## Checked, and how
- File:line citations were printed from the working tree and the pinned source, most of them again at the end.
- State costs come from every host.log under runs/: save n=52, load n=151. Loads on the Mac at the time vary and are mostly unknown.
- Unwind tables: readelf output of build/testapp.elf and testapp-tone.elf. capstone facts: its PyPI page (5.0.9, BSD).

## Not checked
- Idle-machine and PC state costs; whether periodic saves change a run; raw picture cost per frame.
- libctru's reaction to POWER, sleep and wake (its source is not local).
- Whether our key-less core boots an unencrypted .cxi; whether a write to code memory reaches the JIT.
- The physical to guest address rule for textures. That `.cia` is refused was read in the loader, not run.
All are rows of phase 19 except the last.

## Wrong text found in existing files (not edited; phase 19 has them)
- STATUS.md:238 lists the Windows handle leak fixed by patch 0013 (STATUS.md:131-134).
- docs/USING.md:616 says raw states are hundreds of MB; they are compressed, largest on record 3,922,150 bytes.
- python/libazahar/_cli.py:712 and live.py:1284 offer `.cia`; the core has no loader for it.

## For the main session
- Add a docs/storage/in-use.tsv row for this file, the hours row, and item files 1900 to 2700.
