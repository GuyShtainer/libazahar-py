<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-23 14:29 (main loop)

This file lives in docs/status/lazpy/1-in-progress/, beside its item files. It holds only what
the next session needs to act now, and points at the rest. Goals, rules, decisions and history live elsewhere.

## Running now
| What | Item | Where | Agent id | Stops when |
|---|---|---|---|---|
| Release v1.6.0, order table row 3m: fast suite in three parts and the key-bytes scan at b9aff18a | laz-1700 | main checkout, runs/p17/fast3.sh, logs runs/p17/fast/ | main | three parts 0 failed; runs/p17/check13-p1.txt says 0 hits |
| Audit of the changes since the source audit (f5a3304e..b9aff18a) | laz-1700 | read-only | a89ef22a338c625f5 | runs/reviews/release-legal-audit-v1.6.0-delta.md says SHIPPABLE |
| PC half of the preflight: list of cores and apps with sums | laz-1700 | PC D:/lazpy/p8/p17pre, output runs/p17/pcpre/out.txt | main | the list is written |

Cores lazpy.5 (dev builds): Mac in build-core; Windows D:/lazpy/p16/r5/tree/build-dev-r5/azahar_lazpy_dev.dll, also on the PC's shared install.
live-remote-out/ in the repo root belongs to another project's runs; leave it.

## Next steps, in order
1. Nothing is pushed. docs16 and clone16 are merged; the source audit's notes are dealt with (item 1700).
2. From the PC list, write runs/p17/pc-inputs.txt: the path and sum of the stock, lazpy.2 and lazpy.4 cores, the probe, source and phase 16 apps. Ship what is missing.
3. When suite, scan and delta audit are clean: push check with the private words on stdin and the push of main in one gated command. It also wants `0 hits`
   and the pushed commit's sha in check13-p1.txt, so scan again if a commit came after b9aff18a. That push is P1.
4. Dispatch test-linux and test.yml on P1; test-windows and test-windows-live start by themselves.
5. Plan rows 4a to 14, in order. Attested builds only after those runs are green on P1. runs/p17/pre.sh is ready for row 10; rows 9a and 9b pass `--p16-apps` and `--old4-core`.
6. Before row 4c tell the users of the PC's shared install that the release core's fingerprint differs; at row 12 ask Guy about switching it.
7. Gen3D isn't running: when it returns, tell it the PC has core lazpy.5 and that its own save states need a check.
Granted (Guy 2026-12-23, words in item 1700): push libazahar-py main and publish v1.6.0, only after the audit. Not granted: the PC's shared
install on the release build, deleting remote branches. On the PC leave D:/lazpy/build/rosalina-mcp and D:/lazpy/tools alone; no restart
before asking 3DS-MCP. Budget (Guy 2026-12-22): 2 expensive and 12 cheap agents.

## Waiting on Guy (only what blocks a step above)
Nothing blocks. Ask later: move the PC's shared install to the v1.6.0 build; delete GitHub's branches linux-ci and p9 after the tag; why
Windows Explorer on the PC grew to 52.8 GB twice in two days; brew unpin openssl@3 (only after the release); actionlint on the PC.
The full list is generated into `docs/status/README.md`.

## Pointers
- Plan: docs/plans/phase-17.md (differences and order), docs/plans/phase-14.md section 4 (the steps), review docs/reviews/p17-review.md.
- Items: docs/status/lazpy/1-in-progress/1700-release-v1-6-0.md, docs/status/lazpy/1-in-progress/1660-amiitool-notice.md (credits).
- Counts the release cores must reach: docs/status/lazpy/5-done/1600-phase-16-guest-devices.md; the way back on the PC's shared install: its evidence of 2026-12-23 11:04.
- Release commands: docs/map/runners.md lines 41 to 96. Rules that bite every turn: `docs/map/rules.md`. Everything else: `docs/map/README.md`.
