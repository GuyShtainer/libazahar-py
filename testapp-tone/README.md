libazahar-py tone test app: a small 3DS homebrew (`build/testapp-tone.3dsx`) that plays a stereo sine through the
system sound library from guest frame 60: 440 Hz at amplitude 12000 on the left, 660 Hz at amplitude 6000 on the right
(different on each side, so a swapped or duplicated channel shows). It logs once a second to `sdmc:/tone/log.txt`.
Licence: GPLv3 or later (our own code; nothing copied from the devkitPro examples).
Build: built and tested with devkitARM r67.1 (`DEVKITPRO=/c/devkitPro-r67.1` on the PC):
`PATH=/c/devkitPro-r67.1/devkitARM/bin:/c/devkitPro-r67.1/tools/bin:$PATH DEVKITPRO=/c/devkitPro-r67.1 DEVKITARM=/c/devkitPro-r67.1/devkitARM make -C testapp-tone`
(output `../build/testapp-tone.3dsx`). Any devkitARM works, but the tested binary came from r67.1.
The app's audio library looks for a component file on the SD card; the tests seed a made-up one
(`tests/python/dsp_component.py`), which Azahar's high-level DSP ignores apart from logging its hash.
`test_no_component_file_gives_silence` in `tests/python/test_audio_live.py` shows what happens without it. Driven by
`tests/python/test_audio_live.py`.
With the line `voices=2` in `sdmc:/tone/control.txt`, channel 1 also plays 880 Hz at amplitude 4000 on both sides from
the same frame (60), and at guest frame 150 channel 0's volume goes from 1.0 to 0.5 (its 440 Hz and 660 Hz halve),
once; the log then has the line `frame=150 voices=2 volume=0.5`. Without the file the sound and the log are unchanged.

## More lines of `control.txt`

One key per line, at most 63 characters; unknown and wrong lines are ignored. Without these the app is as above.
A and B are the app's own frames, counted from 0; B is not included.

Memory (the app then also keeps its own figures in the global `g_mem`, stored last in each frame):

- `leak=heap,BYTES`: from frame 120, every 60 frames, one `malloc` of BYTES that is never freed.
- `leak=linear,BYTES`: the same with `linearAlloc`.
- `cache=BYTES,N`: from frame 120, every 60 frames, one `malloc` of BYTES, N times in all.
- `pieces=N`: once at the start, 2N `malloc`s of 32 bytes, then every second one freed.
- `hold=linear,BYTES`: once at the start, one `linearAlloc` of BYTES.
- `hold=vram,BYTES`: once at the start, one `vramAlloc` of BYTES.

Sound. With any of these lines channel 0 has three wave buffers of 547 samples in place of four of 4,096, its volume is
2.0 and the samples are written at half; `voices=2` is then ignored. Without a `sound=` line the sound is the chord.

- `sound=chord`: three sines on each side, different on left and right.
- `sound=short`: square notes of 60 ms, cut off hard, with 200 ms of rest (440 Hz left, 660 Hz right).
- `silent=A,B`: the buffers filled in frames A to B are exact zeros.
- `loud=A,B`: the buffers filled in frames A to B are written four times as high, so that the emulator cuts them.
- `late=A,MS`: from frame A nothing is queued for MS milliseconds (at most 60,000).

Each fault writes one line to the log, `fault=NAME sample=N length=M`, where N counts samples from the first buffer
queued. `silent` and `loud` write theirs when the span has ended. For `late`, N is where the queued buffers end and M
is the whole pause in samples; the silence heard is shorter by what was still queued (at most three buffers).
