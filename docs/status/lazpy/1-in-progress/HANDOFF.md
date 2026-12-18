<!-- handoff: slim v1 | current tasks only | rewritten whole from docs/status/templates/handoff.md | budget 80 lines | never append -->
# libazahar-py handoff

As of: 2026-12-18 11:31 SLOWSTOP DONE (main loop; Guy rebooting the Mac)

This file lives in docs/status/lazpy/1-in-progress/, beside its item files. It holds only what
the next session needs to act now, and points at the rest. Goals, rules, decisions and history live elsewhere.

## Running now
| What | Where | Agent id | It stops when |
|---|---|---|---|

- Nothing of ours runs on the Mac. On GitHub: core-win64 run 50264573909 (the attested lazpy.4 Windows DLL, step 4a)
  was in progress at 11:30; it runs without the Mac. live-remote-out/ in the repo root is another session's; leave it.

## Next steps, in order
1. (Release v1.5.0, laz-1400, plan docs/plans/phase-14.md.) Fix the 3 fast tests that fail on Windows CI at P1 (run 50264563149): tests/python/test_clone_check.py's new
   --app-dir dry-run tests stop at "clone_check: LAZ_WIN_PY is missing or older than Python 3.10" on win32. Set
   LAZ_WIN_PY in those tests or skip them on win32 (CI-only fix: Guy's yes covers pushing it). Then push, test-windows green.
2. Step 4a: core-win64 50264573909: `gh run download 50264573909 -n core-win64 -D runs/p14/attested`, `gh attestation
   verify runs/p14/attested/azahar_lazpy_libretro.dll -R GuyShtainer/libazahar-py`, read gate_f2.txt; its build.inputs
   tarball/pin/patch lines must equal build-core/build.inputs (Mac core re-linked at 319a449, sha 55752819, exit 0).
3. Step 4b done: host-bin 50264578186 green; download its zips to runs/p14/host-win and runs/p14/host-mac.
4. Step 4d (N1): mknotices -> NOTICES.md with patches 0000-0020, plus the legal notes (lazpy_debug.h/.cpp ours GPLv2+,
   0020's 7 dynarmic files 0BSD, arm_dynarmic.h and citra_libretro/CMakeLists.txt named as modified). Commit NOTICES.md only.
5. Then plan steps 5-14 in order: Mac gates on the new dylib, PC lane on the attested DLL, PC runner simulation, mkrelease
   + pins, fresh clones (Mac 9a/9c, PC 9b), pre-push release_check, legal audit assets half, push/tag/publish, live CI,
   PC switch and users told (Guy: yes to both).
- The live job now runs at push (unzip fix proven: no "unzip: command not found"); before the tag it fails as planned
  (18 failed, 7 errors, 29 winlive skip problems, fetch takes the v1.4.0 core). Recheck winlive.txt at step 13.

## Waiting on Guy (only what blocks a step above)
- Nothing blocks the release: publishing, the PC switch and CI-only fix pushes are approved (laz-1400 Evidence).
- Older, not blocking: laz-845 N5; GitHub Support purge of pre-rewrite commits; brew unpin openssl@3 (after the
  release); actionlint on the PC.
The full list is generated into `docs/status/README.md`.

## Pointers
- Item: docs/status/lazpy/1-in-progress/1400-release-v1-5-0.md (every step's Evidence). Plan: docs/plans/phase-14.md
  (section 4 steps, 6 pins, 7 legal, 9 tests). Review: docs/reviews/p14-review.md.
- Legal source half: runs/reviews/release-legal-audit-v1.5.0-source.md (SHIPPABLE). Commit map: docs/commit-map-g13.tsv.
- Local backup branches main-before-g13 and main-before-p14rw: never push; delete after publishing.
- Rules that bite every turn, and the stop list's place: `docs/map/rules.md`. Everything else: `docs/map/README.md`.
