# laz-1620 spike: do copies link over local wireless when packets are handed over between frames? (Sonnet, Mac)

Rules: `docs/map/rules.md`. Worktree `.claude/worktrees/p16-ws`, branch `p16-ws`; commit there, never push. Never `git stash`. The main
checkout is read-only except the dev tree and `runs/p16/ws/` below. Design: `docs/reviews/p16-wl-report.md`; read sections 1, 2, 3, 8 and 11.
This is THROWAWAY code: it answers one question. No polish, no Windows, no live route, no docs, no savestate work.

**Question:** does a libctru app get through scan, connect and data when packets are handed over between two `retro_run` calls, and are
two such runs identical?

1. **Dev core.** You own `runs/p9/devcore-mac` (main checkout) for the whole run. Its last build may hold planted faults from an older
   lane, so first make its source equal to `core/patches/0000` to `0020` and prove that by a diff. Its phase 13 use is in
   `docs/briefs/p13-f.md:151-157`. Add `core/patches/0021-lazpy-net-spike.patch` in the worktree: the outbox, `lazpy_net_enable`,
   `lazpy_net_take`, `lazpy_net_put` (section 8 of the design, without the Download Play gate). Build incrementally there, `-j 4`, nice 10,
   in the background. Never touch the main checkout's `build-core/`.
2. **App.** `testapp-uds/` in the worktree, modelled on `testapp-probe/` and libctru's `uds` calls (headers under /opt/devkitpro/libctru; no
   copied example code). Role from an SD file: the host makes a network, the client scans, connects, and both send a counter each frame
   and log frame, status and bytes received to the SD card and the screen.
3. **Driver.** A script that runs two workers of the host binary or `Emulator`, one step = N frames in both, then packets out, sorted by
   (frame, copy index, order sent), then in. A small host change in the worktree is fine. Fresh folders, a fixed generated MAC per copy.
4. **Pass:** at N=1 and at N=4 both sides log the other's counters for at least 100 packets, and two runs of each give the same packet
   log, screens and app memory (hash them). Prove the check can fail: with the net switched off, no peer is found.
   **Fail:** connect timeout, hang, or two logs that differ. Then find out why; try the design's VBlank fallback once. If that fails too, stop.
5. Record: frames per second of a pair in step against one copy alone, the frame at which each stage (beacon seen, connected, first data)
   is reached, and how many frames a save would have to drain (k) while connected. Say what the real patch must do differently.

Emulator runs and core builds under the Mac lock: `sh tools/maclock.sh wait ws 3000`, `release ws`; hold it only while running, other lanes
wait for it. Read the header for `LAZ_CORE` and set it to the dev dylib by its absolute path. Emulator state stays in `runs/p16/ws/`. Never open a window. Stop only processes you started.
Report `/tmp/libazahar-py-p16-ws-report.md` (under 80 lines); hand back in about 15 lines: pass or fail per point, numbers, commit, what the plan must change.
