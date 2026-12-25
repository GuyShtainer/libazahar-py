# laz-2800: adversarial review of roadmap 3, the plan of 1.9.0 (read-only)

Standing rules: `docs/map/rules.md`. Review `docs/plans/roadmap-3.md`; its notes are `runs/p28/notes.md`, the order was `docs/briefs/p28-plan.md`. This is the one plan review of phases 29 and 30: after it comes one
revision, then it is built. Your job is to find what makes it fail, not to praise it.
Read around it as needed: `core/patches/`, `core/README.md`, `host/`, `python/libazahar/`, `tests/python/`, `docs/plans/phase-25.md` to `phase-27.md`, and the patched source in
`.claude/worktrees/core-180/dl/azahar-src/build-src/azahar-unified-source-2126.2/src/`. Never open the key headers under `dl/azahar-src`, private game folders, NAND backups or key files.
Read only: change nothing but your report and files in `runs/p28/review/`; no core build, no emulator, nothing on the PC, no commit, no agents. Small host-only checks (Python, a compile of a few lines) are fine.

Check every [R] claim a step rests on in the code itself, and every [M] figure in its record. In particular:
1. **Call log.** The recorder's real life cycle: threads, callbacks, what is lost on a state load, a call answered later, a blocked system call, HLE services that answer in another thread. Can the hook read r0 to r3 and the result where the plan says?
   Is anything written while the log is off? Does the mapped ring really survive a killed worker on macOS, Linux and Windows, and can Python read it while a row is half written?
2. **Private data.** Is each service on the open list really free of names, keys, codes and console ids, in requests AND answers? Name every function that is not. Does the raw `calls.ring` leave more behind than the plan admits (a killed Python, a live session, a crash report, a pool)?
3. **Lighter states.** Is the 30 % gate measured in a way that can decide it? Are format and size limits right both ways between lazpy.6 and lazpy.7? What happens when memory for the buffer runs out?
4. **Draw list.** Do the named hooks see every draw with every renderer the core ships (hardware shaders, the fast path that skips `DrawArrays`)? Can a skipped draw change the app or a later frame? Is `who_drew` worth its cost, or should it be cut now?
5. **Ideas 4 and 5.** Does the 24 December record really prove that the USB disk explains the 4.8 s, or only that it can? Are the causes of the 14 setup errors right, and does the change work with pytest's fixture order?
6. **Test plan.** Can a row pass on a broken build? Is a real path unproven, or one proven twice? Is every input there today, or does the plan say who makes it?
7. **Steps.** Do two lanes write one file? Is the order right, are the hours believable against `docs/hours.tsv`, is the drop order possible without a second core build? Which part should be cut outright?
8. **Promises.** Anything that breaks the 1.x promise, old states, a 1.8.0 client or session, or that claims more than was measured.

Write `docs/reviews/roadmap-3-review.md`: BLOCKER / SHOULD / NIT, each with the section or file:line, why, and the exact change to the plan; then one line "may be built after the revision: yes/no". Plain English, no private paths or names.
Reply in at most 15 lines: that verdict, one line per blocker and should.
