# laz-1100 phase 11 close on the PC: raw-state RSS gate, teardown, E2E (lane p11-close, no worktree, main 2d7b474)

Standing rules: `docs/map/rules.md` (read it first: privacy, what never leaves the repo, identity). Commands:
`docs/map/runners.md` (Windows PC section: llvm-mingw make line, cenv.sh, the PC lock). Plan: `docs/plans/phase-11.md`
section 6 (E2E). You change no tracked repo file and commit nothing.
Machines: PC only, one job at a time under the PC lock (D:\lazpy\p8\pc.lock) through `runs/p8/bin/pc <dir> p11-close <script>`
(tar over ssh, MSYS2 bash -l; never inline bash through PowerShell; the PC has no `cmp`). Work in D:\lazpy\p8\p11-close.
Before each emulator start: free RAM >= 2 GB + 0.6 GB per copy, at most two copies of ours at once. Another tool may run
live sessions on the PC: never touch D:\lazpy\live\sessions, D:\lazpy\live\code or any process you did not start.
Patterns to copy (outside git, read them): /Users/<user>/VSCodeProjects/3ds-toolkit/projects/libazahar-py/runs/p10/f2/bin/up.sh (ship a tree + test app), /Users/<user>/VSCodeProjects/3ds-toolkit/projects/libazahar-py/runs/p10/f2/pcsh/
(cenv.sh, slow.sh with LAZ_HOST/LAZ_CORE and the venv python), /Users/<user>/VSCodeProjects/3ds-toolkit/projects/libazahar-py/runs/p10/dll/job.log (phase 10's DLL job output).
Run output: /Users/<user>/VSCodeProjects/3ds-toolkit/projects/libazahar-py/runs/p11/d4f/ only (scripts and logs); never write PC addresses, user names or key paths into tracked files.

The host C has not changed since 05b43d3157: use the DLL already built, D:\lazpy\live\host\05b43d3157\libazhost.dll
(sha256 2a5b5bda5e83f4d05bb32483b75a364884939eddb311e0daca0d4ce80749238d; check the sha first). Do not rebuild it.
The last PC check's logs and scripts are in runs/p11/d4f/ (job.log, job2.log, up*/q*): copy its patterns.

## Steps
1. Ship `git archive 2d7b474` plus build/testapp.3dsx, testapp.elf, testapp-probe.3dsx, testapp-probe.elf (all
   four; do not rebuild) and the DLL into D:\lazpy\p8\p11-close\repo; vendor headers via `tools/fetch.sh --headers`.
2. Under the lock, `LAZ_REQUIRE_EMULATOR=1`, LAZ_HOST = the DLL, LAZ_CORE = the lazpy.3 core slow.sh uses:
   a. `tests/python/test_raw_state_live.py -m slow -s` three times (the RSS gate; the PC has no load average so it
      never skips). Report each "peak rss growth" line and pass/fail word for word. This is the deciding run for the
      raw-state growth (the Mac has been at load 50-140 all evening); report docs/reviews/p11-rawleak-report.md
      explains it.
   b. `tests/python/test_live_teardown.py tests/python/test_live_session.py` once (expect 0 failed).
   c. The E2E proof: `python tests/p11_e2e.py --out <PC dir>\e2e` (read the script's --help first; it may need
      LAZ_HOST/LAZ_CORE like slow.sh). Expect `E2E: 8/8 PASS`. Copy its output folder to
      /Users/<user>/VSCodeProjects/3ds-toolkit/projects/libazahar-py/runs/p11-e2e/pc/.
   A failure that passes on one rerun is a load flake: say so. A failure on every run: the error word for word and
   whether it passes on the Mac; do not fix code.
3. Clean up: delete D:\lazpy\p8\p11-close except its logs (copy those to runs/p11/close/ first). Count leftover
   python, fakeholder and azhost processes of yours on the PC: zero.

## Hand-back
Full report to `/tmp/libazahar-py-p11-close-report.md`. Reply in about 12 lines: verdict, the three RSS lines, the
teardown summary, the E2E line, what is left. Hand back once, after everything has finished; never end a turn while a
run is going.
