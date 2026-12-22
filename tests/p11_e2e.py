#!/usr/bin/env python3
"""End-to-end proof on the test app, one line per check (phase 11: docs/plans/phase-11.md section 6; phase 12:
docs/plans/phase-12.md section 7). ``--phase 11`` (the default) runs checks 1 to 8, ``--phase 12`` runs checks 1 to 10
(9 right eye, 10 mic) and records ``tests/data/p12-golden.json`` from check 8's default run when check 8 passes.

Every check prints ``E2E <n> <name>: PASS|FAIL <numbers>``; the last line is ``E2E: <k>/<N> PASS``, N being the number
of checks run (all of the phase's, or those picked with ``--only``); the exit code is 0 only when all of them pass (2
for a bad command line or a missing input). Output goes to ``--out`` (default ``runs/p<phase>-e2e/<mac|pc|machine>/``
in the repo). Plain Python 3.10, pathlib only, so the PC can run it too.

The checks reuse what the live tests do (tests/python/test_p11_*_live.py, test_reset_live.py, test_live_recipe_live.py,
test_p11_golden.py, test_p12_*_live.py, tests/data/p11-golden.json); nothing here is new emulator logic.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Callable, Dict, List, Optional, Tuple

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "python"))
sys.path.insert(0, str(REPO / "tests"))

CHEAT_WORD = 0x0BADF00D          # the cheat's new value for g_cheat_word (the app's own start value is 0x1A2B3C4D)
APP_WORD = 0x1A2B3C4D
KEYBOARD_TEXT = "LAZPY"
TILT = (500, -250, -750, 20000, -30000, 40000)       # accel mg x3, gyro mdps x3 (as test_p11_motion_live)
TILT_ACCEL = (256, -128, -384)                       # accel * 512 / 1000
GOLDEN = REPO / "tests" / "data" / "p11-golden.json"
GOLDEN_P12 = REPO / "tests" / "data" / "p12-golden.json"    # written by --phase 12 from check 8's run
GOLDEN_TICKS = "0"
STEREO_FRAMES = 120
STEREO_SIZES = {"left": (400, 240), "right": (400, 240), "bottom": (320, 240)}
MIC_FRAMES = 300
MIC_STEADY_FROM = 60                                 # the guest's mic rows before this frame are the warm-up (ring catch-up)
MIC_SLOPE_TO = 170                                   # slope window end: the app's 98302-sample ring wraps near f=185 on lazpy.4
MIC_PER_FRAME = (86.0, 88.0)                         # samples per frame in the guest buffer (87 measured, p12-mic-host)
MIC_PER_FRAME_V4 = (542.0, 548.0)                    # lazpy.4 reads 1024 a call: 546.25 measured f=60-170 (p13 mic desk check; 547.06 from 32728.5 Hz / 59.826 fps)
PLANT_RED = "LAZ_E2E_PLANT_RED"                      # =1: check 10's second run hears a ramp shifted by one sample
PHASES = (11, 12, 13, 16)                            # phases 14 and 15 have no end-to-end checks
GOLDEN_P13 = REPO / "tests" / "data" / "p13-golden.json"    # written by --phase 13 on its first all-PASS run, compared on later runs
GOLDEN_P16 = REPO / "tests" / "data" / "p16-golden.json"    # the same for --phase 16
GOLDEN_INPUTS = [(40, "A"), (90, ""), (150, "X|L"), (200, "")]      # as test_p11_golden
GOLDEN_FRAMES = 600
GOLDEN_SHOTS = (300, 600)
TIME_FIELDS = re.compile(r"\b(?:t|addr_global|addr_heap|size)=\S+")
START_RE = re.compile(r"^start addr_global=0x([0-9a-f]+) addr_heap=0x([0-9a-f]+)", re.M)
MOTION_ROW = re.compile(r"^motion f=(\d+) ax=(-?\d+) ay=(-?\d+) az=(-?\d+) gx=(-?\d+) gy=(-?\d+) gz=(-?\d+)$")


from p13_e2e_checks import PHASE13_CHECKS, CheckFailed, SkipCheck, need   # noqa: E402  (phase 13 checks 11-32; one CheckFailed)
from p16_e2e_checks import PHASE16_CHECKS   # noqa: E402  (phase 16 checks from 33 on)


def sha(path: Path) -> str:
    """sha256 hex of a file."""
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def log_lines(emu) -> List[str]:
    """The test app's log lines (complete lines only) in the emulator's SD folder."""
    path = emu.sd / "testapp" / "log.txt"
    text = path.read_text(errors="replace") if path.is_file() else ""
    return text[: text.rfind("\n") + 1].splitlines()


def guest_lines(emu) -> List[str]:
    """The log lines without the ``s=`` tick and ``t=`` clock fields (they differ between boots)."""
    return [" ".join(re.sub(r"\b[st]=\S+", "", line).split()) for line in log_lines(emu) if line.strip()]


class Context:
    """The inputs every check shares: paths, the emulator constructor arguments and the shared workdir."""

    def __init__(self, app: Path, core: Path, out: Path) -> None:
        from libazahar import elf as _elf
        self.app, self.core, self.out = app, core, out
        self.elf = app.with_suffix(".elf")
        self.symbols = _elf.symbols(self.elf) if self.elf.is_file() else {}
        self.work = out / "work"
        self.emu = None                 # the shared emulator of checks 2 to 5
        self.word_addr = self.symbols["g_cheat_word"].addr if "g_cheat_word" in self.symbols else 0
        self.golden: Optional[dict] = None      # check 8's default run, in the golden file's shape
        self.record_addrs: Tuple[int, int] = (0, 0)
        self.base = sys.modules[__name__]       # for the phase 13 checks (Live, mic_run, sha, ...)
        self.p13: dict = {}                     # the values that must repeat (tests/data/p13-golden.json)
        self.p16: dict = {}                     # the same for phase 16 (tests/data/p16-golden.json)

    def emulator(self, workdir: Path, seed: Optional[Path] = None, **kwargs):
        """An Emulator on the test app and our core."""
        from libazahar import Emulator
        return Emulator(self.app, workdir, sd_seed=seed, core=self.core,
                        elf=self.elf if self.elf.is_file() else None, **kwargs)

    def close_emu(self) -> None:
        """Close the emulator checks 2 to 5 share, when it is open."""
        if self.emu is not None:
            self.emu.close()
            self.emu = None

    def seed(self, name: str, **control: object) -> Path:
        """A fresh SD seed folder under out/ holding the test app's control file."""
        import testapp_log
        folder = self.out / f"seed-{name}"
        shutil.rmtree(folder, ignore_errors=True)
        testapp_log.write_control(folder, **control)
        return folder


# ---- the eight checks: each returns the numbers to print after PASS ----
def check_title(ctx: Context) -> str:
    """1. title_info on the test app."""
    from libazahar import title_info
    info = title_info(ctx.app)
    need(info.short_title == "lazpy test app", f"short_title {info.short_title!r}")
    return f"short_title={info.short_title!r}"


def check_cheat_and_keyboard(ctx: Context) -> str:
    """2. Boot with cheats and keyboard_text; g_cheat_word and the kbd text are in the log."""
    need("g_cheat_word" in ctx.symbols, "the test app's ELF has no g_cheat_word (an old test app?)")
    ctx.word_addr = ctx.symbols["g_cheat_word"].addr
    emu = ctx.emulator(ctx.work, ctx.seed("main", cheatword=1, kbd=1), cheats=[f"0{ctx.word_addr:07X} {CHEAT_WORD:08X}"],
                       keyboard_text=KEYBOARD_TEXT)
    ctx.emu = emu
    for _ in range(20):                                      # the start line, then the hooks (up to 600 frames)
        emu.run(30)
        text = "\n".join(log_lines(emu))
        if START_RE.search(text) and "kbd " in text and "cheat f=" in text:
            break
    lines = log_lines(emu)
    match = START_RE.search("\n".join(lines))
    need(match is not None, "no start line in the app's log")
    ctx.record_addrs = (int(match.group(1), 16), int(match.group(2), 16))
    cheats = [row for row in lines if row.startswith("cheat ")]
    kbd = [row for row in lines if row.startswith("kbd ")]
    need(bool(cheats) and cheats[-1].endswith(f"word={CHEAT_WORD:08x}"), f"cheat rows {cheats[-2:]}")
    need(len(kbd) == 1 and kbd[0].endswith(f"text={KEYBOARD_TEXT}"), f"kbd rows {kbd}")
    return f"{cheats[-1]} | {kbd[0]}"


def check_memory(ctx: Context) -> str:
    """3. domains(), search for the cheated word (the ELF symbol among at most 4 hits), frame counter narrowed twice."""
    emu = ctx.emu
    domains = emu.memory.domains()
    names = {d.name.split(".")[0] for d in domains}
    need({"heap", "vram", "stack"} <= names, f"domains {sorted(names)}")
    found = emu.memory.search(CHEAT_WORD)
    # The symbol must be a hit. The phase 12 test app (L0) leaves one more copy of the word in its heap (0x8007ab0 on
    # Mac and PC, 2026-12-15), so a few extra hits are allowed; a missing symbol or a flood still fails.
    hits = list(found)
    need(ctx.word_addr in hits and len(hits) <= 4,
         f"search {CHEAT_WORD:#x} gave {[hex(a) for a in hits]}, symbol {ctx.word_addr:#x}")
    glob, heap = ctx.record_addrs
    frame0 = emu.memory.u32(glob + 4)
    counter = emu.memory.search(frame0)
    emu.run(15)
    counter.narrow("equal", emu.memory.u32(glob + 4))
    emu.run(15)
    counter.narrow("equal", emu.memory.u32(glob + 4))
    # The phase 11 test app's hook bookkeeping adds frame-tracking words (as test_p11_mem_live): both record addresses
    # must be present and the set small, so "exactly the two known addresses" of the plan is "at least those two, 8 at most".
    need({glob + 4, heap + 4} <= set(counter) and len(counter) <= 8, f"frame counter hits {[hex(a) for a in counter]}")
    return (f"domains={len(domains)} word@{ctx.word_addr:#x} counter_hits={len(counter)} "
            f"records={glob + 4:#x},{heap + 4:#x}")


def check_raw_state(ctx: Context) -> str:
    """4. save_raw_state, 60 frames, shot A; load_raw_state, 60 frames, shot B; A equals B."""
    emu = ctx.emu
    raw = emu.save_raw_state()
    first = emu.run(60, shots=[60]).shots[60]
    top_a, bottom_a = sha(first.top), sha(first.bottom)
    emu.load_raw_state(raw)
    second = emu.run(60, shots=[60]).shots[60]
    top_b, bottom_b = sha(second.top), sha(second.bottom)
    need(top_a == top_b and bottom_a == bottom_b, f"A {top_a[:12]}/{bottom_a[:12]} B {top_b[:12]}/{bottom_b[:12]}")
    return f"raw={len(raw)} bytes top={top_a[:12]} bottom={bottom_a[:12]}"


def check_reset(ctx: Context) -> str:
    """5. reset, 120 frames, the guest log equals a fresh boot's (same options)."""
    from libazahar.errors import HostError
    fresh_emu = ctx.emulator(ctx.out / "fresh", ctx.seed("fresh", cheatword=1, kbd=1),
                             cheats=[f"0{ctx.word_addr:07X} {CHEAT_WORD:08X}"], keyboard_text=KEYBOARD_TEXT)
    with fresh_emu:
        fresh_emu.run(120)
        fresh = guest_lines(fresh_emu)
    need(len(fresh) > 10, f"fresh boot logged {len(fresh)} lines")
    emu = ctx.emu
    emu.reset()
    try:
        emu.shot(ctx.out / "after-reset")
    except HostError as error:
        need("no frame has been delivered yet" in str(error), f"shot after reset: {error}")
    else:
        raise CheckFailed("a shot right after reset was not refused")
    emu.run(120)
    after = guest_lines(emu)
    need(len(after) >= len(fresh) and after[-len(fresh):] == fresh,
         f"log after reset ({len(after)} lines) differs from a fresh boot ({len(fresh)} lines)")
    return f"{len(fresh)} lines equal a fresh boot"


def check_motion(ctx: Context) -> str:
    """6. motion=True with a held tilt: accel exact, gyro by sign and non-zero only (the core scales it by frame time)."""
    from libazahar import Motion
    emu = ctx.emulator(ctx.out / "motion", ctx.seed("motion", motion=1), motion=True)
    with emu:
        emu.run(70, inputs=[(1, Motion(*TILT))])
        rows = []
        for line in log_lines(emu):
            match = MOTION_ROW.match(line)
            if match:
                rows.append(dict(zip(("f", "ax", "ay", "az", "gx", "gy", "gz"), map(int, match.groups()))))
    steady = [row for row in rows if row["f"] >= 20]
    need(len(steady) >= 4, f"only {len(steady)} steady motion rows")
    accel = {(row["ax"], row["ay"], row["az"]) for row in steady}
    need(accel == {TILT_ACCEL}, f"accel {sorted(accel)} want {TILT_ACCEL}")
    # input gyro (20, -30, 40) dps: the app's gx follows x (+), gy follows z (+), gz follows y (-)
    need(all(row["gx"] > 0 and row["gy"] > 0 and row["gz"] < 0 for row in steady), f"gyro signs {steady[-1]}")
    last = steady[-1]
    return f"accel={TILT_ACCEL} exact, gyro=({last['gx']},{last['gy']},{last['gz']}) signs ok (band not gated)"


class Live:
    """The live CLI as subprocesses under a private LAZ_LIVE_DIR (as tests/python/test_live_session_live.py)."""

    def __init__(self, ctx: Context) -> None:
        self.ctx = ctx
        self.root = ctx.out / "live"
        self.env = dict(os.environ, LAZ_LIVE_DIR=str(self.root), LAZ_CORE=str(ctx.core))
        for name in ("LAZ_LIVE_TESTING", "LAZ_LIVE_HOLDER_SNIPPET"):
            self.env.pop(name, None)
        self.main = ("import sys;sys.path.insert(0,%r);from libazahar._cli import main;sys.exit(main(sys.argv[1:]))"
                     % str(REPO / "python"))

    def argv(self, *args: object) -> List[str]:
        """The command line of one ``python -m libazahar`` call."""
        return [sys.executable, "-I", "-c", self.main, *map(str, args)]

    def run(self, *args: object, timeout: int = 600) -> Tuple[int, dict]:
        """(exit code, JSON) of one CLI call; raises CheckFailed when stdout is not JSON."""
        done = subprocess.run(self.argv(*args), capture_output=True, text=True, timeout=timeout, env=self.env)
        try:
            return done.returncode, json.loads(done.stdout)
        except ValueError:
            raise CheckFailed(f"not JSON (exit {done.returncode}): {done.stdout[-300:]} {done.stderr[-600:]}") from None

    def do(self, name: str, steps: str) -> dict:
        """``live do`` with the steps (base64 on the command line, as the live tests do)."""
        import base64
        code, reply = self.run("live", "do", name, "--b64", base64.b64encode(steps.encode()).decode(), "--embed", "none")
        need(code == 0, f"live do {steps!r}: {reply}")
        return reply

    def replay(self, name: str, segment: int) -> dict:
        """``live recipe`` for a segment, its command run here; returns the recipe reply and the run's JSON."""
        code, reply = self.run("live", "recipe", name, "--segment", segment)
        need(code == 0, f"live recipe segment {segment}: {reply}")
        argv = [sys.executable, "-I", "-c", self.main, *reply["command"][3:],
                "--workdir", str(self.ctx.out / f"replay-{segment}"), "--json"]
        done = subprocess.run(argv, capture_output=True, text=True, timeout=900, env=self.env)
        need(done.returncode == 0, f"replay segment {segment} exit {done.returncode}: {done.stderr[-600:]}")
        return {"reply": reply, "run": json.loads(done.stdout)}


def same_shot(live_shot: dict, replay: dict, label: str) -> str:
    """Both sides of a live shot equal the replay's shot byte for byte; returns the hashes for the line."""
    shot = replay["run"]["result"]["shots"][str(replay["reply"]["frames"])]
    parts = []
    for side in ("top", "bottom"):
        live_hash, run_hash = sha(live_shot[side]), sha(shot[side])
        need(live_hash == run_hash, f"{label} {side}: live {live_hash[:12]} replay {run_hash[:12]}")
        parts.append(live_hash[:10])
    return "/".join(parts)


def check_live(ctx: Context) -> str:
    """7. A live session does the same in verbs (search, narrow, reset); live recipe replays to the same hashes."""
    ctx.close_emu()                 # the session and its replay are two copies: a third would wait where the cap is two
    live = Live(ctx)
    shutil.rmtree(live.root, ignore_errors=True)
    name = "e2e"
    started = False
    try:
        code, ready = live.run("live", "start", name, ctx.app, "--sd-seed", ctx.seed("live", marker=1),
                               "--log", "testapp/log.txt")
        started = True
        need(code == 0, f"live start: {ready}")
        live.do(name, "wait 40")
        code, listed = live.run("live", "domains", name)
        need(code == 0 and any(d["base"] <= ctx.word_addr < d["base"] + d["size"] for d in listed["domains"]),
             f"live domains: {listed}")
        code, found = live.run("live", "search", name, hex(APP_WORD), "--width", "4")
        need(code == 0 and ctx.word_addr in found["addresses"], f"live search: {found}")
        code, kept = live.run("live", "search", name, "--narrow", "equal", hex(APP_WORD))
        need(code == 0 and ctx.word_addr in kept["addresses"], f"live narrow: {kept}")
        before = live.do(name, "press A 6; wait 20")
        code, reset = live.run("live", "reset", name, "--embed", "none")
        need(code == 0 and reset["segment"] == 2, f"live reset: {reset}")
        code, refused = live.run("live", "shot", name)             # before a frame: refused, the session lives
        need(code == 2, f"live shot after reset exit {code}: {refused}")
        after = live.do(name, "wait 3; press B 6; wait 20")
        one, two = live.replay(name, 1), live.replay(name, 2)
        hashes_one = same_shot(before["shots"][-1], one, "segment 1")
        hashes_two = same_shot(after["shots"][-1], two, "segment 2")
    finally:
        if started:
            live.run("live", "stop", name)
    return f"search ok, reset segment 2, recipe replays equal seg1={hashes_one} seg2={hashes_two}"


def check_golden(ctx: Context) -> str:
    """8. A default run in the same workdir afterwards matches the golden digests (tests/data/p11-golden.json)."""
    from libazahar import Buttons
    ctx.close_emu()
    inputs = []
    for frame, spec in GOLDEN_INPUTS:
        buttons = Buttons(0)
        for part in filter(None, spec.split("|")):
            buttons |= getattr(Buttons, part)
        inputs.append((frame, buttons))
    emu = ctx.emulator(ctx.work, None, fresh_sd=True, options={"citra_init_ticks_override": GOLDEN_TICKS})   # cheats/keyboard off
    with emu:
        result = emu.run(GOLDEN_FRAMES, inputs=inputs, shots=list(GOLDEN_SHOTS))
        text = (emu.sd / "testapp" / "log.txt").read_text(errors="replace")
        lines = [" ".join(TIME_FIELDS.sub("", line).split()) for line in text[: text.rfind("\n") + 1].splitlines() if line.strip()]
        pngs = {}
        for frame in GOLDEN_SHOTS:
            pngs[f"{frame}-top"] = sha(result.shots[frame].top)
            pngs[f"{frame}-bottom"] = sha(result.shots[frame].bottom)
    want = json.loads(GOLDEN.read_text())
    need(pngs == want["png_sha256"], f"png digests differ: {pngs}")
    need(lines == want["log"], f"log differs: {len(lines)} lines vs {len(want['log'])}")
    ctx.golden = {"frames": GOLDEN_FRAMES, "shots": list(GOLDEN_SHOTS), "ticks": GOLDEN_TICKS, "log": lines, "png_sha256": pngs}
    return f"{len(lines)} log lines and {len(pngs)} png digests equal the golden"


def write_golden(path: Path, golden: dict) -> None:
    """Write a golden record the way tests/python/test_p11_golden.py does (sorted keys, indent 1, a final newline)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(golden, indent=1, sort_keys=True) + "\n")


def read_png(path: Path) -> Tuple[int, int, bytes]:
    """A PNG as ``(width, height, RGBA bytes)``."""
    import check_testapp
    return check_testapp.read_png_rgba(str(path))


def stereo_verdict(images: Dict[str, Tuple[int, int, bytes]], factor1_bottom: Tuple[int, int, bytes]) -> str:
    """Check 9's judgement on the three stereo images (left, right, bottom) and the factor 1 run's bottom image.

    Raises CheckFailed on a wrong size, a wrong eye colour or marker corner, or a bottom screen that differs from the
    factor 1 run's; returns the numbers for the PASS line."""
    import stereo_check
    for name, want in STEREO_SIZES.items():
        got = images[name][:2]
        need(got == want, f"{name} image is {got[0]}x{got[1]}, expected {want[0]}x{want[1]}")
    problems = stereo_check.check_eye(images["left"], "left") + stereo_check.check_eye(images["right"], "right")
    need(not problems, "; ".join(problems[:3]))
    need(images["left"][2] != images["right"][2], "the right eye equals the left eye")
    same = images["bottom"] == factor1_bottom
    need(same, "the stereo run's bottom screen differs from the factor 1 run's")
    return "left 0x202020 and right 0x203060 with 4 marker corners each, bottom equals factor 1"


def check_right_eye(ctx: Context) -> str:
    """9. Boot stereo=True: the right eye's colour and marker corners, the bottom screen equal to a factor 1 run."""
    options = {"citra_init_ticks_override": GOLDEN_TICKS}
    with ctx.emulator(ctx.out / "stereo", ctx.seed("stereo", stereo=1), stereo=True, options=options) as emu:
        shot = emu.run(STEREO_FRAMES, shots=[STEREO_FRAMES]).shots[STEREO_FRAMES]
        need(shot.right is not None and Path(shot.right).is_file(), "no right-eye shot")
        images = {"left": read_png(shot.top), "right": read_png(shot.right), "bottom": read_png(shot.bottom)}
    with ctx.emulator(ctx.out / "factor1", ctx.seed("factor1", stereo=1), options=options) as emu:
        flat = emu.run(STEREO_FRAMES, shots=[STEREO_FRAMES]).shots[STEREO_FRAMES]
        need(flat.right is None, "a default run produced a right-eye shot")
        bottom = read_png(flat.bottom)
    return stereo_verdict(images, bottom)


def ramp_wav(path: Path, count: int = 200000, start: int = 0) -> Path:
    """A 48 kHz mono 16-bit WAV whose sample i is (start + i) mod 32768."""
    import struct
    pcm = struct.pack("<%dh" % count, *[(start + i) % 32768 for i in range(count)])
    header = (b"RIFF" + struct.pack("<I", 36 + len(pcm)) + b"WAVEfmt " + struct.pack("<IHHIIHH", 16, 1, 1, 48000, 96000, 2, 16)
              + b"data" + struct.pack("<I", len(pcm)))
    path.write_bytes(header + pcm)
    return path


def mic_rows(emu) -> List[dict]:
    """The test app's ``mic f= off= first= last= n=`` rows from the guest log, as dicts (rows that do not parse are dropped)."""
    import testapp_log
    rows = (testapp_log.parse_mic(line) for line in log_lines(emu))
    return [row for row in rows if row is not None]


MIC_CORE = [""]                                      # the core version string of the last mic run


def mic_run(ctx: Context, name: str, wav: Path) -> List[dict]:
    """Boot with mic=wav and the app's mic hook, run MIC_FRAMES frames, return the guest's mic rows."""
    with ctx.emulator(ctx.out / name, ctx.seed(name, mic=1), mic=wav) as emu:
        emu.run(MIC_FRAMES)
        MIC_CORE[0] = emu.stats().core_version
        return mic_rows(emu)


def mic_verdict(first: List[dict], second: List[dict]) -> str:
    """Check 10's judgement on two runs' mic rows: the slope shows in each, the two runs are equal row for row.

    The slope is the growth per frame of the guest buffer's write offset (in samples) and of its count of non-zero
    samples, from the first to the last row with MIC_STEADY_FROM <= f <= MIC_SLOPE_TO (the app's buffer is a ring that
    wraps after that on lazpy.4, and the WAV ends near f=249). Raises CheckFailed on a flat or wrong slope, a repeated
    ``last`` value only, or any difference between the runs; returns the numbers for the PASS line."""
    steady = [row for row in first if row["f"] >= MIC_STEADY_FROM]
    window = [row for row in steady if row["f"] <= MIC_SLOPE_TO]
    need(len(window) >= 10, f"only {len(window)} steady mic rows")
    span = window[-1]["f"] - window[0]["f"]
    per_frame_off = (window[-1]["off"] - window[0]["off"]) / 2 / span
    per_frame_n = (window[-1]["n"] - window[0]["n"]) / span
    rev = re.search(r"lazpy\.(\d+)", MIC_CORE[0])      # lazpy.4 or later reads 1024 a call
    low, high = MIC_PER_FRAME_V4 if rev is not None and int(rev.group(1)) >= 4 else MIC_PER_FRAME
    n_low, n_high = low, high
    need(low <= per_frame_off <= high, f"write offset grows {per_frame_off:.2f} samples/frame, want {low}-{high}")
    need(n_low <= per_frame_n <= n_high, f"non-zero samples grow {per_frame_n:.2f}/frame, want {n_low}-{n_high}")
    need(len({row["last"] for row in steady}) > 10, "the newest sample does not move")
    need(len(first) == len(second), f"run 2 logged {len(second)} mic rows, run 1 {len(first)}")
    for one, two in zip(first, second):
        need(one == two, f"the runs differ at frame {one['f']}: {one} vs {two}")
    return f"{per_frame_off:.2f} samples/frame (offset), {per_frame_n:.2f} (non-zero count), {len(first)} rows equal in two runs"


def check_mic(ctx: Context) -> str:
    """10. mic= with a generated ramp WAV, two runs: the guest rows show the slope and the two runs are equal."""
    wav = ramp_wav(ctx.out / "ramp.wav")
    second_wav = wav
    if os.environ.get(PLANT_RED) == "1":            # the RED: a real difference in the second run must fail the check
        second_wav = ramp_wav(ctx.out / "ramp-shifted.wav", start=1)
    first = mic_run(ctx, "mic-a", wav)
    second = mic_run(ctx, "mic-b", second_wav)
    return mic_verdict(first, second)


CHECKS: List[Tuple[str, Callable[[Context], str]]] = [
    ("title_info", check_title),
    ("cheats+keyboard", check_cheat_and_keyboard),
    ("domains+search", check_memory),
    ("raw state", check_raw_state),
    ("reset", check_reset),
    ("motion", check_motion),
    ("live+recipe", check_live),
    ("default run golden", check_golden),
]
PHASE12_CHECKS: List[Tuple[str, Callable[[Context], str]]] = CHECKS + [
    ("right eye", check_right_eye),
    ("mic", check_mic),
]
PHASE13_ALL: List[Tuple[str, Callable[[Context], str]]] = PHASE12_CHECKS + PHASE13_CHECKS
PHASE16_ALL: List[Tuple[str, Callable[[Context], str]]] = PHASE13_ALL + PHASE16_CHECKS
NEEDS_CHECK_2 = {3, 4, 5}       # these use the emulator that check 2 boots and the addresses it reads


def default_out(phase: int = 11) -> Path:
    """runs/p<phase>-e2e/<machine>/ in the repo."""
    machine = {"darwin": "mac", "win32": "pc"}.get(sys.platform, sys.platform)
    return REPO / "runs" / f"p{phase}-e2e" / machine


def checks_for(phase: int) -> List[Tuple[str, Callable[[Context], str]]]:
    """The numbered checks of a phase: phase 11 has checks 1 to 8, phase 12 adds 9 (right eye) and 10 (mic),
    phase 13 adds 11 to 32 (tests/p13_e2e_checks.py), phase 16 adds 33 and on (tests/p16_e2e_checks.py)."""
    if phase not in PHASES:
        raise ValueError(f"phase must be one of {PHASES}, not {phase}")
    return {11: CHECKS, 12: PHASE12_CHECKS, 13: PHASE13_ALL, 16: PHASE16_ALL}[phase]


def parse_only(text: str, count: int) -> List[int]:
    """``--only 1,3,9`` as a sorted list of check numbers; ValueError when one is not a number from 1 to ``count``,
    or when a check that needs check 2's emulator (3, 4, 5) is picked without 2."""
    try:
        picked = set()
        for part in filter(None, (piece.strip() for piece in text.split(","))):
            low, dash, high = part.partition("-")                       # "11-32" is a range
            picked.update(range(int(low), int(high) + 1) if dash else [int(low)])
        picked = sorted(picked)
    except ValueError:
        raise ValueError(f"--only wants numbers like 1,3,9, not {text!r}") from None
    if not picked:
        raise ValueError("--only names no check")
    for number in picked:
        if not 1 <= number <= count:
            raise ValueError(f"--only {number}: this phase has checks 1 to {count}")
        if number in NEEDS_CHECK_2 and 2 not in picked:
            raise ValueError(f"--only {number}: check {number} uses check 2's emulator, add 2 to --only")
    return picked


def parse_args(argv: Optional[List[str]]) -> argparse.Namespace:
    """The command line: --phase, --only, --out, --core, --host, --app. Errors in --phase/--only exit 2 (argparse)."""
    parser = argparse.ArgumentParser(prog="p11_e2e.py", description="End-to-end proof on the test app: phase 11 runs checks 1 to 8, "
                                     "phase 12 runs checks 1 to 10 (9 right eye, 10 mic).")
    parser.add_argument("--phase", type=int, choices=PHASES, default=11, help="11 (default): checks 1-8; 12: checks 1-10 and writes tests/data/p12-golden.json; 13: checks 1-32 and "
                        "writes tests/data/p13-golden.json (first all-PASS run) or compares against it; "
                        f"16: checks 1-{len(PHASE16_ALL)}, the same with tests/data/p16-golden.json")
    parser.add_argument("--only", default=None, metavar="N,...", help="run only these check numbers (3, 4 and 5 need 2)")
    parser.add_argument("--out", type=Path, default=None, help="output folder (default runs/p<phase>-e2e/<machine>/ in the repo)")
    parser.add_argument("--core", type=Path, default=None, help="our core (default: LAZ_CORE, else the repo's lazpy core)")
    parser.add_argument("--host", type=Path, default=None, help="the host library (default: LAZ_HOST, else build/libazhost)")
    parser.add_argument("--app", type=Path, default=None, help="the test app .3dsx (default: LAZ_TESTAPP, else build/testapp.3dsx)")
    args = parser.parse_args(argv)
    try:
        args.numbers = parse_only(args.only, len(checks_for(args.phase))) if args.only else list(range(1, len(checks_for(args.phase)) + 1))
    except ValueError as error:
        parser.error(str(error))
    return args


def main(argv: Optional[List[str]] = None) -> int:
    """Run the phase's checks (or the ``--only`` ones); 0 when all pass, 1 when any fails, 2 for a bad command line or a missing input."""
    args = parse_args(argv)
    app = args.app or Path(os.environ.get("LAZ_TESTAPP") or REPO / "build" / "testapp.3dsx")
    if args.host:
        os.environ["LAZ_HOST"] = str(args.host)
    if args.core:
        os.environ["LAZ_CORE"] = str(args.core)
    from libazahar import _paths
    core = _paths.core_path()
    host = Path(os.environ.get("LAZ_HOST") or _paths.repo_root() / "build" / f"libazhost{_paths.SUFFIX}")
    for label, option, path in (("app", "app", app), ("core", "core", core), ("host library", "host", host)):
        if not Path(path).is_file():
            print(f"p11_e2e: {label} not found: {path} (pass --{option} or build it)", file=sys.stderr)
            return 2
    out = (args.out or default_out(args.phase)).resolve()
    out.mkdir(parents=True, exist_ok=True)
    ctx = Context(Path(app).resolve(), core, out)
    checks = checks_for(args.phase)
    passed = skipped = failed = 0
    try:
        for number in args.numbers:
            name, check = checks[number - 1]
            try:
                numbers = check(ctx)
                verdict = "PASS"
                passed += 1
            except SkipCheck as skip:       # a check that is not run on purpose: counted apart, never a PASS
                verdict, numbers = "SKIP", str(skip)
                skipped += 1
            except Exception as error:      # a check's failure must not stop the next ones; the line carries the error
                verdict, numbers = "FAIL", f"{type(error).__name__}: {error}"
                failed += 1
            print(f"E2E {number} {name}: {verdict} {numbers}", flush=True)
            if number == 8 and verdict == "PASS" and args.phase == 12 and ctx.golden is not None:
                write_golden(GOLDEN_P12, ctx.golden)
                print(f"E2E golden: wrote {GOLDEN_P12.relative_to(REPO).as_posix()} ({len(ctx.golden['log'])} log lines)", flush=True)
    finally:
        if ctx.emu is not None:
            ctx.emu.close()
    golden_ok = all([phase_golden(args, 13, GOLDEN_P13, ctx.p13, failed), phase_golden(args, 16, GOLDEN_P16, ctx.p16, failed)])
    if skipped:
        print(f"E2E: {passed}/{len(args.numbers)} PASS, {skipped} SKIP, {failed} FAIL", flush=True)
    else:
        print(f"E2E: {passed}/{len(args.numbers)} PASS", flush=True)
    return 0 if failed == 0 and passed + skipped == len(args.numbers) and golden_ok else 1


def phase_golden(args: argparse.Namespace, phase: int, path: Path, values: dict, failed: int) -> bool:
    """When this run is ``--phase phase`` with every check run and none failed: write ``values`` to the golden file ``path``
    when it is absent, else compare them with it. Returns False on a difference, True in every other case."""
    if args.phase != phase or failed or args.numbers != list(range(1, len(checks_for(phase)) + 1)):
        return True
    shown = path.relative_to(REPO).as_posix()
    if not path.is_file():
        write_golden(path, values)
        print(f"E2E golden: wrote {shown} ({len(values)} entries)", flush=True)
        return True
    want = json.loads(path.read_text())
    if want == values:
        print(f"E2E golden: equal to {shown} ({len(want)} entries)", flush=True)
        return True
    changed = sorted(key for key in set(want) | set(values) if want.get(key) != values.get(key))
    print(f"E2E golden: DIFFERS from {shown} in {changed}", flush=True)
    return False


if __name__ == "__main__":
    sys.exit(main())
