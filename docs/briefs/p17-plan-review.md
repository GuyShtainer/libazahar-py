# laz-1700: fresh adversarial review of the v1.6.0 release plan (read-only)
Standing rules: `docs/map/rules.md`. Plan: `docs/plans/phase-17.md`, which names only the differences over `docs/plans/phase-14.md` section 4.
Read both, the v1.5.0 item's evidence and lessons (`docs/status/lazpy/5-done/1400-release-v1-5-0.md`), `docs/map/runners.md:36-96`, then the real
code the steps run: tools/mkrelease.sh, tools/release_check.py, tools/fetch.sh, tools/mknotices.py, tools/pushcheck.py, .github/workflows/*.yml, runs/p14/pre.sh.
Read only: change nothing but your report, no builds, no emulator, no network writes, nothing on the PC.
Ask: which step fails or proves nothing for v1.6.0? In particular:
1. What in the tools or workflows is pinned to v1.5.0, lazpy.4, host ABI 10 or patches 0000-0020 and is not in the plan (file:line)?
2. The order: P1 is pushed while fetch.sh still pins lazpy.4 and p16_core is optional. Is every workflow on P1 green by design? What about P2?
3. New since v1.5.0: test-linux.yml, docs, the camera, tag, wireless and audio tests. Which gate must run on the release cores and is missing? Which is overkill?
4. A comment in patch 0025 changed: which recorded sums, attestations or stamps move with it?
5. Rollback: what cannot be undone at each push, tag and publish, and is the check before it strong enough?
Write docs/reviews/p17-review.md (main checkout, leave it uncommitted): findings BLOCKER / SHOULD / NIT, each with file:line and the exact change to the plan.
Reply in about 15 lines: go, go with changes or stop; one line per finding.
