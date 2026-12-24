# laz-2100: fresh adversarial review of the phase 21 plan, rewind (read-only)
Standing rules: `docs/map/rules.md`. Read `docs/plans/phase-21.md` (rev 1), its report `docs/reviews/p21-plan-report.md`, `docs/plans/roadmap-2.md` sections 1, 3 and phase 21, the measured costs in item 1904 (`docs/status/lazpy/*/1904-*.md`), and the phase 20 base:
branch `p20` in `.claude/worktrees/p20` (`python/libazahar/_split.py`, `_hooks.py`, `_freeze.py`, `emulator.py`) with its as-built review `docs/reviews/p20-asbuilt-review.md`. Then read the real code each step calls: the host's save, load and reset paths (`host/state.c`, `host/api.c`) and the core patches.
Read only: change nothing but your report, no builds, no emulator, nothing on the PC, no agents.
Ask: which step fails, or passes and proves nothing? In particular:
1. Each signature, command and file:line against branch `p20`. The fix lanes F1 (`_record.py`) and F2 (`_split.py`, `_hooks.py`) land before this phase: does the plan stand on anything they change?
2. The replay from a point to a frame: what of the run is NOT in a state or in the journal (held keys, inputs in a part, camera, tags, motion, freezes, `set_reg`, memory writes, cheats, breakpoints, the microphone, a stop inside a frame, a reset, the user's own load)? Name each case where `back(n)` lands on a different guest without a word.
3. The SD folder in each point: files a script changes between runs, files the replay writes again, the hooks that watch files or the log, a disk that fills, a crash in the middle of a load. Can the user's own files be lost?
4. Ring, limits, cost: is the memory or disk bound kept in every order of calls? Do the defaults (600 frames, 1 GB) fit the measured numbers?
5. Meeting the other features: recording, `freeze`, `on_frame`, `stop_run`, live sessions, Wireless, sound capture, `gdb_server` (branch `p22`): refused, or right?
6. `check=True`: is it worth its lines, and does it find what it claims to find?
7. Each pass rule: can it pass on a broken feature? Does each planted fault really turn its row red?
8. Size: Guy's rule is that each test is necessary, the set minimal, and each starts from the quickest state. Name every test to cut and any missing one.
9. Lanes: do two lanes touch one file? What can start at once?
Write `docs/reviews/p21-review.md` (main checkout, leave it uncommitted): findings BLOCKER / SHOULD / NIT, each with file:line and the exact change to the plan.
Reply in about 15 lines: go, go with changes or stop; one line per finding.
