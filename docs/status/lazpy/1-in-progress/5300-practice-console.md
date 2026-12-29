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
Set by the plan (`docs/plans/phase-53.md`). The proof asked for by that project: its own end-to-end run on one emulated console passes with the new
version, then its run on three. An emulator pass is never a hardware pass.

## Evidence
none yet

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
- Next: when all lanes are in, one opus planner writes `docs/plans/phase-53.md` from `runs/p53/facts/` (order of `mcp-needs.md`; core patches gathered into one new core), one opus
  reviews it, the planner revises, then sonnet builders. The Old 3DS lane also answers the ask in `runs/p51/ask-old3ds.md`: one message to that session.
