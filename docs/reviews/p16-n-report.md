# Lane N (laz-1640 step 1) report
Verdict: DONE. Branch p16-n, tip ca11c9d (on b95c58c). Commit has only python/libazahar/nfc.py and tests/python/test_nfc_tag.py.
Gate: `32 passed in 0.28s` (nice -n 10 /usr/local/bin/python3 -m pytest -q -m "not slow" tests/python/test_nfc_tag.py). First run: 32 passed in 14.44s.
`git show --stat HEAD`: two files only. `git diff b95c58c | grep -ci amiibo` = 0. No home path in the diff.
Plant (uid3 with 0x89 in generator only): RED, 3 failed, 29 passed (test_check_accepts_made_tag, test_other_serial_other_uid_still_passes, plus one more). Removed with git checkout; clean tree.
Layout checked against nfc_types.h NTAG215File (0x21C) rows: all offsets match the brief; field sizes sum to 540 (asserted at import).
Unproven: no emulator has read this tag yet (lane C2 does). The checker rules are our reading of the header, not run against the emulator's own check.
Note: the check at amiibo_crypto.cpp is on the converted form; I took the brief's plain layout table as given.
Wire in python/libazahar/__init__.py:
  from .nfc import make_test_tag, check_tag, NfcState
  __all__ += "make_test_tag", "check_tag", "NfcState"  (nfc.py also exports STATE_NAMES, TAG_SIZE)
storage rows (path, owner, made, frees_when):
  .claude/worktrees/p16-n	lane N	2026-12-22	lane N merged
  /tmp/libazahar-py-p16-n-report.md	lane N	2026-12-22	lane N merged
