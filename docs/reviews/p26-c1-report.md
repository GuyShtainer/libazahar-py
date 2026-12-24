# p26 lane C1 report (branch p26-c1, 2026-12-24 23:20)
## Commits
bf9f9add p26 C1: live protocol 9, the start flags --username --birthday --patch --mods
e45f3d92 p26 C1: set pairs, run --set/--record/--username/--birthday/--patch/--mods, save_dir in --json
## Test lines, word for word
- test_p26_settings.py + test_p26_live_verbs.py: 30 passed in 6.79s
- test_live_recipe.py test_live_cli.py test_p16_live.py test_run_replay_flags.py: 53 passed in 62.43s (0:01:02)
- docs_check: exit 0, 8 PASS, 0 FAIL; status_check: OK: 148 status files, 786 ledger rows each claimed once, entry file and page current
## Planted faults (each undone; then 30 passed)
1. applied one frame late ("at <= frame + 1" -> "at <= frame"): RED "FAILED tests/python/test_p26_settings.py::test_u5_each_key_does_its_call_at_its_frame", "1 failed, 29 passed"
2. pairs checked one by one: RED test_u5_a_bad_second_pair_applies_nothing[1:cheat:nope=on], [5:cheat:#1=on], [5:freeze:0x100000=off], [5:freeze:nope=00], "4 failed, 26 passed"
3. protocol left at 8: RED test_u7_the_start_flags_reach_the_emulator and test_u8_an_older_client_on_a_new_session, "2 failed, 28 passed"
## Findings
- Plan section 2 "Protocol 9" says a new start flag on a protocol 8 session gives exit code 13. The code gives 2 (ArgumentError), as for every earlier protocol (test_p16_live asserts 2). Left at 2; the test asserts 2. The plan line needs a correction, or a decision to change the code.
- A refused start leaves the session listed as ended:stopped (existing behaviour).
## Unproven
- No boot. That cheats are listed right after boot, before the first frame (check() relies on it), and that --set / --record work on the real core: lane V.
- run's --record, the four boot flags and save_dir: no committed test (not in U5); checked once by a throwaway script on a FakeEmu subclass (arguments arrive, recording stopped, save_dir in --json). Same for the "already applied: ..." text.
- --record stop after a failing run rests on Recording's context manager.
- --patch / --mods in a session: proven as arguments only, as the plan says.
## For C2
- _settings.parse / check / apply_all / text are ready; a set reply's refusal text comes from apply_all.
- session.json has username, birthday [m, d], patch (copy patch.bin), mods, mods_sha256 (_live_proto.folder_digest). The recipe writes none of them yet; --set is not in the recipe either.
## Text for the docs
- run --set FRAME:KEY=VALUE (repeatable): batch frame FRAME is the first to see the value. Keys: lid=open|closed, battery=0..5, charging=on|off, adapter=on|off, power=press, slider=0..1, steps=TOTAL[/PER_HOUR], mute=0,3|none (the whole mask), cheat:NAME=on|off (cheat:#N = index N), freeze:TARGET=HEX|off (1 to 64 bytes in memory order), textures=on|off. A pair is cut at its last '='. All pairs are checked before the first is applied.
- run and live start: --username NAME, --birthday MM-DD, --patch FILE ("Applies the patch to a copy. Use it on an app you built or are allowed to change."), --mods DIR (replaced files).
- run --record FILE; run --json has save_dir (null without one). Live protocol 9.
## For main at merge
- docs/map: add _settings.py and the two test files if the map lists them. docs/storage/in-use.tsv: a row for /tmp/libazahar-py-p26-c1-report.md.
