"""Phase 13 end-to-end checks 11 to 32 (docs/briefs/p13-e.md, docs/plans/phase-13.md section 1 exit lines 3-10b).

tests/p11_e2e.py imports this module and appends ``PHASE13_CHECKS`` to its list. Each check takes the shared ``Context``
(``ctx``; ``ctx.base`` is the p11_e2e module, for ``Live``, ``mic_run`` and the helpers; ``ctx.p13`` collects the values
that must repeat, written to tests/data/p13-golden.json) and returns the numbers for the PASS line, raises ``CheckFailed``
for FAIL and ``SkipCheck`` for a SKIP. The addresses and scenario code are ported from the core drivers of lanes C2a
and C2b (runs/p13/c2a/drv.py, runs/p13/c2b/drv.py). Plain Python 3.10, pathlib only.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path
from typing import Callable, Dict, List, Optional, Tuple

PLANT_STATE = "LAZ_E2E_PLANT_STATE"        # =1: check 24's one-byte allowance becomes 0 (must FAIL on the good core)
STATE_RESIDUE_OFFSET = 14822554            # the one byte of the decompressed stream that differs after a watch cycle (C2b)
HOT_BASE = 0x124ee0                        # unused words on the page the app writes every frame (C2b, this build)
COLD_BASE = 0x128000                       # bss pages the app never touches
STORE_FRAME, READ_FRAME, BP_FRAME = 150, 160, 120
TILT = (500, -250, -750, 20000, -30000, 40000)
STEREO_XS = (0, 139, 140, 200, 319)
ZSTD_MAGIC = b"\x28\xb5\x2f\xfd"
IDLE_S = 30
MAX_CPU_RATIO = 0.05


class CheckFailed(Exception):
    """A check's expectation did not hold; the message is the numbers printed after FAIL."""


class SkipCheck(Exception):
    """A check that is not run here on purpose; the message is printed after SKIP."""


def need(condition: bool, message: str) -> None:
    """Raise CheckFailed(message) unless ``condition``."""
    if not condition:
        raise CheckFailed(message)


def load1() -> float:
    """The 1-minute load average (0.0 where the platform has none)."""
    try:
        return os.getloadavg()[0]
    except (AttributeError, OSError):
        return 0.0


def sym(ctx, name: str, offset: int = 0) -> int:
    """An ELF symbol's address plus an offset."""
    need(name in ctx.symbols, f"the test app's ELF has no {name} (an old test app?)")
    return ctx.symbols[name].addr + offset


def boot(ctx, name: str, control: dict, **kwargs):
    """An Emulator on the test app with the given control keys, under out/<name>."""
    return ctx.emulator(ctx.out / name, ctx.seed(name, **control), **kwargs)


def app_lines(emu) -> List[str]:
    path = emu.sd / "testapp" / "log.txt"
    text = path.read_text(errors="replace") if path.is_file() else ""
    return text[: text.rfind("\n") + 1].splitlines()


def app_frame(emu) -> int:
    """The newest ``f=`` frame the app logged (0 before any)."""
    frames = [int(m.group(1)) for line in app_lines(emu) for m in [re.match(r"f=(\d+)", line)] if m]
    return frames[-1] if frames else 0


def u32(emu, addr: int) -> int:
    return int.from_bytes(emu.memory.read(addr, 4), "little")


def hunt(emu, calls: int = 40, chunk: int = 10):
    """run(chunk) until a debug stop; returns the RunResult of the stop or raises CheckFailed."""
    for _ in range(calls):
        result = emu.run(chunk)
        if result.stop is not None:
            return result
    raise CheckFailed(f"no debug stop in {calls * chunk} frames")


# ---- 11, 12 HOME ----
def _press_rows(emu, pattern: str) -> List[int]:
    return [int(m.group(1)) for line in app_lines(emu) for m in [re.match(pattern, line)] if m]


def check_home_reject(ctx) -> str:
    """11. home=1 app, Emulator(home=True), two HOME presses: home_rejected=1 within 3 frames of each."""
    from libazahar import Buttons
    with boot(ctx, "home-reject", {"home": 1}, home=True) as emu:
        emu.run(150)
        starts = []
        for _ in range(2):
            starts.append(app_frame(emu) + 1)
            emu.run(30, inputs=[(1, Buttons.HOME), (9, 0)])
        seen = _press_rows(emu, r"home_rejected=1 frame=(\d+)")
    need(len(seen) == 2, f"home_rejected rows {seen} for presses at app frames {starts}")
    gaps = [row - start for row, start in zip(seen, starts)]
    need(all(0 <= gap <= 3 for gap in gaps), f"home_rejected at {seen}, presses at {starts}, gaps {gaps}")
    return f"two presses at app frames {starts}, home_rejected at {seen}, gaps {gaps}"


def check_home_allow(ctx) -> str:
    """12. home=2: suspend then restore per press, frame counter +60 after the second; HOME refused without home=True."""
    from libazahar import Buttons
    from libazahar.errors import ArgumentError
    from libazahar.inputs import check_buttons
    try:
        check_buttons(int(Buttons.HOME), False)
    except ArgumentError as error:
        refusal = str(error)
    else:
        raise CheckFailed("HOME was accepted without home=True")
    with boot(ctx, "home-allow", {"home": 2}, home=True) as emu:
        emu.run(150)
        for _ in range(2):
            emu.run(40, inputs=[(1, Buttons.HOME), (9, 0)])
        order = [line.split()[0] for line in app_lines(emu) if line.split()[:1] in (["suspend"], ["restore"])]
        before = app_frame(emu)
        emu.run(60)
        delta = app_frame(emu) - before
    need(order == ["suspend", "restore"] * 2, f"apt rows {order}")
    need(58 <= delta <= 62, f"frame counter +{delta} over 60 frames after the second restore")
    return f"suspend,restore x2, frame counter +{delta}; without home=True: {refusal!r}"


# ---- 13, 14, 15 registers and step ----
def _thread_of(emu, tid: int):
    """The ThreadInfo for ``tid`` from ``emu.threads()`` (None when there is none)."""
    return next((t for t in emu.threads() if t.tid == tid), None)


def check_regs(ctx) -> str:
    """13. regs after a stop: 16+1+1+1+64 words; the stopped thread is the one threads() says is current on its core and
    regs() returns its pc (not just the same Python field twice), also for a stop on core 1; set_reg reads back; after a
    thread_switch step regs().tid is the step result's new tid (or regs() refuses when no thread took over)."""
    from libazahar import ArgumentError
    target = sym(ctx, "bp_target")
    with boot(ctx, "regs", {"bp": 1}) as emu:
        emu.breakpoints.add(target)
        result = hunt(emu, 20)
        regs = emu.regs()
        need(len(regs.r) == 16 and len(regs.vfp) == 64, f"{len(regs.r)} GPRs, {len(regs.vfp)} VFP words")
        need(isinstance(regs.cpsr, int) and isinstance(regs.fpscr, int) and isinstance(regs.fpexc, int), "cpsr/fpscr/fpexc")
        thread = _thread_of(emu, result.stop.tid)
        need(thread is not None, f"threads() has no thread {result.stop.tid} (the stop's tid)")
        need(thread.core == 0 and thread.is_current, f"thread {thread.tid}: core {thread.core}, current {thread.is_current}")
        need(regs.tid == result.stop.tid, f"regs tid {regs.tid} vs stop tid {result.stop.tid}")
        need(regs.pc == thread.pc == target, f"regs pc {regs.pc:#x}, threads() pc {thread.pc:#x}, want {target:#x}")
        emu.set_reg(0, 0x12345678)
        got = emu.regs().r[0]
        need(got == 0x12345678, f"set_reg(0) read back {got:#x}")
    site = sym(ctx, "bp_svc_site")
    with boot(ctx, "regs-switch", {"bp": 1}) as emu:
        emu.breakpoints.add(site)
        first = hunt(emu, 20)
        emu.breakpoints.clear()
        switched = None
        for _ in range(15):
            stop = emu.step(1)
            if stop.reason == "thread_switch" or stop.tid != first.stop.tid:
                switched = stop
                break
        need(switched is not None, "no thread switch or tid change in 15 steps over the svc")
        if _thread_of(emu, switched.tid) is None:
            # no thread took over (core 0 is idle, step's tid 0): regs() must not hand back some other thread's registers
            try:
                after = emu.regs()
            except ArgumentError:
                after = None
            need(after is None or after.tid == switched.tid, f"no thread took over (tid {switched.tid}) but regs() gave tid {getattr(after, 'tid', None)}")
            note = "no thread took over, regs refused"
        else:
            after = emu.regs()
            need(after.tid == switched.tid, f"after the switch regs tid {after.tid} vs the step result's tid {switched.tid}")
            thread = _thread_of(emu, after.tid)
            if thread.is_current:
                need(after.pc == thread.pc, f"after the switch regs pc {after.pc:#x} vs threads() pc {thread.pc:#x}")
            note = f"regs tid {after.tid} == the step's tid"
    core1 = sym(ctx, "bp_core1")
    with boot(ctx, "regs-core1", {"bp": 2}) as emu:
        emu.run(25)
        emu.breakpoints.add(core1)
        hit = hunt(emu, 20)
        thread = _thread_of(emu, hit.stop.tid)
        need(thread is not None and thread.core == 1 and thread.is_current, f"the stopped thread is {thread}")
        regs = emu.regs()
        need(regs.tid == hit.stop.tid, f"stopped on core 1 (tid {hit.stop.tid}) but regs tid {regs.tid}")
        need(regs.pc == thread.pc == core1, f"core-1 stop: regs pc {regs.pc:#x}, threads() pc {thread.pc:#x}, want {core1:#x}")
    return (f"16+1+1+1+64 words, stop tid {result.stop.tid} current on core 0 in threads(), pc {target:#x} equal, "
            f"set_reg(0) read back {got:#x}; core-1 stop tid {hit.stop.tid} regs tid and pc equal; after a thread switch: {note}")


def _step_sites(ctx, tag: str) -> Tuple[List[int], dict]:
    """One boot: stop at the ARM, Thumb-BL sites; step over each; the Thumb 16-bit site after the BL. Returns pcs."""
    t_arm, t_bl = sym(ctx, "bp_target", 8), sym(ctx, "bp_thumb", 2)
    t_t16, leaf = sym(ctx, "bp_thumb_leaf", 2), sym(ctx, "bp_thumb_leaf")
    out: Dict[str, int] = {}
    with boot(ctx, f"step-{tag}", {"bp": 1}) as emu:
        for site in (t_arm, t_bl, t_t16):
            emu.breakpoints.add(site)
        # ARM mid-block: add r2, r2, r0
        first = hunt(emu, 20)
        need(first.stop.pc == t_arm, f"arm stop pc {first.stop.pc:#x} want {t_arm:#x}")
        before = emu.regs()
        stop = emu.step(1)
        after = emu.regs()
        need(after.pc == t_arm + 4 and stop.pc == t_arm + 4, f"arm step pc {after.pc:#x} want {t_arm + 4:#x}")
        need(after.r[2] == (before.r[2] + before.r[0]) & 0xFFFFFFFF, f"arm r2 {after.r[2]:#x}")
        out["arm_pc"], out["arm_r0"] = after.pc, before.r[0]
        # Thumb BL pair (the stop of the svc site is not listed here: the next listed site is the BL)
        second = hunt(emu, 20)
        need(second.stop.pc == t_bl, f"bl stop pc {second.stop.pc:#x} want {t_bl:#x}")
        regs = emu.regs()
        need((regs.cpsr >> 5) & 1 == 1, f"bl site is not Thumb: cpsr {regs.cpsr:#x}")
        emu.step(1)
        regs = emu.regs()
        need(regs.pc == leaf and regs.r[14] == (t_bl + 4) | 1, f"bl step pc {regs.pc:#x} lr {regs.r[14]:#x}")
        out["bl_pc"], out["bl_lr"] = regs.pc, regs.r[14]
        # Thumb 16-bit: step once more (movs) to the listed eors, then step it
        emu.step(1)
        regs = emu.regs()
        need(regs.pc == t_t16 and regs.r[1] == 0x55, f"t16 not run: pc {regs.pc:#x} r1 {regs.r[1]:#x}")
        r0 = regs.r[0]
        emu.step(1)
        regs = emu.regs()
        need(regs.pc == t_t16 + 2 and regs.r[0] == r0 ^ 0x55, f"t16 step pc {regs.pc:#x} r0 {regs.r[0]:#x}")
        out["t16_pc"] = regs.pc
    return [out["arm_pc"], out["bl_pc"], out["t16_pc"]], out


def check_step(ctx) -> str:
    """14. step on an ARM site, a Thumb 16-bit site and a Thumb BL site, 3 runs equal."""
    runs = [_step_sites(ctx, str(i))[1] for i in range(3)]
    need(runs[0] == runs[1] == runs[2], f"runs differ: {runs}")
    ctx.p13["step"] = {key: hex(value) for key, value in runs[0].items()}
    return "ARM %#x, Thumb BL leaf %#x lr %#x, Thumb16 %#x; 3 runs equal" % (
        runs[0]["arm_pc"], runs[0]["bl_pc"], runs[0]["bl_lr"], runs[0]["t16_pc"])


def check_step_svc(ctx) -> str:
    """15. step over svcSleepThread ends in thread_switch or a changed tid; then 600 frames change the frame digest."""
    site = sym(ctx, "bp_svc_site")
    with boot(ctx, "step-svc", {"bp": 1}) as emu:
        emu.breakpoints.add(site)
        first = hunt(emu, 20)
        need(first.stop.pc == site, f"svc stop pc {first.stop.pc:#x} want {site:#x}")
        main_tid = first.stop.tid
        emu.breakpoints.clear()
        switched = None
        for index in range(1, 16):
            stop = emu.step(1)
            if stop.reason == "thread_switch" or stop.tid != main_tid:
                switched = (index, stop.reason, stop.tid)
                break
        need(switched is not None, "no thread switch or tid change in 15 steps over the svc")
        shot_a = emu.run(2, shots=[2]).shots[2]
        digest_a = ctx.base.sha(shot_a.top) + ctx.base.sha(shot_a.bottom)
        result = emu.run(600, shots=[600], wall_limit=120)
        need(result.stopped_by == "frames", f"600 frames ended with {result.stopped_by}")
        shot_b = result.shots[600]
        digest_b = ctx.base.sha(shot_b.top) + ctx.base.sha(shot_b.bottom)
    need(digest_a != digest_b, "the frame digest did not change over 600 frames")
    return f"after {switched[0]} step(s): {switched[1]}, tid {main_tid} -> {switched[2]}; digest changed over 600 frames"


# ---- 16-19 breakpoints ----
def _bp_stop(ctx, name: str, control: dict, site: int, label: str) -> Tuple[int, int, str]:
    with boot(ctx, name, control) as emu:
        emu.breakpoints.add(site)
        result = hunt(emu, 20)
        stop = result.stop
        need(result.stopped_by == "breakpoint" and stop.reason == "breakpoint", f"{label}: stopped_by {result.stopped_by}")
        need(stop.pc == site, f"{label}: pc {stop.pc:#x} want {site:#x}")
        r0 = emu.regs().r[0]
        need(r0 == BP_FRAME, f"{label}: r0 {r0} want the pre-value {BP_FRAME} (the app frame argument)")
    return stop.pc, r0, f"pc={stop.pc:#x} r0={r0}"


def check_bp_arm(ctx) -> str:
    """16. a breakpoint on bp_target (ARM): reason breakpoint, pc == address, r0 = pre-value."""
    pc, r0, text = _bp_stop(ctx, "bp-arm", {"bp": 1}, sym(ctx, "bp_target"), "arm")
    ctx.p13["bp_arm"] = {"pc": hex(pc), "r0": r0}
    return text


def check_bp_thumb(ctx) -> str:
    """17. a breakpoint on bp_thumb (Thumb)."""
    pc, r0, text = _bp_stop(ctx, "bp-thumb", {"bp": 1}, sym(ctx, "bp_thumb"), "thumb")
    ctx.p13["bp_thumb"] = {"pc": hex(pc), "r0": r0}
    return text


def check_bp_it(ctx) -> str:
    """18. IT blocks: the ARMv6K test app has none."""
    raise SkipCheck("covered by S1 asm (docs/reviews/p13-s1-report.md)")


def check_bp_core1(ctx) -> str:
    """19. a breakpoint added after the core-1 thread ran once hits, on core 1."""
    target = sym(ctx, "bp_core1")
    with boot(ctx, "bp-core1", {"bp": 2}) as emu:
        emu.run(25)
        ran = [line for line in app_lines(emu) if line.startswith("bp_core1 f=")]
        need(len(ran) >= 1, "the core-1 thread had not run once before the breakpoint was added")
        emu.breakpoints.add(target)
        result = hunt(emu, 20)
        stop = result.stop
        need(stop.pc == target and stop.reason == "breakpoint", f"stop {stop}")
        cores = [t.core for t in emu.threads() if t.tid == stop.tid]
    need(cores == [1], f"the stopped thread {stop.tid} is on cores {cores}")
    return f"hit pc={stop.pc:#x} on core 1 (tid {stop.tid}) after the thread ran {len(ran)} time(s)"


def check_bp_remove(ctx) -> str:
    """20. hit a block-start bp, remove it, 600 frames in the wall limit; again after load_state and after reset."""
    start, loop = sym(ctx, "bp_target"), sym(ctx, "bp_loop", 8)
    walls = []

    def six_hundred(emu, label: str) -> None:
        began = time.monotonic()
        result = emu.run(600, wall_limit=60)
        walls.append(round(time.monotonic() - began, 1))
        need(result.stopped_by == "frames" and result.frames == 600, f"{label}: {result.stopped_by}, {result.frames} frames")

    with boot(ctx, "bp-remove", {"bp": 1}) as emu:
        emu.run(100)
        raw = emu.save_raw_state()
        emu.breakpoints.add(start)
        need(hunt(emu, 20).stop.pc == start, "no hit on the block start")
        emu.breakpoints.remove(start)
        six_hundred(emu, "after removal")
        emu.load_raw_state(raw)
        emu.breakpoints.add(loop)
        need(hunt(emu, 30).stop.pc == loop, "no hit on the new list after load")
        emu.breakpoints.remove(loop)
        six_hundred(emu, "after load")
        emu.reset()
        emu.breakpoints.add(start)
        need(hunt(emu, 40).stop.pc == start, "no hit on the new list after reset")
        emu.breakpoints.remove(start)
        six_hundred(emu, "after reset")
    return f"600 frames after removal / load / reset in {walls} s wall (load {load1():.0f}); the x64 guard is the PC run"


def check_bp_continue(ctx) -> str:
    """21. two sites in bp_loop (tst+8, add+20): exactly 5 hits in 5 continues, the counter r3 advancing each time."""
    p1, p2 = sym(ctx, "bp_loop", 8), sym(ctx, "bp_loop", 20)
    seen: List[Tuple[int, int]] = []
    with boot(ctx, "bp-continue", {"bp": 1}) as emu:
        emu.run(100)
        emu.breakpoints.add(p1)
        emu.breakpoints.add(p2)
        for _ in range(9):
            result = emu.run(60)
            if result.stop is None:
                break
            seen.append((result.stop.pc, emu.regs().r[3]))
    want = [(p1, 0), (p1, 1), (p2, 1), (p1, 3), (p2, 3)]
    need(seen == want, f"hits {[(hex(a), r) for a, r in seen]}")
    return f"5 hits in order, r3 = {[r for _, r in seen]}, a 6th run stops nothing"


# ---- 22, 23 watchpoints (exact route only) ----
def _is_str(insn: int) -> bool:
    return (insn & 0x0C100000) == 0x04000000


def _is_ldr(insn: int) -> bool:
    return (insn & 0x0C100000) == 0x04100000


def _watch(ctx, kind: str, frame: int, name: str) -> str:
    word = sym(ctx, "watch_word")
    with boot(ctx, name, {"watch": 1}, exact_watch=True) as emu:
        emu.run(100)
        emu.watchpoints.add(word, 4, kind)
        result = hunt(emu, 30, 10)
        stop = result.stop
        need(result.stopped_by == "watchpoint" and stop.addr == word and stop.size == 4, f"stop {stop}")
        need(stop.pc_exact is True, "pc_exact is False on the exact route")
        insn = u32(emu, stop.pc)
        need(_is_str(insn) if kind == "w" else _is_ldr(insn), f"pc {stop.pc:#x} holds {insn:#010x}, not the {kind} access")
        logged = app_frame(emu)
        need(abs(logged - (frame - 1)) <= 1, f"app frame {logged} at the stop, the access is at frame {frame}")
        word_now = u32(emu, word)
        if kind == "w":
            need(word_now == 0xC0FFEE00 + STORE_FRAME, f"word after the store {word_now:#x}")
        ctx.p13["watch_" + kind] = {"addr": hex(stop.addr), "size": stop.size, "pc_exact": stop.pc_exact,
                                    "word": hex(word_now), "insn_class": "str" if kind == "w" else "ldr"}
    return (f"addr={stop.addr:#x} size 4 value={stop.value:#x} (not asserted) pc={stop.pc:#x} insn {insn:#010x} "
            f"app frame {logged} (access at {frame}), word {word_now:#x}")


def check_watch_w(ctx) -> str:
    """22. a write watch on watch_word, exact route: the store's pc."""
    return _watch(ctx, "w", STORE_FRAME, "watch-w")


def check_watch_r(ctx) -> str:
    """23. a read watch on watch_word, exact route: the load's pc."""
    return _watch(ctx, "r", READ_FRAME, "watch-r")


# ---- 24 states carry no debug data ----
def inner(data: bytes) -> bytes:
    """The boost archive inside a raw state: the zstd stream decompressed (the zstd CLI), headers skipped."""
    zstd = shutil.which("zstd") or "/opt/homebrew/bin/zstd"
    start = data.find(ZSTD_MAGIC, 0, 4096)
    need(start > 0, "no zstd stream in the state's first 4096 bytes")
    return subprocess.run([zstd, "-d", "-q", "-c"], input=data[start:], capture_output=True, check=True).stdout


def diffs(left: bytes, right: bytes) -> List[int]:
    """Offsets where two equal-length byte strings differ ([-1] when the lengths differ)."""
    if len(left) != len(right):
        return [-1]
    out: List[int] = []
    step = 1 << 20
    for offset in range(0, len(left), step):
        if left[offset:offset + step] != right[offset:offset + step]:
            out += [offset + i for i in range(min(step, len(left) - offset)) if left[offset + i] != right[offset + i]]
    return out


def check_state_clean(ctx) -> str:
    """24. NARROWED 6b: a state with 4 bps + 4 watches loads on a session with none, guest RAM equal, no stale stop, the
    decompressed streams differ in at most the one byte at offset 14822554 (byte identity is not claimed)."""
    allowed = 0 if os.environ.get(PLANT_STATE) == "1" else 1
    bps = [sym(ctx, "bp_target", 8), sym(ctx, "bp_loop", 8), sym(ctx, "bp_thumb", 2), sym(ctx, "bp_core1", 4)]
    wls = [(sym(ctx, "watch_word"), 4, "w"), (HOT_BASE, 4, "rw"), (COLD_BASE, 4, "r"), (COLD_BASE + 0x2000, 8, "rw")]
    def ram(emu) -> bytes:
        """The first 128 KiB (at most) of every mapped domain, read through the host."""
        return b"".join(emu.memory.read(d.base, min(d.size, 0x20000)) for d in emu.memory.domains())

    with boot(ctx, "state-clean", {"bp": 1, "watch": 1}, exact_watch=True) as emu:
        emu.run(100)
        plain, plain2 = inner(emu.save_raw_state()), inner(emu.save_raw_state())
        need(plain == plain2, f"control: two saves differ at {diffs(plain, plain2)[:5]}")
        for site in bps:
            emu.breakpoints.add(site)
        for addr, length, kind in wls:
            emu.watchpoints.add(addr, length, kind)
        need(len(emu.breakpoints) == 4 and len(emu.watchpoints) == 4, "the 4 + 4 were not listed")
        with_lists_raw = emu.save_raw_state()
        with_lists = inner(with_lists_raw)
        d_lists = diffs(plain, with_lists)
        need(len(with_lists) == len(plain) and len(d_lists) <= allowed, f"len {len(plain)} vs {len(with_lists)}, differing offsets {d_lists[:5]} (n={len(d_lists)}, allowed {allowed})")
        if d_lists:
            need(d_lists == [STATE_RESIDUE_OFFSET], f"the differing byte is at {d_lists}, not {STATE_RESIDUE_OFFSET}")
        emu.watchpoints.clear()
        emu.breakpoints.clear()
        d_clear = diffs(plain, inner(emu.save_raw_state()))
        need(d_clear == d_lists, f"after clear the residue is {d_clear[:5]}, with lists {d_lists[:5]}")
        ram_saved = ram(emu)
        emu.run(30)
        emu.load_raw_state(with_lists_raw)
        need(ram(emu) == ram_saved, "guest RAM after load differs from the RAM at save time")
        result = emu.run(60)
        need(result.stop is None, f"a stale list stopped the run: {result.stopped_by}")
    return (f"loads on a session with none, RAM equal, 60 frames run with no stale stop; streams {len(plain)} bytes differ in "
            f"{len(d_lists)} byte(s) {d_lists[:1]} (byte identity not claimed)")


# ---- 25 gyro pin ----
def check_gyro_pin(ctx) -> str:
    """25. exact inputs on, 600 frames of fixed gyro: the guest's motion log is byte-identical over 3 runs."""
    from libazahar import Motion
    digests, loads, counts = [], [], []
    for index in range(3):
        with boot(ctx, f"gyro-{index}", {"motion": 1}, motion=True) as emu:
            emu.run(600, inputs=[(1, Motion(*TILT))], exact_inputs=True)
            rows = [line for line in app_lines(emu) if line.startswith("motion ")]
        need(len(rows) >= 50, f"run {index}: only {len(rows)} motion rows")
        digests.append(hashlib.sha256("\n".join(rows).encode()).hexdigest())
        counts.append(len(rows))
        loads.append(round(load1()))
    need(len(set(digests)) == 1, f"the motion logs differ: {[d[:12] for d in digests]} (loads {loads})")
    ctx.p13["gyro_sha256"] = digests[0]
    ctx.p13["gyro_rows"] = counts[0]
    return f"{counts[0]} motion rows byte-identical in 3 runs, sha {digests[0][:16]}, load1 per run {loads}"


# ---- 26 mic rate ----
def check_mic_rate(ctx) -> str:
    """26. lazpy.4's guest mic rate over frames 60-170 is 542-548 samples per frame (87 on lazpy.3)."""
    base = ctx.base
    rows = base.mic_run(ctx, "mic-rate", base.ramp_wav(ctx.out / "ramp-e.wav"))
    window = [row for row in rows if base.MIC_STEADY_FROM <= row["f"] <= base.MIC_SLOPE_TO]
    need(len(window) >= 10, f"only {len(window)} steady mic rows")
    span = window[-1]["f"] - window[0]["f"]
    per_frame = (window[-1]["off"] - window[0]["off"]) / 2 / span
    low, high = base.MIC_PER_FRAME_V4
    need(low <= per_frame <= high, f"write offset grows {per_frame:.2f} samples/frame, want {low}-{high}")
    return f"{per_frame:.2f} samples/frame over frames {window[0]['f']}-{window[-1]['f']} ({base.MIC_CORE[0]})"


# ---- 27 stereo touch ----
def check_stereo_touch(ctx) -> str:
    """27. crop=sbs_full: touches at x = 0, 139, 140, 200, 319 read back within +-1."""
    import testapp_log
    from libazahar import Touch
    got = {}
    with boot(ctx, "stereo-touch", {"stereo": 1}, stereo=True) as emu:
        emu.run(40)
        for x in STEREO_XS:
            emu.run(25, inputs=[(1, Touch(x, 100))])
            rows = [testapp_log.parse_line(line) for line in app_lines(emu)]
            held = [r for r in rows if r and r.get("kind") == "frame" and r["td"] == 1]
            need(len(held) >= 5, f"x={x}: only {len(held)} touched rows")
            got[x] = held[-1]["tx"]
            emu.run(5, inputs=[(1, Touch.up)])
    bad = {x: v for x, v in got.items() if abs(v - x) > 1}
    need(not bad, f"read back {got}")
    ctx.p13["stereo_touch"] = {str(x): v for x, v in got.items()}
    return f"read back {got}"


# ---- 28 live protocol 6 ----
def _cpu_seconds(pid: int) -> float:
    text = subprocess.run(["ps", "-o", "time=", "-p", str(pid)], capture_output=True, text=True, check=True).stdout.strip()
    total = 0.0
    for part in text.split(":"):
        total = total * 60 + float(part)
    return total


def check_live_debug(ctx) -> str:
    """28. protocol 6 session: break, stop, status, do refused, regs, step, watch, continue, the home step, 10b idle CPU;
    a protocol 5 session.json gets the restart text. The real-session run of LV is its own test (test_p13_live_live)."""
    from libazahar import live as livemod
    from libazahar._live_proto import LIVE_PROTOCOL, restart_message
    live = ctx.base.Live(ctx)
    shutil.rmtree(live.root, ignore_errors=True)
    app, elf = ctx.app, ctx.elf
    target = sym(ctx, "bp_target")
    words: List[str] = []
    started: List[str] = []
    saved_dir = os.environ.get("LAZ_LIVE_DIR")
    os.environ["LAZ_LIVE_DIR"] = str(live.root)          # the in-process attach for `status`
    try:
        code, ready = live.run("live", "start", "e28", app, "--elf", elf, "--sd-seed", ctx.seed("live-dbg", bp=1, watch=1),
                               "--log", "testapp/log.txt", "--exact-watch")
        started.append("e28")
        need(code == 0 and ready.get("protocol") == LIVE_PROTOCOL, f"start: exit {code}, protocol {ready.get('protocol')}")
        code, reply = live.run("live", "break", "e28", "add", "bp_target")
        need(code == 0 and reply["breakpoints"] == [target], f"break add: {reply}")
        code, reply = live.run("live", "do", "e28", "wait 200", "--embed", "none")
        need(code == 0 and reply["stopped_by"] == "breakpoint" and reply["stop"]["pc"] == target, f"do: {reply}")
        status = livemod.attach("e28").call("status")
        need(status["stopped"]["pc"] == target, f"status {status.get('stopped')}")
        code, reply = live.run("live", "do", "e28", "wait 1", "--embed", "none")
        need(code == 2 and "continue or step first" in json.dumps(reply), f"do while stopped: exit {code} {reply}")
        code, regs = live.run("live", "regs", "e28")
        need(code == 0 and regs["pc"] == target, f"regs {regs}")
        code, stepped = live.run("live", "step", "e28", "1")
        need(code == 0 and stepped["stop"]["pc"] == target + 4, f"step {stepped}")
        if sys.platform == "win32":                 # `ps` is POSIX only: the PC leaves the 10b idle line out, says so
            words.append("idle CPU line skipped on Windows (ps is Mac-only; the Mac line is the 10b proof)")
        else:
            before, began = _cpu_seconds(ready["pid"]), time.monotonic()
            time.sleep(IDLE_S)
            spent = _cpu_seconds(ready["pid"]) - before
            ratio = spent / (time.monotonic() - began)
            need(ratio < MAX_CPU_RATIO, f"stopped holder used {spent:.2f} s CPU in {IDLE_S} s (ratio {ratio:.4f})")
            words.append(f"idle {IDLE_S} s: {spent:.2f} s CPU ratio {ratio:.4f} load1 {load1():.0f}")
        code, reply = live.run("live", "break", "e28", "clear")
        need(code == 0, f"break clear {reply}")
        code, reply = live.run("live", "watch", "e28", "add", "watch_word:4:w")
        need(code == 0, f"watch add {reply}")
        code, reply = live.run("live", "continue", "e28", "100")
        need(code == 0 and reply.get("stop", {}).get("reason") == "watchpoint" and reply["stop"]["pc_exact"] is True,
             f"continue to the watch: exit {code} {reply.get('stop')} {reply.get('stopped_by')}")
        words.append(f"watch stop pc={reply['stop']['pc']:#x}")
        code, reply = live.run("live", "continue", "e28", "30")
        need(code == 0 and "stop" not in reply, f"continue after the watch: {reply.get('stop')}")
        # the home step, in a second session whose app rejects HOME
        code, ready2 = live.run("live", "start", "e28h", app, "--elf", elf, "--sd-seed", ctx.seed("live-home", home=1),
                                "--log", "testapp/log.txt", "--home")
        started.append("e28h")
        need(code == 0, f"start home session: {ready2}")
        live.do("e28h", "wait 150")
        reply = live.do("e28h", "home 6; wait 10")
        need("home_rejected=1" in json.dumps(reply), f"home step: no home_rejected row in the reply ({list(reply)})")
        words.append("home step logged home_rejected=1")
        sessions = [p for p in live.root.rglob("session.json") if p.parent.name == "e28h"]
        need(len(sessions) == 1, f"session.json of e28h: {sessions}")
        config = json.loads(sessions[0].read_text())
        config["protocol"] = 5
        sessions[0].write_text(json.dumps(config))
        code, reply = live.run("live", "regs", "e28h")
        need(code == 2 and restart_message("regs", 6) in json.dumps(reply), f"protocol 5 regs: exit {code} {reply}")
        words.append("protocol 5 session: " + restart_message("regs", 6))
    finally:
        if saved_dir is None:
            os.environ.pop("LAZ_LIVE_DIR", None)
        else:
            os.environ["LAZ_LIVE_DIR"] = saved_dir
        for name in started:
            try:
                live.run("live", "stop", name)
            except Exception:       # noqa: BLE001  (the sessions' own idle timeout ends a stray one)
                pass
    return "; ".join(words) + " (first real-session run of check 28 on this build; LV's own run is test_p13_live_live)"


# ---- 29, 30 the watch=2 oracle ----
W2_LABELS = ("w2_atomic_ld", "w2_atomic_st", "w2_stm", "w2_ldm_base", "w2_wb_pre", "w2_wb_post", "w2_pop_pc", "w2_stale",
             "w2_thumb_stm", "w2_thumb_ldm")
W2_TOTAL_FRAMES, W2_STOP_BOUND = 180, 40      # w2 sites run at app frame 170; more than 40 stops is a livelock
# (name, watched byte range start offset in w2_data, length, label of the one accessing instruction or None for atomic)
W2_WATCHES = (("atomic", 0, 4), ("pair", 4, 8), ("pair2", 12, 8), ("stack", 28, 8), ("pop", 36, 4), ("stale", 40, 4),
              ("thumb_w", 44, 8), ("thumb_r", 52, 8))
W2_SITE_OF = {"w2_stm": "pair", "w2_ldm_base": "pair2", "w2_wb_pre": "stack", "w2_wb_post": "stack", "w2_pop_pc": "pop",
              "w2_stale": "stale", "w2_thumb_stm": "thumb_w", "w2_thumb_ldm": "thumb_r"}


def _w2_lines(emu) -> List[str]:
    return [line for line in app_lines(emu) if line.startswith("w2 ")]


def _w2_block(ctx, emu) -> bytes:
    return emu.memory.read(sym(ctx, "w2_data"), 4096) + emu.memory.read(sym(ctx, "w2_unwatched"), 4)


def _w2_run(ctx, name: str, exact: bool, watched: bool) -> Tuple[List[str], bytes, list]:
    """One boot with watch=2 to frame 180: the w2 log lines, the w2_data block and every stop (bound 40 stops)."""
    base = sym(ctx, "w2_data")
    stops: list = []
    with boot(ctx, name, {"watch": 2}, exact_watch=exact) as emu:
        total = emu.run(100).frames
        if not watched:
            total += emu.run(W2_TOTAL_FRAMES - total).frames
        else:
            for _, off, length in W2_WATCHES:
                emu.watchpoints.add(base + off, length, "rw")
            for _ in range(60):
                result = emu.run(10)
                total += result.frames
                if result.stop is not None:
                    stops.append(result.stop)
                    need(len(stops) <= W2_STOP_BOUND, f"{len(stops)} stops and still going (livelock); last pc {result.stop.pc:#x} "
                         f"addr {result.stop.addr:#x}")
                elif total >= W2_TOTAL_FRAMES:
                    break
            need(total >= W2_TOTAL_FRAMES, f"only {total} frames after 60 runs")
        return _w2_lines(emu), _w2_block(ctx, emu), stops


def _w2_oracle(ctx) -> Tuple[List[str], bytes]:
    """The unwatched run, once per check: the 8 site lines and the final data block, checked against what the code means."""
    lines, block, _ = _w2_run(ctx, "w2-l0", False, False)
    base = sym(ctx, "w2_data")
    need(len(lines) == 8, f"the oracle run logged {len(lines)} w2 lines, want 8: {lines}")
    word = lambda off: int.from_bytes(block[off:off + 4], "little")      # noqa: E731
    got = {line.split()[1]: [int(x.split("=")[1], 16) for x in line.split()[2:]] for line in lines}
    want = {"atomic": [0x1008, 0, 0], "stm": [base + 4, 0, 0], "ldm_base": [base + 20, 0x33330003, 0],
            "wb_pre": [base + 28, 0, 0], "wb_post": [base + 32, 0x44440004, 0], "pop_pc": [base + 40, 0, 0],
            "stale": [5, 0, 0], "thumb": [base + 52, base + 60, 0xCCCC000C]}
    need(got == want, f"the oracle lines are not what the sites compute: {got} vs {want}")
    need(word(4) == 0x11110001 and word(8) == 0x22220002 and word(28) == 0x44440004, "the oracle stores")
    need(word(40) == 1 and word(4096) == 5, f"stale site: watched word {word(40)} (want 1), unwatched {word(4096)} (want 5)")
    need(word(44) == 0x55550005 and word(48) == 0x66660006, "thumb stmia stores")
    return lines, block


def check_watch2_exact(ctx) -> str:
    """29. watch=2 oracle on the exact route: the 8 sites give the unwatched run's lines and memory byte for byte; every stop
    of a non-atomic site is pc_exact at that site's label, once; atomic stops are not pc_exact; at most 40 stops."""
    l0, block0 = _w2_oracle(ctx)
    lines, block, stops = _w2_run(ctx, "w2-exact", True, True)
    need(lines == l0, f"w2 lines differ from the unwatched run:\n  {lines}\n  {l0}")
    need(block == block0, "w2_data differs from the unwatched run")
    base = sym(ctx, "w2_data")
    where = {}
    for _, off, length in W2_WATCHES:
        where[off] = length
    labels = {sym(ctx, name) & ~1: name for name in W2_LABELS}
    seen: Dict[str, int] = {}
    for stop in stops:
        need(stop.reason == "watchpoint", f"stop reason {stop.reason}")
        off = stop.addr - base
        if 0 <= off < 4:                                            # the atomic word: LDREX/STREX, the approximate halt
            need(not stop.pc_exact, f"atomic stop at {stop.pc:#x} claims pc_exact")
            seen["atomic"] = seen.get("atomic", 0) + 1
            continue
        label = labels.get(stop.pc & ~1)
        need(label is not None and stop.pc_exact,
             f"stop addr {stop.addr:#x} pc {stop.pc:#x} pc_exact {stop.pc_exact}: not a site's accessing instruction")
        owner = next(n for n, o, ln in W2_WATCHES if o <= off < o + ln)
        need(W2_SITE_OF[label] == owner, f"stop pc is {label} but the address {stop.addr:#x} belongs to {owner}")
        seen[label] = seen.get(label, 0) + 1
    again = {k: v for k, v in seen.items() if k != "atomic" and v != 1}
    need(not again and set(seen) >= set(W2_SITE_OF) | {"atomic"}, f"stops per site {seen} (each non-atomic site exactly 1)")
    need(1 <= seen["atomic"] <= 16, f"{seen['atomic']} atomic stops (at most one per LDREX/STREX, 16)")
    return f"8 w2 lines and the data block equal the unwatched run; {len(stops)} stops, one per non-atomic site at its label, {seen['atomic']} atomic (not exact)"


def check_watch2_approx(ctx) -> str:
    """30. the same with exact_watch off: lines and memory equal the unwatched run, every stop pc_exact False, no livelock."""
    l0, block0 = _w2_oracle(ctx)
    lines, block, stops = _w2_run(ctx, "w2-approx", False, True)
    need(lines == l0, f"w2 lines differ from the unwatched run:\n  {lines}\n  {l0}")
    need(block == block0, "w2_data differs from the unwatched run")
    need(len(stops) >= 1, "no stop at all")
    need(all(not stop.pc_exact for stop in stops), "a stop claims pc_exact on the approximate route")
    return f"lines and data equal the unwatched run, {len(stops)} stops all pc_exact False"


# ---- 31 S2, 32 S3 ----
def check_step_onto_core1_bp(ctx) -> str:
    """31. (S2) stop on core 0 in bp_spin (frame 130: the main thread busy-loops while the core-1 thread is told to call
    bp_core1), list bp_core1, step with growing n until the result is the core-1 breakpoint, then run() twice: each
    continue stops somewhere new (a different pc or a larger core-1 call count), never the same stop twice."""
    entry, core1 = sym(ctx, "bp_spin"), sym(ctx, "bp_core1")
    calls = sym(ctx, "g_core1_calls")
    with boot(ctx, "step-core1", {"bp": 2}) as emu:
        emu.run(125)
        emu.breakpoints.add(entry)
        result = hunt(emu, 10, 2)
        need(result.stop.pc == entry, f"stop at {result.stop.pc:#x}, want bp_spin {entry:#x}")
        emu.breakpoints.remove(entry)
        emu.breakpoints.add(core1)
        landed, trace = None, []
        for n in (1, 2, 4, 8, 16, 32, 64, 128, 256, 512, 1024, 2048, 4096, 8192) + (10000,) * 100:
            try:
                stop = emu.step(n)
            except Exception as err:        # noqa: BLE001  (the trace is the evidence)
                raise CheckFailed(f"step({n}) raised {err}; steps so far {trace}") from err
            trace.append((n, stop.reason, hex(stop.pc), stop.tid))
            if stop.reason == "breakpoint" and stop.pc == core1:
                landed = (n, stop)
                break
        need(landed is not None, f"no step ended on the core-1 breakpoint: {trace}")
        sites = [(landed[1].pc, u32(emu, calls))]
        for _ in range(2):
            result = emu.run(60)
            need(result.stop is not None, "a continue after the step stopped nothing in 60 frames")
            here = (result.stop.pc, u32(emu, calls))
            need(here[0] != sites[-1][0] or here[1] > sites[-1][1],
                 f"continue made no progress: pc {here[0]:#x}, core-1 calls {here[1]} (the stop before: {sites[-1][1]})")
            sites.append(here)
    return f"step({landed[0]}) ended on bp_core1; two continues moved on: " + ", ".join(f"pc {a:#x} calls {b}" for a, b in sites)


def check_regs_after_nostop_run(ctx) -> str:
    """32. (S3) stop on core 1 at bp_core1, remove the breakpoint, run(1) with no stop (the core-1 thread is still busy and so
    current on core 1): regs() (no tid) is core 0's current thread as threads() lists it (tid and pc), and step() names that
    tid."""
    target = sym(ctx, "bp_core1")
    with boot(ctx, "regs-nostop", {"bp": 2}) as emu:
        emu.run(25)
        emu.breakpoints.add(target)
        hit = hunt(emu, 20)
        need(hit.stop.pc == target, f"stop pc {hit.stop.pc:#x} want {target:#x}")
        core1 = _thread_of(emu, hit.stop.tid)
        need(core1 is not None and core1.core == 1, f"the stopped thread is {core1}")
        emu.breakpoints.clear()
        quiet = emu.run(1)
        need(quiet.stop is None, f"run(1) after the removal stopped: {quiet.stopped_by}")
        current = [t for t in emu.threads() if t.core == 0 and t.is_current]
        need(len(current) == 1, f"threads() lists {len(current)} current threads on core 0")
        regs = emu.regs()
        need(regs.tid == current[0].tid, f"regs tid {regs.tid}, core 0's current thread is {current[0].tid}")
        need(regs.pc == current[0].pc, f"regs pc {regs.pc:#x}, threads() pc of core 0's current thread {current[0].pc:#x}")
        stop = emu.step()
        need(stop.tid == current[0].tid, f"step named tid {stop.tid}, want core 0's current thread {current[0].tid}")
    return f"regs and step() read core 0's current thread {current[0].tid} (pc {current[0].pc:#x}) after a no-stop run"


PHASE13_CHECKS: List[Tuple[str, Callable]] = [
    ("home_reject", check_home_reject),
    ("home_allow", check_home_allow),
    ("regs", check_regs),
    ("step", check_step),
    ("step_svc", check_step_svc),
    ("bp_arm", check_bp_arm),
    ("bp_thumb", check_bp_thumb),
    ("bp_it", check_bp_it),
    ("bp_core1", check_bp_core1),
    ("bp_remove", check_bp_remove),
    ("bp_continue", check_bp_continue),
    ("watch_w", check_watch_w),
    ("watch_r", check_watch_r),
    ("state_clean", check_state_clean),
    ("gyro_pin", check_gyro_pin),
    ("mic_rate", check_mic_rate),
    ("stereo_touch", check_stereo_touch),
    ("live_debug", check_live_debug),
    ("watch2_exact", check_watch2_exact),
    ("watch2_approx", check_watch2_approx),
    ("step_core1_bp", check_step_onto_core1_bp),
    ("regs_nostop", check_regs_after_nostop_run),
]
