# laz-1600: the phase 16 plan, part B (Opus planner): local wireless, Linux, and the SD fix after a restore

Read: `docs/map/rules.md`; items 530, 1600, 1620, 1650 in `docs/status/lazpy/1-in-progress/`; `docs/reviews/p16-wl-report.md` (design, its route (b)
is chosen), `docs/reviews/p16-lin-report.md`, `docs/reviews/p16-ip-report.md` (its conditions bind). Model: `docs/plans/phase-13.md`.
Part A (camera, NFC, small follow-ups; brief `docs/briefs/p16-plan-a.md`) is being written now to `/tmp/libazahar-py-p16-plan-a.md`: read it when it
is there, take the slots it leaves, and do not redefine its frame. The frame both share: ONE host ABI bump (11), ONE live protocol bump
(8), ONE core rebuild per platform (lazpy.5). If it is not there when you need a number, write `<slot B1>`, `<slot B2>` and list them at the end.
The main checkout is READ-ONLY; write to `/tmp/libazahar-py-p16-plan-b.md`. Do not build. Do not spawn agents.
Two inputs are still running, so plan with a branch for each: the wireless spike (`docs/briefs/p16-wl-spike.md`; pass, or the fallback) and the
SD fix (the cause is being found: leave a named section with the lane shape for a core fix and for a host or Python fix).
The plan holds:
1. Wireless: what a caller writes, the misuse table, and which of the design's 8 pieces ship in this phase. Full UDS serialize and "client
   learns of an eject" (pieces 6, 7): build or leave out, with a reason. A copy with UDS open must never be saved into a silently broken state.
   Bad guest arguments hit an Azahar ASSERT and end the worker: say what the caller sees.
   Settle the design's open points: patch exports on Windows, the Download Play gate, the outbox limit's error, the USING sentence
   ("No network socket is opened", proven by listing the workers' sockets on macOS, Windows and Linux).
2. Linux: build from source plus CI, no release file (that needs Guy's own yes; say in 5 lines what it would add). The edits as function-level
   changes with file:line, the parent-death fix with no kqueue, GPU-less rendering in CI, which tests run there and which skip and why.
   Everything that can be proven without a push first, for example compiling the Linux branches elsewhere, and what only CI can prove. Say how
   many CI rounds you expect: every push needs Guy's yes, so batch them, and never ask for one before the Mac and Windows gates pass.
3. Core patches, host, Python and test apps at function level. New live tests go in the CI allowed-skips lists in the same change.
4. The test plan: each behaviour, one line; exact input; tool and what a pass looks like; a planted fault that must go RED. Then one
   paragraph on size: too narrow, overkill, too edge-heavy? One input per code path.
5. Lanes: Sonnet briefs (exact files and lines, gate command, under about 100 calls), which run side by side with part A's (up to 12 cheap
   agents at once), which files are shared and who wires them, the order around the one core rebuild, hours per lane, the merge order.
   All Mac emulator runs share one lock, so count waiting time.
Under 450 lines, plain and exact. Hand back in about 15 lines: the shape, the open risks, any question only Guy can answer, the path.
