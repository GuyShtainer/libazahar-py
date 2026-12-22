# p16-w1 report: every run done; finished by the main loop
Branch p16-w1 tip 5513bb5 (testapp-uds). Uncommitted in worktree: wiring edits (Makefile: target testapp-uds after testapp-camnfc, and in the first .PHONY line; tests/python/conftest.py: uds_app fixture + CORE_FIXTURES entry). Wiring commit and gate NOT done.
Results (runs/p16/w1/tN/summary.json):
- T1 PASS (900 frames, step 1): each side stage 4, 132/133 counters of the other, missing 0, bad 0, crc matches. Host f_linked 98, first data 106; joiner f_linked 60 (beacon reply), first data 64.
- T2 PASS (step 4): 130/131 counters, missing 0, crc ok, bad 0; host f_linked 106, first data 118.
- T3 FAIL, core at fault (evidence): both joiners report node_id 2 (mask 7, nodes 3 on all three); host sees node-2 packets repeated and counts bad=132. Azahar nwm_uds.cpp HandleDataFrame/Connecting branch: the host sends the EAPoL-logoff (carries assigned node id) as a BROADCAST (its own TODO says to send to the new client only); two joiners connecting at once both take the first one's id 2. Joiner 3's id 3 arrives when both are already connected. App is fine. Fix for W2: send that frame to the new client's address only. Staggered rerun t3b was queued but not run.
- T4 PASS: before A role/stage/opened_at 0; late role.txt honoured.
- T5-T8, planted red (--drop10): NOT run. chain2.sh (t3b,t5,t6,t7,t8q,t8e,t1red) was queued behind the Mac lock (held by p16-c1) and I stopped it; rerun with `sh runs/p16/w1/chain2.sh`.
Not done: gate, docs_check, <WS> status check (before-state /tmp/w1-ws-status-before.txt empty), run-folder cleanup.
Driver notes: record header is 18 bytes; LAZ_HOST points to runs/p16/host-abi10.

## Added by the main loop, 2026-12-22 12:40: the remaining runs (`runs/p16/w1/chain2.sh`, every rc 0)
- t3b PASS: third copy joins at frame 200 instead of together: node ids 1, 2, 3, mask 7, all six directions heard, missing 0, crc right, bad 0. So T3's fault is joining at the same moment.
- T5 PASS: host `sent` 683 (83 + 600), the joiner got all 683, missing 0. At most 272 packets in one frame, so with step 1 the 512 limit is never reached; the overflow case needs a step of 4.
- T6 PASS: the joiner's worker died with `HostCrashed` (signal 5); the host copy ran on to frame 397.
- T7 as seen: leave with B at 300 (host nodes 2 to 1), join again at 360: `joins` 2 on both, linked again, missing 0.
- T8 as seen, both are the core's gaps that lane W2 closes: `quit_after=300`: the host stops but its status stays 6 with 2 nodes, and the joiner is not told. `eject_at=300`: nothing changes on either side.
- Planted loss (`--drop10`): RED as wanted, 8 missing each way and a wrong crc.
- Wiring committed (Makefile, `uds_app` in conftest.py). Clean build with 0 warnings, docs_check no FAIL, the spike worktree untouched. The Linux half of the Makefile gets its target at the merge. The Python suite runs on the merged tree.
