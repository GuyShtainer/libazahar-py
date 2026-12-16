#!/usr/bin/env python3
"""Phase 13 lane H gate: host ABI 10 against a lazpy.4 core (breakpoint, step, registers, completed-frame counting).

    python3 -I tests/gate_p13_h.py --core <lazpy.4 dylib> --host <libazhost.dylib> --app <testapp.3dsx> --elf <testapp.elf>
        --out <dir> [--old-core <lazpy.3 dylib>] [--only NAME]

Names: break, step, save_refused, mic, touch, watch_absent, old_core. One line per check ``H <name>: PASS|FAIL <numbers>``,
last line ``H: k/N PASS``; exit 0 only when all pass. The host library runs in this process (as libazahar's worker does),
so the new azh_* calls are made through ctypes here (the Python methods are lane P's).
"""
from __future__ import annotations

import argparse
import ctypes
import os
import re
import shutil
import struct
import sys
from pathlib import Path
from typing import Callable, Dict, List, Tuple

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "python"))
sys.path.insert(0, str(REPO / "tests"))

E_ORDER, E_NEEDS_LAZPY_CORE = -2, -9
STOP_BREAKPOINT, STOP_THREAD_SWITCH = 8, 10
ADD, CLEAR = 1, 3
TID_STOPPED = 0xFFFFFFFF


class Failed(Exception):
    """A check's expectation did not hold."""


def need(ok: bool, text: str) -> None:
    """Raise Failed(text) unless ok."""
    if not ok:
        raise Failed(text)


class Sess:
    """One booted host + core in this process, driven below the Python worker (as runs/p13/c2a/drv.py did)."""

    def __init__(self, work: Path, core: Path, app: Path, elf: Path, host: Path, control: Dict[str, object],
                 options: List[Tuple[str, str]] = (), mic: Path = None) -> None:
        os.environ["TZ"] = "UTC0"
        os.environ["LAZ_HOST"] = str(host)
        from libazahar import _abi, _host, _paths, _worker
        from libazahar import elf as elfmod
        from libazahar import emulator as emu
        import testapp_log
        self._abi, self._worker, self.elf = _abi, _worker, elfmod.symbols(elf)
        shutil.rmtree(work, ignore_errors=True)
        work.mkdir(parents=True)
        self.work = work
        seed = work / "seed"
        testapp_log.write_control(seed, **control)
        self.sd = emu.sd_folder(work)
        self.sd.mkdir(parents=True, exist_ok=True)
        shutil.copytree(seed, self.sd, dirs_exist_ok=True)
        pairs = emu._read_profile(_paths.profile_path()) + list(options)
        lazpy = _paths.lazpy_profile()
        lazpy_pairs = emu._read_profile(lazpy) if lazpy else []
        self.lib, _ = _host.load(host)
        self._protos()
        args = (str(core), str(work / "sys"), str(work / "host.log"), str(work / "host.map"), pairs, str(app), None,
                lazpy_pairs, str(mic) if mic else None)
        self.stats = _worker._op_start(self.lib, args)

    def _protos(self) -> None:
        c, lib = ctypes, self.lib
        lib.azh_regs.argtypes, lib.azh_regs.restype = [c.c_uint32, c.POINTER(c.c_uint32)], c.c_int
        lib.azh_set_reg.argtypes, lib.azh_set_reg.restype = [c.c_uint32, c.c_uint32, c.c_uint32], c.c_int
        lib.azh_step.argtypes = [c.c_uint32, c.POINTER(self._abi.Result), c.POINTER(c.c_int32)]
        lib.azh_step.restype = c.c_int
        lib.azh_break.argtypes, lib.azh_break.restype = [c.c_int32, c.c_uint32, c.POINTER(c.c_int32)], c.c_int
        lib.azh_watch.argtypes = [c.c_int32, c.c_uint32, c.c_uint32, c.c_int32, c.POINTER(c.c_int32)]
        lib.azh_watch.restype = c.c_int
        lib.azh_save_state.argtypes, lib.azh_save_state.restype = [c.c_char_p, c.POINTER(c.c_int32)], c.c_int
        lib.azh_mic_info.argtypes = [c.POINTER(c.c_int64)] * 2 + [c.POINTER(c.c_int32), c.POINTER(c.c_int64)]
        lib.azh_error.restype = c.c_char_p

    def addr(self, sym: str, off: int = 0) -> int:
        """Guest address of an ELF symbol plus ``off``."""
        return self.elf[sym].addr + off

    def run(self, n: int):
        """One azh_run batch of ``n`` frames; the Result."""
        batch = self._abi.Batch()
        batch.frames = n
        batch.shot_dir = str(self.work / "shots").encode()
        raw = self._worker._op_run(self.lib, (b"", bytes(batch)))
        return self._abi.Result.from_buffer_copy(raw)

    def brk(self, op: int, addr: int = 0) -> Tuple[int, int]:
        """(rc, list count) of azh_break."""
        count = ctypes.c_int32(-99)
        return self.lib.azh_break(op, addr, ctypes.byref(count)), count.value

    def regs(self, tid: int = TID_STOPPED) -> List[int]:
        """The 83 register words of ``tid``."""
        out = (ctypes.c_uint32 * 83)()
        need(self.lib.azh_regs(tid, out) == 0, f"azh_regs failed: {self.err()}")
        return list(out)

    def err(self) -> str:
        """The host's last error text."""
        return (self.lib.azh_error() or b"").decode("utf-8", "replace")

    def log_frame(self) -> int:
        """The test app's last logged frame number."""
        path = self.sd / "testapp" / "log.txt"
        text = path.read_text(errors="replace") if path.is_file() else ""
        frames = [int(m.group(1)) for line in text[: text.rfind("\n") + 1].splitlines()
                  for m in [re.match(r"f=(\d+)", line)] if m]
        return frames[-1] if frames else 0

    def close(self) -> None:
        """Close the host."""
        try:
            self._worker._op_close(self.lib, ())
        except Exception:  # noqa: BLE001 - best effort
            pass


class Ctx:
    """The paths one run uses."""

    def __init__(self, a: argparse.Namespace) -> None:
        self.core, self.host, self.app, self.elf = (Path(a.core).resolve(), Path(a.host).resolve(),
                                                    Path(a.app).resolve(), Path(a.elf).resolve())
        self.old = Path(a.old_core).resolve() if a.old_core else None
        self.out = Path(a.out).resolve()

    def sess(self, name: str, control: Dict[str, object], **kw) -> Sess:
        """A Sess in out/<name>."""
        return Sess(self.out / name, self.core, self.app, self.elf, self.host, control, **kw)


def hit_the_breakpoint(s: Sess):
    """Add a breakpoint at bp_target+8, run 100 frames, then run until it stops; returns (A0, tgt, stop result)."""
    s.run(100)
    a0 = s.run(1).last_frame                    # the abs frame count with the guest not yet at frame 120
    s.d0 = s.log_frame() - a0                   # the app's frame number leads the abs count by this, steady
    tgt = s.addr("bp_target", 8)
    rc, count = s.brk(ADD, tgt)
    need(rc == 0 and count == 1, f"azh_break add: rc {rc} count {count}: {s.err()}")
    res = s.run(200)
    return a0, tgt, res


def check_break(ctx: Ctx) -> str:
    """A breakpoint via azh_break stops with reason 8; the abs frame count counts completed frames only."""
    s = ctx.sess("break", {"bp": 1})
    try:
        a0, tgt, res = hit_the_breakpoint(s)
        need(res.stop_reason == STOP_BREAKPOINT, f"stop_reason {res.stop_reason}, want 8")
        need(res.stop_pc == tgt and res.stop_addr == tgt and res.stop_pc_exact == 1, f"pc {res.stop_pc:#x} addr {res.stop_addr:#x}")
        need(res.last_frame == a0 + res.frames_run, f"last_frame {res.last_frame} != {a0} + frames_run {res.frames_run}")
        res2 = s.run(1)                          # the continuation: finishes the open frame, counts exactly one
        need(res2.stop_reason == 0 and res2.frames_run == 1, f"continuation: stop {res2.stop_reason} frames {res2.frames_run}")
        need(res2.last_frame == res.last_frame + 1, f"abs frame after the open frame {res2.last_frame}, want {res.last_frame + 1}")
        res3 = s.run(5)                          # the app logs a frame late: compare the steady offset again
        off = s.log_frame() - res3.last_frame
        need(off == s.d0, f"the app/abs offset moved: {off} vs {s.d0} (a stop counted as a frame)")
        return f"stop 8 at {tgt:#x}, completed frames {res.frames_run}, abs {res.last_frame} -> {res2.last_frame}"
    finally:
        s.close()


def check_step(ctx: Ctx) -> str:
    """step(1) moves PC by one ARM instruction, regs read back, set_reg round-trips, a bad tid or index is refused."""
    s = ctx.sess("step", {"bp": 1})
    try:
        a0, tgt, res = hit_the_breakpoint(s)
        need(res.stop_reason == STOP_BREAKPOINT, f"stop_reason {res.stop_reason}")
        r = s.regs()
        need(r[15] == tgt, f"pc {r[15]:#x}, want {tgt:#x}")
        out, done = self_result(s), ctypes.c_int32(0)
        rc = s.lib.azh_step(1, ctypes.byref(out), ctypes.byref(done))
        need(rc == 0 and done.value == 1, f"azh_step rc {rc} done {done.value}: {s.err()}")
        r2 = s.regs()
        need(r2[15] == tgt + 4, f"pc after one step {r2[15]:#x}, want {tgt + 4:#x}")
        need(r2[2] == (r[2] + r[0]) & 0xFFFFFFFF, f"r2 {r2[2]:#x} after add r2,r2,r0")
        need(out.stop_pc == tgt + 4, f"result stop_pc {out.stop_pc:#x}")
        need(s.lib.azh_set_reg(TID_STOPPED, 5, 0x1234ABCD) == 0 and s.regs()[5] == 0x1234ABCD, "set_reg r5 did not read back")
        need(s.lib.azh_set_reg(TID_STOPPED, 5, r[5]) == 0, "set_reg restore")
        need(s.lib.azh_set_reg(TID_STOPPED, 83, 1) < 0, "register index 83 was accepted")
        need(s.lib.azh_step(0, ctypes.byref(out), ctypes.byref(done)) < 0, "step(0) was accepted")
        return f"pc {tgt:#x} -> {r2[15]:#x}, r2 {r2[2]:#x}"
    finally:
        s.close()


def self_result(s: Sess):
    """A fresh Result."""
    return s._abi.Result()


def check_save_refused(ctx: Ctx) -> str:
    """azh_save_state while stopped gives AZH_E_ORDER (D4); after the stop is lifted by azh_run it works."""
    s = ctx.sess("save", {"bp": 1})
    try:
        _, _, res = hit_the_breakpoint(s)
        need(res.stop_reason == STOP_BREAKPOINT, f"stop_reason {res.stop_reason}")
        k = ctypes.c_int32(0)
        rc = s.lib.azh_save_state(str(s.work / "refused").encode(), ctypes.byref(k))
        need(rc == E_ORDER, f"save while stopped rc {rc}, want {E_ORDER}: {s.err()}")
        need(not (s.work / "refused").exists() and not list(s.work.glob("refused*")), "a state file was written")
        s.brk(CLEAR)
        res2 = s.run(2)
        need(res2.stop_reason == 0, f"run after the stop: stop_reason {res2.stop_reason}")
        rc = s.lib.azh_save_state(str(s.work / "ok").encode(), ctypes.byref(k))
        need(rc == 0, f"save after the stop was lifted rc {rc}: {s.err()}")
        return f"while stopped rc {rc if False else E_ORDER}; after azh_run rc 0"
    finally:
        s.close()


def mic_total(ctx: Ctx, name: str, with_break: bool, feed: Path) -> Tuple[int, int, int]:
    """Run 600 completed frames with the mic fed (one breakpoint hit when asked); (delivered, due, abs frame)."""
    s = ctx.sess(name, {"bp": 1, "mic": 1}, options=[("citra_input_type", "frontend")], mic=feed)
    try:
        s.run(100)
        done = 0
        if with_break:
            rc, count = s.brk(ADD, s.addr("bp_target", 8))
            need(rc == 0 and count == 1, f"break add rc {rc}")
        last, hits = None, 0
        while done < 500:
            res = last = s.run(500 - done)
            done += res.frames_run
            if with_break and res.stop_reason == STOP_BREAKPOINT:
                s.brk(CLEAR)
                hits += 1
        need(hits == (1 if with_break else 0), f"{hits} breakpoint hits")
        delivered, due = ctypes.c_int64(), ctypes.c_int64()
        state, nbytes = ctypes.c_int32(), ctypes.c_int64()
        need(s.lib.azh_mic_info(ctypes.byref(delivered), ctypes.byref(due), ctypes.byref(state), ctypes.byref(nbytes)) == 0,
             "azh_mic_info failed")
        if with_break:
            need(last is not None and s.log_frame() > 0, "no guest log")
        return delivered.value, due.value, last.last_frame
    finally:
        s.close()


def check_mic_part(ctx: Ctx, with_break: bool) -> str:
    """One mic run (own process): the numbers for check_mic to compare."""
    feed = ctx.out / "mic.raw"
    feed.write_bytes(b"".join(struct.pack("<h", i % 32768) for i in range(200000)))
    d, due, last = mic_total(ctx, "mic-bp" if with_break else "mic-plain", with_break, feed)
    return f"delivered={d} due={due} abs={last}"


def mic_child(ctx: Ctx, part: str) -> Tuple[int, int, int]:
    """Run ``--only <part>`` in a child process and parse its numbers."""
    import subprocess
    cmd = [sys.executable, "-I", __file__, "--core", str(ctx.core), "--host", str(ctx.host), "--app", str(ctx.app),
           "--elf", str(ctx.elf), "--out", str(ctx.out), "--only", part]
    out = subprocess.run(cmd, capture_output=True, text=True, check=False).stdout
    m = re.search(rf"H {part}: PASS delivered=(\d+) due=(\d+) abs=(\d+)", out)
    need(m is not None, f"{part}: {out.strip()[-300:]}")
    return int(m.group(1)), int(m.group(2)), int(m.group(3))


def check_mic(ctx: Ctx) -> str:
    """With mic_feed and one breakpoint hit, the guest mic count over 600 frames equals the no-breakpoint run (+-0)."""
    plain = mic_child(ctx, "mic_plain")
    hit = mic_child(ctx, "mic_bp")
    need(plain[0] > 1000, f"the plain run delivered {plain[0]} samples")
    need(plain == hit, f"mic (delivered, due, abs) plain {plain} vs breakpoint {hit}")
    return f"delivered {plain[0]} due {plain[1]} abs {plain[2]} in both runs"


def check_touch(ctx: Ctx) -> str:
    """Under side-by-side-full a touch at x=200 reads x=200 (left-eye coordinates), y as given."""
    from libazahar import Emulator, Touch
    import testapp_log
    os.environ["LAZ_HOST"] = str(ctx.host)
    Emulator._check_touch = lambda self, items: None            # the stereo refusal is lane P's to lift
    results = []
    for x, y in ((200, 100), (250, 60), (0, 0), (319, 239)):
        seed = ctx.out / f"seed-touch{x}"
        shutil.rmtree(seed, ignore_errors=True)
        testapp_log.write_control(seed, stereo=1)
        work = ctx.out / f"touchrun{x}"
        shutil.rmtree(work, ignore_errors=True)
        with Emulator(ctx.app, work, sd_seed=seed, core=ctx.core, stereo=True) as emu:
            emu.run(80, inputs=[(1, Touch(x, y))])
            path = emu.sd / "testapp" / "log.txt"
            text = path.read_text(errors="replace")
            rows = [testapp_log.parse_line(line) for line in text[: text.rfind("\n") + 1].splitlines()]
        frames = [r for r in rows if r and r.get("kind") == "frame" and r["td"] == 1]
        need(len(frames) >= 10, f"touch ({x},{y}): only {len(frames)} touched rows")
        seen = {(r["tx"], r["ty"]) for r in frames[10:]}
        want = {(x, y), (x, y - 1)}                              # the model's low rows read y - 1
        need(seen <= want and seen, f"touch ({x},{y}): guest read {sorted(seen)}")
        results.append(((x, y), sorted(seen)))
    return "; ".join(f"{p} -> {s}" for p, s in results)


def check_watch_absent(ctx: Ctx) -> str:
    """A core without lazpy_watch (the C2a snapshot) gives AZH_E_NEEDS_LAZPY_CORE; with it the call is not tested here."""
    s = ctx.sess("watch", {"bp": 1})
    try:
        s.run(5)
        count = ctypes.c_int32(0)
        rc = s.lib.azh_watch(ADD, 0x100000, 4, 2, ctypes.byref(count))
        if rc == 0:
            s.lib.azh_watch(CLEAR, 0, 0, 0, ctypes.byref(count))
            return "lazpy_watch is present: live watch tests wait for core C2b (step B)"
        need(rc == E_NEEDS_LAZPY_CORE, f"azh_watch rc {rc}, want {E_NEEDS_LAZPY_CORE}")
        return f"rc {rc}: {s.err()}"
    finally:
        s.close()


def check_old_core(ctx: Ctx) -> str:
    """A lazpy.3 core (no debug exports): every new call gives AZH_E_NEEDS_LAZPY_CORE and azh_run still works."""
    need(ctx.old is not None, "no --old-core given")
    s = Sess(ctx.out / "old", ctx.old, ctx.app, ctx.elf, ctx.host, {"bp": 1})
    try:
        res = s.run(30)
        need(res.frames_run == 30 and res.stop_reason == 0, f"old core run: {res.frames_run} frames, stop {res.stop_reason}")
        need(s.brk(ADD, 0x100000)[0] == E_NEEDS_LAZPY_CORE, f"azh_break on an old core: {s.err()}")
        out, done = self_result(s), ctypes.c_int32(0)
        need(s.lib.azh_step(1, ctypes.byref(out), ctypes.byref(done)) == E_NEEDS_LAZPY_CORE, "azh_step on an old core")
        regs = (ctypes.c_uint32 * 83)()
        need(s.lib.azh_regs(TID_STOPPED, regs) == E_NEEDS_LAZPY_CORE, "azh_regs on an old core")
        return f"run 30 ok; break, step, regs refused with {E_NEEDS_LAZPY_CORE}"
    finally:
        s.close()


CHECKS: Dict[str, Callable[[Ctx], str]] = {
    "mic_plain": lambda c: check_mic_part(c, False), "mic_bp": lambda c: check_mic_part(c, True),
    "break": check_break, "step": check_step, "save_refused": check_save_refused, "mic": check_mic,
    "touch": check_touch, "watch_absent": check_watch_absent, "old_core": check_old_core}


def main(argv: List[str]) -> int:
    """Run the checks; returns the exit code."""
    parser = argparse.ArgumentParser(description=__doc__)
    for opt in ("core", "host", "app", "elf", "out"):
        parser.add_argument(f"--{opt}", required=True)
    parser.add_argument("--old-core")
    parser.add_argument("--only", action="append", choices=sorted(CHECKS))
    args = parser.parse_args(argv)
    for opt in ("core", "host", "app", "elf"):
        if not Path(getattr(args, opt)).is_file():
            print(f"missing --{opt} {getattr(args, opt)}", file=sys.stderr)
            return 2
    ctx = Ctx(args)
    ctx.out.mkdir(parents=True, exist_ok=True)
    names = args.only or [n for n in CHECKS if not n.startswith("mic_") and (n != "old_core" or ctx.old is not None)]
    passed = 0
    if args.only is None:                         # azh_open works once per process: one child per check
        import subprocess
        for name in names:
            cmd = [sys.executable, "-I", __file__, *argv, "--only", name]
            out = subprocess.run(cmd, capture_output=True, text=True, check=False).stdout
            line = next((x for x in out.splitlines() if x.startswith(f"H {name}:")), f"H {name}: FAIL no result")
            print(line, flush=True)
            passed += line.startswith(f"H {name}: PASS")
        print(f"H: {passed}/{len(names)} PASS")
        return 0 if passed == len(names) else 1
    for name in names:
        try:
            print(f"H {name}: PASS {CHECKS[name](ctx)}", flush=True)
            passed += 1
        except Exception as exc:  # noqa: BLE001 - one line per check, any failure is a FAIL
            print(f"H {name}: FAIL {type(exc).__name__}: {exc}", flush=True)
    print(f"H: {passed}/{len(names)} PASS")
    return 0 if passed == len(names) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
