# laz-911.1: version 1.4.0 and the release docs (lane rel14docs, worktree .claude/worktrees/rel14docs, branch rel14docs from main 9754c0a)

Standing rules: `docs/map/rules.md` (read it first: privacy, what never leaves the repo, identity). Before editing,
read `~/.claude/python-golden-rules.md`.
Commands: `docs/map/runners.md`. Plan: `docs/plans/phase-9.md:183` (section 6, step 1), and section 1-2 for what
phase 9 adds. Design: `docs/research/p9-api.md` (the frozen public names).
Item: `docs/status/lazpy/1-in-progress/911-stage-release-v1-4-0-up-to-the-audited-c.md`. Reviews it answers:
`docs/reviews/p9-as-built.md`, `docs/reviews/p9-legal-patches.md` (wording only).
Stop rule: if the code contradicts an anchor below, stop and report. Never commit on main; commit in the lane per
step, always before the gate. The main checkout is read-only: every path you edit is under the worktree.
Machines: none (docs and version strings only; no emulator, no lock). Never kill another session's processes.
Setup: `git worktree add -b rel14docs .claude/worktrees/rel14docs main`.

## Steps
1. **Version.** `pyproject.toml:7` and `python/libazahar/__init__.py:10` to 1.4.0; any test that pins the version.
   Leave historical mentions of 1.3.0 (emulator.py:259, test_elf.py:231, release_check.py, mkrelease.sh) as they are.
2. **Release notes.** `docs/release-notes/v1.4.0.md`, shaped like `docs/release-notes/v1.3.0.md` (same sections). What
   is new in 1.4.0, from the 900-909 items in `docs/status/lazpy/5-done/` and `1-in-progress/909-*.md` Evidence and
   `docs/USING.md`: exact-frame inputs, the guest fault record, svc 0x11 / exit watch, memory read/write, threads,
   movie play, `--elf/--watch/--watch-every`, host ABI 6 (state meta ABI stays 3; v1.3.0 states load), the Windows
   state-load handle leak fixed (patch 0013, credit VMA/AMD MIT as NOTICES.md does), the macOS core built fresh for
   the first time since v1.0.0 (version `-lazpy.3`). Assets: follow plan section 6 and `tools/release_check.py`'s
   inherited-asset model (910): both cores, both notices, the build tarball and SOURCE.md are new; source, OpenSSL,
   system-archive tarballs and testapp.3dsx byte-identical to v1.0.0's. Anything that can only be checked on the
   published release (the no-compiler route, macos-live with host: release, the attested Windows DLL's PC run)
   says "not yet run". Never claim a hardware pass.
3. **README, STATUS, USING, HOST-API, CI.md, examples/ci/macos.yml.** README's version lines (README.md:10-20, 79,
   87); STATUS.md: a new head (As of: take the date from `date`; v1.4.0 staged, not published) and "New in 1.4.0"
   lines in the style of the 1.3.0 ones, keeping the 1.3.0 history; USING/HOST-API only where they still say a
   phase-9 name is "coming" or name ABI 5; CI.md and `examples/ci/macos.yml:27` stay at v1.3.0 until publish (add
   nothing that points at an unpublished tag) — report them as 912 follow-ups instead.
4. Nothing private: no local paths, machine names, project names other than this repo's, game names, dumps or
   firmware. `git grep -n -i -e onedrive -e '/Users/'` on your diff must be empty (the main loop also checks its private word list).
5. **Gate**, once: `python3 -I tools/docs_check.py`, `nice -n 10 python3 -m pytest -q -m "not slow" tests/python`
   (no emulator; under nice one profile test skips by design), `python3 -I tools/release_check.py --self-test`.
   Full output to `runs/p9/911/docs-*.log`; read only on failure.

## Hand-back
Write the full report to `/tmp/libazahar-py-rel14docs-report.md`: commits, the gate lines word for word, each file
changed and why, every "not yet run" claim listed, the 912 follow-ups. Reply in about 15 lines: verdict, the gate
lines, open items one line each, the report path.
