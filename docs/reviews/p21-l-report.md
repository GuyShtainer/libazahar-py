# Phase 21 lane L (laz-2100): rewind on the real core

Verdict: V1, V2, V3 GREEN on the real core, on the Mac and on the Windows PC (test apps). V4 tool built, not measured.
No fault found in `_rewind.py` / `_journal.py`; neither was changed. STOP_IS_BREAK stays False.

Commit 2df46bd9 on p21-l (no push): tests/python/test_p21_live.py (new), tools/rewind_cost.py (new),
tests/python/test_p20_live.py (V3 row), STATUS.md, docs/USING.md 12k, docs/release-notes/v1.7.0.md.
docs_check, status_check --strict-handoff, map_check: pass.

## Test lines
Mac, test_p21_live.py + test_v3 of test_p20_live.py (load about 40):
    3 passed in 78.10s (0:01:18)
PC, test_p21_live.py + test_p20_live.py, before the V3 row change:
    7 passed in 36.95s
PC, green again after the V1/V2 faults (test_p21_live.py + V3):
    3 passed in 26.04s
PC, green again after the V3 row change, whole test_p20_live.py:
    5 passed in 6.30s

## Planted faults (PC only, each one line, then restored)
- V1a, `pieces` drops the pokes: RED, 1 failed in 5.97s
  `V1a at frame 160: pictures [], log differs from byte 11465, first memory block that differs 0x00120000 (2 blocks differ)`
- V1b, recorded() starts one frame earlier: RED, 1 failed in 12.13s
  `V1b at frame 141: pictures [], log differs from byte 4921, first memory block that differs 0x00120000 (2 blocks differ)`
- V1d, no new SD scan in back: RED, 1 failed in 12.80s, but AT THE V1b COMPARE, not V1d's own:
  `V1b at frame 141: pictures [], log differs from byte 4625, ...`
  V1b does back() and then run(), so the false break already shows there. V1d's own lines cannot see this fault
  (its reset() breaks there anyway). The brief's "each RED at its own compare" is not met for V1d.
- V2, empty picture table at start: RED, 1 failed in 4.44s (test_p21_live.py:136, the app log at frame 175 differs)
- V3, every=1000: SURVIVED the row as W left it (1 passed in 1.52s): a point is always saved right after boot, so
  `rewind_range[0] < TONE_FRAMES` held. Row strengthened (the fault is unchanged): `Rewind(every=10, keep=3)` and
  `rewind_range == (51, TONE_FRAMES)`. Then RED, 1 failed in 1.59s: `assert (2, 75) == (51, 75)`.
  test_p20_live.py is outside lane L's file list; this is the only edit to it.

## Also seen
- PC back(10) in V1d and the V1b range/recorded_inputs check: no false break from late file times.
- rewind_cost.py proof: `testapp-3d --frames 120` on the Mac at load about 40, rc=0, table and json written. The
  figures are worthless (load) and are recorded nowhere in the repo. It warned once "saving a point took 2.5 s".
  Its "points" column also counts points saved during the 300 single runs (scene starts at frame 300, so: 301, 600).

## Not proven
V4 (quiet measurement, second scene). Larger app than the test apps. back() after a guest crash, a full disk, a load
that fails (point files kept), Ctrl-C, step/set_reg breaks on the real core. The faults were not repeated on the Mac.

## For the main session
- Run V4 quiet, with the second scene, once per machine.
- in-use.tsv / runs/p21 rows for this report if wanted; lane wrote none.
- In the worktree `build` was swapped for a real folder to build this branch's host library (MAIN's was older than the
  host change of laz-1903), and is a link to build again. MAIN's host library still wants a rebuild.
- PC folder C:/lazpy/w/p21l deleted; no lock of this lane left on the PC or the Mac.

## Text for the docs
Already in the commit (STATUS.md, USING.md 12k, v1.7.0 release notes).
