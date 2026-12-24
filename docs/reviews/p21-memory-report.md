# p21 step 0: is all guest memory equal after a load and a replay? (Mac, 2026-12-24)

**V1a can use the strict rule: every block of every memory domain equal (no exclusions), plus both pictures, frame count and the app's log rows.**

One boot of build/testapp.3dsx (draw=3d, cheatword=1), worktree p20 code and host, our core. 11 domains, 136,404,992 bytes.
Each case: save_state (k=0), first pass of 60 frames (A held 20-40, touch 30-35), then load + the same 60 frames in one run, twice.

| Case | First pass | Replays equal to first pass | Replay 1 = replay 2 | What differs |
|---|---|---|---|---|
| plain | one run | yes, both | yes | nothing |
| break_cheat | breakpoint on record_fmt_cheat: 1 whole frame, stop with the frame open, then run on | yes, both | yes | nothing |
| break_hid | breakpoint on hidScanInput: stop in frame 1, frame open, then run on | yes, both | yes | nothing |
| cut7 | 9 runs of 7 frames (last 4) | yes, both; a replay also cut in 7s too | yes | nothing |
| plant (control) | byte at 0x00124000 (g_cheat_word) flipped before the note | no, as intended | - | image 0x00124000, 1 byte, g_cheat_word+0x0, 4d / b2 |

No difference found, so there is nothing to classify as clock, counter, buffer or app data. Plan risk 2 (a stop shifting the run): not seen.

## Not checked
- A breakpoint stop after the input starts (both stops came in the first two frames of the stretch). A watchpoint, step() or thread-switch stop.
- A write, a freeze, circle pad, camera, NFC, stereo, microphone, reset; a stretch longer than 60 frames; a load in a new process or a new boot.
- Sound samples (the dsp domains' memory was equal), CPU registers, and what only the host side holds (GPU surfaces not written back to guest VRAM, the core's HLE service state). Memory not mapped into the app's process is not readable.
- A heavier app or a real game; Windows; more than one repeat of the whole boot. The Mac was loaded (load 43 at start).

## Files (main checkout, not in git)
runs/p21/step0/{memeq.py, result.json, run.log, host.log, rc}; the work folder (states, SD) was deleted by the script.
No tracked file changed. Still to do by the main loop: rows in docs/storage/in-use.tsv for runs/p21 and this report (rule 10).
The Mac lock was taken as p21m and is released.
