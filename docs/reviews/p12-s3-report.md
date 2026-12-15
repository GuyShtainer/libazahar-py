# p12-s3 microphone spike (laz-1200 / laz-1114) report

## Verdict: SHIP 1114, with the rate documented (the plan's "arrive slowed but in order" case)
Drop rule, word for word, against the measures:
- Interface never asked for? It is asked (once per boot and once per state load). Not dropped.
- `read_mic` never called? Called once per frame, 128 samples each. Not dropped.
- 3 fails (wrong or corrupted samples)? No: the ramp arrives in order, steps 1 or 2 (mean 1.4712, expected 1.4666),
  one wrap 32766 -> 0 at 32768 as designed, no corruption, no gaps.
- 4 fails (a test tool must repeat)? No: two runs give byte-identical mic rows (r1.rows, r2.rows, cmp equal).
- Slowed but in order: YES. The core reads only 128 samples per retro_run (libretro_input.cpp:211-235 poll once per
  frame, read_buffer 128 at :71 area), resamples 48000 -> ~32728, so the guest gets 87 samples per frame (86 or 87),
  about 5.2 kHz of guest time against the 32.7 kHz it asked for (~6.3x slow, 545 would be needed per frame). So 1114
  ships with the rate documented and the read-size patch (needs >= ~800 per read at 48 kHz) filed for phase 13.
- Callback off the run thread: none (all on the run thread); no mutex needed for thread reasons.

Hack (commit e1dc00f on branch p12-s3, worktree .claude/worktrees/p12-s3; nothing merged): host/run.c ramp stub
(`azh__mic_hack`, sample i = i mod 32768, enabled by env LAZ_MIC_HACK), host/env.c GET_MICROPHONE_INTERFACE answers it,
host/azh_internal.h declaration. Every callback logs `MICHACK t= v= <call> run_active= on_run_thread=` to stderr
(azhost: stderr.txt; Python: <workdir>/worker.err). Test app: MAIN build/testapp.3dsx, control `mic=1`,
option `citra_input_type=frontend`, our core. Driver and logs: <MAIN>/runs/p12/s3/ (s3.py, run.sh, r1/r2/l1/m1/p2/w1).

## Measures
1. When/which thread. All 51 logged callbacks in r1 (and every call in every run) have on_run_thread=1: the
   same thread that runs retro_run. Order at boot: GET_MICROPHONE_INTERFACE(version 1) -> open_mic(rate 48000) ->
   set_mic_state(false) -> set_mic_state(true), all at host frame v=1 inside retro_run (the guest's first mic start).
   Then read_mic(128) once per frame from the 12th frame on; at shutdown (run_active=0) set_mic_state(false) +
   close_mic. get_params and get_mic_state are never called. Matches libretro_input.cpp: open :79-111 (rate 48000
   forced :99-102, idle set_mic_state(false) :111), StartSampling activates :155-181 and sets warmup_frames=10 (:179),
   PollMicrophone :211-235 called from citra_libretro.cpp:236 every retro_run. Anchors are off by one line vs plan
   (plan :80-111, :155-180, :212-234); no substantive contradiction.
   Unplanned: on every state load (file or raw) the core calls set_mic_state(false), close_mic, then
   GET_MICROPHONE_INTERFACE, open_mic, set_mic_state(false), set_mic_state(true) with run_active=0 (outside
   retro_run, same thread). host/mic.c must answer outside a batch (azh__in_run_thread returns 1 then, run.c:21-24)
   and treat a repeated GET/open as a reopen.
2. Samples per frame in the guest buffer: 86 or 87 every frame, mean 86.9977 (frames 21-450, load 48-70). Guest rows:
   174.0 bytes/frame from `off`.
3. Slope: in-chunk steps are only 1 or 2 (20148 ones, 17956 twos over 38106 samples); mean 1.4712 (expected
   1.4666; 0.3% high, from the core's resampler or the app's 32730 Hz request). Wrap 32766 -> 0 exactly once, at ramp
   32768. First samples: 0,1,2,4,5,7,8,10,11,13...
4. Two identical runs (azhost, 600 frames, loads 75 and 66): the 59 mic rows are identical (md5 9ddb59e6...,
   cmp equal). Caveat: the ramp counter is per process (a fresh process restarts at 0).
5. State: both by file (`save_state`/`load_state`) and by raw (`save_raw_state`/`load_raw_state`) in one process, and
   by azhost `--save` then `--state` in a new process: the mic reopens (calls above) and samples restart. After the
   load the guest buffer is flat for 10 frames, then 87 per frame again, write position continuing from the saved
   offset (n 12005 flat x10, then 12092, 12179, ...). Ramp values: same process continues the counter; new process
   restarts at 0 (row f=320: last=1280 instead of 6656).
6. Warm-up: first guest frame with samples is 13 (counts 0 for frames 1-12, 86 at frame 13); host first read at
   frame 12 (v=12) for a start at v=1: warmup_frames=10 skipped polls plus 1. After a state load the gap is 10 frames.

## Timings (load recorded each time; the Mac is busy)
- r1 azhost 600 frames: 2.04 s wall (294 fps), load before 75.5, after 78.6. r2: 2 s, load 65.9.
- state save 300 frames 3 s, load 62.7; state load run 300 frames 0.37 s (814 fps), load 58.7.
- Python runs: m1 2.9 s, w1 5.3 s (load 47-73). The hack adds no measurable cost (tens of microseconds per call).

## Contradictions and findings against the plan / L0
- testapp mic row field `last` is unreliable: it is s[off/2], the slot after the newest sample, so it is 0 in about
  2 of 3 rows (r1.rows, e.g. f=20 last=0 while off=1566); `first` is always 0 (ramp starts at 0). Tests should use
  `off` and `n` (or a memory read), not first/last (testapp/source/main.c:94-107; tests/testapp_log.py MIC_KEYS).
- The last 4 bytes of the app's shared mic buffer hold the write offset (libctru), so a buffer scan must stop at
  0x30000-4 (testapp main.c:97-106 uses micGetSampleDataSize, which is fine).
- Plan section 5 "expect about 87" is not a rate fault by itself: it is the slowed-rate result above (545/frame would
  be real time); the plan's drop-rule sentence for this case applies, so 1114 ships and phase 13 gets the patch.
- Boot mic buffer address in the heap was 0x800d000 for this test app build (found by ramp search).

## Cleanup
Symlinks build-core, dl, vendor removed from the worktree; test SD images and states deleted; runs/p12/s3 holds only
logs and scripts (small). Worktree left for the main loop. Mac lock released. Storage-map rows for runs/p12/s3 and the
report were not added (main checkout read-only for me).
