# laz-1600: re-check of the wireless fixes in core patch 0023 (opus, read-only, short)

Why: the core review found a blocker (two networks in one group mixed), so its fix gets one second look before the one core rebuild. Look only at what changed; do not review 0023 again.
Read first: `docs/map/rules.md`; `docs/reviews/p16-rcore-report.md` (findings B1, S1, S2, S3, nit 1, S4); `docs/reviews/p16-fix-report.md` (what was done, and three cases it added).
`<MAIN>` = the main checkout, the first path `git worktree list` prints.

**What to look at**
- The change: `git diff a639252 p16-w2 -- core/patches/0023-lazpy-net.patch`. Read it in place in the patched source under `<MAIN>/runs/p9/devcore-mac` (holds exactly this version; read only), with the code around it.
- `<MAIN>/runs/p16/fix/0023-lazpy-net.on-0022.patch`: the version for the rebuild. Same code as the branch's; only the two list files differ.
- The two new lines in `core/patches/0021-lazpy-camera.patch` (the deferred capture on a camera that is gone).

You change nothing in the repo; no commit, no push, no core build, no agents, no PC. Scratch only in `<MAIN>/runs/p16/fix/recheck/`. The small model programs in `<MAIN>/runs/p16/fix/model/` hold the real function bodies with address checks: copy and extend them, that is the cheapest proof.
One live run is allowed if a finding needs it: driver `<MAIN>/runs/p16/fix/drive.py`, core `<MAIN>/runs/p16/fix/azahar_lazpy_libretro.dylib`, under `sh tools/maclock.sh wait p16-recheck 3600` and `release p16-recheck`. Follow rule 5's last sentence for any run that may crash.

## What to attack
1. **Did a sender check shut out someone legitimate?** Joining (first node map, the host's answer, a joiner that hears the map before the answer), a spectator, a third copy whose packets the host passes on, a rejoin after an eject, a host that hosts again on the same address with the same number of seats, a node that gets another id.
2. **The new node map after a node leaves.** Its order against packets in flight in the same frame: can a member drop packets of a remaining partner, or take the leaver's? Two leave in one frame. The host itself leaves. Locks: `connection_status_mutex` held while it broadcasts.
3. **The last seat.** Counts after the refused joiner: `total_nodes`, `node_map`, the next joiner once a seat frees.
4. **Record sizes in `lazpy_net_put`.** Each minimum against what the handler really reads, both ways: a legal packet refused, or a short one let through. Alignment and overflow in the size sums.
5. **Off means off.** With wireless off in the host (`LazpyNet::Enabled()` false), is every changed line without effect?

## Severity
As in `docs/briefs/p16-rcore.md`. A finding needs a concrete packet order or input and a run, a model case, or the exact path through the code. Nits: at most five.

## Hand-back
Report to `/tmp/libazahar-py-p16-recheck-report.md` (public repo later: `<MAIN>` for the home path, no hardware addresses, no other project names): verdict GO or GO AFTER FIXES; per old finding closed or open; new findings with file:line and the smallest fix; what you checked and found sound; what stays unproven.
Reply in about 12 lines: verdict, findings one line each, the report path. Hand back once, when nothing of yours still runs.
