# p13-s3 report (laz-1108 spike S3: HOME round trip)

VERDICT: SHIP (allowed mode does not hang; no drop rule fired), with two corrections to D5 (below).
Patch: runs/p13/s3/s3.patch (4 files, 170 lines). Driver drv.py, outputs *.out, kept log lines in runs/p13/s3/keep/.
Spike deviations: switch is env LAZPY_HOME=1 (real patch: core option citra_lazpy_home, which must be registered in the
core's option list or host azh_opts_set refuses the key); HOME injected by a spike export lazpy_s3_force (host/input.c:220 returns 0 for id 14).
Dev tree reverted from backups, touched, rebuilt once: no s3 symbol or string left in the dylib. No scratch worktree (MAIN's build/testapp.3dsx used). SD dirs deleted.

## Checks (Mac, load fine, 150 boot frames, press 8 frames, 60 frames between presses)
- home=1, option on: two presses -> `home_rejected=1 frame=151`, `frame=219` (within 3 frames each). APT state at each press and at every 16 ms tick:
  active_slot=0 (Application), delayed_parameter empty, next_parameter empty. PASS.
- home=2, option on: `suspend frame=150 / restore frame=150 / suspend frame=216 / restore frame=216`. Frame counter 150 -> 215 -> 281, then 281 -> 341 (+60 after the second press): keeps drawing. PASS.
  Each trip: Prepare -> JumpToHomeMenu logs active_slot=0 next=1 (the sent parameter), the app consumes it, the next press line shows active_slot=0 delayed=0 next=0. The state line (logged on any change) never fired after a trip, so Application/empty held for all ticks. PASS.
- option off (home=1 and home=2): no home_rejected, no suspend, no Prepare/Jump (home stays gated: no HomeMenu slot). id 14 swaps screens on both presses (swap_screen 1 then 0). PASS.
- Power button: unchanged `else if (HomeMenu registered)` branch, so stays gated by construction; not injectable here, so by code reading only.

## Anchors corrected
- applet_manager.cpp:1735 ButtonUpdateEvent, :1745-1758 the one `if`, :978-993 Prepare, :995-1043 Jump, :1059-1071 LeaveHomeMenu: confirmed (cited lines in plan right). citra_libretro.cpp L3 swap and binding: confirmed.
- NEW (hang): libctru's jump loop polls APT_IsRegistered(HomeMenu) with svcSleepThread (main thread at APT_IsRegistered apt.c:1064, found with lazpy_threads + addr2line). With no HomeMenu slot it never returns true: the allowed mode HANGS after PrepareToJumpToHomeMenu (frame counter stuck, guest all blocked). Fix used: AppletManager::IsRegistered(AppletId::HomeMenu) returns true when lazpy_home_on. With it the trip completes.
- The skip of EnsureHomeMenuLoaded in Prepare is needed (conditioned on slot not registered) and Jump's Application case with active_slot kept Application and {HomeMenu -> Application, WakeupByPause} works as in the plan.

## What lane C1 (patch 0016) must do differently
1. Add the IsRegistered(HomeMenu) -> true line (gated on the option) or allowed mode hangs. Also expect ReplySleepQuery/NotifyToWait/AppletUtility stubs in the host log (harmless).
2. Register citra_lazpy_home in the core option list; host/input.c must let id 14 through when home is on (and keep the L3 swap skipped, retro_run L3 block).
3. Power gate: keep the power branch under the old registered check; split the `if` as designed.
4. Build pitfall: a change to libretro.osx.def alone does NOT relink citra_libretro; touch a .cpp. And restoring sources with `cp -p` keeps old mtimes so make skips the rebuild: touch them after revert.
5. Log lines used (LOG_CRITICAL, shown in host.log as [error]) are spike-only; drop them.
