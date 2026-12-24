# p25 lane F (C host, ABI 12): report

Branch p25-f, worktree .claude/worktrees/p25-f, clean. Base 7c71241f. Real build/ folder made in the worktree. Not pushed.

## Commits
- 0b021674 host: the pure part of the system controls (ranges, row decoding, code range, texts)   [H1]
- e87ed5b9 host: ABI 12, the system controls bound per part, kept values sent again, --help, encrypted-file sentence   [H2]
- f27e914b host: a load drains with lazpy_drain where the core has it   [H3]
- e7af0e70 host: a guest write into the app's code drops the translated code   [H4]

## MAIN MUST APPLY: /tmp/libazahar-py-p25-f-outside.patch
Five files the brief did not list, so they are NOT committed. `git apply` it on p25-f or at the join.
- host/libazhost.exports: +16 azh_* names. Without it the dylib does not export the new calls.
- python/libazahar/_host.py: 16 prototypes (lane G needs them; no lane's file list has _host.py).
- tests/test_version.c: lazpy.6 is now accepted (pins.h). WITHOUT THE PATCH `make test-version` IS RED:
  `FAIL azh_version_ok("2126.2-lazpy.6", 0) != 0`
- tests/host/test_abi11.c: 40 -> 56 exports.
- tests/python/test_raw_state.py: ABI 11 -> 12 (red at the tip without it; I did not run it).
Verified with the patch applied, then reverted: make ok, `test-version ok`, all six test lines below green,
56 _azh_ symbols in the dylib, `python load ok: abi 12 prototypes 55` (_host.load of the built dylib, no boot).

## Test lines at the tip (without the patch)
make check: rc 0, no "warning:" line (check-obinary: ok 13 open() sites). make: rc 0.
    test-host: 309675 checks, 0 failed
    test-savedrain: 7 checks, 0 failed
    test-guestbind: 63 checks, 0 failed
    test-netbind: 65 checks, 0 failed
    test-netrun: 80 checks, 0 failed
    test-controls: 13 checks, 0 failed
make test-version: RED (above), green with the patch.
tools/docs_check.py: PASS lines. tools/status_check.py --strict-handoff: OK.
`build/azhost --help` and `-h`: usage on stdout, rc 0.

## Faults by hand (all RED, undone, green again)
1. Level 6 accepted (azh__battery_ok):
   `FAIL number range: battery level 6 (calls: battery_set(6,-1,-1);, ...)` ; `test-controls: 13 checks, 3 failed`
2. Row decoding off by one word (buffer_addr = words[21]):
   `FAIL voice words 18..23` ; `test-host: 309675 checks, 1 failed`
3. No re-send (early return in azh__controls_reapply):
   `FAIL exactly those two calls are sent again (calls: , ...)` ; `test-controls: 13 checks, 1 failed`
4. Range test always no (azh__range_hit ends `&& 0`):
   `FAIL .3dsx: a write across its start` (+ end, + both .cxi) ; `test-host: 309675 checks, 4 failed`

## Planting the H6 fault for the live run (L1, test_l1_code_write)
In host/controlsev.c, azh__range_hit: change the return to
    return len > 0u && addr < end && (uint64_t)addr + len > start && 0;
then `make`, run the row (expect the old code still to run, so red), `git checkout host/controlsev.c`, `make`.

## Lane G (Python) must know
- Calls (azhost.h): azh_lid_set(open) / lid_get() -> 1|0; battery_set(level,charging,adapter; -1 = leave) /
  battery_get(int32[3]); power_press; voice_mask(u32); voice_table(u32*, row_words, rows) -> rows written;
  tex_watch(on); tex_list(u32*, row_words, rows, u32 *dropped) -> rows; read_phys(addr, u8*, len); slider(-1..100);
  steps(total, per_hour; -1 = core's own); cycles(u64*); cheat_count() -> n; cheat_get(i, u8 *name, max, int32 *on);
  cheat_set(i, on). Count calls return >= 0, errors are negative AZH codes. Row words: voice 40, texture 16.
- Errors: AZH_E_NEEDS_LAZPY_CORE "azh_<call> needs core lazpy.6". AZH_E_ARG: a bad value or size (host), the
  core's -3, read_phys outside a region. AZH_E_ORDER: not booted; core -1 / -4 / -5 / -6; all power_press
  refusals (also its -3 "the lid is closed"); tex_list while not watching (host check); read_phys with a frame open.
- A bad cheat index is AZH_E_ARG, so check against cheat_count() to raise IndexError. cheat_set takes 0..4095.
- A load whose drain says -5: AZH_E_SAVESTATE "the guest is stopped: run on first".
- Kept and sent again after load/reset: battery fields, slider, steps, mask, cheat switches, watch.
  slider(-1) and steps(-1,-1) forget the kept value. Lid and POWER are never re-sent.

## For the core lanes (the host's typedefs, host/controls.c)
Every lazpy_ export is read as returning int (tex_frame and drain too); lid_get returns 1/0; battery_get fills
int[3]. Parts bound all-or-none, one per core patch: {lid_set, lid_get, battery_set, battery_get}, {power_press},
{voice_mask, voice_table}, {tex_watch, tex_frame, tex_list, read_phys}, {drain}, {slider}, {steps}, {cycles},
{cheat_count, cheat_get, cheat_set}. A half part = the core is refused. lazpy_break is looked up again for code
writes (dbg.c untouched).

## Choices made that the brief did not spell out
- tex_frame before retro_run: run.c is not in the list, so controls.c wraps azh_g.core.run while watching and
  skips tex_frame on the continuation of a stopped frame.
- The encrypted sentence is chosen by the word "decrypted" (the core's two boot messages differ; one has no
  "encrypted").
- The two row decoders (azh__voice_decode, azh__tex_decode) are built and tested as asked, but no shipping code
  calls them: rows go to Python raw.
- tests/host/test_abi11.c: "abi == 11" became ">= 11". test_savedrain.c and test_netbind.c got a one-line
  azh__controls_drain stub. Makefile: besides TEST_SRC, the ctlcore-* rules, the test-controls program that uses
  them, and its test-host / clean entries, in all three halves.

## Unproven
- No test runs the run wrapper (tex_frame each frame), the three azh__controls_reapply() call sites in api.c
  (fault 3 is inside reapply, so dropping a call site would stay green: live L1/L2 must cover it), a bound
  lazpy_drain (test_raw_state_live.py), the break call after azh_write, reading a real app's header at boot, or
  boot_game's encrypted-text call site. No emulator was booted.
- Linux and Windows: the new Makefile rules and controls.c there are not built.
- tests/python not run. Storage rows for this report, the patch and build/ are not added.
