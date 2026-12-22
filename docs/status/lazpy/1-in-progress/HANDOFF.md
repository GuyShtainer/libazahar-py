<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-22 11:30 (main loop; phase 16: plan reviewed, wireless spike passed, both plan parts being revised; then wave 1 starts)

This file lives in docs/status/lazpy/1-in-progress/, beside its item files. It holds only what
the next session needs to act now, and points at the rest. Goals, rules, decisions and history live elsewhere.

## Running now
| What | Where | Agent id | Model | Stops when |
|---|---|---|---|---|
| laz-1600 revision of plan part A and its wave 1 briefs (brief docs/briefs/p16-rev.md) | docs/plans/phase-16-a.md, docs/briefs/p16-{c1,n,g,h}.md | a284227e0e382c8e3 | opus | report in /tmp/libazahar-py-p16-ra-report.md |
| laz-1600 revision of plan part B and its wave 1 briefs (same brief) | docs/plans/phase-16-b.md, docs/briefs/p16-{sd2,w1,l1}.md | a0b87f1072f22cf79 | opus | report in /tmp/libazahar-py-p16-rb-report.md |

live-remote-out/ in the repo root is another session's; leave it.

## Next steps, in order
1. As each report lands: copy it into docs/reviews/, add or drop its storage row, book its hours row, act on what blocks another lane. Briefs: docs/briefs/p16-facts.md, p16-wireless.md.
2. When both revisions hand back: check they agree on the frozen names, commit, fill <BASE> in the seven wave 1 briefs, make the worktrees (vendor, dl and build-core
   linked from the main checkout), start C1, N, G, H, SD, W1, L1 (Sonnet). Then ask the same two agents (SendMessage) for the wave 2 briefs: C2, W2, W3, then P, QL, W5.
   One ABI bump 11, one live protocol bump 8, one core rebuild lazpy.5. Dev cores: C1 then C2 own runs/p16/devcore-a (new); SD then W2 own runs/p9/devcore-mac (clean at 0020).
   Budget (Guy 2026-12-22): 2 expensive and 12 cheap agents at a time. The legal conditions in docs/reviews/p16-ip-report.md bind every lane.
3. laz-530: the fix is core patch 0025, part B section 2. Branch p16-sd: keep the test app, drop the Python warning and sidecar, then merge (after the review).
4. Before any switch of the PC's shared install, tell its users first: a peer session has live sessions open there. Judge test-windows-live by its RESULT line.
   Main has local commits not pushed; no push and no release is granted for phase 16. Linux can only be proven by GitHub CI, so it needs a push grant:
   up to 5 pushes to a branch `linux-ci`. Ask Guy once, after the Mac and PC gates pass.
5. From a session that does not start in it: remove the merged worktree and branch end15, and drop its row (`storage_check.py --drop`).
   laz-1660 stays open for one thing: the next release notes mention the added licence credits (amiitool, bimg, glslang C interface).
6. Gen3D isn't running: when it returns, tell it the PC is on lazpy.4 and its own save states need a check.
7. If the macOS save-state leak check fails again, find the cause; do not raise the limit. Small follow-ups for the plan to take in: RAM_PER_COPY_GB (0.6)
   looks low (item 1510), an open frame reported in the next host ABI (item 1500), the live CI run red on "NOT A PASS".

## Waiting on Guy (only what blocks a step above)
- Older, not blocking: brew unpin openssl@3; actionlint on the PC.
The full list is generated into `docs/status/README.md`.

## Pointers
- Phase 16: docs/status/lazpy/1-in-progress/1600-phase-16-guest-devices.md and its steps 530, 1610 to 1650.
- Phase 15 plan: docs/plans/phase-15.md; as-built review: docs/reviews/p15-asbuilt.md. The release: docs/status/lazpy/5-done/1400-release-v1-5-0.md.
- Legal source half: runs/reviews/release-legal-audit-v1.5.0-source.md (SHIPPABLE). Commit map: docs/commit-map-g13.tsv.
- Rules that bite every turn, and the stop list's place: `docs/map/rules.md`. Everything else: `docs/map/README.md`.
