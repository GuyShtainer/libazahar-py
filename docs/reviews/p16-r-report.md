# Phase 16 as-built review of libazahar-py

Repo `<MAIN>`. Range `<A>` = 5cfb22f to `<B>` = d13ee44 (main when I started, 2026-12-22 20:32). Main has moved on since by
two handoff commits only. Core judged: Mac lazpy.5, sha256 35053e45..., built from 87cd326 with `clean=yes` (hash checked).
I ran no emulator, no build and nothing on the PC. "Proven" below means a small script on the project's own fake
emulators, or a gate log I read. "Read only" means from the code.

## Verdict: SHIP WITH CHANGES

- No blocker found. **No finding needs a core rebuild.** S1 and S2 are small Python fixes.
- "Ship" holds for the Mac. Nothing of this phase has run on Windows with lazpy.5, so the Windows rows (S3) must pass before
  a release says Windows. STATUS already says the Windows run is pending.

## Findings

### Should fix

**S1. Ctrl-C while a link closes leaves emulators running, and a second `close()` does nothing.** Proven (fakes).
- Where: `python/libazahar/wireless.py:457-470`. `_closed = True` is set first. Then come `_threads.shutdown()`, which is
  outside the `try`, and the loop `for emu in emus: emu.close()`.
- Input A: `with Wireless.open(app, [a, b])`, Ctrl-C while copy a is closing. Result: a closed, b not closed; `link.close()`
  again returns at once and b still runs and holds its slot. This is the likely one, because closing takes time.
- Input B: Ctrl-C inside `shutdown`. Result: both copies open, wireless still on, both still "in a Wireless group". Their own
  `run` then says "link.close() first", which does nothing. This window is short, because the threads are idle by then.
- The workers end when the script ends, so it hurts long scripts and notebooks. That is why it is not a blocker.
- Same shape in `open()`, line 278: when a copy fails to boot and one `close()` is interrupted, the others and the slots stay.
  Proven: 1 of the 2 opened copies stayed open and 1 of 3 slots stayed taken.
- Fix: move `shutdown` into the `try`; close every copy even when one close raises, then raise the first error; set `_closed`
  last, so that a second `close()` finishes the job. Use the same helper in `open()`.

**S2. `run --nfc-out F` with an F that cannot be written loses the tag, the `--save` state and the printed result.** Proven
(fake emulator, F an existing folder).
- Where: `python/libazahar/_cli.py:462` checks only the parent folder. `_save_tag` (line 246) then raises inside `_run_once`,
  before `--save` runs (line 396), and the emulator closes.
- Seen: exit code 13, `IsADirectoryError`, `save_state` never called, no `result` in the JSON. A read-only file takes the same
  path (read only).
- Nothing the user already had is damaged, but a long run's output is gone. `live nfc NAME remove --out F` does this right: the
  bytes are still in the reply.
- Fix: refuse a folder or an unwritable file before the boot; and on a write error go on to the save, print the result, and
  report the error with a non-zero exit code.

**S3. Runs still owed**: the tables "Still owed on the PC" and "Still owed on the Mac" below, one finding for all.

### Nits

- N1. `_picture_in.py:128` catches only `OSError`: a path with a NUL character gives a raw `ValueError`. Read only.
- N2. USING 12g does not say that Ctrl-C in `link.run` loses the packet list of that call for the caller (the link itself loses
  none). Read only.
- N3. `_slots.acquire_many`: a group can wait until `LAZ_SLOT_TIMEOUT` while single scripts keep taking the freed slots. USING
  says only that `Wireless.open` cannot deadlock, which is right. One sentence is enough. Read only.
- N4. USING line 1132 (`LAZ_ANY_CORE`) still lists our core as lazpy.1 and lazpy.2 only. It is older than this phase, but wrong
  for a phase that needs lazpy.5.
- N5. The comment in `lazpy_rebase.h` (patch 0025) says the part after the marker is "never text from the guest". For the plugin
  loader path it can be. The code is safe; correct the comment at the next core build, not for its own sake.
- N6. CI (`macos-live.yml:52`, `test-windows-live.yml:80`) lists `p16_core` as an optional input. That is right today. Once a
  release carries lazpy.5 it must come off that list, or the live camera, tag and wireless rows skip with a green result. Put it on the
  release checklist, with the USING sentence "No release has that core yet".
- N7. `release_check.py:913` asks the Windows notices for the amiitool credit only, not bimg or glslang. `mknotices.py` should
  add them by its own scan. Check it when the Windows notices exist. Read only.
- N8. USING 12e says a 2048x2048 photo takes "about 15 seconds". The 14.9 s was the worst case (random picture, slowest filter);
  the lane's report says real files are faster. Say "up to about 15 seconds on our Mac".
- N9. Patch 0022 replaces random filler bytes in the tag code with zeros. Lane c2 says no run is behind that, because the test
  app writes the whole area. The delete and format paths are not run either. Say so in the notes.

## Still owed on the PC

| Run | What it must show |
|---|---|
| Windows core lazpy.5 build | builds from the frozen patches; the script's count of 21 `lazpy_*` names passes; hash recorded; Windows notices made |
| Symbol and key gate | 25 `retro_*` plus the same 21 names, no key data |
| Old states | states of releases v1.0.0, v1.4.0, v1.5.0 and a lazpy.4 state load and run (USING says so for every system) |
| State paths S1 to S4 | new files go to the new folder, the saver's folder unchanged, with `\` and drive letters |
| Core gate `gate_p16_c`, 13 rows | camera and tag rows pass; write date 2000-01-01 |
| Camera and tag live tests | same rows as the Mac's 20 passed, none skipped for a missing core or app |
| Wireless live, `-k "n1_n9 or n2a or n2b or n6"` | linked, 0 missing, 0 bad; equal runs equal. N3, N15, N16, N17 skip on Windows by design |
| N9, the Windows branch (**has never run**) | no socket in either worker; its control sees a TCP and a UDP socket. Then one planted red (a UDP socket in the worker). Check that PowerShell's "nothing found" error is told apart from a real failure |
| End to end 33 to 40 | all PASS and equal to the golden file, or a stated reason why a value differs per system |
| Live sessions, protocol 8 | `--camera`, `--camera-at`, `nfc --out` with a drive letter and with a space; recipe replay equal |
| Host C tests for events and wireless | I saw targets for them only on the Mac side of the Makefile; add them on Windows, or say that the live rows are the only cover |

## Still owed on the Mac

- G1 again on a quiet machine: `t_state` 3.50 s and 2.74 s against 2.5 s at load 32. The other G1 rows pass.
- The full suite (G6): the three fast parts passed on d13ee44 (434, 444 and 525 passed); the slow part was still running.
- Checks 39 and 40 on lazpy.4: not run. Not needed, since that core has no wireless exports.

## Claims

| Claim | Evidence | Verdict |
|---|---|---|
| "No internet socket is opened for it: packets move between the copies through your Python process." | `nwm_uds.cpp` `SendPacket` returns after `LazpyNet::Queue` when wireless is on; every wireless send goes through it. The network library is started only by the Qt, room and Android programs, never by the libretro core. N9 on the Mac (`g/g5c.log`, `runs/p16/w6/n9n3.log`): none in either worker, and its control sees a TCP and a UDP socket | **confirmed as written** (run on the Mac only; N9 looks once, at frame 450) |
| "An app that uses internet sockets itself still opens real ones" | from the code | true, keep it |
| Pictures "arrive with pixels untouched" at the same size | T1, 400x240 random picture, checksum equal | proven, Mac |
| Inner camera "mirrored by default" | T3, both settings | proven, Mac; an emulator fact |
| "Equal runs give equal packets" (fresh `open`; same folders or same state) | N2a, N2b, check 39 | proven, Mac |
| The "no" row (copies opened by hand on fresh folders) | N2b shows different console ids; no run compares packets | reason proven, the difference itself read only |
| "How a client learns that the host left follows libctru's documentation. It is not checked on a console" | text in USING | said as asked |
| Old states load, "lazpy.3 and .4 included" | three release fixtures, S1 to S4, and the OLD row, all passed | proven, Mac; Windows owed |
| A state names neither the tag file nor its folder; the user's file is never written | T18, check 37, T8 | proven, Mac |
| "Packets are never dropped silently" over the limits | C tests and fast tests; N10's live row shows no overflow | proven in parts, not end to end |
| Joiner linked at frame 97, 106, 118 for step 1, 4, 10 | `p16-w5b-report.md:43`, rehearsal core; 97 again on the built core (`n9n3.log`) | supported; 106 and 118 not repeated |
| Pair speed 0.5 to 0.7 | the early trial; date, load and "not of this release" are in the text | labelled honestly |
| 2048x2048 in 15 s | `p16-g-report.md` | worst case, see N8 |
| "Works on Windows" | not claimed: STATUS says "Mac only" and "pending" | right |

## The four plants that survived at first

The new tests are good enough for all four.
- Event one frame late: the new T4 test puts items on frames 1 to 8, compares with split runs, and asserts that the frames cross
  a capture.
- W2 (a): N4 now demands that the ejected copy sees it within 60 frames.
- W5b, first: N14 asserts that the cut step really contains a data packet of the host, then 0 missing.
- W5b, second: N3 sends to node 3 after it left and checks the code `C90113FA` and a gap of 0 or 1 frame.

Skipped check 18: covered by the hand-written code of S1. Fine.

## Attack 10: the fault to plant per row

**T rows**

| Row | Fault |
|---|---|
| T1 | swap red and blue, or shift by one row |
| T2 | crop from the left instead of the centre; swap U and V |
| T3 | swap two lenses; ignore the mirror setting |
| T4 | apply an event one frame late |
| T5 | do not schedule the capture again after a load. For its `host.log` line: hand over a picture of the wrong size (asserted only in `gate_p16_c`, not in the live test) |
| T6 | read PNG filter 4 as filter 2 (planted by lane G: red) |
| T7 | ignore a tag placed while searching |
| T8 | write to the user's file; do not raise the counter |
| T9 | take the date from the machine's clock (the test demands 2000-01-01, so two equally wrong runs still fail) |
| T10 | take the tag off after 3 s, as the stock core does; keep it over a reset |
| T11 | drop the size check, then the layout check |
| T12 | write one wrong check byte in the made-up tag |
| T13 | skip the frame-order check of the event list |
| T14 | leave `camera-at` lines out of the recipe |
| T15 | skip the protocol check |
| T16 | `run.c:494` always gives 0 |
| T17 | count 0.6 GB per copy again, not 0.9 |
| T18 | store the file name in the state |

**S and N rows**

| Row | Fault |
|---|---|
| S1 to S3 | remove the rebase in one of the ten places |
| S4 | leave one path in the state unlisted |
| N1 | router delivers nothing to copy 1 |
| N2a, N2b | do not fix the console ids; sort packets by arrival |
| N3 | keep a node in the list after it left |
| N4 | send no eject message |
| N5 | wrong receiver for one address |
| N6 | swallow the worker's death |
| N7, N12 | allow a save while linked. The live test never loads a saved state; check 40 loads one saved after `close()` |
| N8 | set one wireless field even when off (it compares lazpy.4 with lazpy.5, so it can fail) |
| N9 | open a UDP socket in the worker |
| N10 | drop silently at 513 packets: only the C and fast tests can go red |
| N11 | take the slots one by one |
| N13 | open the outbox for the other wireless service |
| N14 | drop the packets of a cut step |
| N15 | join id=1 to the network of host id=2 and the other way round: **I think this one survives**, because both pairs still look right (the test's own comment says the bytes cannot tell them apart). Sending both joiners to one host would go red |
| N16 | let a third copy into a network with two seats |
| N17 | do not pass the clients' packets on to the spectator (red on the core before that fix, see `p16-fix2-report.md`) |

**End to end**

| Check | Fault |
|---|---|
| 33 | as T1 |
| 34 | as T4 |
| 35 | as T7 and T8 |
| 36 | as T10 |
| 37 | as T18 |
| 38 | wrong bytes in `--out` |
| 39 | drop a packet (done: red, "missing 8") |
| 40 | allow the linked save |

**Error paths with no test that I found:** `live nfc remove --out` when the write itself fails; S1 and S2 above.

`test_p16_rebase_path.py` may skip when there is no C++ compiler. That is fine in CI, but it must not skip on the Mac.

## Checked and found sound

- **Core patches** 0021, 0022, 0023, 0025: no serialized type changed in a way an old state notices; pictures change only between
  frames; packet lengths and node counts are checked; ten places follow the new folder and the mods folder is a documented exception.
- **Host**: event list checked whole before anything runs and dropped after every batch, load, reset and close; packet buffers
  bounded, the core's own count included; PNG size limited before unpacking; tags exactly 540 bytes.
- **Wireless**: packet order does not depend on threads; inputs and packets survive a cut step; no copy of the link can be saved,
  loaded or reset; slots all or nothing, and free again after a failed boot.
- **Live**: old holder with new client gives a restart message; a refused change leaves no line in the recipe; paths with colons and
  spaces parse right. What a load or a reset does to a tag is in USING, section 10.
- **Gates and lists**: the same 21 names in every list I compared; `release_check.py` expects lazpy.5 and names a lazpy.4 zip as the
  wrong one; `build.inputs` has the freeze commit and `clean=yes`; NOTICES has all six new source files and the three credits.
- **Legal conditions**: GPLv2+ headers on the five new core files and "Modified by" lines on the changed source files
  (`CMakeLists.txt` has none in 0021 and 0022, but 0023 adds one to it); no tag, state, core or app file tracked; the brand name once in
  USING and once in README; the key wording cut from the tag report; both page titles changed; no written-out hardware address
  except made-up ones in the push-check tests.

## Not reached

- A debug `step` over a frame boundary inside a link: fast tests only, no live row.
- The two-thread questions of the camera and the outbox: argued from the code, no thread checker run.
- The bodies of all fast wireless tests and of the C tests: I read part of them, and the rest by name.
- `core-win64.yml` and the Windows build script were read, not run.
- The Linux lane: out of scope.
