# p13-f1 report (branch p13-f1, base 5217693)
Commits (worktree .claude/worktrees/p13-f1):
c55af10 F1.1 test app watch=2 sites; 2a4ce5d F1.3 regs tid word 83 (AZH_REGS_N 84); 08d3e3c F1.2 checks 29-32 + check 13/N4 + app bp_spin/busy core-1 thread;
64faef3 F1.5 USING 12d (cost marker `<cost: F2 fills>`); bddcdd5 check 13 core-1 part; a0a02c7 check list pin 28 -> 32.
Gate: pytest "1 failed, 1046 passed, 19 skipped" -> the one failure (test_p12_e2e_cli check-list length 28) fixed in a0a02c7, file rerun "23 passed";
make check && make && make test-version green; "test-host: 308308 checks, 0 failed". map/status/docs checks OK (mkprogress not run).
RED on today's core (MAIN build-core dylib, full --phase 13, run/p13/f1/red-full.log): 27/32 PASS, 1 SKIP (18), 4 FAIL:
 13 (before rewrite of part B: regs after a no-stop thread switch raised ArgumentError; final check 13 PASSES on today's core)
 29 FAIL "41 stops and still going (livelock); last pc ... addr w2_data+4" (stm)
 31 FAIL "continue made no progress: pc 0x101a50, core-1 calls 12 (the stop before: 12)"
 32 FAIL "regs pc 0x101ae4, threads() pc of core 0's current thread 0x1112a4"
 30 PASS (9 stops, all pc_exact False). Checks 11-28 unchanged and passing (24's residue offset still 14822554).
Planted fault for check 13 (label regs with core 0's current tid, scratchpad plant13.py, not committed): check 13 FAILS "stopped on core 1 (tid 4) but regs tid None" -> RED.
Final check 13 on today's core: PASS (core-0 stop, core-1 stop, thread-switch case).
Notes for F2 / main loop:
- Check 32 needs the core-1 thread still current: app change = core-1 thread busy-waits 3 frames after each bp_core1 call (LAZ_CORE1_BUSY_FRAMES); check uses run(1), not run(10) (U sleeps again within ~2 frames, then the S3 case is not reachable).
- Check 31 needs a main thread that does not block: app bp_spin at frame 130 under bp=2 (300000 iterations); the review's check-19 setup alone ends in thread_switch (step -2 "no thread to step").
- Check 29 uses 8-byte "rw" watches on pairs; atomic stops allowed 1..16, non-atomic exactly 1 per site at its label; bound 40 stops. Oracle (unwatched run) is checked against the values the code computes, so a wrong asm site fails loudly. Atomic site was never RED here (arm64 has no abort check: F3's PC x64 job).
- step after thread_switch with tid 0 (no thread took over): regs() raises ArgumentError on today's core; check 13 accepts refusal or tid == step tid. F2's core must not return another thread there.
- azh_set_reg refuses index 83 (word 83 read-only); gate_p13_h.py arrays are 84 words now. Old cores: host pre-fills word 83 = 0xFFFFFFFF, Python keeps the old rule.
- w2_data lives in bss (testapp layout of .data unchanged, HOT/COLD bases and state-residue offset still valid).
Unproven: everything with a fixed core (F2's); 29/31/32 GREEN not yet seen; atomic RED needs PC x64; no hardware.
Cleanup: runs/p13/f1 holds only logs (red-full.log, pytest.log); SD images and cores deleted.
