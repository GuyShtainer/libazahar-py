# laz-1600: phase 16 facts, before the plan (one lane per section; read the common part and your section only)

Rules: `docs/map/rules.md` first (privacy, licences, downloads). Commands: `docs/map/runners.md`. User docs: `docs/USING.md`.
Azahar source, already on disk: `dl/azahar-src/build-src/azahar-unified-source-2126.2/` (call it AZ). Check whether our patches are
applied there; our patch series is `core/patches/`. Host: `host/`. Python: `python/libazahar/`. The core runs as a libretro core.
The main checkout is READ-ONLY for you unless your section names a worktree. Never commit on main, never push. Never kill another
session's processes. No window ever opens. Never use WSL on the PC. Never load a key file or a game dump.
Mark each fact: measured / read in source (file:line) / inference. Say what you did not check. No plan: facts, options and their cost.
Report to `/tmp/libazahar-py-p16-<lane>-report.md`, then reply in about 15 lines: the answer, facts that decide the design, the path.
A source copy, download or scratch goes in the session scratch folder the dispatch names; delete it when done.

## sd (worktree .claude/worktrees/p16-sd, branch p16-sd): no new SD file after a state restore
Item: `docs/status/lazpy/1-in-progress/530-new-sd-file-after-restore.md`.
1. Make the smallest guest app that proves it: a copy of `testapp-probe/` or `testapp-tone/`, or a new mode in one of them (do not change
   `testapp/`, its hash is pinned). On button A it opens a NEW file to read and shows and logs the bytes and the Result code; on B it
   creates a NEW file and writes it; on X it does both through a freshly opened SDMC archive. Test both `fopen` and `FSUSER_OpenFile`.
2. Run with core lazpy.4: from boot (control), after `Emulator(state=...)` with a seed, after `load_state`, after `load_state_bytes` (or the
   in-memory name), each with and without the SD folder being replaced. Mac first under the Mac lock, then the PC under the PC lock. Write a
   table: route x open kind -> result code, and what lands on the host disk.
3. If it fails: find the cause in AZ (`core/hle/service/fs`, `core/file_sys`, serialization of the archive manager) and in our restore order
   (`replace_sd`). Name the line. Prove the cause by an experiment, not only by reading. If it does NOT fail: say what differed in the old
   report's case (PC, v1.4.0, core lazpy.3, a guest file opened with fopen in append mode) and try that case.
4. Do not build a fix in the core. A fix on the Python or host side of under 30 lines may be tried in the lane, committed, and reported.

## au (worktree .claude/worktrees/p16-au, branch p16-au): audio capture on macOS
Item: `docs/status/lazpy/1-in-progress/1610-audio-capture-macos.md`.
1. Find out what "not tested on macOS" rests on (`STATUS.md`, `docs/USING.md` section 12b, `tests/python/test_audio_live.py`, `testapp-tone/`).
2. Run the audio live tests on the Mac under the Mac lock, with the project's core. Then check content: the tone's frequency within 1%, both
   channels, the sample count against guest time (rate x frames / 59.83), silence before the tone, two equal runs give equal samples, no gap
   where two batches join, and the live route (`do --audio`).
3. Say what audio needs that a homebrew app may lack on macOS (DSP firmware file, HLE or LLE setting).
4. Fix what fails outside the core, with a test that goes red without the fix; commit in the lane. Correct the docs line.

## cam: camera
AZ `core/frontend/camera`, `core/hle/service/cam`, `citra_qt/camera` (still image), the libretro front end. Answer: which camera factories a
libretro build registers; which settings choose camera name, config and flip; whether libretro has a camera path today; formats (YUV422,
RGB565), sizes, both outer cameras and the inner one; when a frame is delivered (timing, so runs repeat exactly); what a state save keeps;
what the smallest core patch is, with file:line, against a host-only route. How a test app reads the camera with libctru (a sketch), and what
the devkitPro 3ds-examples camera example would show. How changing the picture during a run could work.

## nfc: NFC tags
AZ `core/hle/service/nfc`, the front end calls that load and remove a tag. Answer: which service calls are real and which are stubs in
this version; which file formats it takes (encrypted, plain, bare NTAG215); exactly which keys, from which file, each path needs, and what works
with NO key file (our patches 0007 and 0008 remove key loading); how the front end puts a tag on and takes it off, and on which thread;
timing against frames; what a state save keeps; write-back to the file. What a libctru app sees (`nfc` in libctru, the 3ds-examples nfc example):
which of its calls succeed with a synthetic tag we make ourselves. The smallest core patch, with file:line.

## lin: Linux
Read item 500's Linux notes (`docs/status/lazpy/1-in-progress/500-phase-5-user-asks.md:37` on), `.github/workflows/*.yml`, `tools/build-core*`,
`host/` (Makefile, `_WIN32` and Apple branches), `python/libazahar` (`sys.platform` branches). Answer: is the old `port-linux` branch or its
commits still in this repo, and what would it take to reuse them; every place that assumes macOS or Windows, with file:line; what the core
needs to build on ubuntu-24.04 x86-64 (AZ's own CI recipe for Linux libretro, compiler, packages, time, disk); running it with no GPU
(lavapipe, how test-windows-live does it); expected line count; what a GitHub-only proof can and cannot show, since we have no Linux
machine. Then the choice: build from source only, or a release file as well.
