# p12-live report (laz-1113 / laz-1114 L4)
Branch p12-live (worktree .claude/worktrees/p12-live), 3 commits on 8874bd0: d47323c (feature + docs + fake tests), de58c68 (protocol 5 in older protocol tests, slow live gate), storage rows commit.
Anchors confirmed (live.py ~1063, holder ~502/520, recipe argv, proto LIVE_PROTOCOL) - no contradiction.

## Changes
- live.py: start(stereo=, mic=), CLI `live start --stereo --mic FILE`; mic copied to session folder `mic.wav`; session.json keys stereo/mic; `_check_mic`; after ready, a holder whose ready.json protocol < 5 gets the restart message; do()/shot() on a session whose session.json has stereo/mic with protocol < 5 gets it too; plain output and --embed handle `right`.
- _live_holder.py: passes stereo/mic to the emulator; shots renamed `...-right.png`, shot reply key `right` (only when stereo); status reply shows `stereo` and `mic`; recipe header `# stereo: on`, `# mic: PATH`.
- _live_recipe.py: replay argv adds --stereo and --mic. _live_proto.py: LIVE_PROTOCOL 5. errors.py: newest_shots groups `_right`.
- docs/USING.md (verbs line, protocol number paragraph, new 'start --stereo and --mic (protocol 5)' paragraph, live.start signature).
- tests: tests/python/test_p12_live.py (11 fast), tests/python/test_p12_live_live.py (slow gate; separate file because the fake-holder `cli` fixture and the real-core one share a name), fakeemu.py (stereo/mic, 3-path shot), protocol asserts 4 -> 5 in test_p11_live2a(_live), test_p11_live2b_live, test_p11_live_steps.
- Not touched: docs/HOST-API.md (names no protocol 4).

## Gate (word for word)
- fast: `920 passed, 17 skipped, 176 deselected, 27 warnings in 220.93s (0:03:40)` (runs/p12/live/fast-final.log). An earlier run had 3 test_parent_death failures under load plus 2 stale protocol asserts (fixed); parent_death passes alone (15 passed, 7 skipped), so load-flaky, not ours.
- live gate (Mac lock taken and released, one short run): `p12 L4 right: live 537fe272...8785b7 replay 537fe272...8785b7`, `p12 L4 mic rows: live 12 replay 12 common 12`, `1 passed in 4.15s` (runs/p12/live/live-gate.log). Session started with --stereo --mic (ramp WAV deleted after start), recipe replay via `run`, compared right PNG sha256 and `mic f= off= first= last= n=` log rows.

## Planted faults (fake-holder tests, test_p12_live.py)
A right key dropped in holder: RED (2 failed). B replay drops --mic: RED (1). C replay drops --stereo: RED (1). D protocol-4 session not told to restart: RED (2). E old holder at start not told: RED (1). F LIVE_PROTOCOL stays 4: RED (7). Live: replay drops --mic: RED (1 failed, at the argv check; it never reached the row compare).

## Unproven / notes
- The mic-rows RED in the live test fails on the argv assertion, not on differing rows; the rows would differ without a feed but that path was not exercised.
- Mac only; PC/Windows not run. Both flags with `--state` not tested. Stereo refuses touch steps (inherited).
- Restart check at start() only fires with wait=True (ready.json read); --no-wait relies on the do/shot check.
- Untracked symlink `dl` in the worktree (not committed; vendor/build-core symlinks are ignored).
