<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-03 09:48 (session 3ds-toolkit-a2; Guy is back, night mode off)

This file lives in docs/status/lazpy/1-in-progress/, beside its item files. It holds only what
the next session needs to act now, and points at the rest. Goals, rules, decisions and history live elsewhere.

## Running now
- laz-911 (abdb1ec22c9104dd1): 911.7 release-legal-audit (opus) on candidate 19bae47, staged copy runs/p9/911/staged-audit
  (SHA256SUMS d1fc1e53...), brief runs/p9/911/audit-brief-v1.4.0.md; report runs/reviews/release-legal-audit-v1.4.0.md.
- laz-911 (main): done 911.4 PC (559 passed, Windows v1.4.0 fixture in runs/p9/911/fixture-win), 911.5 (21 PASS, only the
  37 accepted history hits); 911.6: 3DP asked (09:48) for one job on opt-in folders deploy-py-0bc0268abc /
  deploy-win-7e660cc307 (Gen3D when a session runs). Left: the Mac clone rerun (runs/p9/911/clone/mac.sh) when the Mac load is under ~10
  (run 2 failed only two time bounds at load 53-65); after the audit: fixes, restage,
  compare sums, last pre-push (relcheck-7 recipe: runs/p9/911/pre), stop and report (911.8).
- laz-909 (main): 909b nearly done. PC G on the attested DLL passed 08:47 (561 passed, no leak xfail; 909 Evidence);
  Mac G 04:01 545 passed, 1 failed (state boot 4.9 s vs 2.5 s under load 58; A/B alike). Left: one quiet rerun of
  test_state_boot alone (runs/p9/909b/ab-stateboot.sh pattern) when the Mac load is under ~10; then 909 to done.
- laz-900 (main): phase 9 runs (plan docs/plans/phase-9.md rev 1). 902-908 and 906 done; core/ frozen at 81854d9.
  main = p9 = f702d3e on GitHub (history rewritten 08:03, Guy's word; tests green on both).

## Next steps, in order
1. 911.4: `tools/clone_check.sh` from a local bundle on the Mac and the PC (full suite, emulator required, --list w7;
   runners.md). Restage after every commit (build-files embeds HEAD). Windows core: runs/p9/909b/attested/; host
   zips: runs/p9/911/host/. Then 911.5-911.8 per plan section 6 (fresh-clone runs on both machines, --pre-push,
   Gen3D and 3DP runs through Guy, release-legal-audit), stop and report. 912 only on Guy's word.
2. The quiet state-boot rerun (step above). The old lazpy.2 dylib stays at runs/p9/core-lazpy2/.
3. The PC STAMP full redeploy (deploy_py.py + deploy_win.py) waits for a quiet PC; tell Gen3D and 3DP first.
4. /tmp/p9-apply.rcXt is a leftover unpack (its removal was blocked); ClearCache can take it.
5. Old clones: 3DP and 3DS-MCP were told of the rewrite 08:2x (3DP passes it to Gen3D).

## Waiting on Guy (only what blocks a step above)
- laz-845's N5 (two never-commit patterns that a project rule keeps out of the repo).
- Pushes: P2 on branch p9 is granted (after the push check); main, tags and publishing need his word. After a red
  CI run he is asked again before the next push (asked 08:4x for the skip fix: "Push main and p9", done).
- GitHub Support purge of the pre-rewrite commits (audit N2; still fetchable by id): outward-facing, Guy's call.
- actionlint on the PC: the classifier denied the install earlier (diffutils got installed by 908a's pacman run).
The full list is generated into `docs/status/README.md`.

## Pointers
- Plan: `docs/plans/phase-9.md` rev 1 (section 4 lanes and pushes, 5 steps, 6 staging); review
  `docs/reviews/phase-9-plan-review.md`; design `docs/research/p9-design.md`, shapes `docs/research/p9-api.md`.
- Lane reports: /tmp/libazahar-py-<lane>-report.md. Briefs from docs/briefs/TEMPLATE.md. Worktrees .claude/worktrees/.
- Mac dev core tree: runs/p9/devcore-mac (own dl/, core/, tools/ copies; build with LAZ_ROOT, LAZ_CORE_PIN,
  LAZ_CORE_PATCHES set to it and LAZ_CORE_LTO=OFF, under tools/maclock.sh).
- PC commands: `docs/map/runners.md`; leak rerun: lane leak9's pc-leak906.sh (args: PC lane dir, baseline, DLL).
- Progress page: https://claude.ai/artifact/TFaGBKNbr5pDFZGDCNJUgH (republish only in /progress or on Guy's ask).
- Rules: `docs/map/rules.md`. Everything else: `docs/map/README.md`.
- Lean startup: before = 32.0k at startup, about 48k oriented; the next fresh session runs
  `python3 -I ~/.claude/skills/shift/ctxmeasure.py ~/VSCodeProjects/3ds-toolkit` and records before -> after.
