# p16-rfix: fix round of the phase 16 as-built review (laz-1600)

Verdict: DONE. S1, S2, N1, N2, N3, N4, N8, N9 fixed. Not touched: N5, N6, N7, S3.

## Commits (branch p16-rfix, not pushed)
- 862aebf S1: a close that Ctrl-C interrupts leaves no copy running
- ef15097 S2 + N1
- 97fad6b USING (N2, N3, N4, N8, N9) and the storage row of this report in docs/storage/in-use.tsv

## Gate on 97fad6b (fast tier, two slices, load 36 at start and 58 at the end)
- slice0: 903 passed, 13 skipped, 121 deselected, 0 failed
- slice1: 506 passed, 9 skipped, 120 deselected, 0 failed
- tools/docs_check.py: no FAIL; tree clean
- The 22 skips were not listed by reason.

## Red on the old product code (stash of python/), then green
| Row | Red | Green |
|---|---|---|
| Ctrl-C while copy 0 closes | copy 1 not closed | yes |
| Ctrl-C in the pool shutdown (owned and hand-joined) | copy 1 not closed; hand-joined: run says "the link is closed" | yes |
| open() fails, one cleanup close is interrupted | a copy stays open | yes |
| --nfc-out is a folder | nfc_read reached: it booted | yes |
| --nfc-out is a read-only file (ran, not skipped) | nfc_read reached: it booted | yes |
| the write fails after the run (JSON and text) | no result, no stderr note about --nfc-out | yes |
| NUL in a picture path | raw ValueError | yes |

## Choices to know
- One helper (_close_all) closes every copy, tries an interrupted close a second time, then raises the first error.
- After an interrupted close of copies joined by hand they stay in the group until the next close() finishes.
- N9 sentence: "Where stock Azahar writes random filler bytes into a tag, our core writes zeros; no run has tried that, or a
  guest that deletes or formats a tag."
