# laz-2510, second part: rewrite core patch 0041 as the review says (lane p25-c)

Worktree `.claude/worktrees/p25-c`, branch `p25-c`: first `git merge --ff-only p26` (45254201). Rules, rigs and forbidden places as in `docs/briefs/p25-connect.md`. Read `docs/reviews/p25-connect-review.md` whole: it holds the exact lines.
Do B1, B2, S1, S2, S4, S5, S6, N1 of it, with **one change** to its Windows lines, from the PC check S3 (run 02:52, twice the same):
`first 10035 | refused: ex True, so 10061, so 10061 | new attempt 10035, at once: ex False, so 10061 | refused again: ex True, so 10061 | listener up 10035, then ex False, so 0, repeat 10056`.
So Winsock's SO_ERROR stays set after a read and through the next attempt; `select` with a zero timeout and the socket in exceptfds is exact. While pending on Windows: ask `select` first, and read SO_ERROR only when exceptfds holds the socket. Say that in the comment.
1. Patch 0041 rewritten (one patch, the same number and file name; its text and change notices as in S6; the README row and the notes of 1.8.0 too). The whole series fuzz 0 on a fresh unpack; the licence sweep 0 gaps.
2. App and test as in S4: two more calls after the first ECONNREFUSED. Accept on Windows ECONNREFUSED, EINPROGRESS, EALREADY; on a Mac ECONNREFUSED, ECONNABORTED, ECONNABORTED.
3. S5 in `tools/clone_check.sh`, `tests/python/test_clone_check.py`; run that test. `docs/plans/phase-27.md` is the main loop's (do not edit it).
4. Mac: the new test on today's 0041 first (red in the closed row), then on the new one (green), each once, dev core, under the Mac lock. Build incrementally in `runs/p25/devcore-mac` and put it back as you did before.
5. PC: the new test on the DLL with the old 0041 (`D:/lazpy/p8/p25-connect/dll-0041.dll`; expected red, a repeat of the old refusal), then on the new one (green), then `test_p25_live.py` once on the new DLL. Lock, one copy, below-normal priority, put back as before.
B2 has no test on purpose: a freed record under a race can't be made to fail reliably. Prove it by reading: no write to a holder in the async part.
Hand back: `/tmp/libazahar-py-p25-connect2-report.md` (words before and after for both machines, gate lines, commits, what stays unproven, what is left on the PC); reply in about 12 lines.
