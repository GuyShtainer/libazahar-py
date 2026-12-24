# p27 lane T2: clone check knows the lazpy.5 core

Verdict: done, all three "Done when" gates pass. Worktree .claude/worktrees/p27-t2, branch p27-t2, two commits:
19643fad tests: a missing phase 25 app is an optional source_app input on a runner
b2fcfa52 tools: the clone check knows the kept lazpy.5 core (--old5-core, ten app files)

## Changed
- tools/clone_check.sh: --old5-core PATH (LAZ_CORE_OLD5) in every place --old4-core has; --p16-apps takes ten files (testapp-tone.elf).
- tests/python/test_clone_check.py: tenth file, test ..._ten_files_..., the old4 tests are test_kept_core_* over both options.
- macos-live.yml, test-linux.yml, test-windows-live.yml, docs/CI.md: old5_core optional.
- allowed-skips: winlive.txt and linuxlive.txt state_cores line now lazpy.5; head comments hold the workflow's list;
  renamed test names follow in all three lists (winlive/linuxlive as needed, fast.txt).
- tests/python/test_p25_live.py _app() only (own commit).

## Gates
- pytest tests/python/test_clone_check.py: 43 passed (run in the worktree before the first commit; no emulator).
- python3 -I tools/skips_check.py --self-test: 30 of 30 planted cases, rc 0.
- The three workflows load with ruby YAML.
- sh -n clean; shellcheck finding blocks: 6 before, 6 after.
- Planted fault (LAZ_CORE_OLD5 line removed from cenv): 1 failed, 42 passed:
  FAILED test_kept_core_reaches_the_clean_environment[--old5-core-LAZ_CORE_OLD5]; line restored.
- Step 6 (_app("testapp") with LAZ_P25_APPS empty):
  SKIP: needs_core: <empty>/testapp.3dsx is missing (the source-built test app: run make testapp testapp-tone (needs devkitARM)); optional here (LAZ_OPTIONAL_INPUTS names source_app)
  matches winlive.txt's *::* source_app pattern: True

## Differences from the brief
- docs/CI.md also says "five source-built probe apps" (was four), since files_app joined the list.
- --p16-apps head comment names phase 25's live rows as a user of the tone app.

## Open for the main loop
- Not run: a real clone, the live workflows, Windows and Linux.
- Add a docs/storage/in-use.tsv row for this report file (MAIN was read-only for this lane).
