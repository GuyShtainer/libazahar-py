# Phase 65: a check of an app's sound, and its free memory over time (laz-6500)
Plan by the planner (opus), 2027-01-01; **revised after its review** (`runs/p65/review-plan.md`), started 19:41 the same day. Section 12 says what became of each finding. Library only: no new core, no host change, no new live protocol.
`P/` = `python/libazahar/`, `T/` = `tests/python/`, `S/` = the core's `src/`. Code places are of `67-k2` at `6fd3407f` (core lazpy.17, ABI 20). Marks: [M] measured, [C] read in code, [I] inferred.
**[M, made-up]** = measured in plain Python on sounds or number rows made by a script: no emulator ran for this plan. Briefs of the lanes: `runs/p65/briefs/{B,A,C}.md`. Memory is built first.

## 1. What a user gets
```python
emu.memory_use()                    # MemoryUse: heap, linear, vram, each total / used / free / largest free piece (bytes)
with emu.watch_memory(every=60) as m:
    emu.run(7200, inputs=rounds)
m.result.heap.trend                 # "steady", "rose, then flattened", "keeps rising" or "cannot tell"
m.result.heap.per_minute            # bytes a minute over the second half
m.result.check(limit=0)             # "fail" on "keeps rising" above the limit; "cannot tell" stays "cannot tell", never "pass"

r = emu.run(1200, audio=True)
s = r.sound()                       # SoundResult: counts and places, nothing judged
s.silent, s.longest_silence         # share of the time without sound; the longest stretch
s.clipped, s.clipped_share, s.gaps  # places: sample, seconds, frame (or None), length, level
s.check()                           # fails only when the whole run was silent
s.check(silence=2.0, clipped=0, gaps=0)     # the same call with limits; None = not judged
```
```
python -m libazahar run APP --elf APP.elf --frames 7200 --free-memory
python -m libazahar speed LIB.ini --elf APP.elf        # two more figures: heap used, linear memory used
python -m libazahar sound FILE.wav [--silence S] [--clipped N] [--gaps N] [--json]      # exit 1 on fail or cannot tell
```

## 2. The sentences that must be in the help, the guide and the answer
- **Sound:** "It judges the sound the emulator made. It does not say that a console plays it without gaps."
- **Clicks (guide):** "It does not find clicks: in the samples, a drum or a note that starts hard looks the same as a click."
- **Memory:** "It reads the lists of libctru and of its C library, by their names in the app's ELF. 'Keeps rising' is a leak or a cache that is not full yet: play the same round again and again, and longer."
- **The floor, beside every "steady":** "steady = less than 16 KB more in this run, and no more than about 1 KB in each sixth of it."

## 3. Decisions: what is built
| part | verdict | reason |
|---|---|---|
| Heap and linear memory: one look, and watched over time | **now, first** | every name needed is in the ELF [M] (4) |
| VRAM | **now, the same code**, without a trend | `sVramPoolA/B` are the same kind of list [C libctru `vram.cpp`] |
| Two figures in `speed` | **now** | `heap_kb`, `linear_kb` used at the end of the piece, judged like the others; a piece is 10 s, so no growth there |
| `run --free-memory` | **now, a text line** | it also shows "cannot tell" and the floor; it never changes the exit code |
| Silence, clipping, gaps | **now** | exact facts of the samples. Only an all-silent run fails by itself; gaps and clipping are shown, and judged only when the caller gives a number (5) |
| From a run, and from a WAV | **now** | `run(audio=True)` gives the samples (`P/results.py:190`) [C]. `_wav._chunks` and `_parse_fmt` read a header; stereo is new (`P/_wav.py:52-153`) [C] |
| From a live session | **through the WAV** | `live do --audio` saves one (`P/_live_holder.py:935-1027`) [C], proven by `T/test_p11_live_steps.py:158`; then `sound FILE.wav` |
| Voice by voice | **through the WAVs of `voices.stems()`** | a voice that runs dry under others leaves no zeros in the mix [C `S/audio_core/hle/source.cpp:362-440`]. Guide text only. One stem is full of hard ends, so its gaps are only a list to look at |
| Clicks (jumps in the samples) | **not** | a drum is taken for a click, and clicks under drums are missed [M, made-up]; nobody could act on the list |
| A verb in the live session | later | with the next change of the live protocol; `live var` reads the pools meanwhile |
| Figures without an ELF | **not** | both heaps are mapped whole at the start [C `allocateHeaps.c`]. The text says "give elf= for the free bytes" |
| Apps with their own allocator inside one big block | **not** | the block is seen as used; the guide says so |
| numpy | **not used** | plain Python is fast enough (5) and the PC may have none |

Off by default: nothing is captured or read unless asked.

## 4. Free memory
**What is read** (names checked with `nm` in our ELFs [M]):
| what | how |
|---|---|
| linear: total, free, largest piece | `__ctru_linear_heap`, `__ctru_linear_heap_size`; the list of `_ZL11sLinearPool` {first, last}; each piece is {prev, next, base, size}, four words (libctru `mem_pool.h`) [C] |
| VRAM | `_ZL10sVramPoolA`, `_ZL10sVramPoolB`, 3 MB each, from `OS_VRAM_VADDR` and its middle [C] |
| heap: total | `__ctru_heap`, `__ctru_heap_size` |
| heap: taken from the system | first word of `__malloc_current_mallinfo`: `_malloc_r` adds to it at every growth, `_malloc_trim_r` lowers it [C, disassembly] |
| heap: free inside it | the free pieces in the lists of `__malloc_av_` (0x408 bytes), the top piece (pointer at +8) included. No debug types for these variables [M]: fixed offsets |
| heap: in the middle of a change? | the counter of `__malloc_recursive_mutex` (word at +8): not 0 = a thread is inside `malloc` [C, disassembly of `__malloc_lock`] |

- Used = taken - free inside. Free = total - used. The app stands still while the lists are read; only a change that was half done **before** the stop can spoil a look.
- **Refuse, never guess.** Heap: no look when the counter is not 0; each link points back (`fd->bk`), lies in the heap or in `__malloc_av_`, and is met once. Linear and VRAM have no lock: the **list node** lies in the heap (libctru gets it with `malloc`), its range `base..base+size` in the pool; `prev` is right; `base` rises;
  no two pieces overlap or touch; `pool.last` is the last piece met. A failed rule leaves the look out and counts it (`result.skipped`); over a quarter left out is "cannot tell". `memory_use()` raises StateError "a thread of the app was changing its memory: run one more frame"; `speed` gives None = not judged.
- **An empty list** means "never used" **or** "no byte free" (a piece is unlinked when it is used up) [C `mem_pool.cpp`]. The figure is then None with that text, never "all free". If only one VRAM half is empty, that half is full, as both are made together [C `vram.cpp`].
- A missing name gives StateError with the name: another C library, or the one made for small size, is refused, not misread.
- **Cost: lane B measures it before anything depends on it.** Memory is read in 4 KB blocks around each pointer, kept for that one look, so most pieces cost no request (a request is about 0.11 ms [I]). Test app, 1,000 free pieces. Under 50 ms a look: go on. 50 to 200 ms: the default of `every` becomes 300 and the guide says why. Over 200 ms: stop and report.
- A walk ends at 4,096 pieces. `memory_use()` then says "at least" for free; for the trend such a look is left out like a spoiled one.
- `watch_memory` is a `Cutter` (`P/_split.py:50`) with a cut every `every` frames. **A load or a reset (`changed`: "load", "raw_load", "reset") starts a new series**, as `P/_starved.py` does; the result speaks of the last one and says so.

**A leak or a cache?** The looks are split into six equal parts; of each part the **second lowest** use counts, so loads that come and go fall out, and so does one spoiled look.
- Judged are the **last three steps** (the second half). All three over 1 KB: **"keeps rising"**. Some over and some not: **"cannot tell"** ("play longer, at least six rounds"). None over: "steady" when the whole rise is under 16 KB, else "rose, then flattened".
- A late load: when one of the last two words would be given but the last look is over 16 KB above **every look before the last part**, it is "cannot tell". (Compared with the last part's lowest, as the review put it, an app that loads and frees in rounds would trip it.)
- Under 30 looks or under 3,600 frames: "cannot tell".
- `per_minute` = the difference of the two looks that end the second half (part 3's and part 6's), divided by the time between **those two looks**. None when there are too few looks.

[M, made-up] the rule as written, one look a second, 120 looks unless said:
| input | word |
|---|---|
| 1 KB/s under noise; 1 KB/s + 5 MB load in the first 15 s; 1 KB/s + 300 KB load at second 25 | keeps rising, 59.8 KB a minute each |
| 4 KB a round of 7.3 s, 300 KB taken and freed in each round | keeps rising (with the mean: cannot tell) |
| 4 KB/s, one look 0.5 MB too low in the last part | keeps rising (with the lowest: cannot tell) |
| 64 KB lost a round: of 25 s; of 30 s over 360 s | keeps rising |
| 64 KB lost a round: of 30 s; of 15 s in a 60 s run | cannot tell |
| 2 MB load at second 90; at second 112; a cache full at second 55 | cannot tell |
| 3 MB load at second 5 | rose, then flattened |
| 20 B/s; flat; 300 KB taken and freed each round, high at the end | steady |
| a cache that fills evenly or ever slower and is not full | keeps rising (section 2's sentence allows it) |
| 100 B/s | keeps rising, 5.8 KB a minute (the review expected "steady"; 2,000 bytes a step is over the line, and the word is right) |

The words are "keeps rising", never "leak". The place of a leak is not named; the guide shows the next step, a break at `malloc` with a list of callers.

## 5. The sound check
- **One meaning of quiet:** both channels within +-8 of zero, for silence and for gaps.
- **Silence:** share of the time and the longest stretch. `check()` fails only when the whole run was silent: "the whole run was silent: right for a muted menu". `silence=S` fails on a longer stretch. No samples at all is "cannot tell: the app's sound library never started", with the hint about `3ds/dspfirm.cdc` [C `docs/USING.md:3953`].
- **Clipping:** 3 or more samples in a row at 32767 or -32768 in one channel. Shown as places and as a share of the time; judged only with `clipped=N`, as loud music and a full-scale square wave do it on purpose. `max` and `min` first: a run that never reaches the limit costs 1.3 ms per second of sound [M].
- **Gap:** 32 or more quiet pairs, at most 0.5 s, sound before and after, and a level over 300 in the 32 samples before. Judged only with `gaps=N`: beeps with rests have the same shape (10 of 10 rests [M, review]). Three made-up cuts of 160, 733 and 5000 samples found at the exact place, 0 of 3 faded rests taken; 2 to 3 ms per second of sound [M, made-up].
- **Places are seconds and samples of sound.** The sound chip gives no samples while it is asleep or off (HOME, closed lid, `ndspExit`, the app's end), so a place cannot always be turned into a frame. `frame` is given only when the run's samples fit **all** its frames (within two frames' worth, about 547 samples a frame); else None and the text says
  "the sound library was not on for the whole run". A RunResult does not say where its first sample lies [C `P/results.py:190`], so a run that begins before the library starts has None: run a few frames first. A WAV never has frames.
- Runs that follow each other: `sound_of([r1, r2])` joins them. One minute of sound is 7.9 MB.

**What the emulator hides from a console** (each goes into the guide):
| on a console | here |
|---|---|
| the sound chip's program can come late and drop frames (`ndspGetDroppedFrames`) | its step is set by the emulated clock, never late (`S/audio_core/hle/hle.cpp:49,473`); the count is always 0 [C] |
| an app too slow to refill in time makes a gap | the same gap appears, a silent block of 160 samples added at its end [C `source.cpp`], but the app's work can be cheaper here. **No gap here is no proof; a gap here is worth a look.** A slowed processor, `times=`, and sounds that stop on purpose make gaps too |
| too loud is clipped softly by default (`NDSP_CLIP_SOFT`), with a limiter and a compressor | cut hard at 16 bits, none of the two [C]. Too loud here is too loud there, but sounds different |
| sample rates are changed by a better filter | by straight lines between samples [C] |
| memory not flushed from the cache plays old data | not seen here [I] |

## 6. The test app's keys (all in lane B, so that no file is in two lanes)
Lines of `sdmc:/tone/control.txt`. **Without a new key the app does what it does now.** A and B are the app's frames.
- Memory: `leak=heap,BYTES`, `leak=linear,BYTES` (each second, never given back); `cache=BYTES,N` (heap, one a second, N times); `pieces=N` (N small holes in the heap, once); `hold=linear,BYTES`, `hold=vram,BYTES` (once at the start). As the last thing before it waits for the next frame the app stores `mallinfo()`, `linearSpaceFree()` and `vramSpaceFree()` in one global, `g_mem`.
- Sound: `sound=chord|short` (`short` = square notes cut off hard, with rests), `silent=A,B`, `loud=A,B`, `late=A,MS`. With any of these the app uses **two buffers of 547 samples** (about one frame each) in place of four of 4,096, or three if the clean chord shows a gap. The channel's volume is 2.0 and the samples are written at half;
  `loud` writes them four times as high, so the **emulator** cuts them. `late` queues nothing for MS milliseconds, and MS must be over the two frames already queued. The log gives the **sample number** of each fault: buffer number x length + offset, counted from the first buffer queued.

## 7. Step 0 of the sound (lane A, before `_sound.py` is finished; at most 30 minutes)
Three boots of 20 s: the clean chord; the chord with `silent`, `loud` and `late`; clean `short`.
| must hold | else |
|---|---|
| S1: each of the three faults is found within 320 samples of its place plus the gap's own length, and the clean chord has no gap, no clipping and no silence after its start | look once for a mistake in the app or the rule; if it still fails, that number is left out of the module and the report says so |
| S2: the number of gaps in clean `short` | nothing to hold: the count goes into the report and the guide, as the example of a sound that is right and full of gaps |
| S3: under 15 ms per second of sound, plain Python on this Mac | report; no second way is built |

## 8. Phase 66 (several linked consoles from the command line)
Nothing of it must be built here. Both results are made from samples or from one emulator, so they work for each console of a group. A cutter cannot be added to a copy in a Wireless group (`P/_split.py` `attach`) [C]: there `memory_use()` between runs works, and `watch_memory` is refused with that text.

## 9. Lanes (sonnet; no file in two lanes)
| lane | files | when | agent's time, lock waits not counted [I] |
|---|---|---|---|
| **B: memory** | `testapp-tone/source/main.c`, `testapp-tone/README.md`, `P/_memuse.py`, `T/test_p65_memory.py`, `T/test_p65_memory_live.py` | first: the app's keys (one commit, handed over in `runs/p65/B/app-ready.txt`), then the cost, then the module | 0.7 h |
| **A: sound** | `P/_sound.py`, `P/_sound_cli.py`, `T/test_p65_sound.py`, `T/test_p65_sound_live.py` | from B's app commit on, beside B's module | 0.5 h |
| **C: wiring** | `P/results.py`, `P/emulator.py`, `P/__init__.py`, `P/_cli.py`, `P/_speed.py`, `P/_speed_cli.py`, `P/_scene.py`, `docs/USING.md`, `docs/AGENTS.md`, `P/data/AGENTS.md`, `docs/map/code.md`, `docs/map/runners.md`, `T/test_api.py`, `T/test_p65_wiring.py`, `T/test_p65_wiring_live.py`, `tests/data/allowed-skips/winlive.txt` | after A and B are merged **and** phase 67 is joined. If phase 64's wiring runs then, C waits for it | 0.6 h |

`speed` needs `--elf`, as a library file has no such key (`P/library.py:118-133`) [C]; without it the two figures are missing, and an older saved file is "not judged", as for every newer figure.

## 10. Tests
| | behaviour only it proves | input | tool | pass | must turn red when |
|---|---|---|---|---|---|
| T1 | each number and answer of the sound check | made-up samples: silence, a cut gap, a faded rest, 2 and 3 samples at the limit; an all-silent list; an empty list; once with too few samples for its frames | unit | exact places; rest and the 2 samples not taken; `check()` passes the first, fails the silent one, "cannot tell" on empty; frame None on the last | the level rule or the "3 in a row" is taken out |
| T2 | a WAV gives the same as the samples, and the exit code | T1's samples as a stereo WAV; the command with and without `--gaps 0`; one 8-bit mono file | unit, the command in this process | same counts, no frames; exit 0 and 1; mono read | the channels are not separated |
| T3 | faults in the emulator's real sound are found at their place | `sound=chord`, `silent` (0.7 s, so that it is no gap), `loud`, and `late` last; 900 frames, once | real core | one of each, within 320 samples of the log plus the gap's length, nothing else | `late=` is 0 ms in the app's file |
| T5 | lists read right, damaged or half-changed ones refused | made-up memory: two linear pieces, three heap pieces and a top, nodes in the heap; then a loop; right links with the lock held; touching pieces; an empty list; a missing name | unit | exact sums and largest piece; look left out; None; the error names the symbol | the lock's counter is not looked at; the back-link check is removed (the test limits the reads) |
| T6 | the trend's words, `per_minute` and `check()` | the rows of section 4, as data | unit, one table | the words; 59.8 KB +-1 %; no "pass" on "cannot tell" | the mean is used (the 7.3 s row); the lowest is used (the spoiled look) |
| T7 | our figures are the app's own | `pieces=1000`, `leak=linear,4096`, `cache=65536,8`, `hold=vram,65536`; `watch` every 60 over 3,600 frames | real core | every look equals `g_mem` **to the byte**, VRAM too; linear "keeps rising" at 240 KB a minute +-5 %, heap "rose, then flattened"; the app's log and samples equal those of a run without the watch | the top piece is not counted |
| T8 | the figures reach `run` and `speed` | `run --free-memory` with and without `--elf`, and too short; `speed --save`, then `--against` with `hold=linear,1048576` | real core | the lines; the sentence without an ELF; "cannot tell"; "linear memory used" worse, exit 1 | the figure's direction is 0 |
| T9 | a load starts a new series | the cutter with a stand-in emulator: looks, `changed("load")`, looks from a lower start | unit | only the looks after the load count | `changed` does nothing |
| T10 | the public names and the `sound` command are wired | `RunResult.sound()` on made-up samples; `main(["sound", file])` | unit | same result as `sound_of`; exit 1 on an all-silent file | the command's line is taken out of `main` |

T4 (the live way) is cut: `T/test_p11_live_steps.py:158` proves the file, T2 judges a WAV.
**To run again after the app's change** (they use the app): `test_audio_live`, `test_p20_live`, `test_p25_live`, `test_p26_live`, `test_state_set_live`, once, in lane B.
**What shares a boot:** T7's two runs start from one saved state; T8 uses one app with two cards. T3, T7 and T8 need the Mac's lock, about 3 minutes together [I]. All others need no emulator.
**On a fresh install:** T1, T2, T5, T6, T9 and T10 run everywhere, with Python 3.10 and without numpy (T1 once with `array('h')`, which a run gives then). T3, T7 and T8 skip without `testapp-tone.3dsx` or its ELF: no release ships them. One row per live file in `winlive.txt`; the Linux workflow builds the app [C `.github/workflows/test-linux.yml:88`] and must not skip.
**Size.** Not too narrow: every number is proven on made-up data and once on the real core, and the heap figure against the app's own. Not overkill: nine tests, six without an emulator; step 0's `short` and the cost are measured once and do not become tests. Not too edge-heavy: the odd cases are those that would otherwise give a wrong number in silence.

## 11. Order, and what is left out
1. B: the app, the cost, the module. 2. A starts from B's app commit: step 0, the module. 3. Both merged, phase 67 joined: C. 4. One as-built review, then the full run once on the joined tree. It ships in the next 1.x; it adds names and changes none. If time is short, memory ships alone: C then leaves out the sound rows.
Answered questions: no clicks at all; `check()` without limits fails only on all silent; a live verb later; `run --free-memory` is text; `testapp-tone` stays source only.
Left out: loudness as people hear it; pitch; comparing two sounds; the microphone; system memory outside the two heaps; handles and threads never closed; which call leaked; any word about a console's sound or speed.

## 12. What became of the review's findings
Taken: **1** (4, T6; the late load is compared with all earlier looks, not with the last part's lowest, for the reason given there). **2** (4, T5). **3** and **4** (5; the fallback is gone, S2 is a count). **5** (6, T3, the five files). **6** (4). **7** (5; stricter: from the run's first frame, as a RunResult does not hold the first sample's place).
**8** (T6; with the new rule the mean gives "cannot tell" on the 7.3 s row, still red). **9**, **10**, **11**, **14** (4). **12**, **13** (5, T3). **15**, **16** (6, 9). Jumps, S3 to S5, `click`, the drum and note sounds and T4: gone. Refused: only the word "steady" for 100 B/s (4, last row).
Found in the revision: an empty pool list is not "all free" (4) [C].
