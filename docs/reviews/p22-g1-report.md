# laz-2200 lane G1: the GDB server (branch p22-g1)

## Steps (banked as they land)
1. framing, `_gdb_wire.py` (U5): `2 passed in 0.56s`. Fault "`}` not undone": RED `tests/python/test_p22_gdb.py:25: AssertionError` / `1 failed, 1 passed in 0.48s`; undone `2 passed in 0.18s`.
2. session not resuming (b808bf44), 3. continue (f4be1a5f), 4. stepping (e1c35e4b): no rows yet at those commits (import check only); U6 came with step 5 and closes them.
5. socket, Poll, ends, U6 + U7 (9da7603d): `19 passed in 1.19s` (first run of the new rows: `2 failed, 17 passed in 0.99s`, both the test's own helper unpacking `("step", tid)`).
6. GdbServer itself refuses a callback and a wireless group (e150bbb1): `19 passed in 0.72s`; no row of its own.

## Commits (branch p22-g1, on b9236121)
097941b9, b808bf44, f4be1a5f, e1c35e4b, 9da7603d, e150bbb1
Files: python/libazahar/_gdb.py (~717 lines), _gdb_wire.py (116), tests/python/test_p22_gdb.py (575), tests/data/gdb-next.txt (184).
Trailer is "Claude Opus 5.6" as the task asked; the harness names Sonnet 5.6 for this session. Amend if that is wrong.

## Planted faults (each on the committed tree, then `git checkout` of _gdb.py, then green)
| fault | result | green again |
|---|---|---|
| `}` not undone (U5) | RED `1 failed, 1 passed` (test_p22_gdb.py:25) | `2 passed in 0.18s` |
| `Z0` answered empty | RED `15 failed, 4 passed in 1.56s` (:332 :353 :390 :419 :436 :452) | `19 passed in 1.53s` |
| apply at each packet | RED `2 failed, 17 passed in 1.21s` (recorded session :341, full list :397) | `19 passed in 0.71s` |
| no DEL after a code write | RED `1 failed, 18 passed in 0.88s` (:362) | `19 passed in 0.69s` |
| report the thread switch | RED `1 failed, 18 passed in 0.85s` (:411) | `19 passed in 0.67s` |
| step without the tid check | RED `1 failed, 18 passed in 0.68s` (:424, core 0 after a core-1 stop) | `19 passed in 0.70s` |
| listener looked at only while stopped | RED `1 failed, 18 passed in 3.78s` (second client: TimeoutError) | `19 passed in 0.87s` |
| clean up with `clear()` | RED `12 failed, 7 passed in 0.98s` (:341 :362 :396, U7 :574 x9) | `19 passed in 0.64s` |
None survived.

Run: `PYTHONPATH=$PWD/python:$PWD/tests/python nice -n 10 python3 -m pytest -q -rs -m "not slow" tests/python/test_p22_gdb.py`; the file takes 0.6 to 1.5 s.
docs_check: PASS. status_check --strict-handoff: OK. map_check: OK.

## Where the code differs from the brief or plan
- Fake run follows the real loop (p20 `_split.py`), not the brief's short form: run_started first; part_done for all cutters; at_cut only for a cutter whose due is this frame, and none after guest_exited/guest_error; the run also ends when the frames are done.
- A `vCont;r` range ends on a breakpoint in GDB's wanted set or the user's, not on any entry of emu.breakpoints: one of ours that GDB has removed but that is not yet applied would otherwise end it.
- The breakpoint difference is also applied before a temporary-breakpoint run (it is a run), not only at `c`.
- A breakpoint or watch stop in the same part as a 0x03 is reported as itself; a 0x03 beats a hook's stop_run.
- Code written with no resume after it is cleared (DEL 0) at cleanup.
- Not supported: `c<addr>`; `G` and `p` get the empty reply. `s` steps the `Hc` thread.

## Unproven
- No boot, no real GDB, no real core (V1 to V3 are G2's). Windows not run.
- No row (brief: listed rows only): HostTimeout/HostCrashed -> X09; KeyboardInterrupt cleanup; a hook that raises; the interpreter (Z0 -> E01); the app-pid filter when the ELF is missing or changed; the Poll distance doubling; the 64-slot-full step; M, P, vKill variants beyond the rows; "no_client"; refusal in a callback or group.
- Known edge, untested: the user adds, during a session, an odd address equal to one GDB owns: removing ours would DEL the one core entry.

## Text for USING
    with emu.gdb_server() as server:
        print("target remote 127.0.0.1:%d" % server.port)
        why = server.serve()        # blocks, in this thread, until the GDB session is over
- Listens on 127.0.0.1 only and has no password: while it is open, any program on this computer can connect and read and change the guest.
- One GDB at a time; a second one is told the server is busy. `serve(wait=seconds)` returns "no_client" if nobody came; else "detached", "killed", "vanished", "exited" or "crashed". It can be called again; between calls nobody answers.
- Hooks run while the guest runs: `on_frame` with `press()` plays while GDB is connected.
- Boot with `Emulator(exact_watch=True)` for `watch`; without it the stop comes a few instructions late.
- Ctrl-C in GDB is seen within about 0.3 s. `kill` ends the session, not the emulator. Detach removes GDB's breakpoints and watchpoints; yours stay, and stop the guest with a plain stop.
- At most 64 breakpoints and 16 watchpoints, yours and GDB's together. Thread numbers are hex on the wire. Needs the lazpy core with debugging; with the interpreter, breakpoints are refused.

## For the wiring (main session)
- emulator.py: `def gdb_server(self, port=0)`: `from ._gdb import GdbServer; return GdbServer(self, port)`. The callback and group refusals are inside GdbServer. It also needs `_code_map()` (returns Code or None; only `.section(".text")` is used; ArgumentError from it is tolerated).
- __init__.py: export GdbServer (`from ._gdb import GdbServer`).
- Phase 21: `serve` and `rewind` must refuse each other (one line each; not in my code).
- docs/storage/in-use.tsv may want a row for this report in /tmp. runs/p22/g1/ was not used.
- Skip lists for the Windows run: the file uses only sockets and threads (no signals); not tried on Windows.
