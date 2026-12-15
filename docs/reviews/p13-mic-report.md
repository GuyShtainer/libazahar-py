# p13 mic: why 158 and not 545 (desk check, read-only)
MAIN = /Users/<user>/VSCodeProjects/3ds-toolkit/projects/libazahar-py ; RUN = MAIN/runs/p13/c1/e2e-good-mic/mic-a/sys/Azahar/sdmc/testapp/log.txt

## Verdict
The guest DOES receive ~546 samples/frame. 158.01 is an artifact of the test's slope formula: the guest buffer wraps.

## (1) Cause (measured)
- Test app buffer: LAZ_MIC_BUF=0x30000 (testapp/source/main.c:27), looped (main.c:81), data area micGetSampleDataSize() = 196604 bytes = 98302 PCM16 samples. The core wraps the offset at that size (mic_u.cpp WriteSamples, offset reset `offset >= sample_buffer_size && looped_buffer`).
- RUN rows (every 10 frames, measured): f=20 off=12564, f=30 26524, f=40 39088 ... f=170 184690, f=180 195614, f=190 off=8844 (WRAPPED), ... f=290 118094. n saturates at 98298 (f=190..250) then FALLS (92998, 87536, 82074, 76611) because the 200000-sample WAV (ramp_wav, tests/p11_e2e.py:386) ends at 4.17 s ~ frame 249 and zeros then overwrite the buffer.
- tests/p11_e2e.py:423 slope = (off_last - off_first)/2/span with no unwrap: (118094-39088)/2/250 = 158.01. Exactly the reported number. Same for n: (76611-20241)/250 = 225.48 (n saturated and then dropped). So the 158/225 are wrap/saturation artifacts. (measured + arithmetic)
- Steady growth in the same log, before the wrap: f=60 off=64514 -> f=170 off=184690 = 120176 bytes/2/110 frames = 546.25 samples/frame. Per-10-frame deltas are 10924-10932 bytes = 546.2-546.6 samples/frame. (measured)
- Not the cause (read): the host. host/mic.c:azh__mic_due = floor(frames*48000*4481136/268111856) = 802.2 samples@48k per retro_run (:12-13,:19-30); PollMicrophone (libretro_input.cpp:~196 read_mic, buffer 1024 at :75) takes up to 1024 >= 802, so the cap is not hit; ring 4096 (:41) is enough; mic service writes every 15 samples (mic_u.cpp:66-67). Resample 48k->32728 ratio 0.6818 (libretro_input.cpp Read()): 802.2*0.6818 = 547.0. The app uses PCM16 signed @32730 (main.c:81) and the offset/2 conversion is right (2 bytes/sample), so no byte/sample or encoding error.
- Why 87 before 0018 (read+measured): read of 128 per frame -> 128*0.6818 = 87.3 samples/frame. That total (87*250 = 21.8k) never wrapped, so the old number was real. The 0018 fix did work; its measurement then wrapped.

## (2) Is 545 right? (read + arithmetic)
Yes, to rounding. retro_run rate = 268111856/4481136 = 59.826 fps; 32728.498 Hz / 59.826 = 547.06 samples/frame; measured steady 546.25. 545 +-3 (542-548) contains both. Exit line 8 (phase-13.md:106) is fine as a number, but it says "averaged over 600 frames", impossible with a 98302-sample looped buffer (wraps at ~180 frames) and a 200000-sample WAV (ends at frame ~249).
Minor: the first rows are a start-up burst (f20->30 = 698/frame, f30->40 = 628/frame; ring-buffer catch-up after the 10 warm-up frames, libretro_input.cpp warmup_frames=10), so a window starting at f=40 reads high; start at f>=60.
Also a one-row loss at the wrap (f=180->190 delta 9834 bytes vs ~10930 normal, ~1 frame of data; inference: loop wrap in WriteSamples drops/boundary), so do not cross it.

## (3) Smallest change: the TEST, lane = test (tests/p11_e2e.py check 10 + exit line text). No core or host change.
- mic_verdict (p11_e2e.py:419-427): take rows with MIC_STEADY_FROM=60 and f <= 170 (before the first wrap at ~f=185 and before the WAV ends), or unwrap offsets (add 196604 whenever off decreases) and stop before f=250. Expect MIC_PER_FRAME_V4 = (542.0, 548.0) from the measured 546.25. Lower-bound check of old behaviour: lazpy.3 keeps (86,88), RED (read back to 128) = 87.00 still fails the new range.
- The n slope: use the same window; n_per_frame = ~545.6 (n=non-zero; 5 of every ~10928 samples zero) -> range (540, 548). Drop MIC_N_PER_FRAME_V4 (215-236) and MIC_PER_FRAME_V4 (150-166) which encode the artifact (p11_e2e.py:44-45) and must go or the gate certifies a wrong number.
- Plan line: phase-13.md:106 -> "545 +-3 samples per frame (guest 32728 Hz) over frames 60-170 (before the 98302-sample buffer wraps)". D7 itself needs no change.
- Optional alternative (bigger): test app buffer larger than 0x30000 or MIC_FRAMES<=170 with a 600-frame claim still impossible; not recommended.
- Also update docs/reviews/p13-c1-report.md:35 ("cause not found") and the c1 PASS line (:14).
Claims: wrap/offset numbers measured (RUN); 802.2/547.06 arithmetic from code constants (read); the wrap-row loss and the start-up burst cause are inference.
