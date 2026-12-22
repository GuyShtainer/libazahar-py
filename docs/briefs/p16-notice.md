# laz-1660: the missing amiitool notice, and any other like it (lane nt, worktree .claude/worktrees/p16-nt, branch p16-nt)
Rules: `docs/map/rules.md`. Python golden rules: `~/.claude/python-golden-rules.md`. Item: `docs/status/lazpy/1-in-progress/1660-amiitool-notice.md`.
The main checkout is read-only for you; edit in the worktree only, commit there, never push. No emulator, no core build.
1. Sweep every Azahar source file our cores compile (the list `tools/mknotices.py` uses, core and externals) for files with MORE THAN ONE
   copyright or licence header, or a "based on / ported from / taken from" credit. For each: does NOTICES name every owner? List the gaps.
2. Add a group for amiitool (2017 socram8888/amiitool, MIT, full licence text) and for each real gap found. Licence texts come from the
   source tree on disk or the project's own repository (fetch, record the URL), never from memory.
3. Make `tools/mknotices.py` fail, naming the file, when a compiled file carries a second header that no group names. Test with a planted
   file that goes RED before and GREEN after. Regenerate every NOTICES file in the repo (macOS and Windows) and check the diff adds only
   what step 2 lists. If the Windows one can only be made in CI, say how it gets there.
4. Gate: the mknotices and release_check tests, then `python3 -I tools/docs_check.py`. Report: `/tmp/libazahar-py-p16-nt-report.md`; hand back in 15 lines.
