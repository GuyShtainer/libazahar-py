# Lane ra, second task: briefs for C2, P and QL (libazahar-py phase 16)

Written, uncommitted, in the main checkout: `docs/briefs/p16-c2.md` (67 lines), `docs/briefs/p16-p.md` (59), `docs/briefs/p16-ql.md` (61). Edited: `docs/plans/phase-16-a.md`.
Nothing was built, run or committed. `<BASE>` is left open in each title.

## Owned files (checked against part B section 7, shared files)
- C2: `core/patches/0022-lazpy-nfc.patch`, rows in `tests/gate_p16_c.py` (after C1); alone in `runs/p16/devcore-a`.
- P: `emulator.py`, `_worker.py`, `_host.py`, `errors.py`, `results.py`, `tests/python/test_p16_py.py`, `test_p16_camera_live.py`, `test_p16_nfc_live.py`, `p16live.py`. After L1's lines in `_worker.py`, before W5a.
- QL: `_cli.py`, `live.py`, `_live_holder.py`, `_live_proto.py`, `_live_recipe.py`, `fakeemu.py`, `test_p16_cli.py`, `test_p16_live.py`, `test_p16_live_live.py`, `docs/USING.md` (after SD, before W6), README (one line), STATUS.
- `conftest.py`, skip lists, workflows, `docs/map`, storage rows: handed over as text to the main loop.

## Plan holes fixed in phase-16-a.md
1. 2.5, old holder row: the refusal text now is the one the code prints ("... needs live protocol 8: restart the session: it runs older code").
2. 4.4, `_worker.py` row: `_op_start` does not change. Boot pictures and the tag go as ops of their own right after "start", so a refusal at boot maps to StateError the same way.
3. T8: write count is +2 for the default tag (initapp and update each flush), +1 when the tag has our app id. The plan said +1. From reading the source, not measured; C2 measures it.
4. T9: the plant "random filler back" could never go red (the app writes the whole area, so filler length is 0). Plant is now "write date from the computer's clock"; the filler is proven only by the generator being gone from the source.
5. T14: the app's `mode=both` runs the camera loop only, so T14 is two sessions (camera with a load-state, and tag).
6. Section 7, C2's tree: C2's base may hold 0025. C2 writes 0022 on top of 0021, then builds all patches; if 0025 no longer applies, it stops and the main loop re-makes it.
7. Section 7, new test files: P's and QL's live tests skip on a core without the exports (main's core until step B). Step B turns the skip into a failure.

## For the main loop
- F5 "no" (a tag cannot go on before the first frame): C2 reports it and does not touch `host/`; the host change must then be made before P is dispatched, since P assumes "yes".
- QL needs SD merged for the `old4_core` fixture; the merge order already gives that. QL stops if it is missing.
- P's and QL's T10/T14 read guest memory as the witness, because a state may hold the saver's SD path.
- At step B: turn `need_p16_core` in `tests/python/p16live.py` from skip to failure.

## Checks
Privacy grep over the three briefs and the plan (home paths, six-group addresses, the other project names I know of): no hit. I do not have the push check's private word list, so that check is still yours.
`python3 -I tools/docs_check.py`: exit 0, every line PASS.
