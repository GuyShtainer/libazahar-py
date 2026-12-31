---
id: laz-5300
title: lazpy
order: 5300
kind: phase
page: A practice console for the project that lets the AI drive a real 3DS: the emulator stands in, so it can use, learn and test without one
hours: phase-53
---
# The emulator as the MCP agent's practice console

## What it is
What the sibling project 3DS-MCP needs so that its AI can use this emulator, learn on it and test on it: less memory per copy, an app's
end or crash reported while the emulator goes on, faults on request, HOME with the app kept suspended, Old and New 3DS
closer to the real ones, and a short guide written for an agent.

## Exit gate
Set by the plan (phase-53.md in docs/plans). The proof asked for by that project: its own end-to-end run on one emulated console passes with the new
version, then its run on three. An emulator pass is never a hardware pass.

## Evidence
- Exit gate met 2026-12-31 16:56, emulator only, on 1.17.0 (never run on 1.16.0), logs read here. One console, its own end-to-end run: "1 passed in 69.67s" (3DS-MCP rosalina-mcp/out/emu/logs/t1_5-1.17.0-20261231.log; one press counted once, press to shared picture median 30.1 ms). Three consoles: 600 s, worst minute 59.4 fps (out/emu/runs/g2-20261231-163739/results.json).
- Not good in that one-console run: speed 58.61 fps, rated "Rethink" on that project's own scale, with a Mac load of 14.5; not repeated on a quiet Mac.
- 2026-12-29 23:52 wave 1 is built and joined on branch 53-int: quiet crashes that name the place, reboot, faults on request, `live` and the command line, the guide for agents (docs/AGENTS.md on that branch), core patches 0049 to 0058 (0052 dropped). Joined check on core lazpy.9: 2018 fast tests passed, the live tests green after the test apps were built. Reports `runs/p53/53-*/report.md`.
- 2026-12-29 23:39 memory per copy, fresh / from a state / after 3 saves: 615 / 483 / 753 MB against 2234 / 2238 / 2257 on lazpy.9 (Mac).
- 2026-12-29 23:52 the first half was given to the console project to try (branch 53-guide). 23:54 trial builds of the core candidate for Windows and Linux started on GitHub (branch core-lazpy10-rc).
- 2026-12-29 23:57 wave 2, L1: a run ends as app_ended or app_crashed when the app stays loaded (`runs/p53/53-l1/report2.md`).
- 2026-12-30 00:12 wave 2, L2 joined on 53-int (a8b70a88): what happens after the end, app events, a held HOME, network and memory settings in Python (`runs/p53/53-l2/report2.md`). Its own live tests pass on the core candidate (7 of 7) and fail on a library broken on purpose. The joined check runs: `runs/p53/53-int/join2.sh`.
- 2026-12-30 00:45 the as-built review (a6f202cf5a50044e3, runs/p53/53-rev/report.md: 1 blocker, 9 SHOULD, 18 NIT) and
  the newcomer test's points are fixed in 0fd0a62c: 120 tests of the touched files and 35 on the real core passed. Left for the
  freeze: S9 (test_p53_host_pin.py to >= 10). Left for a later core: S8 (`Accept` in patch 0054 does not ask the net mode; the
  docstring says so now), NIT 6 and 10.

## Pointers
- Its needs, in its order: `runs/p53/facts/mcp-needs.md`; facts for the plan: `runs/p53/facts/`
- The answer of 2026-12-29 morning: `runs/p41/mcp-standin.md`
- Review: none yet

## Lessons and notes
- Guy 2026-12-29 ~22:05: "Im giving you 1 more expensive agent and 6 more cheap. I want you to use them to push the system libazahar for the mcp 3ds agent to use
  and learn and test on". Then: "You in total have now 2 expensive and 12 cheap".
- 2026-12-29 22:08 six fact lanes started (sonnet; parity, home, loop and memory, Old 3DS, newcomer, faults), read-only, reports in `runs/p53/facts/`.
- Code changes in 3DS-MCP stay with that project's own session.
- 2026-12-29 22:09 a seventh fact lane (extras): the four needs that project added.
- 2026-12-29 22:13 fact lane parity done (sonnet a442a8b740b53c9f4, `runs/p53/facts/parity.md`): that project's emulated console serves a pretend SD card, not the app's; about 22
  debugger tools have nothing behind them, because our GDB server lacks what its client asks for (vAttach, vRun, vKill, extended mode, a process list). Other lanes still run.
- Next: when all lanes are in, one opus planner writes phase-53.md in docs/plans from `runs/p53/facts/` (order of `mcp-needs.md`; core patches gathered into one new core), one opus
  reviews it, the planner revises, then sonnet builders. The Old 3DS lane also answers the ask in `runs/p51/ask-old3ds.md`: one message to that session.
- 2026-12-29 22:24 all fact lanes are in (`runs/p53/facts/*.md`): extras a5a4b2daba0910df5, newcomer a5cf86769efadeacb, home aad97fffaf348af8a, loop and memory a4093fdb09e243556, old3ds ab4b82d57cccd28c6,
  faults a6da2931c638b4a05, all sonnet. Main numbers: one copy 2.30 GB (Old model 1.76), of which 1,024 MB is an instruction cache that is only zeros and 512 MB an upload buffer; estimate after
  fixes 0.6 to 0.7 GB, nothing built. A data abort is silent unless `stop_on_fault=True`. With `home=True` a program can already jump into another installed title.
- 2026-12-29 22:24 A measuring program for a real Old and New model is asked for (`runs/p53/facts/measure-ask.md`); it decides what the Old model still needs.
- 2026-12-29 22:24 The answer to the project that asked is sent (`runs/p53/facts/old3ds.md`): its white shapes are failed allocations in the 64 MB mode, and our Old model shows them too.
- 2026-12-29 22:24 Guy: "i keep seeing python errors". A worker that crashes makes macOS open a window. The cure is in this phase's plan (5.2).
- Next: the opus planner writes phase-53.md in docs/plans; one opus review; revision; sonnet builders.
- 2026-12-29 22:33 A checkout without `core=` takes `dl/lazpy-core`, which may be older than the release; the plan's 5.3 refuses that. On lazpy.9 HOME, resume and
  HOME again pass on both models without the workaround (22:32): the plan's U1 is answered.
- 2026-12-29 22:33 The plan is written by opus a5733215fe6203759 (docs/plans/phase-53.md, rev 1); its opus review runs (a89d9500d3d2ab990, report runs/p53/review.md).
- 2026-12-29 22:39 Review done (opus a89d9500d3d2ab990, `runs/p53/review.md`): revise, then build; 3 blockers, 15 shoulds, 11 nits. The planner writes rev 2 and the six lane briefs.
- 2026-12-29 22:50 Rev 2 of the plan and six lane briefs (`runs/p53/briefs/`) are in; every review point taken but one part of S11. Wave 1, all sonnet, from the release branch:
  53-l1 affc0b40c1999c904 (ABI 15 is c5bafa67), 53-l4 a4b21d8763ae7b72a (test app keys 4ee0ad9e), 53-l2 a7880ed1d28dc22cc, 53-l3 ac96735b76cfee8c3. K1 starts when the release's
  installs are done (its first core build takes 27 min), K2 after K1's clone. Lanes are taken in with `git merge --squash`: they stand on commits that are not in the branch any more.
- Decisions: `free_state_buffers` stays off by default (saving and loading +23 %, limit 10 %; without it 865 MB per copy, about 1735 from a state); a backtrace at a debug stop keeps the stopped thread; the card's read-only switch has no live verb; the core is frozen once, after wave 2 and the opus review.
- `make testapp-files` needs LAZ_MAKEROM and the devkitARM PATH. Two pytest runs side by side overwrite each other's list of failed tests (`-p no:cacheprovider`). A test module that names signal.SIGBUS does not load on Windows.
- A brief says: do not end your turn before the commit and the report exist.
- Open from L2: no fast stand-in for the new calls in fakeemu.py, loading a raw state does not check the title, HOME Menu refusal not run. When the core says lazpy.10: core_pin, the worker's version check and the pins.
- 2026-12-30 00:27 all lanes but the guide's last part are joined on 53-int (f1a4dd20). On the Mac with the core candidate: the live tests of the joined tree "346 passed, 15 skipped" (at a8b70a88); after L3's part the
  practice-console, live-session and boot tests "827 passed" with one old test corrected (inject now needs a frame first). The trial cores for Windows and Linux build (runs 52621945033, 52621949259); nothing ran on them yet.
- 2026-12-30 00:33 L4's last part is joined (53-int is 9a4834fb): the guide for lazpy.10 (8180 bytes), the test app's `jump=` asks for the jump itself, a held HOME on an old core names lazpy.10. Tests of what it touches: 42 passed, and 6 of 6
  after the lazpy.8 and lazpy.9 states were made again (a state belongs to one build of the test app; make them again after each change of it).
- 2026-12-30 00:35 newcomer test (`runs/p53/53-new/report.md`): 11 of 11 tasks reached, 16.8 KB read (the guide and the test app's README; the plan's limit was 12 KB), one wrong turn caused by the guide. For the fix round:
  guide: "Faults on purpose" needs a session started with `--keep`/`--stay` (`where` after a crash gave exit 14), a crash backtrace needs `--stay`, how to see no progress in a hang, `load-state` runs 1 frame and
  `resume` 10, `net NAME on` gives the network back, how control.txt gets on the card, the log path is the app's own. Code: `live status` has no field for the network mode; `live list` once showed frames 0 after 120.
- 2026-12-31 08:18 Still open: only the exit gate, the console project's own run on 1.16.0. No result of it is recorded here.
- 2026-12-31 16:52 the console project reports on 1.17.0 (its message, 16:48): three copies side by side for 600 s, 59.4 fps in the worst minute, 6.3 GB free, and its real crash test (load from 0x10 and svcBreak) passed. Whether its own end-to-end run on one console passed is asked; the gate stays open until that answer.
