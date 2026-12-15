---
id: laz-1006
title: lazpy
order: 1006
kind: step
parent: laz-1000
page: -
hours: -
---
# As-built review and fixes of the live session

## What it is
One opus as-built review of L1-L4, then a fix round.

## Exit gate
The lane's gate in `docs/plans/phase-10.md` section 5 R and F (rev 1).

## Evidence
- 2026-12-15 05:53 as-built review launched (opus a89d43abb2108fe9e) on main 835c27a, brief docs/briefs/p10-R.md.
- 2026-12-15 06:01 as-built review back (646c482): SHIP WITH CHANGES, no blockers, 4 majors (M1 fatal do drops recipe frames, M2 multi-do exactness unproven, M3 four exit paths untested, M4 e2e not run), 14 minors; docs/reviews/phase-10-as-built.md. Fix round: F1 Mac-side (docs/briefs/p10-F1.md), then F2 Windows items + replay tests + PC, then main-loop e2e (M4). No opus re-check (no blocker).
- 2026-12-15 06:19 F1 (a10cd570e8b23b969) DONE, merged into main (tip 61bdfb2, 11 commits): M1, M3, m1, m3, m4, m5, m6, m8, m9, m10, m12, docs. Lane fast tier `579 passed, 43 skipped, 121 deselected` (bare worktree: 27 more skips), slow live files 4 passed + the idle test after its fix `1 passed`. Planted faults RED except: m1's first-request wait has no plant; the three 12 sources have no separate plants. Report /tmp/libazahar-py-p10-f1-report.md.
- 2026-12-15 06:22 on merged main after F1: fast tier `621 passed, 15 skipped, 122 deselected`, live slow files (session_live, harden_live) `5 passed`. F2 launched (af651e68b531ba829), brief docs/briefs/p10-F2.md (24d586f).

- 2026-12-15 07:22 F2 merged dbb9095 (agent af651e68b531ba829): M2 replay proof (fast + slow), m2, m7, m11, m13, m14, docs. Merged main: fast `632 passed, 17 skipped, 123 deselected`, live slow files `5 passed in 36.47s`, map_check OK. PC (lane): route a `2 failed, 592 passed, 55 skipped`, route b `4 failed, 590 passed, 55 skipped`, slow `8 passed in 170.97s`; two timing failures fixed (test_s, m11 ended-name WinError 32), left: test_k_a_source_changed_while_the_sd_was_built (m4 guard, Windows, exit 0 not 14) -> laz-1009 brief step 5b; route-b flake test_k_a_client_killed_mid_do. Unproven: live_ssh_check 35-min survive after m2 ACL change; real-core drain k>0.
- 2026-12-15 18:26 Mac rerun at load 4-7 on main 77c560abb8 (under the Mac lock, our core): live slow files session_live, harden_live, peek_live, recipe_live, p11_live2a_live, p11_live_steps_live, p11_app_live, p11_mem_live `20 passed in 55.16s`, none skipped. The load-blocked Mac gate is cleared; M4 is what remains.
- 2026-12-15 19:14 DONE: the as-built review's findings are closed (F1, F2 merged); its last unproven point, the 35-min survive after the m2 ACL change, held on the PC (laz-1000 Evidence 2026-12-15 19:14).

## Pointers
- Plan section: `docs/plans/phase-10.md` section 5 R and F
- Brief: `docs/briefs/p10-R.md`; fixes `docs/briefs/p10-F1.md`, `docs/briefs/p10-F2.md`
- Review: `docs/reviews/phase-10-plan-review.md`

## Lessons and notes
- A gate run in a bare lane worktree is not comparable to main: with no build/, probe ELF or lazpy core, 27 more tests skip (579 passed / 43 skipped vs main's 580 / 16). Briefs must say: symlink main's build/ and set LAZ_CORE, or judge by collected count + 0 failed (measured 2026-12-15).
- m8 (F1): the holder's environment is now the allowlist, and `LAZ_LIVE_IDLE_S` counts only with `LAZ_LIVE_TESTING=1` (it was always a test seam); a slow idle test needed `LAZ_LIVE_TESTING=1` added.
- Our test app logs buttons, touch and circle (`k= tx= ty= td= cx= cy=`) but not the C-stick: a guest-side C-stick check needs a probe that logs it (inference from the PC smoke log, 2026-12-15).
- Left for part 2 (F2): review M2 (multi-do / save-state / load-state replay tests, k>0 drain), m2, m7, m11, m13, m14; the Windows paths of m1 (pipe challenge timeout) and m8 (route a's restricted environment) untested until the PC run.
