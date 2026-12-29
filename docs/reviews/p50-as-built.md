# As-built review of 1.14.0 (v1.13.0..f6c43f90)

**Verdict: not ready. 2 blockers, both small fixes; 6 SHOULD; 9 NIT.** No wrong file can come through `fetch` or `pypi.yml` that I could find.

How checked: "proven" = a stand-in script ran the real functions with a fake library and fake plays, no emulator
(`/private/tmp/claude-501/s/551386515244/scratchpad/rv/proof.py`, `proof2.py`, `g.py`, throwaway). "Read" = from the code only.

## Blockers

**1. BLOCKER: `compare --out DIR` deletes `DIR/work`, whoever owns it.** `python/libazahar/_compare_cli.py:197`
(`shutil.rmtree(out / "work", ignore_errors=True)`). `_out_folder` (89-99) guards only `places`.
Input: `python -m libazahar compare LIB.ini --old old.3dsx --out .` in a project that has its own `work/` folder: the
folder is gone, exit 0, not a word. Proven (a planted `work/letter.txt` was deleted). No test has a file of the user in `--out`.
Fix: `tempfile.mkdtemp(prefix="work-", dir=out)` and remove only that, as `hunt.py` already does.

**2. BLOCKER for the release steps: `tools/mkpins.py` cannot write the pins of a release that is not public yet.**
`size_of` / `write` (77-101) take each size with an HTTP HEAD on the release's download address. The written order
(`runs/p41/47-c-report.md`, "Jobs to start", steps 5-7) is: stage, fill the pins, raise REL_TAG, run mkpins, commit, publish.
At that point every v1.14.0 address answers 404. Proven: a scratch copy with `REL_TAG=v1.14.0` ends in a traceback,
`HTTPError: HTTP Error 404`, and writes nothing. A draft release is not reachable without a login either (known behaviour of GitHub,
not tried). If the pins are made after publishing, the tag holds the 1.13.0 pins: `pypi.yml:47` (`--check` on the tag) stops,
and an install from the tag fetches the 1.13.0 files. It fails loudly, so no wrong file goes out, but the release cannot be done as written.
Fix: `mkpins.py --from DIR`: take the size (and check the sha256) from the staged file when it is in DIR, else ask the server.

## Should

**3. SHOULD: an app that stops in the 2nd or 3rd play gives a false "432 cells differ".** `_speed.py:136` returns the stopped
play's scene (another wait, 9 pictures per look instead of 100); `_compare_cli.py` `_look` compares it with the other
build's first play. Proven: two builds that show the same; the newer one stops in its 3rd play; the report says "432 cells differ
..., first at frame 1", beside the true line "the app stopped". The control without the stop says 0 cells.
Fix: keep the first play's scene for the pictures and add only the `ended` text; or do not compare that piece.

**4. SHOULD: a scene where nothing holds still is reported as "0 cells differ at the looks".** `_compare.look_cells` (43-59)
gives the same empty result for "equal" and for "no cell could be compared"; `_compare_cli.py` `_report` prints the
same heading for both. Proven: every cell moves, with other colours in the two builds: "0 cells differ". The guide says only
still cells are compared; the report does not say that here there were none. (This is not the known start-shift limit: it
is a wrong-looking answer at the end.) Fix: count the compared cells per piece; print "N of 432 compared", and for 0 "nothing held still: not compared".

**5. SHOULD: two `--steps` files with one file name overwrite each other.** `_compare_cli.py:86` uses only the stem, 120 makes the
piece name from it. Input: `--steps a/run.txt b/run.txt`. Proven: two entries `title+run` in the report, one folder, whose
`steps.txt` is that of the second file; both entries show the second file's picture. Fix: refuse equal stems with an ArgumentError.

**6. SHOULD: `speed --against` cannot see a rise above 2048 draw-list rows and says "0 of N scene(s) need more", exit 0.**
`_scene.py:135-138` counts draws and vertices only from the rows kept; `dropped` goes into `rows`, which `_speed.NUMBERS` does not use.
Proven with the real `_count` and `more`: 2100 against 4200 draws per frame gives 2048 -> 2048, nothing "more".
Section 22 of the guide does not name the limit. A heavy scene is needed, but that is where people use `speed`. It touches compare's work line too.
Fix: when a frame dropped rows, say "draw list full (2048 rows): draws and vertices are too low" and do not count the scene as fine.

**7. SHOULD: `compare` overwrites the user's own `DIR/report.md`, and deletes the old pictures before it checks the arguments.**
`_compare_cli.py`: `_report`'s last line writes without a look; `_compare_of` calls `_out_folder` (which removes `places`) before the
libraries and the steps files are read. Proven: (a) a `report.md` starting "# My report" was replaced; (b) after a good run,
a second run with a mistyped `--old` exits 2, `places/` is gone and the old report is still there with dead pictures.
Fix: refuse a `report.md` that does not start with TITLE; call `_out_folder` after `_inputs`; remove the old report with the pictures.

**8. SHOULD: no step of the release tools checks an attestation, yet SOURCE.md states it.** `mkrelease.sh:340` and `:353` write
"Built by the `core-linux` workflow and attested there" for any folder given with `--core-artifact-linux` or `--host-artifact-*`.
In `core-linux.yml` the artifact is uploaded by `build` (139), before the load test, leak check and attest (309-337), and a run can be started on another branch.
So a zip from a run whose load test failed can be staged; `release_check.py` leaves this to the workflow on purpose (47-c-report line 70).
A failed leak check is meant to be covered by `delete-on-leak` (342), unless the zip was downloaded before. In 1.13.0 only the Windows host zip
was verified, by a one-off script (`runs/p40/after-local.sh:8`). Read, not run.
Fix: run `gh attestation verify ZIP --signer-workflow ... --source-digest ...` on each staged Linux and Windows zip, in the 1.14.0 script or as a release_check row.

## Nits

9. `_speed_cli.py:102-110`: a 2D app prints "no draws to compare" per scene and still ends "0 of N scene(s) need more", exit 0. The function part is
   proven, the last line read. Scenes that are only in the saved file are not named. `--limit nan` never warns (proven). Fix: count such scenes apart; refuse nan.
10. `_speed_cli.py`: a scene that stops the app raises at once, so `--save` loses the numbers of the scenes before it; `--save` is not written through a temporary file. Read.
11. `_speed_cli.py:87,101`: two `speed` runs on one library share and delete `LIB-speed/work`. Fix as in 1. Read.
12. `hunt.py` `_hunt_in`: `_write_map` runs in the `finally`; when it fails it hides the hunt's own error and the last line with the report's path. Read.
13. `hunt.py` `hunt()`: with `--model both --map --out DIR`, a `map.*` already in `DIR-old` is refused only after the whole New 3DS hunt. Read.
14. `_compare_cli.py` keeps the cells of every frame of all pieces until the report. My estimate is 47 KB per frame and build: 20 places at `--frames 3600` would be
    about 6-7 GB. Not measured. Fix: drop a piece's cells after `_look`.
15. `release_check.py` does not run `mkpins.py --check`; a stale pins.json is caught by the fast test and by `pypi.yml` only. Read.
16. `pypi.yml` does not compare the tag with the package version (release_check row 14 does), and `pip install build` has no version. Read.
17. `_compare.first_frame` can name a frame that differs only because an animation is one frame off; the report says "first at frame N" as a fact. Read.

## Tests

- No test for: files of the user in `compare --out` (1, 7), a play that stops in the 2nd or 3rd round (3), a scene with nothing still (4), a full draw list (6).
  One fast test each for 1 and 4 would do; `_look` and the report are now covered only by the live test.
- The changed tests I read can fail; I found none that cannot.

## Looked for and found sound (by reading)

- compare: which build is old or new in `side.png`, the report and `steps.txt`; the direction of the shift and which build waits; a place without a fit is not shown as equal.
- `hunt --map`: never writes the library file, takes free names, and removes only its own work folder.
- `_fetch.py`: size and sha256 before a zip is opened, unsafe names refused, exact list of names, a folder per version.
- Model: a state of the other console is refused before the core sees it.
- `pypi.yml`: tag only, `id-token` only in the publish job, pinned actions, exact file lists. `core-linux.yml`, `host-bin.yml`, `linux-released.yml`: started by hand
  (`pypi.yml` too), small permissions, attestation last.
- Linux files come all or none in mkrelease and release_check, with sums against `fetch.sh`; `mknotices` refuses unknown inputs.
- Guide against evidence: 8 of 13 and 0 of 8 places, 16 of 432 pieces, glibc 2.39, software Vulkan only, `Pool` not tested on Linux: all agree with the items.
  The sentence "From 1.14.0 the release has a Linux core and host" is true only if both Linux files are staged (47-c-report lists the lines to take back).

## Not read or not checked

- `testapp/`: only `main.c` and `hooks.c`; not the drawing, record and control files or the Makefile.
- `test_screens.py`, `test_mknotices.py`, and the small changes in other test files.
- `_cli.py`: the doctor command only in part. `docs/USING.md`: the added lines, not the whole guide.
- No emulator, no test suite, no Windows or Linux run; no workflow was started. No attestation was verified.
- Network: only read-only HEAD requests by the scratch copy of `mkpins.py` (finding 2); nothing was sent.

## Re-check of the fixes (branch 50-fix, 99fcb971)

**READY.** Both blockers are gone and no new blocker came in. Findings 1-3 and 5-8 are fixed; finding 4 is fixed only for a picture
that moves as a whole (R1, SHOULD, a few lines). My own scripts from the review ran again on the lane's code, with stand-ins and
no emulator; the lane's gate was not repeated.

| Finding | Now | What I saw |
|---|---|---|
| 1 own `work/` deleted | fixed | a planted `work/letter.txt` and `a.txt` in `--out` survive a whole run; nothing of the run's work folder is left |
| 2 pins before publishing | fixed | `mkpins.py --from` on a stand-in v1.14.0 folder (the real 1.13.0 files, host zips renamed): pins.json written, `mkpins: ok`; only MoltenVK's size came from a server |
| 3 stop in play 2 or 3 | fixed | all four cases (older, newer, play 2, play 3): 0 cells, and "the app stopped" under Not compared |
| 4 nothing holds still | half | everything moves: "nothing holds still here". The top screen moves and the bottom one is still: see R1 |
| 5 equal `--steps` names | fixed | refused, exit 2, nothing made |
| 6 full draw list | fixed | 2100 against 4200 draws: "draw list full before in 1 frames, draw list full now in 1 frames"; `--against` says "cannot tell", exit 1 (the lane's test) |
| 7 own `report.md`, order of checks | fixed | "# My report" survives, exit 2; a mistyped `--old` makes no folder |
| 8 attestations | fixed | row 1e on the real 1.13.0 folder: no finding; a changed zip: FAIL (404, no attestation); another commit: FAIL |

**A second `compare` into the same `--out` is now refused** (exit 2, "already holds report.md, places: name another folder").
Without `--out` three runs gave `lib-compare`, `-2`, `-3`. That is the rule `hunt` has, and the guide says it. Its price is R3.

**The new rows.** 1e: not asking for the branch is right. The signer workflow, the zip's own sha256 and the commit are checked, and the
commit is the one the zip names; `runs/p50/after-ci.sh` also requires that commit to be an ancestor of HEAD. In `core-linux.yml` the attest
job runs only after the load test and the leak check. 11b: good folder no finding, changed staged file FAIL. `--from` stops on a staged
file with another sha256.

### New findings

**R1. SHOULD: a scene that moves in part still reads "0 cells differ at the looks".** `_compare_cli.py:271-274`, `_compare.nothing_still`.
The new text comes only when not one of the 432 cells holds still. Proven: the whole top screen moves and shows other colours in the two
builds, the bottom screen is still and equal: "0 cells differ at the looks", nothing else. This is the common case (a moving 3D
scene above a still menu), and 240 of the 432 cells were never compared. Fix: always print the number compared at that look, e.g.
"0 of the 192 cells that hold still differ (240 move and were not compared)". Not a reason to hold the release: the
guide says only still cells are compared, and the report gives no verdict. I would still take it in before 1.14.0.

**R2. NIT: a `speed` run that ends in an error leaves its `work-XXXX` folder** in `LIB-speed`. `_speed_cli.py:91-111`: the
`rmtree` is not in a `finally`. Proven with an app that stops. It is new: the old fixed name `work` was used again, now each failed run
adds a folder with an emulated SD card. Fix: `try/finally`, as in `_compare_cli._play`.

**R3. NIT: every default `compare` makes all states of both builds again and keeps them** (`LIB-compare-N/old`, `/new`); before, fresh ones were
used again. Read. Cost: the walk to each place twice per run, and the disk space of the states. Fix, later: keep the states in one place
beside the library, or say in the guide that old `-N` folders can be deleted.

**R4. NIT: `hunt --map` whose map cannot be written now says "no map: ..." and can exit 0** (`hunt.py`, `_hunt_in`); it was an error before. Read.
Fix: write the report's line first, then let the error out when the hunt itself had none.

**R5. NIT: row 1e says nothing about a zip whose SOURCE.md section has neither sentence** ("attested there" or "has no attestation").
`release_check.py`, `attest_findings`, `if not said: continue`. Proven: with the sentence taken out, no finding. If the wording in `mkrelease.sh` changes, the
row passes without checking. Fix: FAIL for a host or Linux zip with neither. For 1.14.0 `after-ci.sh` checks the zips by itself.

**R6. NIT: `mkpins.py --from DIR` with a file missing in DIR** still ends in the raw `HTTPError: 404` without the name. Proven. Fix: name the address.

Nit 14 (memory) is only partly better: `_look` drops a piece's cells, but all pieces of the newer build are played first, so their cells
are all held at once. About half of my old estimate; not measured.

**Left on purpose:** 10, the unpinned `build` in `pypi.yml`, and 17: none should stop the release.

**Not checked:** a real Linux zip in row 1e (none is staged), the new step of `pypi.yml` (read only; it looks right), Windows and Linux.
Network: read-only requests to GitHub, by `gh attestation verify` and by `mkpins.py`.
