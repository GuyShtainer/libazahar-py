# S0 report (phase 20 shared base), banked at the usage limit
Branch p20-s0, its own worktree.
Commit: 6e00766c (WIP, only the fast run was still open). docs_check PASS, status_check --strict-handoff OK before it.
Done: _split.py (run, audio_count raise NotImplementedError), _hooks.Hook, class defaults, _run_plain + new run, changed() calls,
five refuse_in_callback lines, thin methods, U5 (tests/python/test_p20_gate.py + tests/data/p20/run_request.json, taken before any edit).
U5: "1 passed in 0.43s" on the unchanged code.
Fast run: in progress, log MAIN/runs/p20/s0/fast.log. Command to repeat it, from the worktree:
    export PYTHONPATH=$PWD/python:$PWD/tests/python LAZ_HOST=<MAIN>/runs/p19/mac/v1.6.0/libazahar-py-host-1.6.0-macos-arm64/libazhost.dylib
    export LAZ_CORE=<MAIN>/runs/p19/mac/v1.6.0/azahar_lazpy_libretro-2126.2-lazpy.5-macos-arm64/azahar_lazpy_libretro.dylib
    F=($(grep -lE "emulator|_client|wireless|live" tests/python/test_*.py)); nice -n 10 python3 -m pytest -q -rs -p no:cacheprovider -m "not slow" $F

## Result (replaces "in progress" above; no repeat needed)
Fast run, rc=0: "1369 passed, 39 skipped, 203 deselected, 40 warnings in 686.49s (0:11:26)". Nothing left to run for S0.
Not proven: the worktree has no build/, so the skips include test_memory (5), test_profile_format (12), test_p13_app_symbols,
test_title, test_elf (needs_core / test app). U5 was never seen red (S0 has no planted fault). No emulator boot.
The commit keeps its WIP subject: not amended, so lanes already made from it do not diverge.

## For the lanes
- Lane functions, emu first: _hooks.on_frame/on_stop/on_log/on_save_written/stop_run; _freeze.freeze/unfreeze/press/release/keys;
  _record.record. The thin methods do not call emu._live(): each function must. Hook(remove_callable).
- _split._stop_request: None = no part loop. L1 sets "" when the loop starts and None before run_ended (request_stop relies on it).
- DEFAULT_EVERY = 1 is in emulator.py (the signature needs it there): L2 imports it, no second constant.
- run_quietly(audio=True) raises ArgumentError; with a capture on, StateError.
- changed("reg") carries what the worker got: tid is AZH_TID_STOPPED for set_reg(tid=None), which public set_reg refuses.
- StateErrors from _split are annotated through emu._client.annotate (a fake emulator needs it on error paths).
- nfc_wait_searching inside a callback refuses only through run(): if the guest already searches it returns 0, unlike the
  plan's table (the plan's "five lines" followed).
- L1: a guest exit calls self.close() in _run_reply, also inside run_quietly in a callback: a deferred close must cover it.
- Docs: none needed from S0. Hours row and status files: main session.
