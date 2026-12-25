# laz-2800: the revision of roadmap 3, the plan of 1.9.0

Standing rules: `docs/map/rules.md`. Revise `docs/plans/roadmap-3.md` to rev 1 so that it answers every finding of `docs/reviews/roadmap-3-review.md` (0 blockers, 16 SHOULD, 7 NIT) and Guy's three choices
(`docs/status/lazpy/1-in-progress/2800-phase-28-plan-1-9-0.md`, Evidence). After this revision it is built, by sonnet lanes that read only their own part: so each part must say what to do, not discuss it.

1. Accept a finding unless the code shows it wrong; then say so with file:line. Do not take a finding's code claim on trust where a step rests on it: look.
2. Guy's choices are fixed: the draw list may wait; the call log shows everything by default (no hiding code, no list of services; a plain warning in the guide and in `calls.txt`'s first line; error texts name the file and never copy its lines); lighter states are
   built even for a small gain. "Not faster at all" still means the patch leaves the branch.
3. `who_drew` and `lazpy_draw_limit` are cut (S14) and go under "Not in this plan" with the reason in one line.
4. Phase 29 gets ready-to-run steps for the measurement: which core, which command, what is written where, how the shares lead to each decision in S9. The Mac is rarely quiet in the daytime: say which results hold on a busy Mac.
5. Every test row names an input that exists (path checked) or the step and lane that makes it. No row may pass on a broken build. Keep the set minimal (Guy: "minimal and nessacery").
6. Lanes: no two write one file at the same time; give each lane its file list. At most one opus and three sonnets at once.
7. The plan must not grow: at most 360 lines. Cut arguments that are settled.
8. Add at the end a table: finding, what changed or why refused, section. One line each, all 23.

Read only besides the plan: no build, no emulator, nothing on the PC, no commit, no agents. Never open the key headers under `dl/azahar-src`, private game folders, NAND backups or key files. `python3 -I tools/docs_check.py` must pass. Plain English, no private paths or names.
Reply in at most 12 lines: findings refused and why, the hours, what phase 29's lanes are, any new question for Guy.
