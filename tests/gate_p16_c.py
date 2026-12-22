#!/usr/bin/env python3
"""Phase 16 lane C gate: the lazpy core's camera (patch 0021) and NFC tag (patch 0022), tested below the host through ctypes,
no Python Emulator.

    python3 -I tests/gate_p16_c.py --host <libazhost.dylib> --core <core dylib> --app <camnfc.3dsx> --elf <camnfc.elf>
        --out <dir> [--old-state FILE] [--only ROW]...
    python3 -I tests/gate_p16_c.py ... --old-state FILE --make-old-state --core <lazpy.4 core>   (makes the OLD row's state)

Rows (the CHECKS table): camera T1 T2 T3 T4 T4b T5 OLD, tag T7a T7b T8 T9 T10 T11. One line per row
``ROW: PASS|FAIL text``, last line ``gate_p16_c: N passed, M failed``; exit 0 only when M = 0. OLD runs only when --old-state is given.

One host per process: the script starts itself again for every emulator session (``--child PLAN.json``); the parent never
loads a host. A session boots the app, calls ``lazpy_camera_frame`` on the already loaded core through ctypes and follows a
plan of steps (set a picture, place a tag, run frames, save, load, snapshot the guest's state and log). Runs are
compared with each other,
never with a computed frame number. Run it under the Mac lock.
"""
from __future__ import annotations

import argparse
import ctypes
import json
import os
import random
import shutil
import struct
import subprocess
import sys
import zlib
from pathlib import Path
from typing import Callable, Dict, List, Optional, Tuple

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "python"))
sys.path.insert(0, str(REPO / "tests"))

CAP_FRAMES = 900          # no wait in a plan runs longer than this many frames
FRAMES_AFTER = 120        # T5: frames compared after a save
TAG_BYTES = 540
NFC_CALLS = ("lazpy_nfc_place", "lazpy_nfc_remove", "lazpy_nfc_state", "lazpy_nfc_read")


class Failed(Exception):
    """A row's expectation did not hold."""


def need(ok: bool, text: str) -> None:
    """Raise Failed(text) unless ok."""
    if not ok:
        raise Failed(text)


# ---------------------------------------------------------------- pictures and the script's own conversion

def make_picture(recipe: dict) -> Tuple[int, int, bytes]:
    """(w, h, rgb bytes) of a recipe: ``rand`` (seeded noise; the first 65536 pixels hold 65536 different RGB565 values, low
    bits free), ``quad`` (four flat colours, tl tr bl br) or ``flat``."""
    w, h, kind = recipe["w"], recipe["h"], recipe["k"]
    if kind == "flat":
        return w, h, bytes(recipe["rgb"]) * (w * h)
    if kind == "quad":
        out = bytearray()
        for y in range(h):
            for x in range(w):
                out += bytes(recipe["rgb"][(2 if y >= h // 2 else 0) + (1 if x >= w // 2 else 0)])
        return w, h, bytes(out)
    rng = random.Random(recipe["seed"])
    out = bytearray(w * h * 3)
    for i in range(w * h):
        low = rng.getrandbits(8)
        if i < 65536:
            v = (i * 40503) & 0xFFFF                       # odd multiplier: a bijection on 16 bits
            r, g, b = (v >> 11) << 3 | low & 7, ((v >> 5) & 63) << 2 | (low >> 3) & 3, (v & 31) << 3 | (low >> 5) & 7
        else:
            r, g, b = rng.getrandbits(8), rng.getrandbits(8), rng.getrandbits(8)
        out[i * 3:i * 3 + 3] = bytes((r, g, b))
    return w, h, bytes(out)


def rgb565_bytes(w: int, h: int, rgb: bytes, mirror: bool = False) -> bytes:
    """The little-endian RGB565 bytes of a picture the size the guest asked for (no fitting), optionally mirrored left-right."""
    words = []
    for y in range(h):
        row = range(w - 1, -1, -1) if mirror else range(w)
        for x in row:
            r, g, b = rgb[(y * w + x) * 3:(y * w + x) * 3 + 3]
            words.append(((r >> 3) << 11) | ((g >> 2) << 5) | (b >> 3))
    return struct.pack(f"<{len(words)}H", *words)


def crc(data: bytes) -> int:
    """CRC-32 as the guest computes it (zlib's)."""
    return zlib.crc32(data) & 0xFFFFFFFF


def r565(recipe: dict, mirror: bool = False) -> int:
    """Guest CRC expected for a same-size picture in RGB565."""
    w, h, rgb = make_picture(recipe)
    return crc(rgb565_bytes(w, h, rgb, mirror))


# ---------------------------------------------------------------- one session (a child process)

FMT = "<42I"          # g_camnfc, see testapp-camnfc/source/main.c; gate_p16_a.py holds the same layout


class Sess:
    """One booted host + core in this process, driven below the Python worker; the plan interpreter is ``play``."""

    def __init__(self, plan: dict, host: Path, core: Path, app: Path, elf: Path) -> None:
        os.environ["TZ"] = "UTC0"
        os.environ["LAZ_HOST"] = str(host)
        from libazahar import _host, _paths, _worker
        from libazahar import elf as elfmod
        from libazahar import emulator as emu
        import gate_p16_a
        self.a16, self._worker, self.symbols = gate_p16_a, _worker, elfmod.symbols(elf)
        self.work = Path(plan["work"])
        state = plan.get("state")
        if state is None:
            shutil.rmtree(self.work, ignore_errors=True)
        self.work.mkdir(parents=True, exist_ok=True)
        self.sd = emu.sd_folder(self.work)
        if state is None:
            self.sd.mkdir(parents=True, exist_ok=True)
            shutil.copytree(gate_p16_a.seed(self.work.parent, self.work.name, plan["control"]), self.sd,
                            dirs_exist_ok=True)
        pairs = emu._read_profile(_paths.profile_path())
        lazpy = _paths.lazpy_profile()
        lazpy_pairs = emu._read_profile(lazpy) if lazpy else []
        self.lib, _ = _host.load(host)
        self.core = ctypes.CDLL(str(core))            # the same image the host loaded
        self.has_export = hasattr(self.core, "lazpy_camera_frame")
        if self.has_export:
            self.core.lazpy_camera_frame.argtypes = [ctypes.c_uint32, ctypes.c_char_p, ctypes.c_uint32, ctypes.c_uint32]
            self.core.lazpy_camera_frame.restype = ctypes.c_int
        if hasattr(self.core, NFC_CALLS[0]):
            types = ([ctypes.c_char_p, ctypes.c_uint32], [], [ctypes.POINTER(ctypes.c_uint32)], [ctypes.c_char_p, ctypes.c_uint32])
            for call, argtypes in zip(NFC_CALLS, types):
                getattr(self.core, call).argtypes = argtypes
                getattr(self.core, call).restype = ctypes.c_int
        args = (str(core), str(self.work / "sys"), str(self.work / "host.log"), str(self.work / "host.map"), pairs, str(app),
                str(state) if state else None, lazpy_pairs, None)
        self.result: dict = {"seq": [], "snaps": {}, "saves": {}, "frames": 0, "rcs": [], "tags": {}, "nfc": {}}
        worker_start = _worker._op_start
        worker_start(self.lib, args)

    def set_picture(self, cam: int, recipe: Optional[dict]) -> None:
        """lazpy_camera_frame for one camera; None clears it. A core without the export (the old one) is skipped."""
        if not self.has_export:
            return
        if recipe is None:
            rc = self.core.lazpy_camera_frame(cam, None, 0, 0)
        else:
            w, h, rgb = make_picture(recipe)
            rc = self.core.lazpy_camera_frame(cam, rgb, w, h)
        need(rc == 0, f"lazpy_camera_frame({cam}) returned {rc}")

    def nfc_state(self) -> List[int]:
        """[return code, device state 0..6, tag on] of lazpy_nfc_state."""
        out = (ctypes.c_uint32 * 2)()
        rc = self.core.lazpy_nfc_state(out)
        return [rc, int(out[0]), int(out[1])]

    def nfc_step(self, step: List) -> None:
        """One tag step; the core's return code goes into the result (rcs, tags or nfc), never into an exception."""
        op = step[0]
        if op == "place":
            data = bytes.fromhex(step[1])
            self.result["rcs"].append(["place", self.core.lazpy_nfc_place(data, len(data))])
        elif op == "remove":
            self.result["rcs"].append(["remove", self.core.lazpy_nfc_remove()])
        elif op == "tag":
            buf = ctypes.create_string_buffer(TAG_BYTES)
            rc = self.core.lazpy_nfc_read(buf, TAG_BYTES)
            self.result["tags"][step[1]] = {"rc": rc, "hex": buf.raw.hex() if rc == 0 else ""}
        elif op == "nfc":
            self.result["nfc"][step[1]] = self.nfc_state()
        elif op == "until_state":
            for _ in range(CAP_FRAMES):
                self.one_frame(False)
                if self.nfc_state()[1] == step[1]:
                    return
            raise Failed(f"the device state never was {step[1]}, it is {self.nfc_state()}")
        else:
            raise Failed(f"unknown tag step {op}")

    def guest(self) -> Dict[str, int]:
        """The app's g_camnfc as a dict."""
        raw = self._worker._op_read(self.lib, (self.symbols["g_camnfc"].addr, struct.calcsize(FMT)))
        return dict(zip(self.a16.NAMES, struct.unpack(FMT, raw)))

    def log(self) -> str:
        """The guest's log file so far."""
        path = self.sd / "camnfc" / "log.txt"
        return path.read_text(encoding="utf-8", errors="replace") if path.is_file() else ""

    def one_frame(self, record: bool) -> Dict[str, int]:
        """One frame (one azh_run batch of 1); the guest's state after it."""
        from libazahar import _abi
        batch = _abi.Batch()
        batch.frames = 1
        batch.shot_dir = str(self.work / "shots").encode()
        self._worker._op_run(self.lib, (b"", bytes(batch)))
        self.result["frames"] += 1
        st = self.guest()
        if record:
            self.result["seq"].append([st["count"], st["crc"], st["waiting"]])
        return st

    def batch(self, n: int) -> None:
        """One azh_run batch of n frames."""
        from libazahar import _abi
        batch = _abi.Batch()
        batch.frames = n
        batch.shot_dir = str(self.work / "shots").encode()
        self._worker._op_run(self.lib, (b"", bytes(batch)))
        self.result["frames"] += n

    def play(self, steps: List[list]) -> None:
        """The plan: set, run, frames, until_waiting, until_count, until_count_up, until_log, sleep_ms, save, load, reset, snap,
        and the tag steps of nfc_step."""
        import time
        for step in steps:
            op = step[0]
            if op == "set":
                self.set_picture(step[1], step[2])
            elif op == "run":
                self.batch(step[1])
            elif op == "frames":
                for _ in range(step[1]):
                    self.one_frame(True)
            elif op == "until_waiting":
                for _ in range(CAP_FRAMES):
                    if self.one_frame(True)["waiting"] == 1:
                        break
                else:
                    raise Failed("the guest never waited for a capture")
            elif op == "until_count":
                for _ in range(CAP_FRAMES):
                    if self.one_frame(True)["count"] >= step[1]:
                        break
                else:
                    raise Failed(f"count never reached {step[1]}")
            elif op == "until_count_up":
                start = self.guest()["count"]
                n = 0
                for _ in range(CAP_FRAMES):
                    n += 1
                    if self.one_frame(True)["count"] > start:
                        break
                else:
                    raise Failed("count never went up")
                self.result["up_after"] = n
            elif op == "until_log":
                for _ in range(CAP_FRAMES):
                    self.one_frame(False)
                    if step[1] in self.log():
                        break
                else:
                    raise Failed(f"the guest's log never had {step[1]!r}, device state {self.nfc_state()}, log {self.log()[-200:]!r}")
            elif op == "reset":
                self._worker._op_reset(self.lib, ())
            elif op in ("place", "remove", "tag", "nfc", "until_state"):
                self.nfc_step(step)
            elif op == "sleep_ms":
                time.sleep(step[1] / 1000.0)
            elif op == "save":
                k = self._worker._op_save_state(self.lib, (str(self.work / f"{step[1]}.state"),))
                self.result["saves"][step[1]] = {"k": k, "guest": self.guest()}
            elif op == "load":
                self._worker._op_load_state(self.lib, (str(self.work / f"{step[1]}.state"),))
            elif op == "snap":
                self.result["snaps"][step[1]] = {"log": self.log(), "guest": self.guest()}
            else:
                raise Failed(f"unknown plan step {op}")

    def close(self) -> None:
        """Close the host and leave the host log in the result."""
        log = self.work / "host.log"
        self.result["dest_size_lines"] = (sum("destination size" in x for x in log.read_text(errors="replace").splitlines())
                                          if log.is_file() else -1)
        self.result["final"] = self.guest()
        self.result["log"] = self.log()
        try:
            self._worker._op_close(self.lib, ())
        except Exception:  # noqa: BLE001 - best effort
            pass


def child_main(plan_file: str, args: argparse.Namespace) -> int:
    """Run one plan in this process; prints one ``CHILD_RESULT {json}`` line."""
    plan = json.loads(Path(plan_file).read_text())
    core = Path(plan.get("core") or args.core)
    sess = Sess(plan, Path(args.host), core, Path(args.app), Path(args.elf))
    try:
        for cam, recipe in plan.get("pics", {}).items():
            sess.set_picture(int(cam), recipe)
        sess.play(plan["steps"])
    finally:
        sess.close()
    print("CHILD_RESULT " + json.dumps(sess.result), flush=True)
    return 0


# ---------------------------------------------------------------- the parent: rows

class Ctx:
    """The paths of one run, and the way to start a session."""

    def __init__(self, a: argparse.Namespace) -> None:
        self.a = a
        self.out = Path(a.out).resolve()
        self.n = 0

    def session(self, name: str, steps: List[list], control: str = "mode=camera\ncam=0\nsize=ctr\nfmt=rgb565\n",
                pics: Optional[Dict[int, Optional[dict]]] = None, state: Optional[str] = None, work: Optional[Path] = None,
                core: Optional[str] = None) -> dict:
        """Run one plan in a child process; its result dict. ``work`` and ``state`` reuse a saver's folder (a state holds
        its saver's SD path)."""
        plan = {"work": str(work or self.out / name), "control": control, "steps": steps, "state": state,
                "pics": {str(k): v for k, v in (pics or {}).items()}, "core": core}
        self.out.mkdir(parents=True, exist_ok=True)
        plan_file = self.out / f"{name}.plan.json"
        plan_file.write_text(json.dumps(plan))
        cmd = [sys.executable, "-I", __file__, "--child", str(plan_file), "--host", self.a.host, "--core", self.a.core,
               "--app", self.a.app, "--elf", self.a.elf, "--out", str(self.out)]
        proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
        line = next((x for x in proc.stdout.splitlines() if x.startswith("CHILD_RESULT ")), None)
        need(line is not None, f"session {name} failed: {(proc.stderr or proc.stdout).strip()[-400:]}")
        return json.loads(line[len("CHILD_RESULT "):])


def caps(log: str) -> List[dict]:
    """The ``cap`` lines of a guest log: count, bytes, crc and the four corner words."""
    rows = []
    for line in log.splitlines():
        p = line.split()
        if len(p) == 11 and p[0] == "cap" and p[2] == "bytes":
            rows.append({"n": int(p[1]), "bytes": int(p[3]), "crc": int(p[5], 16), "c": [int(x, 16) for x in p[7:11]]})
    return rows


def full_caps(log: str) -> List[dict]:
    """caps(), kept apart so a half-written last line is dropped (the log is flushed per line, but be exact)."""
    return caps(log[: log.rfind("\n") + 1])


def row_t1(ctx: Ctx) -> str:
    """T1: a 400x240 picture with every pixel different arrives exactly, RGB565."""
    pic = {"k": "rand", "w": 400, "h": 240, "seed": 11}
    res = ctx.session("t1", [["until_count", 3], ["frames", 12]], pics={0: pic})
    want = r565(pic)
    got = res["final"]["crc"]
    cap = full_caps(res["log"])
    need(len(cap) >= 3 and all(c["crc"] == want for c in cap), f"guest crc {got:08X}, want {want:08X}; caps {len(cap)}")
    need(res["final"]["bytes"] == 400 * 240 * 2, f"guest bytes {res['final']['bytes']}")
    return f"guest crc {got:08X} = script's {want:08X} on {len(cap)} captures"


def row_t2(ctx: Ctx) -> str:
    """T2: YUV, 800x200 picture of four flat colours fitted to 256x192; corners worked out by hand.

    Fit (height limited, since 256*200 < 192*800): sy = (2y+1)*200 / 384, sx = ((2x+1-256)*200 + 800*192) / 384, whole numbers.
    x = 0 gives 102600/384 = 267, x = 255 gives 204600/384 = 532 (both inside the left and right halves, split at 400);
    y = 0 gives 0, y = 191 gives 199 (top and bottom halves, split at 100). So the corners are the four flat colours.
    Each colour is a flat pair, so U and V are the colour's own. With Y = (77R + 150G + 29B + 128) >> 8,
    U = (-43R - 85G + 128B + 32896) >> 8, V = (128R - 107G - 21B + 32896) >> 8, each clamped to 0..255:
      red    (255,0,0):     Y = 19763>>8 = 77 = 0x4D, U = 21931>>8 = 85 = 0x55, V = 65536>>8 = 256 -> 255
      green  (0,255,0):     Y = 38378>>8 = 149 = 0x95, U = (-21675+32896)>>8 = 11221>>8 = 43, V = 5611>>8 = 21 = 0x15
      blue   (0,0,255):     Y = 7523>>8 = 29 = 0x1D, U = 65536>>8 -> 255, V = (-5355+32896)>>8 = 27541>>8 = 107
      yellow (255,255,0):   Y = 58013>>8 = 226 = 0xE2, U = (-10965-21675+32896)>>8 = 256>>8 = 1, V = 38251>>8 = 149 = 0x95
    The pixel at an even index holds Y | U<<8, the pixel at an odd index Y | V<<8. Corner 0 (top left, index 0) is even,
    corner 1 (top right, odd), corner 2 (bottom left, index 191*256, even), corner 3 (bottom right, odd). So:
      c0 = 0x4D | 85<<8 = 0x554D,  c1 = 0x95 | 21<<8 = 0x1595,  c2 = 0x1D | 255<<8 = 0xFF1D,  c3 = 0xE2 | 149<<8 = 0x95E2.
    """
    pic = {"k": "quad", "w": 800, "h": 200, "rgb": [[255, 0, 0], [0, 255, 0], [0, 0, 255], [255, 255, 0]]}
    res = ctx.session("t2", [["until_count", 3], ["frames", 12]], control="mode=camera\ncam=0\nsize=ds\nfmt=yuv\n", pics={0: pic})
    got = [res["final"][f"c{i}"] for i in range(4)]
    want = [0x554D, 0x1595, 0xFF1D, 0x95E2]
    need(res["final"]["bytes"] == 256 * 192 * 2, f"guest bytes {res['final']['bytes']}")
    need(got == want, f"corners {[hex(x) for x in got]}, want {[hex(x) for x in want]}")
    return f"corners {' '.join(f'{x:04X}' for x in got)} = by hand"


def row_t3(ctx: Ctx) -> str:
    """T3: each lens its own picture; the inner one mirrored by default, plain with flip=none."""
    pics = {k: {"k": "rand", "w": 400, "h": 240, "seed": 30 + k} for k in (0, 1, 2)}
    steps = [["until_count", 3], ["frames", 12]]
    cases = [("t3-cam0", 0, "", False), ("t3-cam2", 2, "", False), ("t3-cam1-default", 1, "", True),
             ("t3-cam1-none", 1, "flip=none\n", False)]
    notes = []
    for name, cam, extra, mirror in cases:
        control = f"mode=camera\ncam={cam}\nsize=ctr\nfmt=rgb565\n{extra}"
        res = ctx.session(name, steps, control=control, pics=pics)
        want = r565(pics[cam], mirror)
        got = res["final"]["crc"]
        need(got == want, f"{name}: crc {got:08X}, want {want:08X}")
        notes.append(f"{name} {got:08X}")
    need(len({r565(pics[1], True), r565(pics[1], False), r565(pics[0]), r565(pics[2])}) == 4, "the four expected CRCs are not distinct")
    return "; ".join(notes)


def row_t4(ctx: Ctx) -> str:
    """T4: set B mid-run: two equal runs and one split 60 + 59, logs equal, B seen."""
    a = {"k": "rand", "w": 400, "h": 240, "seed": 41}
    b = {"k": "rand", "w": 400, "h": 240, "seed": 42}
    plans = {"t4-x": [["run", 119], ["set", 0, b], ["run", 181]], "t4-y": [["run", 119], ["set", 0, b], ["run", 181]],
             "t4-z": [["run", 60], ["run", 59], ["set", 0, b], ["run", 181]]}
    logs = {name: ctx.session(name, steps, pics={0: a})["log"] for name, steps in plans.items()}
    need(logs["t4-x"] == logs["t4-y"] == logs["t4-z"], "the three logs differ: " + ", ".join(f"{k} {len(v)} bytes" for k, v in logs.items()))
    seen = {c["crc"] for c in full_caps(logs["t4-x"])}
    need(r565(a) in seen and r565(b) in seen, f"A {r565(a):08X} / B {r565(b):08X} not both in {sorted(f'{x:08X}' for x in seen)}")
    return f"3 logs equal ({len(logs['t4-x'].splitlines())} lines), A and B both seen"


def row_t4b(ctx: Ctx) -> str:
    """T4b: B set while a capture is pending, with a pause: the capture that completes next is B."""
    a = {"k": "rand", "w": 400, "h": 240, "seed": 41}
    b = {"k": "rand", "w": 400, "h": 240, "seed": 42}
    steps = [["until_count", 2], ["until_waiting"], ["sleep_ms", 5], ["set", 0, b], ["snap", "before"], ["until_count_up"],
             ["until_waiting"], ["snap", "after"]]       # count goes up first; the guest's crc follows a frame or two later
    res = ctx.session("t4b", steps, pics={0: a})
    before, after = res["snaps"]["before"]["guest"], res["snaps"]["after"]["guest"]
    need(before["waiting"] == 1, "the guest was not waiting when B was set")
    need(before["crc"] == r565(a), f"the capture before B was {before['crc']:08X}, want A {r565(a):08X}")
    need(after["count"] == before["count"] + 1, f"count {before['count']} -> {after['count']}, want one more")
    need(after["crc"] == r565(b), f"next capture {after['crc']:08X}, want B {r565(b):08X} (A is {r565(a):08X})")
    return f"capture {after['count']} = B {r565(b):08X}, not A {r565(a):08X}"


def t5_variant(ctx: Ctx, tag: str, pic: dict) -> str:
    """T5 for one save point (a: right after waiting turns 1, b: on the last frame before count goes up)."""
    control = "mode=camera\ncam=0\nsize=ctr\nfmt=rgb565\nctx=b\n"
    probe = ctx.session(f"t5{tag}-probe", [["until_count", 4]], control=control, pics={0: pic})["seq"]
    i_a = next((i for i, s in enumerate(probe) if s[0] == 2 and s[2] == 1), None)
    i_b = next((i for i, s in enumerate(probe) if s[0] == 3), None)
    need(i_a is not None and i_b is not None, "the probe found no capture 2 to 3")
    frames_to = (i_a + 1) if tag == "a" else i_b          # a: frames until waiting is 1; b: the frame before count goes up
    work = ctx.out / f"t5{tag}"
    steps = [["frames", frames_to], ["save", "s"], ["frames", FRAMES_AFTER], ["snap", "ref"], ["load", "s"],
             ["frames", FRAMES_AFTER], ["snap", "same"]]
    saver = ctx.session(f"t5{tag}", steps, control=control, pics={0: pic}, work=work)
    seq = saver["seq"]
    ref, same = seq[frames_to:frames_to + FRAMES_AFTER], seq[frames_to + FRAMES_AFTER:]
    saved = saver["saves"]["s"]
    need(saved["guest"]["waiting"] == 1, f"{tag}: saved with the guest not in a capture wait")
    need(ref == same, f"{tag}: the run after a load in the same process differs from the unbroken one")
    need(saver["snaps"]["ref"]["log"] == saver["snaps"]["same"]["log"], f"{tag}: logs differ after a same-process load")
    newp = ctx.session(f"t5{tag}-new", [["frames", FRAMES_AFTER], ["snap", "new"]], pics={0: pic}, state=str(work / "s.state"), work=work)
    need(newp["seq"] == ref, f"{tag}: a new process that loaded the state differs from the unbroken run")
    need(newp["snaps"]["new"]["log"] == saver["snaps"]["ref"]["log"], f"{tag}: log differs in the new process")
    want = r565(pic)
    for label, res in (("saver", saver), ("new", newp)):
        need(res["dest_size_lines"] == 0, f"{tag}: host.log of {label} has {res['dest_size_lines']} 'destination size' lines")
    seen = {s[1] for s in ref if s[1]}
    need(seen == {want}, f"{tag}: crcs after the load {sorted(f'{x:08X}' for x in seen)}, want only {want:08X}")
    return f"{tag}: saved at frame {frames_to} (k={saved['k']}, count {saved['guest']['count']}), 3 runs equal, crc {want:08X}"


def row_t5(ctx: Ctx) -> str:
    """T5: a state saved mid-capture with context B active, at two points, loads the same in and out of the process."""
    pic = {"k": "rand", "w": 400, "h": 240, "seed": 11}
    return "; ".join(t5_variant(ctx, tag, pic) for tag in ("a", "b"))


def row_old(ctx: Ctx) -> str:
    """OLD: a state saved by the lazpy.4 core loads in this core; with a picture set, a later capture shows it."""
    state = Path(ctx.a.old_state).resolve()
    work = Path(str(state) + ".work")
    pic = {"k": "rand", "w": 400, "h": 240, "seed": 11}
    res = ctx.session("old", [["frames", FRAMES_AFTER], ["snap", "end"]], pics={0: pic}, state=str(state), work=work)
    cap = full_caps(res["snaps"]["end"]["log"])
    want = r565(pic)
    need(any(c["crc"] == want for c in cap), f"no capture shows the picture {want:08X}: crcs {[format(c['crc'], '08X') for c in cap][-3:]}")
    return f"state loaded, {len(cap)} captures, the picture {want:08X} shown"


# ---------------------------------------------------------------- the tag rows (patch 0022)

NFC_CONTROL = "mode=nfc\nwrite=1\nagain=1\n"
APP_ID = 0x4C5A0001                                   # the test app's own app id
SEARCHING, REMOVED, MOUNTED = 2, 4, 5                 # device states
APPCRC = ["until_log", "appcrc"]                      # the last line of the app's work on a tag
DATE_2000_01_01 = (0 << 9) | (1 << 5) | 1


def make_tag(**kwargs: int) -> bytes:
    """A made-up plain tag (libazahar.nfc, our own generator; never a real one)."""
    from libazahar.nfc import make_test_tag
    return make_test_tag(**kwargs)


def be16(data: bytes, off: int) -> int:
    """The big-endian 16-bit word at ``off``."""
    return struct.unpack_from(">H", data, off)[0]


def log_words(log: str, name: str) -> List[int]:
    """The hex words of the guest's log lines ``name N XXXXXXXX``, in order."""
    return [int(p[2], 16) for p in (x.split() for x in log.splitlines()) if len(p) == 3 and p[0] == name]


def need_found(res: dict, tag: bytes, where: str) -> None:
    """The placed tag was found: every call 0, the logged serial is the tag's first four id bytes, state mounted, tag on."""
    want = struct.unpack_from(">I", tag, 0x1D4)[0]
    need(log_words(res["log"], "serial") == [want], f"{where}: logged serial {log_words(res['log'], 'serial')}, want one {want:08X}")
    need(log_words(res["log"], "load") == [0], f"{where}: the guest's load returned {log_words(res['log'], 'load')}")


def row_t7a(ctx: Ctx) -> str:
    """T7a: a tag placed right after boot, before any frame, is found by the guest (settles F5)."""
    tag = make_tag(serial=7)
    res = ctx.session("t7a", [["nfc", "boot"], ["place", tag.hex()], ["nfc", "placed"], APPCRC, ["frames", 5], ["nfc", "end"]],
                      control=NFC_CONTROL)
    need(res["rcs"] == [["place", 0]], f"place before the first frame returned {res['rcs']} (state then {res['nfc']['boot']})")
    need(res["nfc"]["placed"][2] == 1, f"no tag on after the place: {res['nfc']['placed']}")
    need_found(res, tag, "t7a")
    need(res["nfc"]["end"] == [0, MOUNTED, 1], f"at the end the device is {res['nfc']['end']}, want mounted with a tag on")
    return f"place 0 before frame 1 (state {res['nfc']['boot'][1]}), serial {log_words(res['log'], 'serial')[0]:08X} logged, state 5"


def row_t7b(ctx: Ctx) -> str:
    """T7b: placed while the guest searches; then a second place is refused and the tag is taken off."""
    tag = make_tag(serial=0x2B000007)                 # another first four id bytes than T7a's, so the log follows the tag
    steps = [["until_state", SEARCHING], ["place", tag.hex()], APPCRC, ["frames", 5], ["nfc", "end"], ["place", tag.hex()],
             ["remove"], ["nfc", "off"], ["tag", "off"], ["remove"], ["frames", 10]]
    res = ctx.session("t7b", steps, control=NFC_CONTROL)
    need(res["rcs"] == [["place", 0], ["place", -4], ["remove", 0], ["remove", -5]], f"return codes {res['rcs']}")
    need_found(res, tag, "t7b")
    need(res["nfc"]["end"] == [0, MOUNTED, 1], f"after the find the device is {res['nfc']['end']}, want mounted with a tag on")
    need(res["nfc"]["off"] == [0, REMOVED, 0] and res["tags"]["off"]["rc"] == -5,
         f"after the remove: device {res['nfc']['off']}, read {res['tags']['off']['rc']}")
    need(any(x.startswith(f"state {REMOVED} ") for x in res["log"].splitlines()), "the guest never saw the tag leave")
    return f"placed while searching, serial {log_words(res['log'], 'serial')[0]:08X}, state 5; second place -4; removed, the guest saw it"


def write_session(ctx: Ctx, name: str, tag: bytes) -> dict:
    """Place ``tag``, let the guest write its app area, read the tag back."""
    res = ctx.session(name, [["place", tag.hex()], APPCRC, ["frames", 5], ["tag", "end"]], control=NFC_CONTROL)
    need(res["rcs"] == [["place", 0]] and res["tags"]["end"]["rc"] == 0, f"{name}: place {res['rcs']}, read {res['tags']['end']['rc']}")
    return res


def row_t8(ctx: Ctx) -> str:
    """T8: the guest's writes come back out: the app area it wrote, and how often it flushed. Both tags are always run."""
    notes, bad = [], []
    own = bytes(range(0x10, 0x10 + 0xD8))             # the app reads the area of a tag that is its own and writes it back
    for name, tag, want, full in (("t8-new", make_tag(), 2, b"\xD8" * 0xD8),
                                  ("t8-own", make_tag(app_id=APP_ID, app_data=own), 1, own)):
        res = write_session(ctx, name, tag)
        got = bytes.fromhex(res["tags"]["end"]["hex"])
        rose = be16(got, 0x29) - be16(tag, 0x29)
        area = got[0x0DC:0x0DC + 0xD8]
        notes.append(f"{name} write counter +{rose}, app area {area[:4].hex()}...")
        if area != full:
            bad.append(f"{name}: the app area is not what the guest wrote")
        crcs = [int(x.split()[1]) for x in res["log"].splitlines() if x.startswith("appcrc ")]
        if crcs != [zlib.crc32(full)]:
            bad.append(f"{name}: the guest read an area with crc {crcs}, want {zlib.crc32(full)}")
        if rose != want:
            bad.append(f"{name}: the write counter should rise by {want}")
    need(not bad, "; ".join(bad + notes))
    return "app areas as the guest wrote them; " + "; ".join(notes)


def row_t9(ctx: Ctx) -> str:
    """T9: two equal runs give equal tags, logs and guest state; the write date is the guest's fixed clock. The tag is placed
    with another write date (2001-02-03), so a date that is right was written by the core."""
    tag = bytearray(make_tag())
    struct.pack_into(">H", tag, 0x32, (1 << 9) | (2 << 5) | 3)
    a, b = (write_session(ctx, name, bytes(tag)) for name in ("t9-x", "t9-y"))
    need(a["tags"] == b["tags"], "the tags differ")
    need(a["log"] == b["log"], "the guest logs differ")
    need(a["final"] == b["final"], "g_camnfc differs")
    date = be16(bytes.fromhex(a["tags"]["end"]["hex"]), 0x32)
    text = f"{2000 + (date >> 9)}-{date >> 5 & 15:02d}-{date & 31:02d}"
    need(date == DATE_2000_01_01, f"write date {text}, want 2000-01-01")
    return f"tag, log ({len(a['log'].splitlines())} lines) and g_camnfc equal; write date {text}"


def row_t10(ctx: Ctx) -> str:
    """T10: a mounted tag through a state into a new process, 400 frames without an NFC call, then a reset (settles F3)."""
    work = ctx.out / "t10"
    saver = ctx.session("t10", [["place", make_tag().hex()], APPCRC, ["frames", 5], ["save", "s"], ["tag", "saved"], ["nfc", "saved"]],
                        control=NFC_CONTROL, work=work)
    need(saver["tags"]["saved"]["rc"] == 0 and saver["nfc"]["saved"] == [0, MOUNTED, 1], f"the saver: {saver['nfc']['saved']}")
    new = ctx.session("t10-new", [["nfc", "loaded"], ["run", 400], ["nfc", "later"], ["tag", "later"], ["reset"], ["tag", "reset"],
                                  ["nfc", "reset"]], state=str(work / "s.state"), work=work)
    need(new["nfc"]["loaded"] == [0, MOUNTED, 1], f"after the load the device is {new['nfc']['loaded']}")
    need(new["nfc"]["later"] == [0, MOUNTED, 1], f"400 frames after the load the device is {new['nfc']['later']}")
    need(new["tags"]["later"] == saver["tags"]["saved"], "the tag's bytes changed through the state")
    need(new["tags"]["reset"]["rc"] == -5, f"after the reset a read gives {new['tags']['reset']['rc']}, want -5")
    return f"mounted, on and the same bytes 400 frames after a load in a new process; after reset read -5, device {new['nfc']['reset'][1:]}"


def row_t11(ctx: Ctx) -> str:
    """T11: wrong sizes, a wrong check byte and random bytes are refused while the guest searches; the reader stays empty."""
    tag = make_tag()
    flipped = bytearray(tag)
    flipped[0x1D4 + 3] ^= 1
    noise = bytes(random.Random(16).getrandbits(8) for _ in range(TAG_BYTES))
    cases = [("539", tag[:539], -3), ("541", tag + b"\0", -3), ("572", tag + bytes(32), -3), ("check byte", bytes(flipped), -2),
             ("random", noise, -2)]
    steps: List[list] = [["until_state", SEARCHING]]
    for name, data, _ in cases:
        steps += [["place", data.hex()], ["tag", name]]
    res = ctx.session("t11", steps + [["frames", 10], ["nfc", "end"]], control=NFC_CONTROL)
    got = [rc for _, rc in res["rcs"]]
    need(got == [want for _, _, want in cases], f"places returned {got}, want {[want for _, _, want in cases]}")
    reads = {name: res["tags"][name]["rc"] for name, _, _ in cases}
    need(set(reads.values()) == {-5}, f"reads after the refusals {reads}, want -5")
    need(res["nfc"]["end"] == [0, SEARCHING, 0], f"at the end the device is {res['nfc']['end']}, want searching with no tag")
    return f"places {got}, every read after them -5, still searching"


def make_old_state(ctx: Ctx) -> int:
    """Make the OLD row's state with the lazpy.4 core (--core): saved while the app waits for a capture."""
    state = Path(ctx.a.old_state).resolve()
    work = Path(str(state) + ".work")
    steps = [["until_count", 2], ["until_waiting"]]
    plan_steps = steps + [["save", "s"]]
    res = ctx.session("old-make", plan_steps, control="mode=camera\ncam=0\nsize=ctr\nfmt=rgb565\n", work=work)
    made = work / "s.state"
    need(made.is_file(), "no state written")
    state.parent.mkdir(parents=True, exist_ok=True)
    for suffix in ("", ".meta"):
        shutil.copy2(str(made) + suffix, str(state) + suffix)
    shutil.rmtree(str(state) + ".sd", ignore_errors=True)
    shutil.copytree(str(made) + ".sd", str(state) + ".sd")
    print(f"made {state} (k={res['saves']['s']['k']}, count {res['saves']['s']['guest']['count']})")
    return 0


CHECKS: Dict[str, Callable[[Ctx], str]] = {"T1": row_t1, "T2": row_t2, "T3": row_t3, "T4": row_t4, "T4b": row_t4b, "T5": row_t5,
                                           "OLD": row_old, "T7a": row_t7a, "T7b": row_t7b, "T8": row_t8, "T9": row_t9,
                                           "T10": row_t10, "T11": row_t11}


def main(argv: List[str]) -> int:
    """Run the rows; returns the exit code."""
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for opt in ("host", "core", "app", "elf", "out"):
        parser.add_argument(f"--{opt}", required=True)
    parser.add_argument("--old-state")
    parser.add_argument("--make-old-state", action="store_true")
    parser.add_argument("--only", action="append", choices=sorted(CHECKS))
    parser.add_argument("--child")
    args = parser.parse_args(argv)
    if args.child:
        return child_main(args.child, args)
    for opt in ("host", "core", "app", "elf"):
        if not Path(getattr(args, opt)).is_file():
            print(f"missing --{opt} {getattr(args, opt)}", file=sys.stderr)
            return 2
    ctx = Ctx(args)
    ctx.out.mkdir(parents=True, exist_ok=True)
    if args.make_old_state:
        need(bool(args.old_state), "--make-old-state needs --old-state FILE")
        return make_old_state(ctx)
    names = args.only or [n for n in CHECKS if n != "OLD" or args.old_state]
    passed = failed = 0
    for name in names:
        try:
            need(name != "OLD" or bool(args.old_state), "OLD needs --old-state FILE")
            print(f"{name}: PASS {CHECKS[name](ctx)}", flush=True)
            passed += 1
        except Exception as exc:  # noqa: BLE001 - one line per row, any failure is a FAIL
            print(f"{name}: FAIL {type(exc).__name__}: {exc}", flush=True)
            failed += 1
    print(f"gate_p16_c: {passed} passed, {failed} failed")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
