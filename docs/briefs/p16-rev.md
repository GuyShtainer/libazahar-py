# Phase 16 plan revision, then the wave 1 briefs (two Opus lanes, one per plan part)

You revise **one** part: lane `ra` owns `docs/plans/phase-16-a.md`, lane `rb` owns `docs/plans/phase-16-b.md`. The other part is being revised at the
same time by the other lane, so do not edit it. This revision is the green light: the lanes start from your briefs with no further review.

Work in the main checkout, only on the files you own: your plan part and your new briefs `docs/briefs/p16-<lane>.md`. Commit nothing (the main loop
commits). Build nothing, run no emulator, start no agents, push nothing. Short read-only commands and `git apply --check` in a scratch copy are fine.

**Read:** `docs/reviews/p16-review.md` (the review), your plan part, `docs/briefs/TEMPLATE.md`, `docs/map/rules.md`, and `docs/reviews/p16-a-report.md`
(the probe lane; its last part lists changes to part A). Open the source or other reports only where a finding needs it.

## Rulings (settled; both parts must say the same)
1. **Every finding of the review is accepted**, blockers, should-fix and small, unless your reading of the source shows it is wrong. Then say so in your
   report with the file and line, and keep the plan as it was on that point.
2. **Blocker 1.** A save is refused only while wireless is enabled for that copy by our host (`azh_net_enable`). Everyone else saves as on lazpy.4, with
   one line in USING. `drop_wireless`, `azh_net_drop_ok`, `--drop-wireless` and its protocol key do not exist. Protocol 8 then carries part A's keys only,
   and lane W5 does not touch `live.py` or `_live_holder.py`.
3. **Blocker 2.** The main loop adds `--extra-names a,b,c` to `tests/gate_f2.py` before wave 1 (names on top of the checked-in 12). Lane C1 passes its 1,
   C2 its 5, W2 the 4 of part B. The checked-in lists go from 12 to 21 in one edit by the main loop, in the rehearsal tree before W5: no lane edits an export list
   in `gate_f2.py` or `build-core-win64.sh`. The `.def` files inside the core patches belong to the patch's lane.
4. **Breakpoint in a wireless pair (finding 3):** a stop by break, watch or step keeps the group; the next `link.run` finishes the open frame first. Only an
   exit, a fault or a dead worker ends the group.
5. **`link.close()` with wireless open (finding 4):** always allowed; queued packets are dropped, later sends are dropped silently, the copy may go on alone.
6. **Already done by the main loop:** `*.bin` and `*.nfc` are in `.gitignore`; the key wording is cut from `p16-nfc-report.md`; today's Mac core is kept in
   `runs/p16/core-lazpy4/azahar_lazpy_libretro.dylib`; lane A is merged (`testapp-camnfc`, fixture `camnfc_app`, `tests/gate_p16_a.py`), F1 and F2 pass.
7. **Lanes after the cuts.**
   Part A: C1, N, G (takes K), H, then C2, then P, then QL (Q and LV in one), then E, R, F. The `.cia` fallback is gone.
   Part B: SD, W1, L1 (takes L2), then W2, W3, then W5 (takes W4), then W6. L4 is short: X1 to X3 only, no core build in the container.
   L3 (core script, workflow) and L5 (CI rounds) come last and are dropped first. Slot 0024 stays unused; do not mention it as work.
8. **Python:** every lane runs pytest as `/usr/local/bin/python3 -m pytest` (the default `python3` has no pytest).
9. `AZH_MAX_FIELDS` goes from 192 to 256 in lane H, with the matching lines of `python/libazahar/_abi.py`.
10. **Docker (finding 9):** `colima start ... --activate=false`, every command as `docker --context colima-lazpy-linux`, the context recorded before and after. Never
    stop or change another project's VM. Start only when the Mac has the memory free.
11. The SD fix also repairs states saved by lazpy.3 and .4. A refused old state at step B is a stop for Guy.
12. No push and no release. Legal conditions of `docs/reviews/p16-ip-report.md` go into each brief they touch. Never name other projects of Guy's.
13. **Dev cores:** C1 then C2 own `runs/p16/devcore-a` (new). SD then W2 own `runs/p9/devcore-mac` once the main loop has taken the spike's patch out.

The wireless spike's report may land while you work; the main loop then sends lane `rb` its result. Until then use the reading in the review
(connect and data work at step 1 and step 4, repeat runs equal) and mark each sentence that rests on it.

## Then write the wave 1 briefs
From `docs/briefs/TEMPLATE.md`, for a Sonnet agent that has read nothing else: exact files, lines, signatures, commands, the test rows it must show green
and the planted fault that must go red. One brief per lane, under about 90 lines, no copy of the plan (point at its lines). Name the worktree
`.claude/worktrees/p16-<lane>`, branch `p16-<lane>`, base `<BASE>` (the main loop fills the commit). Say which files the lane must not touch and which lines
it hands over for the main loop to wire. Run output goes to `<MAIN>/runs/p16/<lane>/`. The report goes to `/tmp/libazahar-py-p16-<lane>-report.md`.
- Lane `ra` writes: `p16-c1.md`, `p16-n.md`, `p16-g.md`, `p16-h.md`.
- Lane `rb` writes: `p16-sd2.md` (goes on in the branch `p16-sd`), `p16-w1.md`, `p16-l1.md`.
Freeze in the plan every name that crosses lanes: core exports, host calls, Python arguments, fixture names.

## Hand-back
Write `/tmp/libazahar-py-p16-<ra|rb>-report.md`: one line per finding (number, done or refused, where in the plan), anything you changed beyond the
review, and what is still open. Reply in about 12 lines: ready or not, findings refused and why, lanes with hours and waves, which briefs are written, anything
that needs a ruling from the main loop.
