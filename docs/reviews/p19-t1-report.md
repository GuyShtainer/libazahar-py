# laz-1900 phase 19, lane T1: tools/state_times.py (M1)

Commit 94ea35b9 on p19-t1 (not pushed; only tools/state_times.py). status_check --strict-handoff OK before it.
Sums at the start of each run: core 0451569ebd73, host 20596f0bf419.

## Planted fault (RED)
Command: state_times.py --plant slow --rounds 3 --scene testapp-3d (via runs/p19/mac/m1/run.sh plant), load 26.9 -> 28.5, 100 s.
  save median 3.620 <= 1 s: OVER; load median 12.711 <= 10 s: OVER; k [0]: ok
  FAIL            (exit 1)
Without the fault (the rehearsal's testapp-3d, 2 rounds, not the identical command):
  save median 0.399 <= 1 s: ok; load median 1.164 <= 10 s: ok; k [0]: ok
  PASS            (exit 0, whole run)

## Rehearsal (--rounds 2, both scenes, under quiet_run --max-wait 0; loaded, load 27.4 -> 28.5: no time counts)
Seconds, median (lowest-highest), 2 rounds
| call | testapp-3d | REAL (label real1) |
|---|---|---|
| raw save | 0.379 (0.249-0.509) | 0.913 (0.827-0.999) |
| file save | 0.399 (0.325-0.472) | 0.711 (0.701-0.721) |
| raw load | 1.164 (1.085-1.244) | 1.568 (1.412-1.723) |
| file load | 1.017 (0.994-1.039) | 1.780 (1.531-2.028) |
| run(60) after | 0.057 | 0.448 |
| bytes | about 221-222 k | about 12.55 M |
| k | 0 | 0 |
| boot to start | 1.2 | 7.3 |
| rounds | 6.3 | 11.9 |
Verdict PASS; "quiet_run: loaded". Whole command: 27 s (timed around quiet_run, lock wait excluded).

## Sizing the quiet window (inferred, not measured)
10 rounds at these times: about 30 s test app + 60 s REAL + boots, so about 2 minutes on this loaded Mac, under the
plan's 7. A scene stops after about 4 minutes of rounds (never under 6 rounds) if loads are much slower.

## Choices the plan does not spell out
- A k other than 0 is FAIL on any machine; a missed time limit on a loaded machine is LOADED; a planted one is FAIL.
- Exit codes: PASS 0, FAIL 1, LOADED 3. Without quiet_run the machine counts as loaded.
- The 4 minutes count from the first round (boot excluded). run(60) follows the last load directly, no gap.
- Median includes round 1; round 1 is also shown alone. REAL is labelled real<index of --scene>.

## Unproven
- No time counts (loaded Mac). Windows: not run.
- Not exercised: the 4-minute stop, the LOADED verdict, work-folder deletion after an error or SIGTERM
  (after the two normal runs no work folder was left).

## Files
- MAIN/runs/p19/mac/m1/: run.sh, plant.log, rehearse.log, plant/ and rehearse/ (state_times.json, host-*.log, load.tsv)

## Left for the main loop
- mkmap after the merge (new tool); a docs/storage/in-use.tsv row for this report (not my file to edit).
