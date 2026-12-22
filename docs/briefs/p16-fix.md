# laz-1600: fix the five faults the core review found (opus, patches 0023 and 0021)

Read first: `docs/map/rules.md`; the review `docs/reviews/p16-rcore-report.md` (its B1 and S1 to S4 are the work order: input, place and smallest fix are there); `docs/reviews/p16-w2-report.md` (how 0023 was built and tested). Rulings: `docs/briefs/p16-rev.md`.
`<MAIN>` = the main checkout, the first path `git worktree list` prints. `<OUT>` = `<MAIN>/runs/p16/fix`. `<DEV>` = `<MAIN>/runs/p9/devcore-mac` (a dev tree, already built with 0023 + 0025). `<W2>` = `<MAIN>/runs/p16/w2` (driver `drive.py`, `solo.py`, `rows.sh`, `small.sh`, `mkpatch.sh`, `red.py`; copy what you need to `<OUT>` and repoint it: the worktree they name is gone). The review's model programs are in `<MAIN>/runs/p16/rcore`.
Your worktree is `.claude/worktrees/p16-fix` on branch `p16-w2` (base a639252). That branch stays unmerged; the rehearsal lane takes it later.

**Ruling of the main loop:** two networks in one group are supported, not forbidden: all three sender checks of B1 go in.

## Steps
1. **0023, in `<DEV>`'s source.** B1 (three sender checks), S1 (no ASSERT when full: forget the sender, return), S3 (a minimum size per record type in `Put`, answer -3; the review lists the sizes), nit 1 (`lazpy_net_state(NULL)` answers without writing). S2 is cured by B1's first check. Everything that changes stock code acts only when `LazpyNet::Enabled()`. No serialized type changes, no new export.
   Check each fix against the code yourself. If a proposed fix is wrong or incomplete, do the right thing and say so in the report. One known question: a joiner must still accept its first node map and the host's answer while it is connecting (B1's checks must not refuse a join).
2. **Small build** (`cmake --build`, 1 to 2 minutes; `small.sh` shows it), under the Mac lock: `sh tools/maclock.sh wait fix 3000` / `release fix`. Lane P uses the lock too. Never start a build with less than 25 % free memory (`memory_pressure -Q`) or 20 GB of free disk. The Mac is loaded by other projects' work: leave their processes alone, and judge time limits accordingly.
3. **Live rows,** with the test app `testapp-uds` (build it in your worktree with `DEVKITPRO=/opt/devkitpro DEVKITARM=/opt/devkitpro/devkitARM`) and the driver:
   | # | Behaviour | Input | Pass |
   |---|---|---|---|
   | F1 | two networks in one group stay apart | four copies: A hosts, B joins A; C hosts, D joins C, all in one group, 600 frames | each joiner has its own host's counters only, 2 nodes each, `bad` 0, `missing` 0. On the old core (`<W2>/azahar_lazpy_libretro.dylib`) the same row is red |
   | F2 | two joiners for the last seat | host with 2 seats, B and C connect in the same step | the host lives, one joins, the other gets the app's timeout or refusal. Red on the old core |
   | F3 | a short record is refused | `lazpy_net_put` with each type one byte under its minimum, and at its minimum | -3, and the core lives; at the minimum not -3 |
   | F4 | nothing old moved | the lane's rows R1, R4 (rejoin 60 frames or less after the eject), R5 (three copies), R7, R8 | as in the W2 report |
   If the app cannot pick its host, its channel or its seat count, add the smallest `role.txt` option for it (the app's source is `testapp-uds/`; keep its default behaviour the same, byte for byte in `g_uds`) and list it in the report: W5b uses it.
4. **0021.** Do not edit it on your branch and do not touch `<MAIN>/core/patches`. Write the fixed patch to `<OUT>/0021-lazpy-camera.patch` (S4: first line of the lambda; also bound the capture against an out-of-memory exception only if it is one line). Prove: 0000 to 0022 and 0025 of main with your 0021 in place apply on a clean copy with `patch -p1 --fuzz 0`, and `cam.cpp` compiles as an object (compile command from `<MAIN>/runs/p16/devcore-a`'s `compile_commands.json` or its build log, run on a copy, output in `<OUT>`). Do not rebuild or write in `devcore-a`: lane P loads its core. The full build comes in the rehearsal; say that S4 is not proven live.
5. **The patch.** Regenerate `core/patches/0023-lazpy-net.patch` with `mkpatch.sh`'s way: 0 rejects, 0 fuzz alone and with 0025, same as the tree. Commit on your branch, exact paths, identity `Guy Shtainer <293649481+GuyShtainer@users.noreply.github.com>`, trailer `Co-Authored-By: Claude Code <noreply@anthropic.com>`. Leave `<DEV>` built with the final source, and copy the core to `<OUT>/azahar_lazpy_libretro.dylib`.

Not yours: 0022, 0025, host C code, Python layer, export lists, docs outside your report. No push, no merge, no agents, no `git stash`, no PC. Stop only processes you started. Clean your throwaway copies of the source tree.

## Hand-back
Report to `/tmp/libazahar-py-p16-fix-report.md` (public repo: `<MAIN>` for the home path, no hardware addresses except made-up ones starting 02:4C:5A, no other project names): each finding with what was changed and where, the rows with their numbers on the old and the new core, new app options, what is not proven, sha256 of the core and of both patches.
Reply in about 15 lines. If about 100 calls are not enough, commit what is green and report what is left.
