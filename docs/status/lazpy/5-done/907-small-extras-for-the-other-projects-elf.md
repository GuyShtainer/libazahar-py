---
id: laz-907
title: lazpy
order: 907
kind: step
parent: laz-900
page: Phase 9: small extras for the other projects (ELF symbols, PNG decode, no SD seed)
hours: -
---
# Phase 9: small extras for the other projects (ELF symbols, PNG decode, no SD seed)

## What it is
E4 (ELF32 `.symtab` and `.dynsym` reader), E5 (a stdlib PNG decode split out), E6 (no `--sd-seed`), all to 902a's shapes; USING and the examples.

## Exit gate
Mac fast tests; planted: a wrong section offset goes RED; `stats` passes with numpy blocked from import; one live CLI run on each machine. Plan: `docs/plans/phase-9.md:175`.

## Evidence
- 2026-12-03 02:18: lane extras9 merged (to fe292fd): `libazahar/elf.py`, `images.stats`/`ImageStats`, CLI `--elf`,
  `--watch`, `--watch-every`. Gate: Mac fast "407 passed, 10 skipped, 92 deselected"; live CLI Mac
  "frames=20 stop=frames first=1 last=20 vblanks=20 wall=1.086" + watch row equal to objdump; PC the same rows,
  rc=0. Planted RED: three ELF offsets, the Thumb bit, numpy imported in stats, `--watch` split at the first colon
  (first SURVIVED, then pinned with a `ns:var` symbol test). USING 2a fixed to the shipped behaviour (`result` filled
  after a guest exit), pinned in test_guest_exit_is_code_10.

## Pointers
- Plan section: `docs/plans/phase-9.md:175`
- Review: `docs/reviews/phase-9-plan-review.md`

## Lessons and notes
Read this part only when you work on this item.
- Step name in the plan: extras.
