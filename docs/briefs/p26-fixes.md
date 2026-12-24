# laz-2600: fixes of the as-built review of phase 26 (sonnet, worktree .claude/worktrees/p26-fix, branch p26-fix)

Read first: `docs/reviews/p26-asbuilt-review.md` (each finding with file, line, input and fix), `~/.claude/python-golden-rules.md`,
and the USING sections 2a, 2b and 12s in your worktree. Work only in your worktree; never commit on another branch.

Do all of these. Each code fix gets one short fake-emulator test that is red before the fix:
1. **B1**: a `set` with `freeze:` on an address that is not mapped is exit 2, the session lives, and no pair of that call is
   applied. So read the range in the check that runs before the first pair is applied, and catch `GuestMemoryError` in
   `_set` too.
2. **S1**: a freeze carried over a `reset` or `load-state` gives a caveat in the recipe: the address must be mapped at
   frame 1 of the replay, else the replay stops with an error. Do not make `--set` accept unmapped addresses.
3. **S2**: a film that fails in a `do` is exit 13, the session lives, the film is dropped, the frames that ran are in the
   recipe. If the emulator itself is closed, it ends as before.
4. **S3**: `stems` always leaves its one comment and the caveat that what its passes wrote to the SD card stays, also with
   0 drained frames. Its test uses a drain of 0.
5. **S4**: `write_wav` and the PNG writer write to a temporary name in the same folder, then `os.replace`; on an error the
   temporary file is removed and an older file stays whole. Test with a write that raises `OSError`.
6. **N1** to **N5** as the report says; N3 is one sentence in USING 2b; for N5 join a tuple or list with commas.
7. `test_v3_film`: compare the picture count with the frames that ran (the live file is not yours to run).
8. USING: change only the sentences that these fixes make wrong or incomplete. No new section.

Tests, no more than these: the fake-emulator files of the parts you touch, then `tools/docs_check.py`. No real core, no PC,
no full suite. Set your worktree up as `docs/map/runners.md` says for a Python-only lane.
Commit in small steps on `p26-fix` with the no-reply identity already set in the repo and the trailer
`Co-Authored-By: Claude Opus 5.6 <noreply@anthropic.com>`. Never push, never `git stash`, never start other agents.
Report to `/tmp/libazahar-py-p26-fix-report.md`: per finding the change, the test, its red line before and green line
after, and what you left. No home paths and no private names in it. Final message: about 12 lines.
