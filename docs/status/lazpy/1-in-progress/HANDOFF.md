<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-03 01:05 (session 3ds-toolkit-a2; night mode from 01:05, Guy: no questions)

This file lives in docs/status/lazpy/1-in-progress/, beside its item files. It holds only what
the next session needs to act now, and points at the rest. Goals, rules, decisions and history live elsewhere.

## Running now
- laz-845 (main): the v1.3.0 audit's follow-ups on lane `audit-fu` (.claude/worktrees/audit-fu), commit 56904d1,
  unmerged; it lands with the next release.
- Wave 0 of phase 9 (plan section 4), lanes under .claude/worktrees/<lane>, reports /tmp/libazahar-py-<lane>-report.md:
  - laz-905 probe9 (main): built 01:39 on lane probe9 (af6212f, unmerged; merges at 909). .3dsx/.elf in
    runs/p9/905/, sha256 equal on both machines; ring at symbol g_probe_ring; settings sdmc:/probe/control.txt.
    Unproven until 904's live runs: IR_RST period change, svc 0x11's value, the fault at address 4, the timing.
  - laz-907 extras9 (main): built 02:02 on lane extras9 (6 commits to 59d6775; unmerged): fast tests 407 passed;
    live CLI --elf/--watch on Mac and PC. USING 2a now says `result` is filled after a guest exit (shipped behaviour).
  - laz-910 rel9 (main): built 02:02 on lane rel9 (8bf9b13 audit-fu merge, 1bcc25f, 3b9640f; unmerged): self-test
    66 of 66. Placeholders for 911: the core and host sha pins (FAIL/PEND until filled). Live Mac checks unproven.
  - laz-906 leak9 part 2 (agent a67bfd3793ff7fdca, sonnet, box 2.5 h, started 01:57): renderer A/B, then the PC
    semaphore stack log, then patch 0013. Part 1 (5a2d0c1): 2.10 Semaphore handles per load on v1.3.0. The 4 h
    checkpoint for Guy counts from 906's hours (0.10 so far); at night it is parked as a (night) question.
  - laz-903 core9 (agent a175fc404b8852dc7, sonnet, started 02:00): patches 0012, 0014, 0015 and lazpy.3 in the
    Mac dev tree runs/p9/devcore-mac (core9 owns it). Its base build (0000-0011, LTO off) finished 01:58.
  (Guy 2026-12-03 ~00:5x via the goodnight round: "if there are more ways of improving it, so my other sessions would
  benefit than sure, plan these features and build them"). Push/release still need his word.

Phase 8 is finished. v1.3.0 is published (2026-11-20 ~22:08, tag at c2b0bb1, 15 files, digests equal SHA256SUMS);
the legal audit said shippable (runs/reviews/release-legal-audit-v1.3.0.md, private). After publishing, the
no-compiler route passed on both systems (a fresh clone from GitHub on the PC; macos-live with `host: release`)
and test-windows-live passed on the published core (laz-840 Evidence). All PC jobs go through one shared PC lock
(D:/lazpy/p8/pc.lock).

## Next steps, in order
0. Before any push of branch p9: commits 6eb43e0 (plan rev 0) and b23ef78 (the review) carry a private project
   name. They are local and unpushed (origin/main is 7c03fb0). Rewrite them to drop the word, then scan every commit
   since 7c03fb0 with the private needles.
1. Nothing is planned past phase 8. The next core phase (laz-833 exact-frame inputs, with laz-829's leak fix) is
   parked and needs a plan (opus: plan, two review loops) and Guy's go. Asks from Gen3D and 3DPlatinum go to laz-500.
2. The v1.3.0 audit's follow-ups (laz-845): N6 and N4 are done on lane `audit-fu`; merge with the next release.
   N5 waits for Guy (the item's notes say why).
3. The PC STAMP (C:\lazpy\STAMP.json) got a quick refresh about 11:00 on Guy's word ("Quick refresh, redeploy later"):
   only core/options-lazpy.txt's drift hash changed. The full redeploy (deploy_py.py + deploy_win.py with the new
   profile) waits for a quiet PC moment. Tell Gen3D and 3DP the new deploy ids a little BEFORE it (Gen3D's lanes
   remake their savestate checkpoints after it).
4. Done 2026-12-03: docs_check now walks the files on disk when there is no .git (the PC lane copy).
5. History rewrite leftovers (private): the commit map runs/p8/c6/commit-map-private.txt and the deleted CI run list
   runs/p8/c6/deleted-ci-runs-private.txt stay out of git. Old ids survive only inside GitHub's cached objects until
   its own clean-up; Guy may ask GitHub Support for a purge.

## Waiting on Guy (only what blocks a step above)
- laz-845's N5 (two never-commit patterns that a project rule keeps out of the repo).
- Pushes: each one needs his word, and after a red CI run he is asked again before the next push.
- The PC install of diffutils and actionlint: the classifier denied it; Guy was asked and has not answered.
The full list is generated into `docs/status/README.md`.

## Pointers
- Plan: `docs/plans/phase-8.md` (rev 1; phase D at line 208, Q4 at line 314).
- Items: 830, 835 and 840 in 5-done; 833 parked (next core phase, with laz-829's leak fix).
- PC commands: `docs/map/runners.md` (Windows PC section); the release staging dir D:/lazpy/p8/c6 (art = the
  v1.2.0 Windows core's CI artifact, rel/v1.2.0 = the published files).
- Progress page: https://claude.ai/artifact/TFaGBKNbr5pDFZGDCNJUgH. Republish it only inside the progress command
  or when Guy asks.
- Rules that bite every turn, and the stop list's place: `docs/map/rules.md`. Everything else: `docs/map/README.md`.
- Lean startup (shift step 8, 2026-12-03): before = 32.0k at startup, about 48k oriented (the 2026-11-16 session). The
  next fresh session runs `python3 -I ~/.claude/skills/shift/ctxmeasure.py ~/VSCodeProjects/3ds-toolkit` and writes
  before -> after into ~/.claude/CLAUDE-plan.md.
