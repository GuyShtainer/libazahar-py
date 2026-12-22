# Lane p16-w6 (laz-1620), Mac half: report

**Verdict: PASS on the Mac. The PC part was not done (not this lane's job). The Windows branch of N9 has never run.**
`<MAIN>` = the main libazahar-py checkout. Branch `p16-w6`, base 2f9e699, tip b5dcb64, not pushed, not merged.

## Commits
- 6b4a5b0 USING 12g, one-line places in 2a, 13, 19 (three rows), 20 (number sources in the message)
- d5f9fd0 STATUS ("Since 1.5.0 (not released)", Known limits, two stale "dropped" lines removed) and one README Status sentence
- 976add9 N9 Windows branch plus control; N3 skip reason
- b5dcb64 one USING sentence: `run(10)` twice differs from `run(20)` "with step=4" (with step 2, 5 or 10 it does not)

## Examples (word for word from USING, core lazpy.5 build sha256 35053e45..., testapp-uds, load 41-55)
Both exit 0 (plus LoadWarning lines).
- example 1: `600 frames None 261 <MAIN>/.claude/worktrees/p16-w6/runs/wireless/a/shots/shot_000600_top.png`, `linked copies, as each one sees it: [2, 2]`
- examples 1+2 (2 is a continuation of 1): the same two lines, then `linked copies, as each one sees it: [2, 2]`
- State for example 2: W5b's keep/ state was not used (made with another app build: its sha256 differs). The example makes its own lobby state.

## Gate
- N9 and N3 on the Mac: `2 passed, 14 deselected, 2 warnings in 18.29s` (N1: linked at 97 joiner / 59 host, 133 packets each way; N3: leave seen after 3 and 4 frames)
- Fast tests, three lists, on 976add9: `525 passed, 7 skipped, 86 deselected, 24 warnings in 326.51s (0:05:26)` / `434 passed, 4 skipped, 72 deselected, 2 warnings in 122.62s (0:02:02)` / `441 passed, 8 skipped, 83 deselected, 11 warnings in 138.13s (0:02:18)`, all exit 0
- b5dcb64 changes one USING sentence after that run. Not repeated in full: the fast tests of the files that name USING, README or docs_check, `20 passed, 12 deselected in 42.70s`
- docs_check on b5dcb64: PASS numbers, forbidden, gated, quickstart, steps, links, first-paragraph, images
- `git diff 2f9e699 -- docs README.md STATUS.md | grep -E "([0-9A-Fa-f]{2}:){5}"`: prints nothing

## Sentences in 12g that rest on reading source, plan or reports, not on a run of mine or a named live row
- The error texts for: wireless open at the join, a stopped frame at the join, a save/load in a link, the ended link, a closed copy, the two send limits, the old-core refusal (copied from code; fast tests cover some with fake cores)
- "A load or a reset would switch its wireless off" (host/state.c)
- A saved state of an unlinked copy with wireless open: "after a load the app believes it is open and the service is closed"
- A copy that went on alone can join again only after its app closed wireless
- The 512 packets / 1 MiB / 8 MiB limits being hit (N10 only shows 600 packets arriving)
- 5 to 8 copies (rows run up to 4); a copy that hangs
- "What repeats": the `fresh_sd=True` on the same folders case; "opened by hand: no"; random bytes: not promised
- Password not checked; full network ends in a time limit; spectators; attribute call; no scan while connected; broadcast reports success; the short gap returning 0; no receive queue limit; service closed without destroy; libctru "host left"
- Two scripts can both wait for a slot; `Wireless.open` cannot
- Speed 0.5 to 0.7: the spike (lazpy.4 plus a throwaway patch, load 45-54), marked in USING as rough and not of this release
- Link frames 97/106/118 for step 1/4/10: W5b report, rehearsal core

## Code or repo differs from the brief or plan
- Brief step 2 calls 2a a "table of what the library can do": 2a is the command line section with no table. I added one sentence there.
- Plan 3.1 presses A at frames 10 and 200; the examples use 60 (release 65), as the live tests do. The early presses were not tried.
- N3 already had a Windows skip ("three and four copies run on the Mac only"); only its reason changed.
- N16 opens three copies and has NO Windows skip. A full slow run on the two-copy PC would try it. Not changed (not mine).
- The brief's PC command `-k "n1 or n2 or n6 or n9"` also selects n10, n14-n17. Use `-k "n1_n9 or n2a or n2b or n6"`.
- USING 17 still says "This host accepts cores lazpy.1 and lazpy.2" (stale, not mine).

## Windows branch of N9 (never run)
`Get-NetTCPConnection` / `Get-NetUDPEndpoint -OwningProcess`; "none" is an error whose FullyQualifiedErrorId starts `CmdletizationQuery_NotFound` (from my knowledge of PowerShell, unverified). If that id is wrong, the test fails on a worker with no sockets; it does not pass falsely. The control child runs on `_client.worker_python()` so a venv stub does not own the sockets. `lsof` now runs with `-n -P`.
The brief's planted red for N9 (a UDP socket in the worker's `net_run`) is still to do on the PC.

## Lines for the main loop
Skip-list lines (`tests/data/allowed-skips/`, w7.txt and winlive.txt):

    test_p16_wireless_live.py::test_n3_three_copies_and_one_leaves => ^three copies: the test PC's limit is two$

N15 and N17 also skip on Windows and need, if those lists do not cover them:

    test_p16_wireless_live.py::test_n15_two_pairs_in_one_link_do_not_hear_each_other => ^three and four copies run on the Mac only$
    test_p16_wireless_live.py::test_n17_a_spectator_hears_both_and_sends_nothing => ^three and four copies run on the Mac only$

(winlive.txt has a `test_p16_wireless_live.py::*` line for a missing uds app only.)
storage in-use.tsv: `runs/p16/w6` (logs and scripts), owner lane w6, made 2026-12-22, frees when phase 16 is closed.
STATUS still says the Windows run is pending; remove that when lane E and the PC rows are green.

## Cleanup
Run folders in `<MAIN>/runs/p16/w6` deleted; logs, scripts and test lists kept. Mac lock released. The worktree has ignored leftovers under runs/ from the fast tests.
