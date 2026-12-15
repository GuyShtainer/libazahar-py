# libazahar-py phase 12 as-built review (R, laz-1200)

Reviewer: opus, read-only, 2026-12-16. Main at afbb87d. Brief: docs/briefs/p12-R.md.

## Verdict: SHIP WITH CHANGES

No blockers. The host ABI 9 code (crop allow-list, right-eye refusal paths, mic feed, pacing, leak accounting) is
correct as far as I traced it end to end. Python, CLI and live protocol 5 do what the plan says, with one plan
deviation (no sha256 on the recipe's mic key). The real defects are in the docs that ship (one wrong claim about
`right_eye()`, one stale sentence, missing section 20 rows) and in the WAV reader's peak memory. Four should-fix, eight nits.

## Scope note (read first)

The brief says "phase 12 = everything after 0694015". That misses L0 and L2: both merged before phase 11 closed
(9e417be L0, f92a79c L2 with host/mic.c, host/mic_cb.c, tests/host/test_mic.c, tests/mic_gate.c, the testapp hooks and
the golden re-record 054df5f). I reviewed `55ec57f..HEAD` (from the phase 12 item commit), which covers them.

## Exit gates checked

- Gate 6 (core unchanged): **holds.** `git diff --stat 55ec57f..HEAD -- core/` is empty, and `git log 55ec57f..HEAD -- core/`
  has no commits.
- Gate 4 (golden): **holds as intended.** 054df5f changes two lines of tests/data/p11-golden.json: the start line gains
  `hooks=` (the planned new field, L0 commit 3) and `f=1`'s `s=` moves. The reason is in the commit message and in
  test_p11_golden.py:33-36. The gate wording "only s= may differ" leaves out `hooks=`, so that is wording drift, not a
  defect. tests/data/p12-golden.json equals p11-golden.json key for key.
- Gate 7 (ABI refusal both ways): **holds.** `_abi.py:250-251` refuses any `layout.abi != 9`. test_abi.py:44-48 pins
  older hosts 4/5/6/8. An ABI 8 Python refuses an ABI 9 host through its own `!=` check. test_abi9.c pins the exports
  and constants. Live protocol is 5 (`_live_proto.py:19`).
- Gate 3 (skips): no new load-gated test in any phase 12 file. The phase 11 load skips remain at
  test_raw_state_live.py:76 and test_reset_live.py:100; per the brief they are D3's job. One hidden skip is filed
  below (N2).
- Fast tests run here: test_p12_mic_py 29, test_p12_stereo_py 14, test_p12_live 11, test_p12_e2e_cli 21,
  test_p12_app 20, test_abi 12. All passed, 0 skipped.
- E2E check 10: **yes, it compares guest rows.** It parses the test app's own `mic f= off= first= last= n=` rows from
  the guest SD log (`p11_e2e.py:69-73`, `:400-404`) and requires the two runs to be equal row for row as dicts
  (`:427-429`), after the slope checks. The planted shifted ramp (`LAZ_E2E_PLANT_RED`) changes `first`/`last`, so it
  fails. Rows that do not parse are dropped in both runs; a mismatch in the drops shows up as a row-count difference.

## Findings

### S1 should-fix (verified): USING 9 says the opposite of what `right_eye()` does to earlier `screens()` arrays
- docs/USING.md:489-490: "`right_eye()` returns ... a copy (an earlier `screens()` array does not change)".
- The code does change them:
  - `screens()` returns `numpy.frombuffer` views of the map (emulator.py:739-753; `_map.py:151-157` returns
    `self._view[...]` slices).
  - `right_eye()` takes a RAW RIGHT shot that the host writes into the map's top slot (run.c:211-213).
  - The method's own docstring says the truth: "arrays from an earlier screens() call then show the right eye".
  - Plan D3 has the same wrong sentence.
- Scenario: `top, _ = emu.screens(); eye = emu.right_eye(); diff(top, eye)`. `top` now holds the right eye, so the
  diff is silently zero.
- test_p12_stereo_py_live.py:52-62 copies every array, so no test pins either behaviour.
- Fix: replace the USING sentence with the docstring's wording ("an earlier `screens()` array then shows the right
  eye; `.copy()` it first"). Optionally add one live assert without `.copy()` to pin it.

### S2 should-fix (verified): USING 12c still says live sessions take no `--mic`
- docs/USING.md:701: "Live sessions do not take `--mic` yet (a later step)."
- L4 shipped `live start --mic FILE` (live.py:225, :1099), and USING 2b documents it.
- Fix: delete the line, or point it to 2b.

### S3 should-fix (verified): section 20 lacks `right_eye()`, and `shot()` there is stale
- Exit gate 1 requires a section 20 row per shipped item.
- docs/USING.md:1027 still says `shot(prefix)`: "save both screens as PNG, returns two `Path`".
- `right_eye()` appears nowhere in section 20 (grep finds it only at :489). `set_mic`/`mic_info`/`MicInfo` (:1030)
  and `Shot.right` (:1036) are there.
- Fix: add `right_eye()` (stereo only, `(240, 400, 4)` copy), and make `shot()` "two paths, three under `stereo=True`".

### S4 should-fix (verified, measured): the WAV reader decodes the whole file into Python lists
- `_wav.py:95-108` `_mono` works on the whole file:
  - 8-bit input becomes a list comprehension over every byte.
  - Stereo input is averaged with `zip(wide[0::2], wide[1::2])` into a full Python list.
- Plan D4/m5 said "resamples linearly in `array` blocks"; only `_resample` uses blocks.
- Measured on the largest legal input (87 s at 192 kHz, stereo; script in the scratchpad, pure Python, no emulator):

  | Input | File size | Peak RSS growth | Time |
  |---|---|---|---|
  | 16-bit stereo | 66.8 MB | +250 MB | 3.3 s |
  | 8-bit stereo | 33.4 MB | +450 MB | 10.2 s |

- This happens in the parent process on every `Emulator(mic=)` and every `set_mic`, and a `Pool(mic=...)` repeats it
  for each instance.
- No correctness impact; the output is deterministic.
- Fix: walk the input in blocks of about 64k frames. Decode with `array.frombytes` (8-bit: `bytes.translate`, or an
  `array('b')` built from `x ^ 0x80`, then shift), average stereo per block, and feed `_resample` block by block,
  carrying the last sample across blocks. Optionally convert once per Pool.

### N1 nit (verified): recipe `# mic:` has no sha256, and its replay path does not outlive the session
- `_live_holder.py:347` writes `# mic: <session>/mic.wav`. Plan D5 specified `# mic: FILE sha256=...`.
- The replay uses that path (`_live_recipe.py:91`). `live clean` keeps only `end.json` and `recipe-*.txt`
  (live.py:832-836), so a kept recipe's `--mic` then names a deleted file.
- There is no drift caveat like the app line's (`_live_recipe.py:105-118`).
- `cheats.txt` has the same pre-existing pattern.
- Fix: record `sha256=`, reuse the app-line caveat, and keep `mic.wav` in `_clean_one`'s keep list (or say so in USING).

### N2 nit (verified): the live protocol checks for `--stereo`/`--mic` do not fire in the case they target
- `_need_flag_protocol` (live.py:580-584) reads `session.json`. That file is written by `start()` with
  `"protocol": LIVE_PROTOCOL` (5) whenever it carries `stereo`/`mic` (live.py:281-283), so the check can never fire
  for a real session. Only a hand-made protocol 4 file with those keys triggers it (test_p12_live.py:106).
- The real hazard is a holder running older code with `wait=False`. That goes unchecked, and the shots then silently
  lack `right`.
- With `wait=True`, `start()` raises after the holder is up (live.py:294-295), leaving a running session in a slot.
- Fix: check the holder's `ready.json`/`status` protocol in `do`/`shot`, and stop the session before raising in
  `start()`.

### N3 nit (verified): the hook skip rule exists only in its unit test; one live test skips past LAZ_REQUIRE_EMULATOR
- `tests/testapp_log.py hook_skip_reason` (plan D1/M7) is called by no emulator test (grep finds only
  test_p12_app.py). A stale test app gives colour/row assertion failures instead of a named "missing hook" failure.
  That is stricter, not a hidden skip.
- test_p12_live_live.py:39-40 does a raw `pytest.skip(f"missing {app}")` when build/testapp.3dsx is absent, even
  under `LAZ_REQUIRE_EMULATOR=1`. It copies the pattern at test_live_session_live.py:96.
- Fix: route the app check through conftest's skip-or-fail helper. Optionally call `hook_skip_reason(...,
  require=REQUIRE)` from the slow p12 tests.

### N4 nit (verified): `azhost run` stereo and mic flags are literal
- host/azhost_main.c:155-157 treats a run as stereo only for the exact `--opt citra_render_3d=side-by-side-full`. A
  `--profile` that sets it gives the stereo crop but no `_right.png`, with no message.
- `--mic RAW` (:148, :567) does not add `citra_input_type=frontend`, so without that `--opt` the feed is never asked
  for, also silently. HOST-API.md:161 does say the option is needed.
- Fix: derive stereo from the host's crop mode, and log a warning when `--mic` is given without `frontend`.

### N5 nit (verified): HOST-API line anchors drifted
- HOST-API.md:18 cites `host/azhost.h` line 9; the define is at :10.
- :41 cites `azh_shot` at line 96; it is at :123. The other rows have drifted the same way.
- The ABI 9 mic rows (:55-56) cite no line.
- Part of the drift is older than phase 12. Fix: regenerate the anchors, or drop the line numbers.

### N6 nit (suspected): the run-thread assert in the mic callbacks proves less than its comment says
- mic_cb.c:18 etc. assert `azh__in_run_thread()`. That returns 1 whenever `run_active == 0` (run.c:21-24), so a
  callback between batches from another thread would pass it.
- Today this is safe: S3 measured every callback on the run thread, and the worker runs ops on one thread, so
  `azh_mic_feed` swaps (which `free` the buffer) cannot race `read_mic`.
- Fix (optional): record the worker thread at `azh_boot` and assert against it, or state the limit in the comment.

### N7 nit (verified): E2E check 9 is a lighter compare than the plan text
- Plan section 7 says "compares its three shots against S2's references".
- `stereo_verdict` (p11_e2e.py:354-366) checks sizes, eye colours and marker corners, and compares only the bottom
  pixel for pixel against factor 1. The full left/right/bottom equality with factor 1 lives in
  test_stereo_host_live.py:75.
- Acceptable. Fix: make the plan or check docstring say which is which.

### N8 nit (verified): the brief's base commit is wrong for this review (see the scope note)
- Fix: future briefs for phase 12 use 55ec57f (or 79d09dc, plan Rev 1) as the base.

## Checked and fine (no finding)
- **crop.c:** allow-list; NULL/off maps to default.
- **api.c:419-437:** an unknown `citra_render_3d` value and stereo without factor 2 are both `AZH_E_ARG` at boot, and
  the phase stays OPEN.
- **`azh_screens_check` (frame.c:135-147):** wired into `check_shots`, `azh_shot`, `azh_frame_write` and the raw shot.
  It refuses 1..7 out of range, RIGHT without stereo, and raw RIGHT mixed with other screens.
- **Raw RIGHT (run.c:211):** copies the right eye into the top slot; the map dimensions and `AZH_WATCH_AREA_OFF` do not
  move.
- **mic.c feed:**
  - Even-size and 8 MiB cap checks happen before malloc.
  - A failed swap keeps the old feed.
  - The `live` byte count balances; `test_leak_and_cap` runs 100 cycles, deterministic and never load-gated.
- **mic.c read:** past the end of the feed, `at = len` means the read gets zeros and never `buf[len]`.
- **mic.c pacing:** `due(n)` splits off the quotient first, so it is exact well past 1e8 (pinned to 1e12).
- **Cursor restarts:** boot, reset, file load and raw load (api.c:471, :502, :665, :685), plus open/state(true).
- **Teardown:** `azh__mic_close` runs after `azh_core_close`.
- **`azh_mic_feed(NULL)`:** never reaches the `%s` in the error strings.
- **File modes:** `fopen(path, "rb")` and Python `write_bytes` are binary, so Windows text mode cannot touch the feed.
- **Python options:**
  - `stereo=` clashes with the same keys in `options=` raise `ArgumentError`.
  - The stereo pairs and `MIC_OPTION` go after the profile, so they win.
- **Touch refusal under stereo:** covers `run`, `run_until`, `run_frame`, `set_input` and live `do` steps.
  `Touch.up` is allowed.
- **`set_mic`:**
  - Without `mic=` it is an `ArgumentError`.
  - A bad WAV keeps the old feed.
  - `None` gives silence.
  - The worker passes the path before `azh_boot` (_worker.py:46-48).
- **Mic feed reuse:** the `keyboard_text` second boot reuses `_mic_boot`, and `fresh_sd` does not delete `mic.raw`.
- **`Shot.right`:** added last with a default of None, so old positional constructions still work.
- **Live and errors:** the live `right` key and `--embed right_b64` work; `errors._shot_key` knows `_right`.
- **WAV parser:**
  - It handles chunk padding, EXTENSIBLE PCM and truncated data.
  - The cap check comes before decoding.
  - Integer resampling stays in int16 range (floor of `diff*frac/48000` lies between the two samples).
- **Docs claims:** USING gives cost numbers as measured on the emulator; no hardware is claimed for either feature.
  README makes no stereo or mic claims.
