# laz-2100 step 0: is all guest memory equal after a load and a replay? (measure, Mac)
Standing rules: `docs/map/rules.md`. The question is finding S12 of `docs/reviews/p21-review.md`. It decides the pass rule of row V1a, so lane R waits for it.
Work in the main checkout; new files only in `runs/p21/step0/` (not in git). Change no tracked file, start no agent, do nothing on the PC, commit nothing.
Use the code of branch `p20`: `PYTHONPATH=.claude/worktrees/p20/python`, host `.claude/worktrees/p20/build/`, core `build-core/azahar_lazpy_libretro.dylib`, test app `build/testapp.3dsx`. `memory_blocks` is in `tools/save_effect.py:88`; copy the idea, do not edit the tool.
One script, one boot with the plain test app:
1. Run about 60 frames, `save_state` to a file with its SD folder. Run 60 more with a button held over frames 20 to 40 and one touch. Note: hash of both pictures, every readable memory block's hash, the frame count.
2. Load the state, give the same input on the same frames, run the same 60 frames in ONE run where the first pass used one run. Compare. Repeat once, so you know whether two replays agree with each other.
3. Same as 1 and 2, but with a breakpoint stop and `cont()` inside the stretch of the FIRST pass only (the replay has no breakpoint). This is the plan's risk 2.
4. Same as 1 and 2, but the first pass cut into runs of 7 frames.
For each difference: the address, size, the symbol from `build/testapp.elf` when there is one, both values, and whether it is a clock, a counter, a buffer or real app data. Show that the comparison can fail: change one byte before a compare and see it reported.
The Mac lock: take `sh tools/maclock.sh wait p21m 3600`, release it at the end, also after an error. The boot is short; write and check the script before you take the lock.
Report `/tmp/libazahar-py-p21-memory-report.md`: a table (case, equal yes or no, what differs), one sentence that says which pass rule V1a can use, what you could not check. Reply in about 10 lines.
