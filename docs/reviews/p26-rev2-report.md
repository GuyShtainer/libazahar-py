# laz-2600: revision 2 of the phase 26 plan, report of the planner

Written: `docs/plans/phase-26.md` (rev 2, 199 lines) and `docs/briefs/p26-lanes.md` (125 lines: D, S, T, C1, C2 in two parts, C3, V).
Checks: `docs_check.py` 8 PASS, `map_check.py` OK, `status_check.py --strict-handoff` OK. No home path in either file. Not checked: the private word list (I have none; main's push check does it). Nothing built, booted or committed. All statements come from reading source; no finding was refused.

## Findings (P = plan line)
| # | Result | Where | Note |
|---|---|---|---|
| 1 held input | applied | P34, P36, P122, U4 P161 | confirmed in `run` / `load_raw_state` (p21, p20) |
| 2 `back` after reset | applied | P106, U6 d P163 | exact limit: a target below segment base + 1 is refused; straight after a reset nothing is reachable |
| 3 `back` trims too little | applied, with additions | P105-110, P127, U6 c P163 | kept values come from one pure function over the recipe's own lines (P101); a trailing release waits as pending again; refused while a film is recorded; P3 is the start condition of C2, C3, V |
| 4 V2's `pack.json` | applied | P67, P172 | three keys, own file, cap of 120 frames, opaque picture |
| 5 state leaves out filter etc. | applied | P39 | |
| 6 a rewind point drains frames | **changed** | P103, P127, U6 e P163 | the review compares with the frames asked for. An `until` ends early, so that is wrong; and a drain falls in the middle of a `do` (`_split.py` `step()`: `before_part` runs before every part), so later input records move too. The holder takes the gaps between the `Part`s instead |
| 7 V1's PNG reader | applied | P177, P171 | types 0, 2, 3, 4, 6; 1 to 8 bits; PLTE, tRNS; five filters; cap; `target` compares RGB |
| 8 four start flags | applied | P100, P126, U6 b P163 | |
| 9 generator runs on | applied | P147, P66 | |
| 10 citro2d writes depth | applied, one part **changed** | P148, P32, P171 | sentence dropped, tie rule, target named. "Restore citro2d's" is not needed: `scene3d_draw` calls `C2D_Prepare()` every frame after `cube_draw`, and the new quads are drawn before it |
| 11 V3's faults stay green | applied | P173 | fixed frames 60, 30, 30, 20, back 30, 40; `sys=1`; lid closed from 121, `back` lands on 110 |
| 12 apply before a part | applied, with additions | P124, U5 P162 | `next_cut` must lie after the current frame; a `Freezer` attached in `before_part` joins only at the next part, so one more cut follows; order 25 |
| 13 lane D on `p20` | applied | P121, P134 | uses `_write_png_rows`; `images.py` does not change |
| 14 names for lane S | applied | brief S.1 | row fields read in one function, so main can rename |
| 15 ETC1 facts | applied | P59, brief D | |
| 16 `rest` | applied | P37 | |
| 17 `set` words | applied, decided | P95-96 | cut at the last `=`; `cheat:#N`; freeze HEX = bytes in memory order, as `peek` prints |
| 18 V5: 75 frames | applied | P175 | |
| 19 empty lists | applied | P27 | |

Coordinator's points: stride in pixels P25; second watch call: phase 25's brief, nothing here; last buffer id P35; lane M cut; texel budget 4,194,304, about 17 s at the slowest measured rate, P30 and U2 P159; U8 one `do` P165; verbs `voices` and `disasm` dropped P84, P89, P195.

## New in rev 2, worth a look
1. C2 is two agents (7a verbs and recipe, 7b rewind): with findings 3, 6 and 8 it does not fit in 100 calls.
2. Risk 4 (P190) changed: if `back` stays red after one fix round, it opens a new segment from a state saved at F instead of a caveat line.
3. T merges into `p26`, not `p25`, so phase 25's gates keep the app they were built with.
4. Part 1 of C2 needs only phase 25's G and P2, not P3. I kept P3 for all of C2 as told; main may start part 1 earlier.

## Open or not proven
- Whether Azahar's dump and custom textures work in this build (V1, V2; risk 3).
- The turn of the target, and which depth value is nearer (V1).
- Whether a rewind point drains in V3 (risk 5).
- `p21` has a lane at work (`p21-l`), so its line numbers move; the briefs name functions.
- D, S and T can start now.

## For main
Rows in `docs/storage/in-use.tsv` for this report and the lane worktrees; the hours row of this revision; the item's Evidence; run `mkmap.py` if the map lists briefs; commit both files.
