# laz-2500: the fixes from the core review

Model: sonnet. Worktree: `.claude/worktrees/p25-fix`, branch `p25-fix`, made from `p25`. Commit there only; never on `main` or `p25`. No agents of your own, no push.
Read: `docs/reviews/p25-core-review.md` (all five findings are accepted), the patch rules in `docs/briefs/p25-lanes.md`, the C rules in the user's `c-golden-rules.md`.

## Build
1. **F1** `host/controlsev.c`, `azh__code_range`: read an ELF32 header's executable PT_LOAD segments when the program headers lie in the bytes already read. An image it cannot read keeps the whole range.
   Do not skip the clear when the bytes are equal: a write of equal bytes over changed code must stay simple. One case each in the existing host test: an ELF with one code segment, an ELF whose headers lie outside the bytes read.
2. **F2** patch 0040, the button tick: `wait` also holds while the unread message is `PowerButtonClick` or `OrderToClose`. Nothing changes when POWER was never used.
3. **F3** `sleep_rule.h` and its caller: when a power message is unread at `Complete`, `SleepAwake` goes out and the power message is sent again once `SleepAwake` is read. One row in the table test.
4. **F4** the comment in `host/controls.h` (word 33 is the last buffer id, 34 to 39 are spare).
5. **F5** `lazpy_drain` answers -5 when the guest is stopped after a failed drain.

Change the patch files themselves so that each stays one topic; no new patch number. Keep a header or a hunk in the patch that owns it.

## Prove
- The host tests and the sleep rule table test pass; each new case is red once with its fix taken out.
- All patches, and the stacks with parts left out, apply at `--fuzz 0` (model: `runs/p25/join/stacks.py`, path under the main checkout; copy it, do not edit it).
- No core build and no emulator: the main session builds afterwards.

## Hand back
Report to `/tmp/libazahar-py-p25-fix-report.md` (no home paths, no names of other projects): what changed per finding, the test lines, the faults, what is unproven. Reply in 15 lines at most.
