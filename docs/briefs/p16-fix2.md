# laz-1600: three small wireless fixes from the re-check (opus, patch 0023)

Read first: `docs/map/rules.md` (rule 5: no crash popups); the work order `docs/reviews/p16-recheck-report.md` (N1, N2, N3: input, place and smallest fix are there); `docs/reviews/p16-fix-report.md` (how 0023 was last changed, built and tested).
`<MAIN>` = the main checkout, the first path `git worktree list` prints. `<FIX>` = `<MAIN>/runs/p16/fix` (last round: `drive.py`, `solo.py`, `rows.sh`, `small.sh`, `mkpatch.sh`; the re-check's model is in `recheck/`). `<OUT>` = `<FIX>/fix2`: copy what you need there and repoint it, the worktree those scripts name is gone. `<DEV>` = `<MAIN>/runs/p9/devcore-mac` (dev tree, holds the final 0023 source and its build).
Your worktree is `.claude/worktrees/p16-fix2` on branch `p16-w2` (base 72e22c5). That branch stays unmerged; the rehearsal lane takes it later.

**Rulings of the main loop:** all three fixes go in. N2 takes the node-list broadcast, not the documentation route. Nit 1 (an oversized hand-made beacon) goes in only if a one-line size bound in `GoodData` cannot refuse a beacon the core itself makes; say which. Nits 2 and 3 stay.

## Steps
1. **Source, in `<DEV>`.** N1, N2, N3 as the report proposes; check each against the code yourself. Two questions to answer: can N2's list reach a client that is still connecting, or a spectator, and do harm there? Does N2's list and node map go out in an order in which a client never holds a count that disagrees with its map for longer than one frame? Everything acts only when `LazpyNet::Enabled()`. No serialized type changes, no new export.
2. **Test app `testapp-uds`:** the smallest `role.txt` options for a spectator joiner and for a send to one node id (with its result code shown in `g_uds` or the log). Default behaviour stays the same, byte for byte in `g_uds`. Build: `DEVKITPRO=/opt/devkitpro DEVKITARM=/opt/devkitpro/devkitARM`. List the options in the report: W5b uses them.
3. **Small build** (`cmake --build`, 1 to 2 minutes, `small.sh`) and the rows under the Mac lock: `sh tools/maclock.sh wait fix2 5400` / `release fix2`. Lane P holds the lock now: do the source, app and patch work first. No build with under 25 % free memory (`memory_pressure -Q`) or 20 GB of free disk. The Mac is loaded by other projects' work: leave their processes alone and judge time limits accordingly.
4. **Live rows.** Old core = `<FIX>/azahar_lazpy_libretro.dylib`.
   | # | Behaviour | Input | Pass |
   |---|---|---|---|
   | G1 | a spectator hears the clients | A hosts, B joins, then S joins as spectator, 600 frames | S gets A's and B's counters. Old core: only A's |
   | G2 | a client learns that another left | A hosts, B and C join, C leaves, B sends to C's node id, then to the host | B shows 2 nodes, mask 3; the result code of the send to the gone node is written down; the send to the host works. Old core: B shows 3 nodes, mask 7 |
   | G3 | impossible sizes are refused | secure data with `protocol_size` 0, 13, 14, 1492, 1493 through `lazpy_net_put` | -3, -3, taken, taken, -3; a good packet afterwards arrives. Old core: 13 is taken (do not run the overflow case on it) |
   | G4 | nothing old moved | rows F1, F2, R1, R4, R5, R7, R8 of the last round | as in its report |
5. **The patches.** Regenerate `core/patches/0023-lazpy-net.patch` with `mkpatch.sh`'s way: 0 rejects, 0 fuzz alone and with 0025. Then re-make the version for the rebuild, `<FIX>/0023-lazpy-net.on-0022.patch`, over the old one: it may differ from the branch's only in `CMakeLists.txt` and `libretro.osx.def`, and must apply with `patch -p1 --fuzz 0` on a clean tree with main's 0000 to 0022 (0021 as it is on main now) and then 0025. Commit on your branch, exact paths, identity `Guy Shtainer <293649481+GuyShtainer@users.noreply.github.com>`, trailer `Co-Authored-By: Claude Code <noreply@anthropic.com>`. Leave `<DEV>` built with the final source; copy the core to `<OUT>/azahar_lazpy_libretro.dylib`.

Not yours: every other patch, host C code, Python layer, export lists, docs outside your report. No push, no merge, no agents, no `git stash`, no PC. Never `cd` into another lane's worktree. Stop only processes you started. Remove your throwaway copies of the source tree. Keep short notes in `<OUT>/notes.md`.

## Hand-back
Report to `/tmp/libazahar-py-p16-fix2-report.md` (public repo: `<MAIN>` for the home path, no hardware addresses except made-up ones starting 02:4C:5A, no other project names): each fix with its place, the two answers of step 1, the rows on both cores, new app options, what is not proven, what USING must say about sends to a node that left, sha256 of the core and both patches.
Reply in about 15 lines. If about 80 calls are not enough, commit what is green and report what is left.
