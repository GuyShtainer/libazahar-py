# Phase 25 as built: review of the core and host half (laz-2500)

Reviewed: branch p25 at 03f62c47: `core/patches/0026` to `0040`, `core/EXPORTS`, `host/controls.c`, `host/controlsev.c`,
the reapply and drain sites in `host/`, `tests/host`, `tests/hostfake`; the patched source tree; libctru's `apt.c`
(public source). The branch tip has since moved to a merge of lane G (Python); `host/`, `core/`, `tests/host` and
`tests/hostfake` are unchanged by it.

**How: by reading only.** No build, test or emulator was run for this review.

## Verdict: GO WITH CHANGES

No blocker. One SHOULD (F1, a speed cost whose size is not measured) and four NITs. All are host- or
message-rule-sized edits. F2 and F3 change the core, so if they are wanted, put them in before the Windows build.
F1 and F4 are host only and need no core rebuild.

## Findings

### F1. SHOULD: an `.elf` app loses its translated code on every memory write
`host/controlsev.c`, `azh__code_range` (line 151):
```c
if (size == 0u || at > UINT32_MAX - size) {
    at = AZH_CODE_BASE;
    size = AZH_CODE_END - AZH_CODE_BASE;
}
```
Only 3DSX and NCCH headers are read. An `.elf` (an accepted APP), and an NCSD image such as `.3ds`/`.cci`, falls to
the whole range 0x00100000 to 0x04000000, which also holds .data and .bss.
- Sequence: boot an `.elf`, `freeze` one variable in .bss. The Python freeze writes it before every frame;
  `azh_write` (`host/api.c` line 810) calls `azh__controls_code_written`; the range matches; `lazpy_break` op 2 clears
  the translated code of all cores, every frame. Results stay right, but every frame translates its code again.
  This cost did not exist in lazpy.5 / ABI 11. How large it is has not been measured.
- Not affected: `.3dsx`, `.cxi`, and `.cia` (turned into a `.cxi` copy before boot).
- Smallest fix: in `azh__code_range`, read an ELF32 header's executable PT_LOAD (`p_vaddr`, `p_filesz`) when the
  program headers lie in the bytes already read. Or, for every format: skip the clear when the bytes written equal
  the bytes already there (this fixes a steady freeze, not a changing write).
- Test: one more case in the existing host test of `azh__code_range`. No planned row shows it (L1 uses a `.3dsx`).

### F2. NIT: HOME replaces a POWER message that the app has not read yet
`applet_manager.cpp` line 1806 (patch 0040):
```cpp
const bool wait = press && (lazpy_lid_get() == 0 ||
                            LazpyAppUnread() == static_cast<int>(Notification::SleepAwake));
```
- Sequence: `press_power()`; the app's main thread is busy, so its APT event thread has not read the message; HOME is
  held in the next batch. The button tick sends `HomeButtonSingle` into the same slot. The click (or, with home off,
  the close order) is lost, `power_after_read` never sees it, and the app does not close.
- Smallest fix: let `wait` also hold while the unread message is `PowerButtonClick` or `OrderToClose`. Only those two:
  neither is sent unless POWER is used, so "off" stays equal to lazpy.5.
- Test: none planned shows it. None is needed beyond the fix; pressing POWER again is the way out today.

### F3. NIT: the wake-up message can replace an unread close order
`citra_libretro/lazpy/sleep_rule.h` line 37:
```cpp
case SleepEvent::Complete:
    return lid_open ? SleepMsg::Awake : SleepMsg::None;
```
`Complete` does not look at the unread message.
- Sequence: the lid is opened while the app is still in a slow sleep hook; the first `SleepAwake` is sent and read;
  `press_power()` puts `OrderToClose` in the slot; then the app's `ReplySleepNotificationComplete` arrives and
  `SleepAwake` overwrites the order. The app wakes and never closes.
- Smallest fix: when a power message is unread at `Complete`, send `SleepAwake` and send the power message again when
  `SleepAwake` is read (the `Read` event already exists). Dropping `SleepAwake` instead would leave the app asleep.
- Test: one row in the existing table test of `sleep_rule.h`. L3 does not cover it. The window is narrow.

### F4. NIT: a stale comment on the voice row
`host/controls.h` line 18: `words 33..39 are zero and not kept`. In the core's `voices.h`, word 33 is
`last_buffer_id`; 34 to 39 are the spare words. The decoder drops word 33, which harms nothing today (only tests use
the decoder). Fix: correct the comment.

### F5. NIT, not new in this phase: a breakpoint hit during the drain reads as a time-out
`lazpy_drain` answers -5 only if the guest was already stopped on entry. A breakpoint hit while the drain itself runs
the guest ends after 5 s with -2, so the host says "drain timed out" although the guest is stopped. lazpy.5 did the
same. Smallest fix, if wanted: in `lazpy_drain`, return -5 when `LazDbg::g.stopped` is set after a failed drain.

## Checked and found sound

- **Locks.** The HLE lock is recursive. Every new export takes it except `lazpy_drain`, which rightly takes none
  because it runs the guest loop. The hooks run under it, so the nested `lazpy_lid_get` is safe. The cheat list has
  its own lock.
- **`lazpy_read_phys` between frames, Vulkan.** It uses the flush path a save state already uses outside
  `retro_run`; submits go through the host's queue lock; it is refused while a frame is open. The region check refuses
  one past the end and wrapping. **OpenGL:** this host is Vulkan only, so that path cannot be reached from it and
  is unproven for any other frontend.
- **Sleep rule against libctru's APT code.** Lid closed before `aptInit`; slot busy at closing; closed and opened with
  no frame between; opened between the query and ACCEPT; late or double ACCEPT; REJECT, then allowed again; inactive
  app; a second `SleepAwake`. libctru clears its event before it inquires, so a message sent by a hook is not lost.
- **HOME while closed** waits as long as it is held; released before the lid opens, it is lost, as documented.
- **POWER's two messages.** With home on, click then close: the jump to HOME returns with no HOME Menu present, the
  main loop then ends, and the close path ends in a shutdown request. With home off, only the close order is sent.
  L3 covers home on; the `press_power()` that ends L2 covers home off.
- **Save states.** No serialize function changed and no new timing event was added. The lid and an unread message live
  in the state, the battery in the saved shared page. By reading, lazpy.5 states load in lazpy.6, and with every
  feature off the state bytes and frames are the same (L6 is the live proof).
- **Sent again** after reset, `load_state` and an in-memory load, and not after a failed load. Lid and POWER are never
  sent again. Reading the slider option once is right with one boot per process.
- **Cheats.** The core keeps the list, order and switches over load and reset for the same title; sending again is
  harmless.
- **Voice mask.** Held in the core outside the state, so it survives a load mid-voice and covers a voice that starts
  later. A muted voice still advances its buffers and gain ramp. The range is checked on both sides.
- **Texture list.** The table is never more than half full; past 1024 rows it counts `dropped`; the list is that of
  the frame just run, or the last frame that drew; `tex_frame` is not called for the rest of a stopped frame. The
  watch is unhooked before teardown, so "game unloaded while watching" cannot happen in this host.
- **Drain answers.** 0 loads; -5 gives "the guest is stopped: run on first"; -2 and others give "drain timed out"
  (see F5). A core without the export falls back to asking for the size.
- **C ABI.** Every new export returns `int`; row words times rows is checked; longer rows are cut and shorter ones
  zero-filled; steps per hour above 65535 are refused; header offsets for 3DSX and NCCH are right.
- **Compile.** No MSVC build exists: Windows is mingw gcc, Linux is gcc 12. New files are found by glob, hook
  installers sit in an object library and so are linked, exports come from the `.def` or `nm` and are checked against
  `core/EXPORTS`, and core warnings are not errors. Nothing was found that gcc or mingw should refuse; only the
  build itself proves it.

## Left unproven

Any run at all: the gcc and mingw compiles, frame and state-byte equality with lazpy.5, a real lazpy.5 state loading,
the time of the between-frames GPU flush, and the cost in F1. The lane reports leave the live behaviour to L1 to L6.
