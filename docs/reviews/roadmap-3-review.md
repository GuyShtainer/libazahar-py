# Review of roadmap 3 (phases 29 and 30)

Reviewer: opus, 2026-12-25, read-only. No core was built, no emulator started, nothing committed. Reviewed: `docs/plans/roadmap-3.md` rev 0 ("the plan"), together
with the three answers to its section 7: the draw list may wait; the call log **shows everything**; lighter states are built **even below 30 %**.
`AZ` is the patched source tree of lazpy.6, `src/`. **[I]** marks my own inferences; the rest was read at the place cited. One small check ran on the host: the pytest
fixture order (S15).

## Verdict: no blocker, 16 should-fix, 7 nits. May be built after the revision: **yes**

The three answers make the plan smaller: the hiding code goes, the 30 % gate goes, and I recommend cutting `who_drew` now.

## Blockers
None. S1 to S3 come closest: as written, `waiting()` gives wrong or empty answers in cases the feature exists for.

## Should fix

### Call log (4.1)
**S1. `waiting()` can name a hang that is not one, and a failed call can leave no row.** `SVC::SendSyncRequest` (`AZ core/hle/kernel/svc.cpp:663-690`) returns on a bad handle
**before** `RegisterRequest`. The plan leaves 0x32 out of the svc rows, so that call appears nowhere. When the other side has closed the session, the request is registered, then the
call returns `ResultSessionClosed`: no reply is ever recorded, the row stays "Sent", and the thread runs on.
*Change:* the svc hook handles 0x32 too. If it returns an error, close the thread's open service row with that result, or write an svc row if there is none. Add both cases to C1 or C5.

**S2. After a state load `waiting()` is empty, although "load a state just before the hang" is the normal use.** The load makes a new recorder (`AZ core/core.cpp:974-977`), and the
plan empties the thread table. A thread already inside a call has no record. Its later reply reaches `SetReplyInfo` without a record, which logs an error and calls nobody back. Switching the log on
late has the same effect.
*Change:* after a load and after `watch()`, fill the table from the kernel's thread list: thread, wait status, "waiting since before the log, call not known". Say so in the guide. Add a row: save during
C2's hang, load, `waiting()` still has that thread.

**S3. Reset is missing from the plan.** `System::Reset()` keeps the recorder, with its switch, callbacks and old records, and puts it into the new kernel (`AZ core/core.cpp:839` and `:500`). Binding again in
`OnReload`, which `retro_reset` also calls (`AZ citra_libretro/citra_libretro.cpp:571`), can then bind twice and log every call twice; old records can meet reused thread numbers [I].
*Change:* on every reload unbind first, give a fresh recorder, write a mark row "reset" or "state loaded". C3 gets a reset beside the load, and checks that no row is doubled.

**S4. Two ways to switch on again are named.** Section 2 rule 2 says the host sends the switches again (`host/controls.c:452-479`); 4.1 says the core binds in `OnReload`.
*Change:* choose one. The host's way is the tested one and serves the draw list too; the core then only drops its old binding.

**S5. A half-written row can be read.** One call makes up to three callbacks (Sent, Handling, Handled), so a row is changed after it was written. The mapped file does survive a killed worker (`MAP_SHARED` in
`host/hostmap.c`, a file mapping in `host/plat/win_compat.c:179-199`), but nothing marks a row as whole.
*Change:* a sequence number per row, made odd before a change and even after it, with release order. Python skips an odd or changed row and counts it. Add a torn row to C5.

**S6. The table of 64 threads has no rule for the 65th thread or for ended ones.** *Change:* reuse the rows of ended threads first, then count what did not fit and let `waiting()` say so. Only a real wait status counts
as waiting, so an ended thread never does.

**S7. Files and folders get neither a port nor a function name.** The recorder fills `function_name` only through `parent->port` (its header says so), so Read, Write and Close would be nameless. The
session's name, which first act 1 wants to use, is the **path**: `GetName()` returns "Path: ..." and "Directory: ..." (`AZ core/hle/service/fs/file.h:46`, `directory.h:18`).
*Change:* take the function name from the session's own handler; show the path, which is useful in a debugging log. Then correct 4.1's sentence "File names ... are not in the words but in buffers": file names **do** appear.

### Private data, now that everything is shown
**S8. What goes, what stays, what the user is told.**
- **Goes:** the open list, "words hidden", the seed rule, `last(private=True)` (an argument that would mean nothing but be promised for all of 1.x), the hiding half of C5 with its fault, "`calls.ring` is gone" in C4, the
  special deletion of the ring, and "the private-data list" in section 5 step 1. Section 7 question 2 becomes the answer.
- **Stays:** C5's count of lost rows, plus S5's torn row. The ring is treated like `host.map`: deleted at the next boot (`python/libazahar/_client.py:147`) and when a live session ends (`_live_holder.py:1767`, which
  must name it, or each folder in `_ended/` keeps 1 MB). An old `calls.txt` is deleted at boot too, or a later crash is explained with the wrong run.
- **The guide says**, beside `calls=True`: the log shows what the app and the system exchange, unhidden. Examples read in the code: the profile's user name and friend key (`frd.cpp:93, 109`), the console's
  number (`am.cpp:2956`), content seeds in a request and in an answer (`fs_user.cpp:1342, 1374`), step counts (`ptm.cpp:117`), title numbers, file paths. They are real only if the user's emulator holds
  real console data. Text typed in the keyboard and file contents are not copied. The places: `calls.ring` and `calls.txt` in the work folder, **one pair per job folder of a pool**, the session folder and its `_ended/` copy, the output
  of `calls NAME`. Look at them before posting; keep the work folder out of git.
- **Does libazahar-py send or publish such a file by itself? No.** The GitHub workflows upload only the core and host packages (`core-win64.yml:213`, `host-bin.yml:89, 151`); release archives are made with `git archive`; our
  `runs/` is ignored; no example uses the log; the package has no upload code. One path to guard: GitHub's test logs are public and pytest prints error texts. *Change:* the error text **names** `calls.txt` and never quotes its lines,
  and `end.json` gets no tail of it, unlike `host.log` (`_live_holder.py:1740`).

### Lighter states (3.4, 4.2)
**S9. Phase 29's measurement is still needed, but for other things.** It no longer decides whether to build. It decides (a) which costs to remove, (b) whether level 1 is worth its size, (c) whether to keep the buffer while rewind is on, and (d) what the
release text may promise. *Change:* replace the 30 % rule in 3.4, section 4's table ("only if 3.4 says so"), 4.2's acceptance, 4.6 and section 7 question 3. Drop "roughly 1000 frames a second" until it is measured.

**S10. The measurement cannot be done with the cores the plan names.** `tools/build-core.sh:182` strips the core. The copy in use, the shipped lazpy.6 and the dev core kept from phase 25 all lack `SaveStateBuffer` in `nm`,
so `sample` would show no names. *Change:* use the unstripped link output under `build-core/build/bin/Release/`. It has the names; it lacks `lazpy_lid_set`, so it is older than lazpy.6, but no lazpy.6 patch is listed for `savestate.cpp`:
its shares hold, its seconds are taken from the shipped core. Check first that it loads.

**S11. A cost is missing from the list.** `CompressDataZSTD` makes `std::vector<u8> compressed(ZSTD_compressBound(n))` (`AZ common/zstd_compression.cpp`), which writes about 304 MB of zeros before every packing. *Change:* add it to
3.4 step 2, and let 4.2's own call pack into memory that is not cleared first. Do not stream without the size: old cores read it from the frame header.

**S12. Running out of memory and packing errors are not handled in the plan.** On a zstd error the shared function returns an empty vector, and today's code would return a "state" that is only a header. *Change:* the own call throws on a zstd error or a failed allocation;
`retro_serialize_size` already catches that and the host reports a failed save. Free the buffer then. Add one fault row: the packer fails, `StateError` comes, the next save works.

**S13. New acceptance for 4.2 and S1.** `tools/state_times.py` takes one core and judges fixed limits (1 s, 2 s, 10 s); its `--plant slow` trips those, not a comparison, so S1 as written can pass on a core that is not faster.
*Change:* a small compare step over two of its JSON files, both cores in turn, 10 rounds:
- in **both** scenes the median raw save is faster by more than the spread of the rounds; file save, both loads and the 60 frames after them are not slower beyond that spread;
- packed size at most **1.15** times the old one (1.5 is far above the 1.08 that was measured);
- planted fault: the new core's times plus 5 %, or the two files swapped, must turn it red;
- if it is only equal, the patch leaves the branch: "build it anyway" covers a small gain, not none.

**Is level 1 worth it?** The plan's own numbers: small app 0.03 s saved for 18 KB more, large scene 0.12 s for 1.0 MB more (both 8 to 9 %). With the default `max_mb` of 1024 the size hardly matters, so yes for large apps, no real effect for small
ones. Judge it apart from the copies: the dev build gets a switch for the level, and level 1 stays only if it alone saves at least 0.05 s in the large scene. Otherwise keep level 3.

### Draw list (4.3)
**S14. Cut `who_drew` and `lazpy_draw_limit` now; keep the plain list.** The list itself is sound: `DrawArrays` contains the accelerated path, so a hook at its top sees every renderer, and all fills and copies pass the two functions in `gpu.cpp`. The search is not:
- It costs about 8 loads and replays (3 to 9 s by the plan) and starts from an in-memory state, which does not carry the SD folder: an app that writes files writes them 8 times.
- A skipped draw is not free of traces. The skip must come after the time is counted, reset the immediate-mode attribute counter and the geometry pipeline, and it changes `primitive_assembler.IsEmpty()`, which chooses the path of later draws.
- Apps that draw with the CPU have no draws; a frame may end with a half-drawn target.
- It carries two of the three live rows (D2, D3), one export and both unproven first acts.
*Change:* 45 exports, D1 only, no `--at` in V1. `draws()` with targets and textures already narrows the search; `who_drew` can come later in Python plus one export if someone asks. `lazpy_frame` must skip a frame that is still open, as `run_with_tex` does (`host/controls.c:86-93`).

### Tests, lanes, records
**S15. Phase 29's tests: the causes are right, the inputs of S2 and S3 are not all there.** By count, the 14 setup errors are 12 rows of `test_p26_live.py` (all but the two tone rows) and V2 and V3 of `test_p22_live.py`. I ran the fixture order: a module-wide automatic fixture that skips runs before a
module-wide boot, and every row skips. For phase 30:
- S2 wants Windows fixtures of 1.6.0 and 1.8.0. On the Mac `runs/release-fixtures/` holds only Mac ones and `runs/p27/fixture-win` is empty. *Change:* name where each lies, or who makes it, before step 3.
- S3 with lazpy.6 as the old core needs a new kept core, `LAZ_CORE_OLD6` or a changed `old5_core` (which insists on 21 names), its option in `tools/clone_check.sh`, and changed rows in both skip lists and three workflows. *Change:* give this to lane A.
- O1's 3 % is inside the measured spread (Mac rounds of one core: 3587, 3975, 3974), and no fault can turn it red. *Change:* at least 7 rounds in turn, a limit from the spread, and a run with the log **on** as the check that the script sees a slowdown.
- C2 proves the thread table only if the ring has wrapped. *Change:* a busy second thread in `hang=N`, and check that the lost-row count is above 0.
- "No two lanes write one file" is not true yet: B and C both add to `test_p30_live.py`, `host/controls.c` and probably the host header, `_abi.py` and the guide. *Change:* two test files, and lane A places all shared rows and empty functions (all names in the export list need a body, or the link fails).

**S16. The USB record proves less than 3.3 says, and the guide text understates it.** The figures match their record. They prove that the SSD removes the delay and that our code adds 0.02 s. They do not prove that the disk alone explains 4.8 s: the copy test took 0.61 to 1.44 s, the SD part of the slow
saves 1.2 to 5.4 s, and the item itself says "the USB disk, alone or with that scan". *Change:* "slow on the USB disk (the disk itself, many small files or the virus scan: not separated); gone on the SSD". Guide: "a file save took 4.8 s on a USB disk and 0.6 s on an SSD".

## Nits
- Section 3 has no 3.1.
- 3.2, tone row: starting the skip text with "the source-built test app:" lets the existing wildcard rows match; no new list rows are needed.
- S2's fault, one byte flipped 100 before the end: zstd writes no checksum here, so whether it is refused depends on the file. It was seen refused on one old fixture. Try it on the two used, or cut the file short instead.
- 4.4's drop order names the draw list before `who_drew`, a part of it; S14 removes the question.
- Section 6 lacks "a 1.8.0 client on a 1.9.0 session: old verbs work". One row in V1's test.
- C1 is the common case but asks for the battery only. A file read in the same boot would prove S7 at no extra boot.
- Hours: 4.0 to 7.5 is believable (phase 25, the nearest in kind, took 6.15; phase 27 took 2.37 against 2.0 to 4.0 here). Without the hiding and `who_drew` I expect the lower half [I]. The drop order needs no second release core, since all drops fall before step 6.

## Checked and found right
Old states load on lazpy.7 and new ones on lazpy.6: the loader checks magic, title and revision, and any zstd level opens. r0 to r3 and the result can be read around `CallSVC`, and the caller is still the current thread there. Replies of services
that work in another thread are written on the emulation thread. The switch in the recorder is tested at each call today. Nothing in the plan breaks the 1.x promise once `private=` is gone.

May be built after the revision: **yes**
