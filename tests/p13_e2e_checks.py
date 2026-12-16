"""Phase 13 end-to-end checks 11 to 28 (docs/briefs/p13-e.md, docs/plans/phase-13.md section 1 exit lines 3-10b).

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
def check_regs(ctx) -> str:
    """13. regs after a stop: 16+1+1+1+64 words, tid equals the stop's, set_reg reads back."""
    target = sym(ctx, "bp_target")
    with boot(ctx, "regs", {"bp": 1}) as emu:
        emu.breakpoints.add(target)
        result = hunt(emu, 20)
        regs = emu.regs()
        need(len(regs.r) == 16 and len(regs.vfp) == 64, f"{len(regs.r)} GPRs, {len(regs.vfp)} VFP words")
        need(isinstance(regs.cpsr, int) and isinstance(regs.fpscr, int) and isinstance(regs.fpexc, int), "cpsr/fpscr/fpexc")
        need(regs.tid == result.stop.tid, f"regs tid {regs.tid} vs stop tid {result.stop.tid}")
        need(regs.pc == target, f"pc {regs.pc:#x} want {target:#x}")
        emu.set_reg(0, 0x12345678)
        got = emu.regs().r[0]
        need(got == 0x12345678, f"set_reg(0) read back {got:#x}")
    return f"16+1+1+1+64 words, tid {regs.tid} == stop tid, set_reg(0) read back {got:#x}"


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
    """24. NARROWED 6b: a state with 4 bps + 4 watches loads on a session with none, guest RAM equal, lists empty, the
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
        need(len(emu.breakpoints) == 0 and len(emu.watchpoints) == 0, "the lists are not empty after the load")
        result = emu.run(60)
        need(result.stop is None, f"a stale list stopped the run: {result.stopped_by}")
    return (f"loads on a session with none, RAM equal, lists empty, no stale stop; streams {len(plain)} bytes differ in "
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
    from libazahar._live_proto import restart_message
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
        need(code == 0 and ready.get("protocol") == 6, f"start: exit {code}, protocol {ready.get('protocol')}")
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
]
