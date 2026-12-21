---
id: laz-845
title: lazpy
order: 845
kind: step
parent: laz-840
page: The v1.3.0 legal audit's small follow-ups, for the next release
hours: -
---
# The v1.3.0 audit's follow-ups

## What it is
Three notes from the v1.3.0 legal audit, none of which blocked that release:
- N6: the Windows host zip's SOURCE.md should record the MSYS2 package versions that were linked in.
- N4: the release's loose SOURCE.md should say which host zip carries its own notices.
- N5: the never-commit list gaps.
They land with the next release, on the side branch `audit-fu` until then.

## Exit gate
The next release's host-bin run prints the package list into the Windows zip's SOURCE.md (the workflow's own
`grep -q '^- mingw-w64-x86_64-gcc '` check). The staged SOURCE.md carries the two new sentences. release_check passes.

## Evidence
- 2026-12-03 00:48: lane `audit-fu` commit 36652ea (N6 in host-bin.yml, N4 in mkrelease.sh). Checks run: `sh -n` and
  shellcheck on mkrelease.sh pass; the package filter and its gate line were tried on a sample `pacman -Q` list. The
  workflow itself runs only after a push, so that check waits for the next release.
- 2026-12-03 00:50 (main, same night, from the handoff's list): docs_check's links and numbers checks walk the
  files on disk when the copy has no .git (the PC lane). In a copy with no .git: all checks PASS, and --plant-red
  catches 9 of 9 plants, the same as in the checkout. The disk walk finds the same 495 files as git ls-files.
- 2026-12-03 08:05 N6 and N4 are on main as 36652ea (the history rewrite carried them; a cherry-pick onto the new main came out empty) and went public with the P1 push; the old lane and branch are removed. Only N5 is left, and it waits for Guy, so the item moves to waiting. N6 and N4 count as proven once the v1.4.0 host-bin run passes (911.3).
- 2026-12-21 15:59 N5 dropped, item closed. Guy (12-21 card): "Drop it (Recommended)": the push check's private list already blocks those words.

## Pointers
- Audit: the private v1.3.0 audit report, notes N4 to N6.
- Lane: none now (audit-fu removed 2026-12-03; its commit is 36652ea on main).

## Lessons and notes
- N5 is left for Guy. It asks for two file patterns in .gitignore and release_check's forbidden list, but a project
  rule keeps those names out of the repo. Adding them needs Guy's word.
- 2026-12-03 (goodnight round): Guy chose "Yes, on a branch (Recommended)" for doing these tonight.
