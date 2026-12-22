# Phase 16 plan review: one fresh, adversarial, read-only pass (Opus)

You did not write this plan. Find what would make it fail, cost too much or ship something false. Change no file except your report. Build
nothing, run no emulator. Short read-only commands (grep, `make -n`, `git apply --check` in a scratch copy) are fine. No agents.

Read: `docs/plans/phase-16-a.md`, `docs/plans/phase-16-b.md`, `docs/map/rules.md`. When a claim needs it: `docs/reviews/p16-{cam,nfc,ip,lin,sd,wl}-report.md` and the source,
AZ = `dl/azahar-src/build-src/azahar-unified-source-2126.2/src`. Items: `docs/status/lazpy/1-in-progress/{530,1600,1620,1630,1640,1650}*.md`.
Guy asked for: the saved-state bug fixed, audio on the Mac (done), wireless between copies, camera, amiibo (NFC) and Linux. No push, no release.

**Judge, in this order**
1. **The SD fix (B section 2)**, the only item that repairs a real fault. Part B rejects `FileUtil::Path::make` and rewrites the folder on load instead. Check in the source: are the
   twelve strings all of them (`layered_fs`, `plgldr`, anything outside the archive classes)? Can the rewrite hit a wrong prefix, a Windows separator or drive letter, a nested folder,
   or a state saved in the same folder? Is the load order right, so the new folder is known by then? Do lazpy.3 and .4 states really get fixed, and does a lazpy.5 state behave on lazpy.4 as claimed?
   What about files that were open? Is the test able to fail?
2. **Correctness of the riskiest patches:** 0021 (capture made in the timing callback, state load in mid-capture), 0022 (D1 to D3: the tag in `amiibo_filename`; does any code open that string as
   a path?), 0023 (thread safety, order of packets, what a refused save does to callers that save today without wireless; must be no change for them).
3. **Promises that could be false:** "No network socket is opened for it" (read what `lazpy_net_enable` starts, and what a guest's own `soc:u` use does); equal runs; "old states load".
   No sentence may promise more than a test shows.
4. **Legal conditions** of `p16-ip-report.md`, each one met or not. Condition on host paths in a state: is the wording right now that states already hold the workdir path?
5. **The frame:** two plans, one ABI bump, one protocol bump, one rebuild. Shared files, merge order, export counts (12, 17, 21), `AZH_MAX_FIELDS`, fuzz-0 patches. Is there a deadlock or a
   lane that cannot run its own gate?
6. **Test plans** (Guy's rule: each behaviour, its input, its tool, a pass; one input per code path). Which row cannot fail? Which is overkill? Which real path has none?
7. **Size.** 24 lanes, about 14 agent hours. What should be cut or merged into another lane? Say what you would drop first.
8. **Linux without a push:** is the local container route real on this Mac (Docker CLI and colima are installed; arm64 host, x86-64 target), and what would it leave unproven?

**Still being measured** (the main loop sends you the results if they land while you work; otherwise review the plan's branches for each outcome): the wireless spike (does scan, connect and
data work when packets are handed over between frames, and repeat?), and F1/F2 of part A (state load during a capture; one .3dsx opening both services).

**Report** `/tmp/libazahar-py-p16-review.md`, under 150 lines: verdict (GO, GO AFTER FIXES, NO-GO); then findings, each with severity (blocker, should fix, small), the place in the plan, the evidence
(file:line or a command you ran), and the exact change to make. Say which claims you checked and found right, and what you did not check. No praise, no restating the plan.
Hand back in about 15 lines: verdict, blockers one line each, count of the rest, what to cut.
