# Phase 25 lane B: lid, battery, POWER, sleep. Verdict: DONE (no build, no boot)

Branch p25-b (worktree .claude/worktrees/p25-b), tree clean, not pushed:
- 9a4da7c4 core/patches/0027-lazpy-lid-battery.patch
- a17e6016 core/patches/0028-lazpy-power.patch
- 1b1a6b6c core/patches/0040-lazpy-sleep.patch, tests/host/lazpy_sleep_rule_test.cpp

## Exports to add at the join (5; 0040 adds none)
0027: lazpy_lid_set, lazpy_lid_get, lazpy_battery_set, lazpy_battery_get
0028: lazpy_power_press

## Proof (word for word)
- `lazpy sleep rule: all checks passed` (H5; c++ -std=c++20 -Wall -Wextra -Werror), rc=0
- apply at `patch -p1 --forward --batch --fuzz 0` on fresh copies of A's source: each of the three alone rc=0; all three
  in name order rc=0, `tree equals b`, no .rej
- `-fsyntax-only` with A's flags, LAZPY_FAULTS 0 and 1, on system.cpp, power.cpp, sleep.cpp, ptm.cpp, apt.cpp,
  applet_manager.cpp, ptm_u.cpp: `bad: 0` (again on the freshly patched tree).
  A's flags end in `-w`, so those runs cannot warn. Re-run of my three new files without it (-Wall -Wextra
  -Wno-unused-parameter): the only warnings are from boost/config and core/hle/result.h.
- `PASS exports: the .def of the patch series exports the 21 names of core/EXPORTS`
- `status_check: OK: 148 status files, 742 ledger rows each claimed once, entry file and page current`
- `map_check: OK: 160 files read, 26 top-level entries and 38 scripts covered, generated lists current`
- docs_check: PASS lines, no failure shown (last: `PASS images`)

## Planted fault, H5 (ACCEPT with the lid open sends SleepAccepted: `!lid_open &&` dropped, on a copy of the header)
RED:
    FAIL accept with the lid open: got 5, want 0
    FAIL order 1: last message: got 5, want 6
    FAIL order 1: nothing waits: got 5, want 0
    lazpy sleep rule: 3 checks failed
GREEN again: `lazpy sleep rule: all checks passed`
Order 1 has the program read the wake-up before its late ACCEPT arrives. With the wake-up still unread the slot is busy
and that fault cannot be seen, so the harsher order is the one tested.

## Core fault switches (compiled both ways, NOT run: lane I)
battery (GetBatteryLevel always 5) -> test_l1_battery; accept (ACCEPT ignored) -> test_l1_sleep;
allow (command 4 ignored) -> test_l2_allow_again; power (no OrderToClose after the click) -> L3.

## For main: the Makefile rule for H5 (not added; `make test-host` does not run the test without it)
AZ_SRC is the unpacked, patched source (holds src/):

    test-sleep-rule: tests/host/lazpy_sleep_rule_test.cpp
    	@mkdir -p build
    	c++ -std=c++20 -Wall -Wextra -Werror -I"$(AZ_SRC)/src/citra_libretro/lazpy" $< -o build/lazpy-sleep-rule
    	build/lazpy-sleep-rule

## Choices and differences from the brief (none contradicts the code)
- sleep_rule.h includes "hooks.h" for SleepEvent (hooks.h adds only <cstdint> and declarations), so it is not strictly
  "only <cstdint>".
- AppletUtility command 4 carries no applet id, so "only for the Application's id" holds for the two replies only.
- lazpy_lid_set refuses anything but 0 and 1 with -3.
- "No real HOME Menu" is asked through the public GetAttribute(HomeMenu): IsRegistered() says yes with the HOME option.
- ptm.h: two inline accessors in Interface. ptm.cpp: only the three getters from :31 to :67, one helper and one
  include above common/archives.h. Lane E's draft edits neither spot (read-only look at runs/p25/e).
- battery_is_charging stays a member (serialize uses it); no getter reads it now.
- 0028 and 0040 declare lazpy_lid_get (0027) extern "C": they apply alone but link only with 0027.

## Stays unproven
- No link and no run: the exports, the two static hook installs, the PTM service lookup, every live row (L1 to L3).
- HOME's wait is outside the pure function; H5's order 3 models it in the test (a press waits for an empty slot).
  In the core it runs lazpy_lid_get() (takes the recursive HLE lock) inside the APT button timing event: not run.
- A HOME button released before the lid opens is lost: it waits only while held. That follows the brief's
  "do not update last_home_button_state".

## Text for the docs
System controls: `close_lid()` / `open_lid()` set the flag the program reads and send the sleep messages; frames go on,
where a console would stop. `set_battery` writes the shared page, which PTM reads, so both agree and a save state holds
it. `press_power()` with `home=True` gives a click, then the order to close; without it the order only. A HOME press
while the lid is closed is delivered at the opening only if the button is still held.

## Leftovers
runs/p25/b/ holds only four small scripts (edit.py, mkpatch.py, syn.py, synw.py); the source copies are deleted.
No docs/storage row for this /tmp report, no status or hours row: main session.
