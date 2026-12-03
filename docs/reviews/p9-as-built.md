# libazahar-py phase 9: as-built review (laz-909)

Reviewer: opus, read-only, adversarial. Scope: `git diff v1.3.0..125d091` (main HEAD 650f4ec only adds the dispatch
commit). Brief: docs/briefs/909-review.md. Date 2026-12-03.

## Verdict: SHIP WITH CHANGES

No blockers. The core patches, the ABI 6 host and the Python layer look right as built. The changes needed before the
v1.4.0 freeze fall into two groups: first, user-facing docs for exact inputs and the fault hook that the design
required and that are missing; second, two proofs the design promised but that are not in the evidence: off-path
byte-exactness, and old states on the PC.

Counts: 0 blocker, 6 should, 12 nit.

Gate lines run by this review (no emulator):
- `python3 -m pytest -q -m "not slow" tests/python`: 438 passed, 11 skipped, 108 deselected (rc=0). (.venv is absent
  on this Mac, so system python3 was used.)
- `python3 -I tools/release_check.py --self-test`: 66 of 66 cases passed. This includes the new inherit self-test:
  every check passes on its baseline, and every plant goes RED on its own reason.

## 1. Core patches 0012-0015, 0000, 0005 (against p9-design item 1)

- The source archive is untouched. core/PIN and core/PIN-nokeys change only LAZPY_REV 2→3. The SRC/archive hashes
  are identical. OK.
- ABI: host/azhost.h, python/libazahar/_abi.py and docs/HOST-API.md all say ABI 6. AZH_STATE_META_ABI stays 3. OK.
- Old states: the v1.0.0 fixture (the same lazpy.2 core as v1.3.0) loads on the Mac dev core. See S4 for the gap.
- Six exports: the same six names appear in release_check.py:72-73 (EXPORT_EXTRA), gate_f2.py:255-256,
  core-win64.yml:280, build-core-win64.sh:182 (count 6) and the .def lines in 0012/0014. The signatures
  `int lazpy_exact_inputs(int)` and `int lazpy_fault(int, struct lazpy_fault*)` (20-byte record) match
  _abi.py/USING. OK.
- 0012:
  - The hook runs at the top of GPU::VBlankCallback, before PDC0 is signalled. It runs only when g_vblank_hook is
    set, which happens only while the flag is on.
  - The exact-mode refusal covers a playing movie, a recording movie and a pending movie path.
  - retro_deinit clears both the flag and the hook.
  - With the flag off, UpdatePadCallback and IR UpdateCallback are refactored into WritePadEntry(false) or
    WriteEntry(), then the slider, then the reschedule. By reading, this keeps the order of the old code.
  - Unproven: off-path byte-exactness against lazpy.2 by digest (S1).
- 0013:
  - Guarded `#if defined(_WIN32) && defined(__GLIBCXX__)`, so MSVC and macOS builds are unchanged.
  - VmaRWMutex has all six methods (LockRead/UnlockRead/TryLockRead/LockWrite/UnlockWrite/TryLockWrite) over
    SRWLOCK, which is the interface VMA's VMA_RW_MUTEX contract expects. `#define VMA_RW_MUTEX` comes before
    VMA_IMPLEMENTATION, and windows.h is included with WIN32_LEAN_AND_MEAN and NOMINMAX.
  - I did NOT open the Azahar/VMA source (dl/azahar-src is off-limits), so the call sites are checked against the
    VMA contract, not the vendored file. The PC dev DLL compiled and linked with it, which is indirect proof.
- 0014:
  - Fires only when g_fault_hook is non-null, which happens only while armed (host arms only when
    stop_on_fault==1).
  - Placement: Read is hooked on the non-optional path only; Write and WriteExclusive on the unmapped branch.
  - It reads the PC and writes only the static record; it touches no guest state. OK.
- 0015: `GetCurrentProcessorNumber` returns `GetRunningCore().GetID()`. The table entry is 0x11. It is read-only,
  so no guest state is written. OK.
- 0000/0005: notices cover every file 0012/0014/0015 touch, and the version suffix is -lazpy.3. OK.

## 2. host/ and python/libazahar/

- host:
  - The exact flag and the fault arm last one batch only: begin/end in mem.c, poll after each OK frame in run.c.
  - The stop order is brk, then fault, then debug.
  - Input records grow to 9 ints while script lines stay at 7 (fields 7-8 are zeroed).
  - query_analog index 1 gives the C-stick with y negated.
  - The layout rows were added in api.c. OK.
- python:
  - run/run_until take strict-bool exact_inputs/stop_on_fault. RunResult.fault holds a MemoryFault. CStick and
    `set_input(cstick=...)` are new, and `Emulator(..., elf=)` is keyword-only.
  - symbols is a read-only MappingProxyType, and watch/memory take names.
  - elf.py: all bounds are checked before slicing, and the file is never executed.
  - images.stats works without numpy.
  - CLI: --elf, --watch NAME[:SIZE] (rpartition), and --watch-every bounded at 100000.
  - Every new public name appears in USING section 20 except `elf.Symbol` (N5).

## 3. Tools and CI

- mkrelease.sh --inherit (v1.4.0 mode):
  - Inherits four assets (source, OpenSSL, system archives, testapp), each checked three ways: against v1.0.0's
    SHA256SUMS, against the pinned digest of that file, and against the repo pins.
  - Builds both core zips new. It refuses a macOS zip name or core bytes that v1.0.0 lists.
  - Builds one build tarball for both builds.
  - make_source_md/make_core_zip are correctly fed the macOS build.inputs and restore the Windows one.
- release_check.py:
  - v1.4.0 checks: both cores are new, LAZPY_REV is 3, notices are byte-equal, SOURCE.md has the new wording, and
    the Windows .def count matches EXPORT_EXTRA.
  - The macOS binary checks run when build-core/ holds the core. Otherwise they SKIP, and SKIP is a FAIL under
    --pre-push (line 1618). Self-test is green.
- build-core-win64.sh: the count is 6. core-win64.yml checks all six exports by name. OK.
- host-bin.yml:
  - Records MSYS2 package versions in SOURCE.md, with a grep that proves the gcc line landed.
  - macos-live.yml gains a `host: release` route.
- leak_baseline.py, restore_probe.py, pc-leak906.sh and tools/pc/devcore-win64.sh are measurement and dev tools. They
  are fine for their purpose, with small nits (N10-N12). devcore-win64 is clearly labelled never-a-release-path, and
  it waits on the shared lock rather than breaking it.

## 4. The known flip finding (a state with bytes flipped mid-file can load silently)

Judgement: document it in 1.4.0, do not fix it.
- It predates phase 9 (v1.3.0 behaves the same). Azahar's state body is a boost archive with no checksum. Only the
  flip at 209948 happens to land on a field the loader validates.
- A real fix (a sha256 of the body in our meta, checked on load) changes the meta format. That means a
  STATE_META_ABI bump and a new compatibility rule for old states. Doing it at the 1.4.0 freeze would put the 1.x
  old-state promise at risk for little gain: the threat is a corrupt file, not an attack.
- Action: S6 (a USING note). Plan the checksum for a later minor version with a META_ABI bump that still reads old
  states.

## Findings

### Blockers
None.

### Should (fix before the v1.4.0 freeze)
- S1 should: there is no A/B digest proving `exact_inputs=False` on lazpy.3 is bit-exact with lazpy.2 (p9-design X1
  "Equivalence": "to be proven by 904's A/B digest"). The off path rewrote UpdatePadCallback/IR UpdateCallback, and
  only code reading backs it. Add one same-script frame-digest run, lazpy.2 vs lazpy.3 with the flag off —
  core/patches/0012-lazpy-exact-inputs.patch; tests/python/test_exact_inputs_live.py.
- S2 should: USING section 4's exact-inputs text lacks the effects the design required users to be told. Circle
  values differ during a ramp, not only timing (the averaging history is flushed). Touch loses its one-frame lag. An
  extra HID ring entry and event signal happen per frame. Timing is not stock. Section 6 still says "the guest
  averages 3 polls" with no exact-mode caveat. Section 6a lacks the stock-core c_stick_and_touchscreen caveat from
  p9-api section 4 — docs/USING.md:151-155, 179-185. (The Python docstring already points at "USING section 4" for
  this.)
- S3 should: USING section 7's fault scope omits two things p9-api section 5/M5 required it to say. Single-word
  kernel/SVC pointer accesses to unmapped addresses are counted too. HLE block copies (Read/WriteBlock) are not —
  docs/USING.md:193-197.
- S4 should: old states are proven only on the Mac (the v1.0.0 fixture, same lazpy.2 core). No v1.3.0-written state
  has been loaded on lazpy.3 on either machine, and none on the PC at all. 911.2 defers this, so 911 must run it —
  runs/p9/901 preflight; tests/python/test_release_fixture.py (it checks only the frame count and that the log
  advances).
- S5 should: `Emulator(app.elf)` now parses the ELF on every construction. Any parse error other than NoSymbolTable
  (an unterminated name, a bad symbol size, a link past the section list) now raises ArgumentError for an app that
  v1.3.0 ran. That is a 1.x behaviour regression for the implicit path. Catch ArgumentError there, fall back to an
  empty table with a warning, and keep raising for an explicit `elf=` —
  python/libazahar/emulator.py:256-266.
- S6 should: USING should say plainly that states are not integrity-checked: a corrupted state file may load and run
  wrongly instead of being refused (finding 4 above) — docs/USING.md, the state section.

### Nits
- N1 nit: `catch (...)` in lazpy_vblank_hook swallows silently. In lazpy_exact_inputs it returns -1, which the host
  reports as "movie" even when an exception caused it — core/patches/0012-lazpy-exact-inputs.patch:48, :71.
- N2 nit: the lazpy_fault_first/lazpy_fault_count statics are plain non-atomic. This is fine while only the CPU
  thread writes and the host reads between frames. Add a comment that says so —
  core/patches/0014-lazpy-fault-hook.patch:27-28.
- N3 nit: retro_deinit nulls the hook but does not reset lazpy_fault_count. The next arm clears it via lazpy_fault,
  so there is no user effect — core/patches/0014-lazpy-fault-hook.patch:7.
- N4 nit: `_fault` maps any kind other than STORE to "load", so an unknown kind would be mislabelled rather than
  refused — python/libazahar/emulator.py:547.
- N5 nit: `elf.Symbol` is described at docs/USING.md:348 but not listed among the section 20 names that the 1.x
  promise freezes — docs/USING.md:659-660.
- N6 nit: AZH_SCRIPT_INTS has no `const.` layout row next to AZH_INPUT_INTS — host/api.c:196.
- N7 nit: elf.py does not check that the linked string-table section is SHT_STRTAB. It is bounds-safe and only
  gives garbage names — python/libazahar/elf.py:85-93.
- N8 nit: runners.md:131 lists lazpy_exact_inputs/lazpy_fault for the core that `fetch.sh --lazpy-core` fetches,
  which is still v1.3.0's lazpy.2 until 911. It also lists "lazpy_libretro", which is not an export (that predates
  phase 9) — docs/map/runners.md:130-131.
- N9 nit: a fault in a frame whose rc != AZH_OK is never polled, so the batch reports the frame error and drops the
  fault record (the next arm clears it) — host/run.c:391.
- N10 nit: pc-leak906.sh uses the default name `base` for the workdir but `baseline` for the tee file, and it
  hard-codes /d/lazpy/p7/w10 for the venv and cenv — tools/pc-leak906.sh:23-25.
- N11 nit: leak_baseline.py `--option` without `=` raises a ValueError traceback, not exit 2 —
  tools/leak_baseline.py:104.
- N12 nit: restore_probe.py does not catch a failure of the maker emulator, so it ends with a traceback rather than
  the documented exit codes 0/1/2 — tools/restore_probe.py:53-56.

## What stays unproven

- Everything timing-related on real hardware. The emulator runs (Mac and PC) are not a hardware pass, and
  exact-inputs predictions are proven only in Azahar.
- That `exact_inputs=False` is bit-exact with lazpy.2 (S1).
- v1.3.0-written states on lazpy.3, on both machines (S4).
- 0013 in the release build: the attested CI DLL (Debian cross build, LTO on) with 0013 has not been built or
  leak-measured. Only the PC dev DLL has been (0.03-0.07 handles per load). The macOS descriptor variant is open too
  (909b).
- VMA call sites and the early-return paths in UpdatePadCallback/IR UpdateCallback. These are checked against patch
  context only, because the Azahar source was not opened (key-material rule).
- The Mac G gate's one red (test_state_boot timing). It is A/B'd as machine load, since the v1.3.0 core fails the
  same way, but not re-run clean.

## Open questions for the main loop (not for Guy)

1. Is S1's A/B digest meant to be part of 911, or was it dropped? p9-design still lists it as the proof.
2. Should the S5 fallback warn (warnings.warn) or stay silent? I recommend warn.
