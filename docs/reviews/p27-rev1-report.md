# laz-2700: phase 27 plan, rev 1, and the lanes brief
Files, both uncommitted in the main checkout: `docs/plans/phase-27.md` (rev 1), `docs/briefs/p27-lanes.md` (new).
Read at main 8b61cb0d, p25 80c8fe32, p26 5fbb500d. "Right" = checked against the source and taken in. Step numbers are kept from rev 0, so the review still points right; the rows stand in the new order.

- B1 right: `mkrelease.sh:189-207` makes both core zips. Now 9a first staging in `runs/p27/stage1/v1.8.0`, 9b pins (P2), 10 second staging, diff allows one line.
- S1 right in order. Sweep done: at p25 80c8fe32 36 patches, 23 files made, 65 changed, **0 gaps**: no patch lacks anything. Lane N only keeps the check. The human reading of the notices' wording is still open.
- S2 right: order 2, 5, 6, 7, with 3 and 4 beside; NOTICES.md is committed after P1.
- S3 right, with one correction: the Mac list has no `core_exports.py`. `tools/build-core.sh` calls only `untar_checked.py` (:84), so naming it would void the Mac core for nothing. Tried on v1.6.0's real files: the DLL list is clean; the Mac list shows `untar_checked.py` (changed by c97d5047 after that build). So a change in that one file is read by main and named, not an automatic void.
- S4 right (`release_check.py:300` is a NOTE). `source-check.sh` is in lane S; v1.6.0's own two `build.inputs` are its test input: 25 equal patch lines, tarball sum equal, both heads ancestors.
- S5 right: `LAZ_CORE`, `LAZ_HOST` and a fixture gate for steps 4 and 8.
- S6 right: whole `build-core` folder, `cp -Rp`, keg, patched tree. A moved folder is fine for the parts of `gate_f2.py` read (:198-231).
- S7 right: no push of `main` between step 1 and step 14, plus the ancestor mark.
- S8 right; the command was tried in a toy repository. Changed: the work records are left out of the restore, or status, plans, hours and briefs would go back too.
- S9 right, all three parts.
- S10 right: GitHub's host in step 8; the fixture test is cut there.
- S11 right: `test_p26_live.py` out of the Mac clone; the size claim is corrected.
- S12 right: `test-windows-live.yml:15-16`.
- S13 half right. The two list lines are right. But `test_p25_live.py` does not skip on a runner, it **fails**: `_app()` (:93-100) names the fixture `lazpy_core`, which no workflow lists, and `_missing` (`conftest.py:48`) fails then. A new skip line would not help. T2 changes the reason and the name to `source_app`; the existing `*::*` line then allows it. `p25-i` is merged, so T2 can start now.
- S14 right: rows laz-1700 = 6.14 h; section 12 added, estimates marked.
- N1 mostly right: USING :1662, :1771, :1789 are in. STATUS :63, :282 and `runners.md:160` say "needs core lazpy.5", a minimum that stays true: read once, not changed by rule.
- N2 right: done on p25. N3, N4 right: through `push.sh` and `pre.sh`. N5 right: `runs/p27/win`. N6 right: `--source-digest`. N7 right: `pc13/clone.sh`. N8 right.
- New facts in: commits are those after the rewrite; the dev core is not the release core; a new verb on an old session exits 2.

Found on the way:
- T1's check must look for "macOS host zip has no attestation": the notes may say that the macOS core has none, and the short text would pass on that.
- `docs/HOST-API.md` on p25 still has no ABI 12 section.
- Phase 26's `test_p26_live.py` must name a missing app like T2 does, or GitHub's live runs fail.
- `host-bin.yml:140` writes "GitHub-hosted runner" into the Mac zip's SOURCE.md; a zip built here must not.

Not verified: the hour estimates; `gh attestation verify` for a build from a branch; the container route; v1.7.0's steps in a clone of 1.8.0; whether p25's `release_check.py --self-test` is green; exit code 2 (taken from the coordinator).
