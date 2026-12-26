---
id: laz-3300
title: lazpy
order: 3300
kind: phase
page: Choose and plan what the next version brings
hours: phase-33
---
# Phase 33: what the version after 1.10.0 brings

## What it is
Roadmap 3 is finished with 1.10.0. This phase finds what the projects that use the tool still work around or wait for, and turns the best of it
into roadmap 4: phases, order, test plan. No code.

## Exit gate
`docs/plans/roadmap-4.md` is written, has had its one review, and the review's findings are worked in.

## Evidence
- 2026-12-26 18:18 Guy: "yes, duh... obviously! keep building next" (after 1.10.0 was published; the clean-up and the next work). The planner starts.
- 2026-12-26 18:25 rev 0 is written (`runs/p33/roadmap-4.md`): 1.11.0 without a new core; steps in plain scripts, one linked game file outside the states, a state library, texts. Its one review runs.
- 2026-12-26 18:32 the review: GO WITH CHANGES, 5 BLOCKER, 12 SHOULD, 6 NIT (`runs/p33/review.md`). The planner works them in as rev 1; step 0 is measured beside it.
- 2026-12-26 18:37 step 0 measured on the Mac with 1.10.0 (`runs/p34/step0.md`): random console ids gave two different random results; the same console id and mac.txt in two fresh folders gave the same one, screens byte-identical. Part 4 is built. Not separated: mac.txt alone, random bytes; not run on the PC.
- 2026-12-26 18:42 rev 1 is in `docs/plans/roadmap-4.md`, all 23 findings answered in its section 8. The state library is cut (it removes about 200 lines in one project, none in the other). Exit gate met.

## Pointers
- Plan section: `docs/plans/roadmap-4.md`
- Review: `docs/reviews/roadmap-4-review.md`

## Lessons and notes
- A script that publishes is refused by auto mode when Guy's word for it is only in a file of an earlier session: test first with a script that
  publishes nothing, ask in the chat, then publish.
- The planner's own drop order if time runs short: part 4, then part 3. Its three warnings: the button release after the last step (4.3); 1.10.0
  cannot refuse a state whose game file was left out (4.8); `mkrelease.sh` and `release_check.py` carry a core only from v1.6.0 (section 5).
- Commits since 8873d5d1 are not pushed. `runs/p32/push.sh p3` cannot push them (it also deletes the release branch); use its checks with a plain push.
- Three dev core trees of about 1.4 GB each stay (runs/p25/devcore-mac, runs/p30/devcore-mac, runs/p30/devcore-mac-b); a phase without a new core
  needs none of them, so settle which one stays at the next clean-up.
