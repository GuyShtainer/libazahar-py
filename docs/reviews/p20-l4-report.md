# p20 L4: profile and thumbnail (steps 4.1 to 4.3, row U11)
Worktree .claude/worktrees/p20-l4, branch p20-l4. Commits:
1dfb9a8b birthday in the config file (4.1); 5df8668a username=, birthday= (4.2); b056e6b1 save_state(thumbnail=True) (4.3)

## Row U11 (tests/python/test_p20_profile.py): "6 passed in 0.40s"
Planted faults, each seen RED, undone, green again:
- 4.1 write at the row's offset value: RED "1 failed, 5 passed in 0.19s" (test_a_birthday_is_patched_between_two_first_boots_and_given_back); undone "6 passed in 0.36s"
- 4.2 birthday left out of the second-boot condition: RED "1 failed, 5 passed in 0.55s" (same test); undone "6 passed in 0.46s"
- 4.3 picture taken after the save: RED "1 failed, 5 passed in 0.34s" (test_the_thumbnail_is_taken_before_the_save_and_holds_both_screens); undone "6 passed in 0.50s"

## Old fast tests (all files naming emulator/_cfg/images/results, -m "not slow"; no emulator boot)
"1 failed, 1277 passed, 7 skipped, 202 deselected, 32 warnings in 537.86s (0:08:57)", log runs/p20/l4/fast.log (load was about 70).

### OPEN: the one failure needs a line outside L4's files (not committed)
tests/python/test_cli.py::test_run_json_success_keys: the CLI's `run --json --save` builds "saved" from every SaveInfo field, so it now has
"thumbnail": null. The plan says the CLI stays as it is until phase 26, so fix python/libazahar/_cli.py (the `body = {...}` of `--json`, near line 506):
    "saved": to_jsonable(saved) and {k: v for k, v in to_jsonable(saved).items() if k != "thumbnail"},
(or a clearer two lines). Tried in the worktree, then reverted: test_cli.py "69 passed, 3 skipped". `_cli.py` is also L5's file (`_holder_pid`), so apply at the merge.
The other way (keep the new key and update the test) is a CLI change. Live sessions build their own reply and are unaffected.

## Gates
docs_check.py rc=0; status_check.py --strict-handoff OK. No push, nothing on main, no agents, no emulator.

## Unproven
- No real core: that the core's config has block 0xA0001 where expected and keeps the birthday across the second boot (row V2, lane LV).
- The thumbnail on real screens (the plan cuts the live row); nothing on Windows.

## Choices made inside the plan
- The thumbnail is written to <path>.png.tmp before the save and renamed after it: a failed save leaves an older .png as it was.
- A rename that fails after a good save raises StateError("the state is saved, but cannot write ...").
- A .png target that is a folder is refused before anything runs.

## Text for the docs (main session)
- USING 14a / Emulator docstring (class docstring not edited): `username=` is the console's name, the same field as `keyboard_text` (1 to 10
  characters); passing both is an ArgumentError. `birthday=(month, day)` sets the console's birthday, a real date (29 February is fine).
  Neither works with `state=`. A fresh workdir boots twice for either; a later open without them puts the original back.
- USING 10: `save_state(path, thumbnail=True)` also writes both screens, as they are just before the save, to `<path>.png` (400x480, bottom
  screen centred). `SaveInfo.thumbnail` is that path, else None. If the picture fails nothing is saved. A save without it leaves an older
  .png alone. It takes a new raw picture, so arrays still held from `screens()` change.

## Housekeeping
runs/p20/l4/ (fast.log) and this file need their rows in docs/storage/in-use.tsv.
