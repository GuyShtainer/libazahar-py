---
id: laz-4300
title: lazpy
order: 4300
kind: phase
page: pip install: two commands from nothing to a first picture
hours: phase-43
---
# pip install

## What it is
A wheel on PyPI that fetches the emulator files on first use, published from GitHub without a stored token. For 1.14.0.

## Exit gate
The plan's P gates, a clean legal audit, then TestPyPI and PyPI. Guy makes the accounts and clicks Approve.

## Evidence
- 2026-12-29 07:18 steps A and B start (lane 43-ab); nothing is uploaded.
- 2026-12-29 07:36 steps A and B merged (lane tip 258b05de; report runs/p41/43-ab-report.md). Lane suite: 1906 passed, 48 skipped. From the wheel alone, in an empty folder on the Mac: fetch, then doctor with a 60-frame boot, ok. Planted: sum check off and wrong system's pins, both red.
- Not shown yet: the workflow itself (never run), any upload. Before the first upload: the legal audit of wheel, sdist and page text.
- 2026-12-29 07:38 the wheel on the Windows PC: install, fetch, doctor with a 60-frame boot (RTX 3060) ok. Two fetches at once: one failed with WinError 5, because Windows refuses to replace a small note file the other fetch is reading. 2026-12-29 07:39 fixed with a test that is red on the old code's behaviour; second try 07:40 passed whole: two fetches at once, a third, doctor with a boot.
- 2026-12-29 the replace alone under load on the PC, two writers and two readers for 12 s: before 547 of 602 refused, now 0 of 1141 (runs/p41/43-race.run).
- 2026-12-29 11:59 the code is public in v1.14.0 (tag on 30c81f78). Left: rebuild the wheel and compare it with the audited one, then the accounts, TestPyPI, PyPI.
- 2026-12-29 12:55 the README's speed table names no private project and no game any more (audit row 12). The first upload is planned from the 1.15.0 tag, because the page text comes from the tagged README.
- 2026-12-30 22:46 Wheel and sdist built from the public tag v1.16.0 (runs/p43/v1.16.0/src/dist, wheel 335b2dc0, sdist cb3ef7dd, 88 and 93 files). Found: pypi.yml's list of allowed files lacks `libazahar/data/AGENTS.md`, new in 1.16.0, so the upload job would refuse; to fix on main (wheel and sdist patterns share the `data` line). The legal audit runs: runs/p43/audit-1.16.0.md. Then Guy's steps with RealSteps (plan section 4).

## Pointers
- Plan: `docs/plans/phase-43.md`
- Review: `docs/reviews/p41-47-review.md`

## Lessons and notes
- At each release: `python3 -I tools/mkpins.py` after the pins in `tools/fetch.sh` change, and commit `python/libazahar/data/`; README and guide say "from 1.14.0".
- 2026-12-30 22:48 The upload workflow would have refused 1.16.0, because the guide for agents (AGENTS.md) was not on its list of allowed files. Fixed on main (9134a04f); its own file check then passed on the built package. The legal audit runs (a18cd2b081031f125).
- 2026-12-30 22:59 Legal audit of the package: SHIPPABLE (runs/p43/audit-1.16.0.md). Guy's cards: upload "Yes, both (Recommended)" (TestPyPI first, then PyPI if an install from there works; he presses Approve once), GitHub environments "Yes, create them (Recommended)". Made and read back: `testpypi` and `pypi`, branch main only, `pypi` with him as reviewer, self-review allowed. Left: his two accounts with a pending publisher each, main pushed (pypi.yml), then the runs; after each upload compare the files member by member with runs/p43/v1.16.0/src/dist (audit C3).
- 2026-12-30 23:16 main with pypi.yml is pushed; both GitHub environments read back (branch main only; `pypi` with a reviewer); the name is free on both sites (404). The account steps were given to Guy in the chat; he writes "accounts done". Then run pypi.yml with ref v1.16.0 to TestPyPI, install from there on the Mac and the PC, then PyPI.
- 2027-01-01 00:29 Everything on our side is built and checked. Left, for Guy: make the PyPI and the TestPyPI account, each with a pending publisher (docs/plans/phase-43.md section 4), and write "accounts done". Then the uploads run.
