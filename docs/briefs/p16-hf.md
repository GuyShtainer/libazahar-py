# laz-1600: fixes from the review of the new host C code (lane hf, worktree `.claude/worktrees/p16-hf`, branch `p16-hf` from the base commit named in your dispatch)

Standing rules: `docs/map/rules.md` first, then `~/.claude/c-golden-rules.md` and `~/.claude/python-golden-rules.md`. Commands: `docs/map/runners.md` (Mac section). What you fix, with evidence: `docs/reviews/p16-hrev-report.md`; its finding numbers are used below.
`<MAIN>` = the main checkout, the first path `git worktree list` prints. `<OUT>` = `<MAIN>/runs/p16/hf`, the only place in `<MAIN>` you write to.
Stop rule: if the code contradicts an anchor below, stop and report. Grep each anchor; line numbers move. Commit in the lane per step, exact paths, identity
`Guy Shtainer <293649481+GuyShtainer@users.noreply.github.com>`, trailer `Co-Authored-By: <model> <noreply@anthropic.com>`. Never on main, never `git stash`, no push, no merge, no agents.
Machine: Mac, fake cores only: no emulator, no core build, no lock. Write C that the Windows (mingw) and Linux (gcc) builds take too. `df -h /System/Volumes/Data` before the build; stop below 8 GB free.

**Must not touch:** `core/`, `tools/`, `.github/`, `docs/map/`, `docs/storage/`, `docs/USING.md`; in `python/` only `_host.py` and `_abi.py`. `AZH_ABI_VERSION` stays 11, `size_result` 368, `n_fields` 201, no struct changes.

## Steps
1. **The layout call takes the caller's size (finding 1).** New export `int azh_abi_layout_sized(void *out, uint32_t size)`: `out` NULL, or `size` not `sizeof(azh_layout)`: `AZH_E_ARG` with both sizes in the text, nothing written. Else what `azh_abi_layout` does today.
   `azh_abi_layout(azh_layout *out)` stays exported and now writes only the bytes before `fields[]` (`offsetof(azh_layout, fields)`), with `n_fields` 0. Its comment in `host/azhost.h` says why: older callers pass a shorter record.
   `host/libazhost.exports` 39 -> 40, and the 39 in `tests/host/test_abi11.c`. `print_layout` in `host/azhost_main.c` uses the sized call; `tests/mic_gate.c` reads only the head and stays.
   Python: `_host.py` binds and calls the sized one with `ctypes.sizeof(_abi.Layout)`. A library without that name must still end in the error the name check gives today. The tests that call `azh_abi_layout` for its rows (`test_abi.py`, `test_abi_layout_y.py`, `test_memory.py`) move to the sized one.
   Test (Python, `test_abi.py`): the old call on a 7,732-byte record inside a larger buffer filled with 0xA5: `size_layout` is 10292, `n_fields` 0, every byte from offset 52 on is still 0xA5. The sized call with 7732: `AZH_E_ARG`, all bytes still 0xA5.
2. **A refused batch leaves no old packets (finding 2).** `azh__net_batch_begin()` becomes the first thing `run_checked` in `host/api.c` does after its assert.
3. **A state load switches wireless off, as a reset does (finding 3).** The link is not in a state, and the console address the guest reads comes from the state. After a load that worked (slot and raw), when `azh__net_on()`: `azh_net_enable(NULL)`. "Loading a state keeps the switch" in `docs/HOST-API.md` becomes the opposite, with: to go on, `azh_net_enable(mac)` again after the load.
4. **Refused calls change nothing (finding 6).** `azh_reset`: the event-list and wireless drops go below the `AZH_E_ORDER` check. `azh__state_load` and `azh__state_mem_load`: the drops go below the checks that can refuse the path or the bytes, so a refused load keeps the list, the packets and the switch. A load that fails later, when the guest may have changed, drops both.
5. **The core's byte count (finding 7).** In `host/net.c`, where the core's take returns 0: a count above the buffer size is `AZH_E_CORE`, with nothing parsed.
6. **Text (findings 4, 5, 6, 8).** `docs/HOST-API.md`: an event refused at frame N leaves that frame's input records and earlier events applied, and the batch's packets are lost; a wireless overflow hides the stop reason of the same frame; when the core refuses packet K of an `azh_net_put`, packets 0 to K-1 are already in, so do not repeat the call.
   `host/azhost.h`, comments of `azh_camera` and `azh_net_enable`: missing exports come before the open frame. Remove `azh_run_batch` if grep finds no caller in the repo.
7. **Tests.** Copy `<MAIN>/runs/p16/hrev/work/t/tests/hostfake/test_netrun.c` to `tests/hostfake/` (read it first; the report says how it links: every `host/*.c` except `azhost_main.c`, a `build/netcore-all.dylib`, no stubs). Make rule `build/test-netrun`, prerequisite and run line of `test-host`, and `clean`, in the macOS part only, as `test-netbind` has.
   Its "started with any argument" part, which prints the old behaviour of findings 2, 3, 4 and 6, becomes checks of the new behaviour in the normal run: steps 2, 3 and 4 here, and for finding 4 what the text now says.
   `tests/hostfake/fakecore_net.c`: `lazpy_net_put` also refuses `len != 20 + size`; a lever that makes `lazpy_net_enable` return -1; a lever for a byte count above the buffer. New checks: core -1 on enable is `AZH_E_ORDER` and wireless is off; run, enable again, take gives 0 bytes; step 5.
   **Plants, each RED, then removed:** the packet hook in `run_frames` removed; step 2's line back at its old place; step 3's switch-off left out of the raw load; the old layout call clearing `fields[]` again. This Mac's make compares whole seconds: delete the test's binary after every plant and every `git checkout`.

**Gate, once**, output to `<OUT>/gate.log`: `make check && make && make test-version && make test-host` exit 0 with every program at 0 failed; `sh tools/check_darwin_make.sh` says `same as v1.5.0`; `python3 -I tools/docs_check.py` no FAIL;
`nice -n 10 /usr/local/bin/python3 -m pytest -q -m "not slow"` no failure (the default `python3` has no pytest; other sessions load this Mac, so rerun a timing failure alone before judging it).

**Report** to `/tmp/libazahar-py-p16-hf-report.md`, at most 60 lines: verdict, gate lines, each finding with its commit, plants, anything left. Reply in 15 lines at most. If you run out of room, commit, write what is left in the report and hand back.
