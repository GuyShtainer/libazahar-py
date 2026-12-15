# p13-s2 report (laz-1112 spike S2: watchpoints in the Azahar libretro core)

VERDICT: SHIP (a), exact stop, option off by default, with two conditions: (1) the save-identity check FAILED (see below),
lane C2b must fix or define it; (2) cost is proportional to accesses on the watched pages (hot page worst case ~11x).
Route (b) has the same cost, so exactness is free; it only overshoots.

Patch: runs/p13/s2/s2.patch (7 files + new src/core/lazpy_watch.h, 476 lines). Driver and results: runs/p13/s2/drv.py,
main1.json (route a), main2.json (route b), cost.jsonl. Spike-only exports: lazpy_watch_red, lazpy_watch_strip.

## Measurements (route a = check_halt_on_memory_access + suppress flag; route b = approximate halt)
- heap/stack/.data/.bss write watch: stop reason 9, right addr/value/size, same guest frame, pc == accessing insn (0x1000b0), resumes, memory holds the value: PASS (a). Route b: stops, pc_exact=0, 0-1 guest frames late.
- read watch on the 4 targets: pc == load insn 0x1000c0, value right, a write does not stop a read watch, write watch ignores reads: PASS (a).
- byte store inside a word watch: size 1, addr+1, pc 0x1000b8: PASS.
- HLE svcOutputDebugString on a watched buffer: guest does not stop and continues; GetPointer on a watched page returns NULL in stock code (the anchor), fixed to return watchpoint_pages_map backing; probe returns the right bytes. RED (fix off) returns null: PASS.
- code on a watched page still translates (code_fn call returns 0x1234): PASS. Code fetches use Read32OrNullopt, so the hook skips them.
- unmapped address: rejected at once (-4, 0.000 s) by a page pre-check. Without the pre-check stock RegisterWatchpoint loops forever (see anchors).
- tight loop (route a): first hit pc == 0x1000d8 with g_loop 0. Each resume then advances exactly one iteration (one suppressed re-run, then the next hit). Route b: overshoot 1 iteration here, stop at the slice end, pc inexact.
- framebuffer-page watch: PNG sha identical with and without the watch (fb 1 0 / 1 1): PASS.
- SAVE IDENTITY: FAIL. Control (load, save, load, save) differs in 1 byte (offset 136, noise). With 4 watches set the save is 3281 bytes bigger; after add+clear of any single watch it is +3 bytes and content diverges (compressed stream); with watch_strip it is +4 bytes. So registering a watch leaves a residue in the state. Not localised (the state is compressed).
- frames keep advancing after stops (+100): PASS.

## RED (suppress flag)
Route a with the suppress flag off: every resume re-hits the same store; the child, unbounded, was killed by the 5 s limit (rc 137, 180000+ re-hits). With the flag on: finishes, hits delta 1, suppressed 1. RED caught, SURVIVED.
Supporting REDs: GetPointer fix off returns null (caught); :458 fix off with an unmapped address hangs, killed at 5 s (rc 137); fix on returns at once.

## Cost (1000 frames, ratios vs 0-watch same job, 3 interleaved runs, Mac load 50-150; wall_s)
- 0 watch route 2: 0.90, 1.25, 0.96. 0 watch route 1 (option on): 1.22, 1.07, 0.99 (option on costs nothing measurable).
- 4 watches route 1 (a): 7.74, 11.86, 11.85 (median ratio ~11x). 4 watches route 2 (b): 7.63, 10.20, 10.40 (~10.7x).
- 34.65 M hook calls per 1000 frames: the test app hammers the 4 watched pages (worst case). Watches on cold pages cost nothing. Not <=5 %, so the night default (<=5 % ship a) does not apply literally; both routes cost the same so (a) is chosen for exactness.

## Anchors corrected
- memory.cpp RegisterWatchpoint `default:` branch `continue` never advances `current` (endless loop on unmapped pages): fix, plus a validity pre-check.
- GetPointer on MemoryWatchpoint pages returns nullptr (HLE breaks): both overloads need the watchpoint_pages_map backing.
- Dynarmic headers are not on citra_libretro's include path: frontend must call a free function defined in arm_dynarmic.cpp.
- The halt reason is cleared on return from the run code; PC must be read after Run returns (Regs()[15]).

## What lane C2b must do differently from the plan
- Key the suppress flag on (addr, kind, core) and clear it when THAT core's ARM_Dynarmic::Run returns, not after the first RunLoop: after a stop the other cores are skipped and the next RunLoop takes the delayed-core path, so core 0 re-executes later (clearing early gave a second real hit).
- Add `if stopped break` in the per-core loop of RunLoop and at retro_run start/after RunLoop.
- Check pages mapped before RegisterWatchpoint and fix the :458 advance; fix both GetPointer overloads.
- The save-identity requirement is not met by strip nor by clear; C2b must find the residue (probably watchpoint_pages_map or page table serialisation) or limit the claim.
- Cost warning in the docs: slow path per access on watched pages.
- Drop the lazpy_watch_red/strip spike exports. No in-use.tsv rows added (MAIN read-only for me): runs/p13/s2 and this /tmp file need rows.
