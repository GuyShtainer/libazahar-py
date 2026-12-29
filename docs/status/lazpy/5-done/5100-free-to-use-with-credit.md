---
id: laz-5100
title: lazpy
order: 5100
kind: phase
page: Say plainly that everyone may use and change it as they like, and ask for credit when it helps their development
hours: phase-51
---
# Free to use and change, credit is welcome

## What it is
First in the backlog on Guy's word. The project says in plain words that anyone may use it however they want and alter it however they
want, and that he would like credit when it was used for development. Today the README names only the licence and the credits we give.

## Exit gate
A short part near the top of the README says both things, with a credit line ready to copy; GitHub's "Cite this repository" works
(`CITATION.cff`); the guide and the pip page point at it. The text agrees with the licence and passes the ip-legal agent.

## Evidence
- 2026-12-29: README "Free to use, free to change", `CITATION.cff` and a paragraph at the top of docs/USING.md are written (307175d4 and the
  commit after it). The pip page is the README, so it says the same.
- 2026-12-29: ip-legal: credit wording fine, no added condition; its README changes are in (what passing it on asks, scripts that import it,
  the cores, homebrew).
- Open: "Cite this repository" shows on GitHub only after the push with 1.15.0; look at it then.
- 2026-12-30 00:05 public in v1.15.0 (tag on 4cb6d276, 2026-12-30 00:04); GitHub shows "Cite this repository" on the project page.

## Pointers
- Plan section: none, a text change; README.md "Licence and credits"
- Review: the ip-legal agent, 2026-12-29

## Lessons and notes
- 2026-12-29 14:25 Guy: "just wrote for backlog, but make it first, that i want everyone to feel free using it how ever they want, its open source so they can alter it however they want, but id like credit when used for develeoment"
- To settle with ip-legal, not checked yet: the credit is worded as a request, not a condition, so that it fits GPLv3; and the text says in one line what GPLv3 does ask of someone who passes on a changed version (its source, the same licence), so "however they want" promises nothing false.
- An idea from the legal check, for Guy, blocks nothing: the files docs/CI.md tells people to copy (`examples/ci/macos.yml`,
  `examples/verdict.py`) stay GPLv3 in their repo. They could get a freer licence, if all of their text is ours.
