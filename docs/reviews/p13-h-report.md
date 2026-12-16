# Lane p13-h report (laz-1300; items 1108/1111/1112/1115): host ABI 10 and completed-frame accounting

Worktree .claude/worktrees/p13-h, branch p13-h (base 38802aa). Nothing pushed, nothing on main.

## Commits (identity no-reply, trailer Claude Sonnet 5.5)
- e766f2a host: ABI 10 debug calls, completed-frame accounting, stereo touch (laz-1300 lane H)
- 342e6d6 tests: lane H gate runs each check in its own process, mic needs citra_input_type=frontend
- a8aaf56 tests: layout test follows ABI 10 (192 rows, result 368 bytes)

## Gate lines (word for word)
- make check && make && make test-host: "make-chain exit=0", "test-host: 308308 checks, 0 failed", "test-savedrain: 0 failed"
- Live gate (tests/gate_p13_h.py, core runs/p13/h/core-c2a.dylib, last full run g5):
  - H break: PASS stop 8 at 0x1019dc, completed frames 19, abs 120 -> 121
  - H step: PASS pc 0x1019dc -> 0x1019e0, r2 0x78
  - H save_refused: PASS while stopped rc -2; after azh_run rc 0
  - H mic: PASS delivered 479749 due 479749 abs 600 in both runs
  - H touch: PASS (200, 100) -> [(200, 100)]; (250, 60) -> [(250, 60)]; (0, 0) -> [(0, 0)]; (319, 239) -> [(319, 239)]
  - H watch_absent: PASS rc -9: azh_watch needs a newer libazahar core (this core lacks the export) (core: Azahar 2126.2-lazpy.4)
  - H old_core: PASS "run 30 ok; break, step, regs refused with -9" in run g3 (runs/p13/h/g3.log, while MAIN build-core was still lazpy.3). In g5 it FAILED only because step B replaced MAIN build-core/azahar_lazpy_libretro.dylib with a lazpy.4 core at 04:33 (it now exports lazpy_break). Not a host fault; rerun old_core needs a real lazpy.3 core.
- ABI 9 callers refused: tests/python/test_abi.py parametrize [4,5,6,8,9]: "host abi 9, Python abi 10" (passes).
- Fast suite (LAZ_CORE=MAIN build-core, which is lazpy.4 by then): "2 failed, 1004 passed, 19 skipped, 184 deselected". Fixed/cleared after: test_memory layout test (abi 10, 192 rows, result 368; passes, a8aaf56); test_live_harden::test_alone_appearing... failed under load 175 and passes alone ("15 passed in 55.32s").
- tools/map_check.py: FAIL "docs/map/plans.md:7: docs/status/lazpy/4-not-started/ is gone" - pre-existing on the base (status folders moved on main), not from this lane; docs/status and maps untouched.
- make check also ran clean in the worktree (clang-analyzer, -Werror).

## Planted faults
- (a) abs frame counted per retro_run: RED (H break: last_frame 122 != 101 + frames_run 19).
- (b) mic tick on continuation retro_run: RED (mic delivered plain 479749 vs breakpoint 480551).
- (c) touch mapping left at 400x480 (set_stereo ignored): RED (test-host: 1 failed, the stereo pixel round trip; note x=200 alone reads back 200 in the self-consistent model, the frame pixel check fx=x+40, fy=y+480 is what catches it; the live touch check also reads the real core).
- (d) azh_watch missing from libazhost.exports: RED (test-host "FAIL break and watch are exported"). The Mac link itself does not fail (an export list may omit names); the check is the exports test.
- (e) save while stopped accepted: RED (H save_refused: save while stopped rc 0, want -2).
All reverted; tree equal to commits (git status clean except untracked dl symlink, not committed).

## Anchors corrected
- C naming: azh_watch was a typedef; now `struct azh_watch` + `typedef azh_watch_t` (as azh_stats), azh_batch.watch is azh_watch_t[]. Python Watch struct unchanged.
- Touch under sbs_full: frame 800x960, bottom at (40,480); the old 400x480 mapping read x=200 as 40 and doubled y. Caller x,y stay 320x240 coordinates.
- A step/stop with frame_done 0 is not a frame: azh_run frames_run is i-1 for the open frame, no shots, watch rows, heartbeat, input advance; the continuation run(1) completes the frame and counts exactly one (abs 120 -> 121). The app's log lags one frame, so the check compares the steady offset 5 frames later.
- Mic needs option citra_input_type=frontend; azh_open works once per process (gate runs one child per check).
- HOME: C1 already had HOME_BIT 0x1000 and id 14 only when on (verified); no input.c HOME change needed.

## HOME mechanics
The host sets nothing itself. The caller (lane P) calls azh_set_option("citra_lazpy_home","on") only when HOME is wanted and the core is lazpy.4; options.c then calls azh__input_set_home(1). It is not in options-lazpy.txt (stays 6 keys); a lazpy.3 core refuses the key (AZH_E_ARG).

## For lanes P and LV
- API (all need core lazpy.4, else AZH_E_NEEDS_LAZPY_CORE -9; need phase BOOTED else AZH_E_ORDER):
  - int azh_regs(uint32_t tid, uint32_t out[83]);   tid 0xFFFFFFFF = stopped thread (AZH_TID_STOPPED)
  - int azh_set_reg(uint32_t tid, uint32_t idx, uint32_t value);
  - int azh_step(uint32_t n, azh_result *out, int32_t *done);   n 1..10000; marks the host stopped; out gets stop_*; reason 10 on thread switch
  - int azh_break(int32_t op, uint32_t addr, int32_t *count);   op AZH_DBG_ADD 1 / DEL 2 / CLEAR 3; max 64; JIT only (interpreter -> AZH_E_UNSUPPORTED)
  - int azh_watch(int32_t op, uint32_t addr, uint32_t len, int32_t kind, int32_t *count);   len 1..4096, kind AZH_WATCH_READ 1/WRITE 2/RW 3 (host's guess, core encoding unverified); -9 until the core exports lazpy_watch
- Stops: AZH_STOP_BREAKPOINT 8, WATCHPOINT 9, THREAD_SWITCH 10; a guest BKPT is still stop 3 (guest_break). azh_result gains stop_addr, stop_value, stop_size, stop_pc, stop_pc_exact, stop_tid (uint32, after fault_size; Result 368 bytes). Zero when no debug stop.
- Error codes: break/watch core -1/-3 -> AZH_E_ARG, -4 -> AZH_E_UNSUPPORTED; step -2/-5 -> AZH_E_ORDER, -3 -> AZH_E_ARG; regs/set_reg -2/-3 -> AZH_E_ARG; azh_save_state/azh_state_mem_save while stopped -> AZH_E_ORDER (host-side flag, cleared by the next azh_run, load, reset).
- azh_run semantics: a stop ends the batch; the next azh_run continues the same frame. frames_run counts completed frames only. Inputs with frame==1 in the resuming batch are applied at the start of the continuation but the core polls them from the next frame. The mic clock ticks once per frame, not per retro_run.
- python/_abi.py has the constants, Result fields, STOP_NAMES; _host.py _PROTOTYPES has NOT got the five new functions (lane P adds argtypes and methods; gate_p13_h.py shows ctypes use). AZH_MAX_FIELDS is 192 and the layout table is exactly full (192 rows): raise it before adding rows.
- The azhost CLI stop_name knows 11 names.

## Coordinator's four findings
1. Stop record has no read/write kind for watch stops: OPEN (host copies the 9 words; stop_value/addr/size carried; no kind field in azh_result). Needs a core field or kind in value; then add stop_kind.
2. Save while stopped: handled by the host-side stopped flag (not the core's), gate save_refused PASS and RED (e) proven.
3. azh_run counting all N frames on an early stop: fixed and confirmed (H break: frames_run 19 of 200, abs 120 -> 121 after the continuation).
4. citra_lazpy_exact_watch boot option: not set by the host; the caller passes it through azh_set_option (generic). OPEN for lane P: whether Emulator(...) sets it for watch use.

## Waits for step B / not proven here
- azh_watch live (needs the core's lazpy_watch; the C2a snapshot has none; step B core is now in MAIN build-core, host gate not rerun against its watch). The kind encoding AZH_WATCH_* must be checked against the core.
- PC (llvm-mingw) build and its .def export list: the Windows .def derives from libazhost.exports; not built here. Mac only.
- old_core gate needs a real lazpy.3 core now.
- Gate rerun on the B core (the coordinator said it will).

## Files and storage
- Outputs under runs/p13/h/ (core-c2a.dylib, g1..g5 and red/, g*.log): need storage rows (docs/storage/in-use.tsv left to the main loop). /tmp/libazahar-py-p13-h-report.md (this file), /tmp/p13h-*.log/.sh scratch.
- hours.tsv row left to the main loop. Untracked `dl` symlink in the worktree not committed.
