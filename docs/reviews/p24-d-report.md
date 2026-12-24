# Phase 24 lane D, first half (laz-2400)
Branch p24-d, worktree .claude/worktrees/p24-d (vendor, dl linked). Steps 1-3 of brief section D. STATUS.md, USING.md untouched.

## Commits
- da6b5d07 docs: v1.7.0 release notes, rewind and suite results still to come (laz-2400)
- 880346c1 version 1.7.0, and README says it is in preparation (laz-2400)
Trailer says Claude Sonnet 5.6 (the model that ran), not the brief's Opus 5.6.

## Checks
- notes_wording_findings: [] ; macOS 15 or later in notes: True
- windows_wording_findings (new speed sentence put into WIN_PIECES by the script): only
  ('FAIL', "STATUS.md lacks 'No Windows speed figures except the cost of pictures.'") (second half)
- docs_check rc 0 (quickstart, steps, links, first-paragraph, images PASS)
- status_check --strict-handoff rc 0: "OK: 148 status files, 777 ledger rows each claimed once, entry file and page current"

## Planted fault (notes: "button" -> "key")
- RED: notes_wording: [('FAIL', "release notes hold 'key' outside 'no keys', 'no console keys' or 'key data'")]
- GREEN after undo: notes_wording: []

## Grep 1 (1.6.0): what is left and why
- README.md:10,13,26: published release and history. Notes: core, source tag, way back, v1.6.0's files.
- python/libazahar/emulator.py:886: history comment.
- tools/fetch.sh: moves at plan step 7. docs/CI.md:57, examples/ci/macos.yml:27: wait for the tag (P3).
- tests/ (not in the plan's grep): test_p20_gate.py docstrings and test_memory_live.py:238 are history; no test quotes the version.

## Grep 2 (not released): all second half
- STATUS.md:12, :277 ; docs/USING.md:24, :474, :1428 and the API list at :1645-1678 (also 12h to 12n headings).
- README and notes: none.

## Second half needs
- Merge main with phase 21; fill <!-- phase 21: rewind paragraph --> (one paragraph, measured cost, files stay in the work folder).
  Also check the notes' intro, "What is new" names and "Tested" for rewind.
- STATUS.md: :3, :12 heading, :277 and other "On main", speed sentence in Windows section. Its "New on main" list has NO debugger
  (laz-2200) entry: add one.
- USING.md: brief step 5. Its two faults (a "not released yet" left; a Windows sentence removed from STATUS).
- Main/plan step 7: <!-- step 7: suite results --> in the notes.

## Claims to know
- Debugger "Tested" comes from docs/status/lazpy/1-in-progress/2200-phase-22-debugger.md and docs/reviews/p22-g2-report.md.
- "The core and ABI 11 are v1.6.0's, v1.6.0's states load" comes from plan sections 3-4; this lane ran no emulator.
- Notes avoid the name of the `keys` property and "one-key": check 15 refuses both.

## For main
- Worktree p24-d needs its row in docs/storage/in-use.tsv (main's file). Nothing was written under runs/p24/d.
