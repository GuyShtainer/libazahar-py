# Phase 16, planner C: the last five briefs (2026-12-22)

Written, uncommitted, in `docs/briefs/`: `p16-stepb.md`, `p16-e.md`, `p16-w6.md`, `p16-l3.md`, `p16-r.md`. Nothing was built, run, pushed or locked; all statements come from reading the code, plans and earlier reports. The lane reports of C1, C2, SD, W1, W2, W3, P, QL, L1, L4 and W5 did not exist yet, so each of the first four briefs opens with a "Fill in before dispatch" table (the review brief has one line).

## The briefs
- **stepb** (runbook). Part 1 is a sonnet lane `p16-reh`: fresh tree, 0023 re-made on 0022 with a proof that only the shared hunks changed, export lists 12 to 21 in one commit (all seven places named), a build that already calls itself lazpy.5 in that tree only, five proof rows. Part 2 is the main loop: freeze commit, `need_p16_core` to failure, old cores kept, peers warned, both builds, identity, NOTICES. Part 3: gates G1-G6 on the Mac, W1-W4 on the PC, stops, rollback.
- **e**. Eight e2e checks (33-40), `--phase 16` = 40 checks, new golden without tag bytes, expected line "E2E: 39/40 PASS, 1 SKIP, 0 FAIL" (one more SKIP if QL is not merged), three reds, then the PC run of all camera, NFC and live rows and the golden compare.
- **w6**. USING 12g, STATUS, README, both examples run word for word, and S1, S3, N1, N2, N6, N9 on the PC. It writes the Windows half of N9, with a control that proves the check can see a socket.
- **l3**. Linux build script, workflow, fetch rows, skip lists; eight local proofs (P1-P8) before the first push; the push plan for the main loop.
- **r**. Eleven attacks, a claims table, severity scale, blocker rules; the reviewer must confirm the socket sentence.

## Gaps and contradictions
Ruled in the briefs:
1. **Socket sentence.** `phase-16-b.md` 3.3 ("No network socket is opened for it") against `p16-w5b.md` legal conditions ("only 'no internet socket'"). The proof N9 covers internet sockets only. Ruling: "No internet socket is opened for it: ..." (w6 step 1); R confirms.
2. **Windows workflow.** `phase-16-b.md` 5.4 (:314) says each Linux push also starts it. True as the file stands (`test-windows.yml`, `on: push:` with no filter), but avoidable: `branches-ignore: [linux-ci]` in the pushed commit. `[skip ci]` would stop Linux too (l3 step 5).
3. **Main cannot build a core between W2's merge and the rehearsal's merge**: 0023 is written against a tree without 0021/0022. Ruling: rehearse directly after W2; no core build from main in between (stepb "Order").
4. **`need_p16_core` as a failure** hits people with the published lazpy.4 core. Ruling: through `conftest._missing`, so only under `LAZ_REQUIRE_EMULATOR=1`; optional on CI runners where needed (stepb step 7). A fresh clone with the published core fails those files under that variable until the next release.
5. **`release_check.py` and `fetch.sh`** no longer name the same core after the freeze. Ruling: the check moves to 5 and 21 names, `fetch.sh` stays on published v1.5.0. A check of the old v1.5.0 folder with the new script then fails, by design.
6. **T18's planted fault has no owner** (`phase-16-a.md` :287). Lane E makes it (R2).
7. **N9 on Windows and N3 on the PC**: W5b writes only `lsof`, and three copies break the PC's two-copy limit. W6 adds the Windows branch and the skip.
8. **`STATUS.md` "Considered and dropped"** still says HOME is not offered and wireless/camera are not built. W6 removes both.
9. **The variant name `r5`** in the plan already names a phase 13 tree holding lazpy.4. Ruling: a new folder, check the version text.
10. **`gate_f2_pe.py` cannot run on the PC's dev DLL** (it needs lines only the CI build writes). Three direct checks replace it. The tarball without keys also has no key headers, so L3's key window scan needs the same temporary fetch that `core-win64.yml` does.

To be done by the main loop, not ruled:
11. **`p16-w5a.md` :37 names `scan_nfc` and `write_state`; lane P has neither** (its frozen name is `nfc_wait_searching`). W5a would stop and report. Correct the line before dispatch.
12. **`make win64 test-host` on the PC has not run since lane H merged**, though plan A's risk row wants it right after H. It is gate W1 at the latest; better now, it needs no core.
13. **The Mac core rebuild makes the PC's `py` route refuse** (stamp mismatch) for peer sessions until a redeploy. Not in the plans; warning text is in stepb step 9.
14. `old4_core` must be wired in `conftest.py` when SD merges; B4, G3 and S3 need it.
15. Lane reports land in `/tmp`; the briefs read them from `docs/reviews/`. File each one at its merge.
16. `phase-16-b.md` :27, :143 and `p16-w1.md` :49 spell out the made-up address pattern. It is locally administered and nobody's, but decide before the next push if it should be in words.
17. Small: QL's brief says USING 10 and 10b where the plan says 10 and 10a.

Not provable before their time: the Windows core here is a dev build (no LTO), the release DLL needs `core-win64.yml` and so a push; the Linux core is proven only in CI.

## Proposed order
| When | Mac (one emulator or core job at a time) | PC | No machine |
|---|---|---|---|
| now | lanes as running: C1, SD, W1, W3, L1 | gap 12 | fix gap 11 |
| then | C2, P, W2, by the merge order; L4 only when no core build runs | - | QL's code |
| 1 | rehearsal (27 min build plus five rows) | - | - |
| 2 | W5a, then W5b; QL's live gate between their runs | - | fast tests |
| 3 | freeze, Mac core build, G1-G6 | dev build beside it, then W1-W3 | - |
| 4 | E steps 0-4 | W6 step 5, then E step 5 (by turns, two copies in all) | W6 texts, L3 |
| 5 | fix round | PC rows a fix touches | R (opus) after E and W6 are merged |
| 6 | L3's container proofs | - | Guy's answer on Linux pushes |

E and W6 share no file and may run together. L3 may start any time after L4 and never holds anything. R is the only expensive agent left; a second look only if it finds a blocker.
Measured machine times to plan with (phases 9 and 13): fresh Mac development build 27 min, full Mac build 30-45 min, full Mac suite 11 min, PC development build 13 min.

## Questions only Guy can answer
1. **Linux on GitHub:** may the main loop push a branch `linux-ci`, up to 5 times, about 75 minutes each? The first push makes all phase 16 commits public. Ask once, after the Mac and PC gates are green. Recommended: yes; no costs nothing but the Linux claim.
2. **The PC's shared install:** switch it from lazpy.4 to lazpy.5 after the gates? Peer sessions would be told before and after. Recommended: yes, after R.
3. Only if it happens: the new core refuses an old state. Then step B stops and Guy decides: keep the old states working and drop the patch that breaks them, or make new states.
