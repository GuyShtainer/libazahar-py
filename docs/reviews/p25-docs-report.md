# laz-2500 phase 25, lane docs: the user guide of the new controls

Branch p25-docs. No emulator booted, nothing pushed, no sub-agents.

## Commits
- 76de44aa docs/USING.md: new 12o (System controls) and 12p (Voices, textures, GPU memory); intro, 11, 12a, 12d, 12i, 12n, 14a, 16, 17, 20
- 5b595982 STATUS.md, README.md
- d9f2a439 core/README.md (leaving a part out), docs/map/runners.md, docs/research/option-and-texture-facts.md
Release notes of 1.7.0 not touched.

## Gate lines
docs_check: PASS numbers / PASS forbidden / PASS gated / PASS quickstart / PASS steps / PASS links / PASS first-paragraph / PASS images (rc=0)
`python3 -m pytest -q -m "not slow" tests/python/test_api.py`: `5 passed, 7 deselected in 0.28s` (the 7 slow ones boot an app: not run)
`status_check: OK: 148 status files, 786 ledger rows each claimed once, entry file and page current`
`map_check: FAIL: targets.md: stale; run python3 -I tools/mkmap.py`
No test under tests/python reads USING, README or STATUS (the matches are comments and test_pushcheck's temp repo).
Extra: test_p25_controls.py `4 passed`; core_exports `PASS exports: ... 39 names`.

## Examples
The three new python blocks (12o, 12p, 14a) ran against the Python layer with a fake worker client (FakeClient of
test_p21_rewind, answering the control ops). That proves names and argument checks, not behaviour.

## Live markers
`<!-- p25 live: Ln -->`: L1 15, L2 3, L3 1, L4 1, L5 3, L6 1.

## Where code and plan differ (the docs describe the code)
1. set_steps: plan says ValueError for negative; code takes None or -1 as "the core's own", total is a required
   argument, per_hour at most 65535.
2. emu.slider is what Python set (no host getter).
3. gpu.read: at most 256 MiB; ArgumentError.
4. Texture list: the frame just run (changed at the lane D merge); over 1024 rows are dropped and the count is not public.
5. voices/gpu/cheats refuse a link only when the property is read: an object kept from before the link still works.
   Docs say "do not keep one across a link"; a code fix is open.
6. Code writes take effect from lazpy.4 (host calls lazpy_break), not only lazpy.6; so freeze on code too (12i, STATUS
   known limits changed). The code range comes from .3dsx, .cxi and .elf headers, else 0x00100000..0x04000000.
7. HOME also waits on an unread POWER message, only while held; a replaced POWER message is sent again (not in the
   plan's rules table).
8. Brief limit "back() past the first set_battery": by _rewind.py the old values ARE restored, but as caller-set ones, so
   a later load keeps them. Docs say that; read from code, no test covers it. L1 should check it.
9. 12n: dropped "and so may a write to code" from "may differ" (writes now clear translated code). Unproven: L1.

## Open
- docs/map/gen/targets.md is stale by one line (my commits change no make file; mkmap output was reverted): run mkmap at the join.
- No storage row for this report file in docs/storage/in-use.tsv (MAIN is read-only for the lane).
- Item 5 above: decide whether to fix in code.
