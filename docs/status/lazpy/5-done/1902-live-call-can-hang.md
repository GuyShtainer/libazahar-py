---
id: laz-1902
title: lazpy
order: 1902
kind: step
parent: laz-1900
page: Stop a live command from waiting forever when its session has died
hours: -
---
# A live call can wait forever for a session that has died

## What it is
Without `--timeout`, a client of a live session waits for its reply with no limit. Seen once on 2026-12-24: the session's process was gone, no end of file came,
and the client had been blocked for about 13 minutes when it was ended by hand. A script that drives a session would hang the same way.

## Exit gate
A client whose session process dies while it waits for the reply ends with the "crashed" exit code (13) within a few seconds, on macOS and Windows; one unit test with the
fake holder shows it, red without the fix.

## Evidence
- 2026-12-24 20:59 the fix started as the first job of phase 20 lane L5: sonnet, ac8950c9d7e48331b.
- 2026-12-24 21:20 fixed on `p20` (lane L5): with no time limit the client checks that the session holder lives; exit 13 for a dead holder, 14 when it left an end record. The macOS hang itself was never reproduced. Closes when `p20` is merged into main.
- 2026-12-24 22:43 closed: `p20` is merged into main (acaf7732). Not known still: why macOS gave no end of file.

## Pointers
- Code: `python/libazahar/live.py:600-613` (`_exchange`: `conn.recv_bytes()` when `timeout` is None).
- Test that hung: `tests/python/test_live_recipe.py:65`, with `tests/python/fakeholder.py`.

## Lessons and notes
- Seen in lane D's run (macOS, load 27 to 88), after 201 passed tests. The client (pid 15379) sat in `os.read` under `multiprocessing/connection.py:412`; its unix socket still had a peer address, but
  no process that `lsof` shows held it, and the holder (pid 22995) no longer existed. Stack: `runs/p19/live-hang-sample.txt` (not in git).
- Not known: why macOS gave no end of file (guess: the holder ended while the connection still waited to be accepted), and how often it happens. Not reproduced yet.
- Likely fix: with no timeout, poll in short steps and check that the session's process is alive between them. Phase 20's lane L5 owns `live.py`, so do it there or after it.
