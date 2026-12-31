# Phase 56: closer to a console, part two (core lazpy.12, release 1.18.0)

Rev 2, last form, after the review (what was not taken: section 14). **Starting point:** 1.17.0 as it ships: `strict`, `times="sd"`, patches up to 0066, **no drawing times**. Those were built in phase 54,
taken out by the owner's decision ("The setting waits until the times are closer.") and are kept on the local branch `56-draw`. This phase brings them back, closer.
Marks: **[M]** measured on a console or here, **[C]** read in the code or a manual, **[I]** inferred. `S/` = `src/` of the core source; line numbers are those of `runs/p54/54-f/snap65` (patched to 0065, drawing times in).
"Console rows" = the measuring program's results of phase 53 for `new268`, `new804`, `old268`; "here" = the same program on the **draw core** (`runs/p54/cores/lazpy11.dylib`, sha 03b16265990a7da6) with `strict` and
`times="sd,draw"`: `runs/p54/54-f/compare-new.txt`, `compare-old.txt`. Percent = here against the console. "On paper" = calculated from those two files, not run.

## 1. What and why
A program tested here can still be far too fast for a console in three places. Each gets its own word, so each can ship, or be dropped, alone.

| | A console | Here (draw core) | After (on paper) | Word |
|---|---|---|---|---|
| 16 full-screen textured layers, New 268 [M] | 9.94 ms | 0.76 ms | 9.79 ms | `times="draw"`, now with pixels |
| Drawing rows more than 15 % off, of 84 [M] | | 26 (18 are layers, 8 are the program's own wait) | 0, worst 13 % | the same |
| Two threads answering each other, core 0 and core 1, Old [M] | 27,640 ticks | 123,919 | about 31,000 [I] | `times="calls"` |
| 8 chained multiplies / float multiply-adds, cycles, New 268 [M] | 40.2 / 64.3 | 18.1 / 10.0 | 39 / 59 | `times="cpu"` |

## 2. Scope
**In, best value first:** P1 drawing times, whole; P2 system calls and hand-overs; P3 processor waits. **Built in the other order**, `calls` and `cpu` first and drawing last, so that dropping `draw` costs the others nothing.
The L2 answer is in 1.17.0 as patch 0066. If another phase takes a core patch before this one, all numbers here move up together.

| Left out | Why |
|---|---|
| Memory beyond 16 KB (chase 256 KB: 230 ns New 268, 34 ns New 804, here 4.7 and 1.6) [M] | The same load costs 15 or 230 ns depending on what was read before. A fixed cost would be wrong by up to 15 times; a cache model needs work at every access, which the JIT avoids. The guide gets the measured table |
| Branches (0.55) | The row is a pattern the predictor cannot learn. A predicted loop branch is even free: `m2.int_alu8` is 9.04 cycles against 10 here [M]. To measure (12.3) |
| Higher fixed costs for every multiply or float operation | The rows are chains, the worst case. P3 charges the wait only |
| A GPU query for the pixels | Differs by graphics chip and driver, counts after the depth test, stalls every list |
| A bound from the viewport | Charges a full screen for every small triangle: 1,000 triangles would cost 566 ms instead of 0.9 |
| Hiding `nfc:u` | On neither console, though the app may use it [M]; one line once 12.6 is measured |
| Time the program needs to build a frame (`m4.*.cpu`, 0.10 ms against 0.03) [M] | Small, mostly cache work [I] |
| Blending, depth, several textures, no texture, long shaders, texture formats | No console row (12.1). The guide says which one kind of layer the pixel cost comes from |

## 3. Decisions
1. **`draw` always includes the pixels.** No release ever had `draw`, so no recipe depends on it. If section 7 fails, `draw` does not ship.
2. `times` takes `sd,draw,calls,cpu` in any order and stores them in this order. Boot options `citra_lazpy_draw_times` (the old name returns), `citra_lazpy_call_times`, `citra_lazpy_cpu_times`, off by default. Host ABI 15 and live protocol 14 stay: `times` is already a text there.
3. **No new saved field in any part.** The settings are fixed at boot and not in a state. States of lazpy.11 and older load, with or without the new words; lazpy.11 loads states of lazpy.12, also one saved inside a draw: the waiting signal and thread are in the timing queue, which is saved.
4. The pixel count never uses the machine's graphics chip, the shader JIT or the C library's math.
5. Without the new words, pictures and ticks are byte-equal to the released lazpy.11, also under `strict` and `sd`.

## 4. Facts from the source
| Fact | Where |
|---|---|
| On the draw core a list costs a fixed part + 39,300 per triangle + 91,000 per call (thousandths of a tick); fills and copies per byte and pixel; every test frame also holds one 400x240 copy to the screen | [C] `S/video_core/pica/pica_core.cpp:137`, `S/video_core/gpu.cpp:458,519,521` |
| The program's own part of a fill or copy row is 15,484 ticks here at 268 and 5,161 at 804. It is made of SendSyncRequest (5825), ArbitrateAddress (5664), WaitSynchronization1, ClearEvent, GetSystemTick; `calls` changes only the third and the last, about 1,740 ticks (580 at 804) | [M] row less cost; [C] installed libctru, `S/core/hle/kernel/svc.cpp:2321-2346` |
| A console needs 0.65 / 0.63 / 0.58 of our ticks for signals and waits (`m9.event.core0_core0`), so about 9,300 and 3,100 of those ticks are real [I] | [M] ratio, [I] for the other calls |
| Between a program's `C3D_FrameEnd` and the chip's clock a console spends more time than here: 22,800 ticks New 268, 25,400 New 804, 9,500 Old. `C3D_FrameEnd(0)` cleans the cache over the **whole linear heap** exactly there (not with the flag `GX_CMDLIST_FLUSH`), free here | [M] `end_to_done` less `gpu`; [C] installed libcitro3d, `S/core/hle/service/gsp/gsp_gpu.cpp:329`. **That the clean is the cause is [I]**: 2.4 times between New 268 and Old at the same speed does not fit |
| With hardware shaders the processor never sees a position; the slow path that does (`LoadVertices`) runs the shader and keeps the last 64 indexed results | [C] `pica_core.cpp:1063-1117`; `:1117-1202` |
| The x64 shader JIT uses a machine's own approximations; the interpreter uses plain float operations, but `std::exp2`, `std::log2`, and in MOVA a float-to-integer cast that is undefined out of range; no build file sets `-ffp-contract` | [C] `S/video_core/shader/shader_jit_x64_compiler.cpp:672-705`; `shader_interpreter.cpp:359,454,471` |
| Ticks per instruction are asked for when code is **translated**, with its address; the sum is a constant of the block. MUL 2, float 1, LDR 1: cost to issue, not to wait | [C] `S/core/arm/dynarmic/arm_dynarmic.cpp:273`; `arm_tick_counts.cpp:174,286,351` |
| ARM11: MUL 2 cycles, result 2 later, inputs needed 1 early: 5 in a chain; LDR 1, result 2 later, an address needed 1 early: 4 | [C] ARM11 cycle timings, table B3.14 and its text |
| VFP11 single: add, multiply, multiply-add latency 8, issue 1; double 8/9/9; load 4; divide 19 (double 33) | [C] VFP11 manual, table 4-17 |
| SleepThread 946, SignalEvent 3285, WaitSynchronization1 4005, GetSystemTick 340 | [C] `svc.cpp:2306,2320,2332,2336` |
| Cores run one after another; the slice is at most the time to the next event of any core; an **idle** core uses its whole slice at once ("we can easily revert the time of idle cores" is a TODO there) | [C] `S/core/core.cpp:291-328` |
| A wake-up ends the slice of the core that runs, not of the core that is woken. At limit 30, core 1 gives the app 0.6 ms of every 2 ms | [C] `core.cpp:568`, `S/core/hle/kernel/thread.cpp:251,667-678` |

## 5. Design
### 5.1 `calls`, patches 0067 and 0068
**0067, costs** (the consoles differ by 13 %, so the value lies between them):

| Call | Today | With `calls` | Row and error on paper: New 268 / New 804 / Old |
|---|---|---|---|
| GetSystemTick | 340 | 189 | `m9.tick_pair` 0 / 0 / +1 % |
| SleepThread | 946 | 756 | `m9.sleep_0` -2 / -2 / +2 % |
| SignalEvent | 3285 | 1984 | `m9.event.core0_core0` -6 / -2 / +6 % for both together |
| WaitSynchronization1 | 4005 | 2420 | the split between the two keeps today's ratio [I] (12.2) |

A side effect, **accepted**: `m2.tick_overhead` (console 244 / 80 / 280) goes from 352 / 117 / 352, too long by 44 %, to about 201 / 67 / 201, too short by 18 / 17 / 28 %: one read and a pair do not fit one number. SendSyncRequest, ArbitrateAddress and ClearEvent stay: no row times them (12.2).
**0068, idle cores. Cause [I]:** core 0 waits, is idle and uses its whole slice at once. Then core 1 answers, but core 0 has already jumped ahead and sees it only at the next event. That fits a loss that does not come from work: at 804 a console's trip takes a third of the ticks, here it only falls from 69,161 to 47,810 [M].
In the loop at `core.cpp:307`, cores with a thread run first, in core order; idle cores then move only as far as the busy ones really came. With all cores idle nothing changes. The order follows from the thread state alone, so it repeats and nothing new is saved. Paper: 9,283 / 0.30 = 30,900 ticks, +7 / +14 / +12 % [I].
**First step, before 0068 is written:** log slice length and wake time for 20 round trips. If the time is not lost where this says, 0068 is dropped, not redesigned. Two busy cores still see each other only once per slice; the guide says so.

### 5.2 `cpu`, patch 0069
In `GetTicksForCode`: decode the instruction and look back at up to 8 instructions before it. If one of its inputs is a result that is not ready yet, add the missing cycles; instructions between them count as time passed. The look-back stops at a page edge, at unreadable memory and at anything that never falls through.
- A pure function of the code, so equal for run and step, after a state load, and on all systems. It costs time only when code is translated.
- Results known: multiplies, loads of one register, single and double float operations, float loads and moves, with the manuals' numbers. Everything else waits 0. ARM and Thumb.
- **Loops, both ways:** a wait from the last line of a loop to its first is not seen: too short. The first line of a loop looks back at the line **before** the loop and is charged that wait on every pass, though only the first pass has it: too long (`vmul s0`, then `loop: vadd s1, s0`). At most the wait of one instruction per pass; the guide names both, T7 pins both.
- Atomic lock: libctru's free LightLock takes 101.5 cycles against 40.0, at every clock and on Old [M]. The barrier (`MCR p15, 0, Rx, c7, c10, 5`) gets +30, twice per lock and unlock [I]: a fit to one row, checked only by the other clock and Old.

| On paper, cycles (no value below is fitted) | Console New / Old | Here | With `cpu` |
|---|---|---|---|
| `m2.int_mul8`; `m2.vfp_mla8` | 40.16 / 40.10; 64.25 / 64.17 | 18.07; 10.03 | 39, -3 %; 59, -8 % |
| `m3.heap.chase.4k.warm`; `.16k.warm`, per load | 4.11 / 4.06; 4.35 / 4.25 | 1.25 | 3.88, -6 / -4 %; -11 / -9 % |
| `m2.int_alu8`, `m3.heap.write.4k.warm` (check: must not move) | 9.04 / 9.03; write within 2 % of here | 10.03 | the same |

`m3.*.read.4k.warm` (2.4 times too fast) is **not** claimed: the manual does not say which of two causes makes the wait (12.4).

### 5.3 `draw`, patches 0070 to 0073
**Put back first, unchanged,** from `git show 56-draw:<path>` (old numbers 0062 and 0063 stay unused): commands finish one after another = **0070**; costs and the option = **0071**, with one condition more for the timed wait of 0064, which acts for `strict` alone now.

**0072, the 8 rows of the program's own wait.**
- *Fills (4 rows, 16 to 24 % long).* The old cost was fitted to the whole row, the program's own part included. Mean of the console's four rows at 268 less the 9,300 real ticks of section 4 = **111** per byte; the two at 804 less 3,100 = **80** (was 127, 87). Rev 1 took off all our 15,500 ticks (106, 78); the chip's own rows got worse for it.
- *Copy from video memory on Old (1 row, 18 % long).* 8,000 ticks less in the fixed part on Old (26,300), the same cost per pixel as New. The consoles' lowest values give 0.87 per pixel on New and 0.89 on Old, so a slope of its own would be noise [M].
- *Clear and 1,000 triangles at 804 (3 rows, 16 to 18 % short).* **One number, 16,000 ticks, for all three modes**, charged in `FlushDataCache` (`SleepClientThread`, as 0061 does) only when the range covers the whole linear memory block it starts in and is at least 1 MB. Smaller cleans cost nothing until 12.7 is measured. The guide calls it "time per frame that we cannot place yet, charged at the cache clean".

**0073, pixels.** A triangle costs the larger of 39,300 and 1,580 x its covered pixels, the same at both clocks. The number is the slope from 4 to 16 layers on New 268 [M]; New 804 gives 1,571 and Old 1,589, neither used for the fit: **the only real prediction among the drawing numbers.** The two costs meet at 25 pixels; nothing between 4 and 48,000 pixels is measured (12.1).

About 15 numbers stand behind the 84 rows, 5 of them new or changed, and `.gpu` and `.end_to_done` come from the same frames: the rows show that the numbers fit, not that every scene does. Errors on paper, in brackets the draw core:

| Rows, in % | New 268 | New 804 | Old |
|---|---|---|---|
| `m4.quad1 / quad4 / quad16.tex.gpu` | -6 / -5 / -2 (-45 / -76 / -92) | -4 / 0 / 0 (-54 / -81 / -94) | -5 / -2 / -1 (-43 / -75 / -92) |
| `m4.quad1 / quad4 / quad16.tex.end_to_done` | -7 / -5 / -2 (-45 / -74 / -91) | -6 / -1 / 0 (-54 / -80 / -94) | -3 / -1 / -1 (-41 / -73 / -91) |
| `m4.clear_only.gpu`; `.end_to_done` | -6; -10 (-3; -14) | -10; **-11** (-8; -18) | +1; +2 (+9; +1) |
| `m4.tri1000.plain.gpu`; `.end_to_done` | -6; -6 (-3; -9) | -8; **-11** (-6; -17) | -6; -3 (0; -4) |
| `m4.fill_1mb.linear`; `.vram` | +6; -1 (+20; +12) | +8; -2 (+16; +6) | +10; +4 (+24; +17) |
| `m4.transfer.400x240 / 512x256.vram_to_linear` | **+11** / +8 (+11 / +8) | +5 / +4 (+5 / +4) | +7 / **+13** (+12 / +18) |
| **the 8 `.gpu` rows without layers, mean; worst** | -4.6; -7.8 (-2.9; -6.4) | -5.4; -10.1 (-4.4; -8.2) | -2.5; -5.8 (+1.8; +8.5) |

So the New's own frame rows get about 1 to 2 points worse for the fills' sake; that is the price of one rule for both kinds of row. With `calls` on, every wait row loses 1,740 (580) ticks: worst then +12 %, none over 15 %.

**The count.** New file `S/video_core/pica/lazpy_pixels.{h,cpp}`, called in `DrawArrays` after `AddVertices`, only with `draw`. Steps 3 and 4 are plain C++ without core headers (T1).
1. Load each vertex with the core's own `VertexLoader` and run the vertex shader in the **interpreter**, in a shader unit of its own that is zeroed for each draw; put the shader's entry point back afterwards. Keep the last 64 indexed results. A vertex that takes over 10,000 steps ends the count of its draw.
2. A switch that only this caller sets gives EX2 and LG2 our own fixed formula, MOVA a range check before the cast (outside or not a number = 0), and counts the steps. Pictures of the software path do not change. This file and the interpreter are built without joined multiply-adds (`-ffp-contract=off`, `/fp:precise`).
3. Build the triangles (list, strip, fan) within the draw; cut at the near plane and w > 0; apply the viewport; round to 1/16 pixel after a range check (not a number counts 0); drop culled sides; cut to viewport, scissor box and render target; area in 64-bit integers.
4. No depth test: on a console it normally comes after the texture work [I], and the 16 layers were measured without one.

**Host cost is limited per command list, in shader steps**, not per draw: a list has a budget B; a vertex costs its shader's steps + 10 for loading. A draw may use half of what is left. Its first vertex tells the steps, so k = triangles x 3 x (steps + 10) / that half, rounded up; every k-th triangle is run and stands for k, the last one for the rest.
A draw that would get fewer than 8 triangles is not counted and keeps 39,300 per triangle. A draw of one or two triangles (a sky, a picture, a menu) is always counted whole, until the list has used 4 B in all; after that it keeps 39,300 per triangle too. So a list costs the computer about B, and never more than 4 B.
k comes from the triangle count and the shader alone, so it is equal everywhere. Large triangles sit mostly in draws of few triangles [I]; a heavy 3D scene is counted only in part and comes out mostly too short, and the guide says so.
*Uneven draws:* a triangle over 1,000 pixels that has fewer than 4 like it in the sample counts once, not k times. So two screen-sized triangles among 5,000 small ones are never counted k times; one that is not in the sample is missed. **Allowed error, written in the guide:** a draw that is thinned may be too short by its few large triangles, never too long by them.
**B comes from the speed trial (R0), the first build step:** the largest of 200,000 / 100,000 / 50,000 / 25,000 steps that takes at most 0.45 ms, a quarter of the 1.8 ms a real 3D scene takes per frame (README, 550 frames a second).
**Not counted:** draws with a geometry shader, vertices sent one by one, a scissor box that excludes its inside, pixels removed by a clip plane. They keep 39,300 per triangle.

## 6. Lanes
| | Core lane K (sonnet, brief `runs/p55/briefs/K.md`) | Library lane L (sonnet, brief `runs/p55/briefs/L.md`) |
|---|---|---|
| Files | `core/patches/0067` to `0073`, `core/README.md`, `core/options-lazpy.txt`; at the freeze `0005` (version) and `core/PIN*`. In the source: those of old 0062 to 0064, `svc.cpp`, `core.cpp`, `gsp_gpu.cpp`, new `lazpy_pixels.*`, `shader_interpreter.*`, `arm_dynarmic.cpp`, `arm_tick_counts.*`, `lazpy/hooks.h`, `lazpy/fault.h`, `core_settings.cpp`, two CMake files. `tests/host/pixels/` (R0's timer, T1) | `python/libazahar/`: `_model`, `emulator`, `_live_proto`, `_worker`, `_cli`, `live`, `_speed_cli`, `data/AGENTS.md`; **`tools/measure_compare.py`** and its lists `tools/measure-rows/*.txt`; `testapp/source/pixels.c`, `cycles.c`, `handover.c`, `vshader_long.v.pica` and the keys in `main.c`, `control.*`; `tests/python/test_p56_*.py`, the returning `test_p54_draw.py`, the `draw` cases of `test_p54_wakes.py`, `test_p54_lib.py`, `test_state_cores_live.py`; `docs/USING.md` 10d and 14, `docs/AGENTS.md` |

Main loop: `NOTICES.md`, versions, `STATUS.md`, `README.md`, `docs/map`, `docs/status`, `docs/storage`.
**`measure_compare.py --limit PERCENT --rows FILE`** (L): judges only the rows of FILE (`name<TAB>mode`), prints "N rows judged, K over PERCENT %, worst NAME MODE +x.x %" and ends with 1 when K > 0 or a listed row is missing. Lists: `drawing.txt` (84 rows), `calls.txt`, `handover.txt`, `waits.txt`, `lock.txt`.
**Test app keys (off by default):** `pixels=1` (T2 to T4), `bigdraw=1` / `bigdraw=2` (R2's two scenes, every frame), `cycles=1` (seven loops), `handover=1`. L does words, tool and keys first; K starts with R0 and 0067, which need nothing from L.
**Order in K:** R0; 0067; 0068; 0069, each judged at once; 0070 + 0071 with T0; 0073; 0072; the verdict on `draw`. **Base:** `54-int` after the 1.17.0 work there. One dev core in `runs/p55/devcore-k`, built under `tools/maclock.sh`.

## 7. Stop rules
Judged by `tools/measure_compare.py --limit --rows` on the measuring program, New and Old, before the release build.

**The one rule for drawing (R1):** `times="draw"` is released only if **every one of the 84 drawing rows** is within **15 %** of the console: the 33 `m4.*.gpu` rows (the chip's own time), the 33 `m4.*.end_to_done` rows and the 18 `m4.fill_*` / `m4.transfer.*` rows (the program's own wait), over `new268`, `new804` and `old268`. The verdict is the **worst row**, named with its number. No row is excused, and neither kind stands in for the other.
**Four runs**, New and Old each, about 12 s a run, all with `strict`: A `sd,draw` · B `sd,draw,calls` · C `sd,draw,cpu` · D all. A misses: `draw` failed. A passes and B misses: `calls` is dropped. C misses: `cpu` is dropped. B and C pass, D misses: **`cpu` is dropped**.
**One correction round for A**, only of numbers that have a reason outside the 84 rows; the report says which number moved, from what to what, and why.

| Rule | Judged by the row | Console (268 / 804 / Old) | Draw core | On paper | Limit | If it fails |
|---|---|---|---|---|---|---|
| **R0** speed trial, first | no console row: host time of one interpreter step on this Mac, shaders of 10 and 100 instructions, 12,000 vertices each, median of 5, the slower of the two | | | 10 to 20 ns [I] | **18 ns** (= 25,000 steps in 0.45 ms) | K stops P1, reports both times and the JIT's beside them, and goes on with `calls` and `cpu`; the main loop decides on `draw` |
| R1 drawing | the worst of the 84. Watch **`m4.transfer.512x256.vram_to_linear` at `old268`** and **`m4.clear_only.end_to_done` at `new804`** (it draws nothing, so pixels cannot hide a miss) | 167,411 at Old; 181,537 at 804, ticks | 197,502, +18 %; 148,256, -18 % | 189,500, +13 %; 161,600, -11 % | 15 %: at most 192,500; 154,300 to 208,800 | one correction round; still over: 0070 to 0073 and the word `draw` stay out, **1.18.0 ships `calls` and `cpu`** |
| R1, layers | in the 84: `m4.quad16.tex.end_to_done` at `new268` | 2,717,790 ticks | 233,617, -91 % | 2,669,000, -2 % | the same 15 % | the same |
| R2 speed of the count | no console row: host time per frame with `draw` against without, median of 5, Mac: `bigdraw=1` (one draw of 20,000 triangles) **and** `bigdraw=2` (100 draws of 1,000, shader of 100 instructions) | | | under 1.25 if R0 holds [I] | **1.25 times, both** | the next smaller B once, not under 25,000; still over: as R1 |
| R3 equal | no console row: T2's counts on Mac, Windows, Linux, software renderer | | | equal | equal | one fix, then as R1: no "nearly equal" |
| R4 calls, 0067 | `m9.tick_pair`; `m9.sleep_0`; `m9.event.core0_core0` | 404 / 132 / 397; 791 / 261 / 756; 9,836 / 3,136 / 8,732 | 704 / 233 / 704; 963 / 319 / 963; 15,055 / 5,000 / 15,055 | 402 / 132 / 402; 773 / 256 / 773; 9,283 / 3,076 / 9,283 | **10 %**, all modes; `m2.tick_overhead` 30 % | the call that misses keeps its old cost; the others ship |
| R5 hand-over, 0068 | **`m9.event.core0_core1_limit30`** | 28,959 / 9,004 / 27,640 | 69,161 / 47,810 / 123,919 | 30,900 / 10,250 / 30,900 | **25 %**, all modes; every `m5.limit*.main_*` row within 2 % of lazpy.11 | 0068 dropped; `calls` ships with 0067 alone |
| R6 waits, 0069 | `m2.int_mul8`, `m2.vfp_mla8`, `m3.heap.chase.4k.warm`, `m3.heap.chase.16k.warm` | 5.2, cycles | 5.2 | 5.2 | **15 %**; `m2.int_alu8`, `m3.heap.write.4k.warm` within 1 % of lazpy.11; `m3.heap.copy.4k.warm` at most 10 % slower than the console | `cpu` dropped whole, the lock too |
| R7 lock | `m9.lightlock_uncontended`, with the waits in | 101.5 / 33.8 / 101.7 | 40.0 / 13.3 / 40.0 | 100 / 33.3 / 100 | 10 %, all modes | the +30 is dropped, the waits stay |

If R1, R4 and R6 all fail, there is no 1.18.0. **Stop and ask the main loop when** a patch needs a saved field, a host function or a file outside its list, or T9 is not equal after one fix.

## 8. Guide (`docs/USING.md` 10d)
The three words; the measured errors for **both** kinds of drawing row; the pixel cost comes from one plain layer with a noisy 256x256 texture, so **a full-screen pass without a texture may be much too slow here**, and blending, depth, several textures and long shaders are not in it; the allowed error of a thinned draw; the 16,000 ticks that we cannot place; both loop errors of `cpu`.
Two runs are equal, and equal on all three systems, **with the same renderer**: vertices written by the graphics chip may not be in memory yet when we count. `draw` slows the run on the computer by the measured factor. The table of memory times beyond 16 KB, with "a loop over more than 16 KB can be up to 49 times slower on a console at 268 MHz than here". A dropped word is not in the guide.

## 9. Test plan
Shortest way: each key runs from boot and is done in seconds, so no saved state is needed, except in T8, T12 and D4. "Fault" = a `LAZPY_FAULT` switch of the test build. "Draw core" = the kept lazpy.11 with drawing times.

| # | Behaviour | Input | Tool | Pass | Red on |
|---|---|---|---|---|---|
| T0 | what was put back works as before | D1 to D5 of phase 54 and the `draw` cases of W1, W2, on 0070 + 0071 alone | as in phase 54 | green, D1's words equal to the draw core's | lazpy.11 as released |
| T1 | cutting, area, EX2, LG2 and the range checks are right and equal on two processors | 12 triangles with an area known by hand; 8 values each for the formulas; MOVA of 3e9, -3e9 and "not a number" | the plain files alone as a host program, for arm64 and x86_64 (this Mac runs both), later on Linux and Windows | outputs equal; areas equal to the hand values | one cut left out |
| T2 | the whole count is right and the same everywhere | `pixels=1`: full screen as list, strip, fan and indexed; half off the screen; through the near plane; culled; cut by the scissor box; w = 0; a shader whose position uses EX2, LG2, RCP, RSQ and MOVA | the count, printed by the core's test log | within 1 % of the hand value, culled and w = 0 are 0; **all counts equal on three systems** | fault: no cutting; for equality, fault: `std::exp2` |
| T3 | pixels become time | the same boot: 1, 4 and 16 layers; 1,000 small triangles | tick words | 151,680 ticks a layer +-1 %; small triangles as without 0073 | the draw core |
| T4 | the budget: a thinned draw is right when even, never too long when uneven | the same boot, one draw each: 5,000 equal triangles of 1,500 pixels; two of 48,000 pixels (the first in the sample, the second not) among 5,000 of 4 pixels; then ten more even ones in one list | the count | even: within 1 % of the full count; uneven: the small ones + **exactly one** large, +-1 %; the last of the ten costs 39,300 a triangle | fault: k not multiplied; fault: large ones multiplied by k |
| T5 | the program's own wait | clear only, one 1 MB fill, one cache clean of 4 KB; at 268 and at 804 | tick words | clear and fill within 15 % of the console's rows; the 4 KB clean costs **exactly** what it does on lazpy.11 | the draw core (804: -18 %); fault: every clean charged |
| T6 | the four call costs; an answer from core 1 wakes core 0 at once | `handover=1`, New at 268: one core; then core 1 at limit 30, 200 round trips; then all threads asleep for 100 ms | tick words | calls within 1 % of 5.1; below 36,000 a trip; the sleep ends at the same tick as without `calls` | lazpy.11; fault: idle core uses the full slice |
| T7 | waits are charged only when there is a wait, and the two loop errors are as written | `cycles=1`: chained and unchained MUL, chained and unchained VMLA, load then address, the lock, and `vmul s0; loop: vadd s1, s0` | cycles per pass | chained as 5.2; unchained equal to lazpy.11; the last loop exactly 7 cycles a pass over lazpy.11 | fault: look-back finds nothing; fault: wait always added |
| T8 | equal after a state load and when stepping | a state saved in T7's chained loop: load and run; and 50 single steps against one run | tick counts | equal | fault: the look-back starts at the block's edge |
| T9 | without the new words nothing changes | the long run of phase 54's N1, plain and with `strict` + `sd` | lazpy.11 as released against lazpy.12 | ticks and picture hashes equal at every mark | fault: `cpu` always on |
| T10 | two runs are equal | T2 again, a second boot (planned on the software renderer; the host boots only with Vulkan) | words | equal | fault: shader unit not zeroed |
| T11 | words, order, errors, recipe, library; the tool's verdict; live session and replay | stand-in worker and two made-up result files, no emulator; one `live start` and its replay | unit test; live | `pixels` is an unknown word; `draw` on lazpy.11 says "needs core lazpy.12 or later"; an old recipe keeps its text; `--limit` ends 0, 1 (over) and 1 (row missing); replay's words equal | lazpy.11 stand-in; the tool as it is |
| T12 | an old state loads | a lazpy.11 state, plain and with all words | `test_state_cores_live.py` | same frame count and picture plain; 60 frames run with all | fault: one more saved field |

**Independent parts, side by side.** Each part is its own test file with its own boot and work folder; none reads another's result, so any part runs, fails and is repeated alone. Phase 54's took 1 to 30 s each and the measuring program 8 s (New) and 4 s (Old) [M]; a part over 30 s is split.

| Where | Parts | How |
|---|---|---|
| No emulator | K: R0, T1 on two processors; L: T11's unit half | any time, beside a build and beside each other |
| Mac, dev core, first half | a: T6; b: T7, T8; measuring New, Old for R4 to R7 | one hold of the Mac lock, two parts at a time (the cap of two copies) |
| Mac, dev core, `draw` | c: D1, D2; d: D4, D5, W; e: T2 to T4; f: T10; g: T5 at 268; h: T5 at 804; R2's two scenes alone, nothing beside them; the four runs of R1, New beside Old | the same |
| Mac, frozen core | i: T9 plain; j: T9 with `strict` + `sd`; k: T12; l: T11 live; run D of R1 | the same |
| Windows, Linux | e first (R3), then a, b, c, g, h, one job per part | both systems at the same time as the Mac's frozen parts |

The red runs are parts of their own, in the same holds. T0's parts run again only once, after 0072 and 0073.
**The long one is the full suite** (17 minutes in one row in phase 54 [M]): once per system on the frozen core, on the Mac as two halves side by side; a test that fails only there is run once alone before it counts.

**Size.** Too narrow? No real program is in the tests, blending and depth are not measured, and two busy cores are only named in the guide. Overkill? T2 has many scenes, but each runs its own branch of the cutting code, all in one boot; T1 proves the geometry without an emulator, T2 what only the shader and the loader can get wrong, T3 the time. Too edge-heavy? w = 0, MOVA out of range and the near plane are rare on purpose: there machines round differently and a wrong area is huge. The common cases come first in the same boot.

## 10. Exit gate
1. T0 to T12 green on lazpy.12, each seen red once, or the part dropped by section 7 and the guide says so.
2. The comparison for both models, its worst row named, and its errors in the guide.
3. The full suite once per system; `NOTICES.md` lists the new patches; `release-legal-audit` before the push.

## 11. Risks
| Risk | Answer |
|---|---|
| **The riskiest bet: the pixel count is too slow, or not equal on every machine** | R0 is the first hour and may well fail (18 ns against my guess of 10 to 20); T1 compares two processors on the first day. All of `draw` depends on it; `calls` and `cpu` do not |
| The 512x256 copy on Old has 3,000 ticks of room | with `calls` it has 4,700; its cost is a constant, so the run should give the paper's value |
| A small B leaves most meshes of a heavy scene uncounted (25,000 steps are 76 triangles of a 100-instruction shader) | mostly too short, never slow; the measured case, large layers, is always counted. K reports B with R0, so the main loop sees it on the first day |
| 0068 changes which core goes first, and a hidden race in a program shows | only with `calls`; a console has the same freedom |
| `cpu` makes a program that is just fast enough miss frames | that is its purpose, but memory times are still missing: a pass here is not a pass there |
| Code rewritten just before a block that is already translated | the block keeps its old wait of a few cycles; a state load translates again. Two equal runs stay equal; a run that loads a state in between may differ by those cycles. Named in the guide |

## 12. To measure on a console (New and Old; the plan is buildable without it)
| # | What | How | What it decides |
|---|---|---|---|
| 1 | **One layer without a texture**; triangles of 8, 25, 50, 200 and 2,000 pixels; one layer with blending, with a depth test that rejects all, with 2 and 3 textures, other texture formats, a texture in VRAM, 16-bit target | the chip's own time for 1,000 triangles or 4 layers | "the larger of", and a cost per kind of pixel |
| 2 | A signal nobody waits for; a wait on something already signalled; mutex, semaphore, ArbitrateAddress, ClearEvent, an empty SendSyncRequest; round trip core 0 to core 2 on New | ticks per call, 1,000 calls | the split in 5.1, the other call costs, and with them the fills |
| 3 | A branch taken always, never, every second time, every eighth; call and return | cycles per pass | whether any fixed branch cost is honest |
| 4 | Loads into eight registers with a moving address, and into one with a fixed address; a barrier alone, LDREX + STREX alone | cycles per pass | the 4 KB read row; the +30 |
| 5 | `svcGetSystemInfo(0x10001)`, parameters 1 and 3 at both clocks | result and value | whether parameter 1 may answer 1 (patch 0066) |
| 6 | `nfc:u` and `mvd:STD` with and without the module in the app's list | `svcinfo` | hiding `nfc:u` |
| 7 | The cache clean call: 4 KB, 64 KB, 256 KB, 4 MB, whole heap, dirty and clean, both clocks; the time from `C3D_FrameEnd` to the first command, with and without `GX_CMDLIST_FLUSH` | ticks per call | whether the 16,000 ticks are the clean at all, and its cost by size |

## 13. Cost and build order
Opus: this plan, its review, this revision, one as-built review, one at a time; sonnet: K and L side by side. In phase 54 the core lane took 18 minutes, the library lane 34 and the fix round 11 [M]; with 0069 and 0073 new, about an hour for each lane [I], builds included.
**Builds:** one dev core on the Mac, kept up to date. Then, still without a release build, T1's host program on Linux and Windows: seconds, and it finds most of what could break R3. Only after R0 to R2 and R4 to R7 are decided on the Mac: freeze lazpy.12 and build all three systems at once. On Windows and Linux part e runs first. If R3 misses there, the one fix, or taking out 0070 to 0073, costs a second build on all three; as drawing is last, no other patch is redone.

## 14. Review: what was not taken, or taken in another form
All four blockers and nine smaller points hold; I checked them against the source and recalculated the 84 rows. Three differ in form:
- **B1, budget in vertices:** taken as a budget in shader steps, because a vertex of a 100-instruction shader costs about ten times one of 10. The rule for few large triangles is added.
- **B2, "that is what `calls` is for":** not so. `calls` takes only about 1,740 of the 15,500 ticks, as most are calls it does not touch. The 8,000 ticks for Old are taken. For the same reason the fills go to 111 and 80, not 106 and 78.
- **Patch numbers:** `calls` and `cpu` are now 0067 to 0069 and drawing 0070 to 0073 (the review's 0071, 0072, 0073 and 0067 to 0070), so that a drop of `draw` leaves no gap and nothing to redo.
