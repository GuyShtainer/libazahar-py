# laz-1900, lane R-pc: run the phase 19 measurements on the Windows PC (no commit, no tracked file)

Read first: `docs/map/rules.md`, then sections 3 and 4 of `docs/plans/phase-19.md` (M1, M2, M3), then all of `runs/p19/pc/report.md` ("Next agent" says how to ship files and start a job). MAIN is the main checkout.
You touch only `runs/p19/pc/` and, on the PC, only `D:/lazpy/p8/p19`. You change no script in `tools/`: a script that fails on Windows is a finding. If a one-line fix is plain, write it as a patch file in `runs/p19/pc/` with the proof, try it in the PC
tree only, and say so.
M6 already ran on the PC and passed: do not repeat it.

## Guy's test rule (2026-12-24)
Each run is necessary, the set is minimal, and it starts from the quickest state. So: one run per row below, no extra scenes, no extra repeats. Repeat a row only when its result is `LOADED` and a two-sided number needs a quiet run, once.

## Steps
1. Ship `tools/state_times.py tools/save_effect.py tools/picture_cost.py` (also `tools/scenes.py tools/quiet_run.py` if MAIN's differ from the PC's). It must end PASS.
2. **First, seconds long:** `quiet_run.py` has never run its Windows branch. Run it with `--max-load 0 --max-wait 0` around a 25 s sleep in python: it must run at once, end `loaded`, and its log must have rows with believable CPU
   numbers, program names and a power source. Read the rows yourself. If they are empty or wrong, stop the timing rows, do step 3, and report the fault.
3. **M2**, `testapp-3d` only: `save_effect.py`. Not a timing run, no `quiet_run.py`. No planted fault here: it was red on the Mac and the comparing code is the same.
4. **The real scene's first boot on the PC** is the first boot of M3. If it does not reach its ready text, stop that scene, copy the last 50 lines of its host log into `runs/p19/pc/`, and go on with `testapp-3d` alone.
5. **M3**, then **M1**, each through `quiet_run.py`, the plan's commands with the PC's full paths. Quiet is waited for up to 3600 s, so start these with `run_in_background`, then end your turn; you are woken. Never poll with `sleep`.
6. Copy each JSON, load log and the job's output to `runs/p19/pc/<row>/` on the Mac. Delete the work folders of your runs on the PC. **Leave the PC tree itself:** the main session removes it.

## Limits
One job at a time, under the shared lock (`job.sh` takes it). No restart, no change of the power plan, no program stopped that you did not start. Never touch `D:/lazpy/tools`, `D:/lazpy/build/rosalina-mcp`, the shared install, WSL or
`C:\lazpy\games-private`. Start no agents.

## Hand-back
`/tmp/libazahar-py-p19-rpc-report.md`: a table per row (every median, lowest, highest; bytes; `k`; frames a second of the three ways; same or different for M2), `quiet` or `loaded` with the load numbers, sums of core, host and app, start and end
times, and what you could not check. In it the real scene is called `REAL`: no file name, no path below its folder, no game name. Reply in about 15 lines: verdict per row against the plan's pass rule, the paths.
