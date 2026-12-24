"""Phase 25's live rows L1 to L5 (docs/plans/phase-25.md section 5): the system controls of core lazpy.6 on real apps.

One module fixture a row boots once, does the whole input, keeps what it saw and closes. One small function a part then
only reads, so a row costs one boot and a fault shows in the function of the part it breaks. A step that raises is kept
under its name and the later steps still run; the function that needs what is missing fails with that text.

Needs the joined core (LAZ_CORE, a file name with "lazpy") and the phase's test apps. Environment:
  LAZ_P25_APPS    folder with testapp and testapp-tone, .3dsx and .elf (default runs/p25/H, else build)
  LAZ_P25_RUN     where the runs go (default runs/p25/i)
  LAZ_P25_STATES  where L1's asleep state and its recipe are kept (default runs/p25/states)
  LAZ_P25_ASLEEP  an asleep state L2 loads instead of L1's (the fault run of L2 needs a good one)
  LAZPY_FAULT     read by a fault core; the worker then ends with the signal's number instead of a crash report"""
from __future__ import annotations

import contextlib
import math
import os
import shutil
import struct
import sys
import time
from pathlib import Path
from typing import Any, Dict, Iterator, List

import pytest

import testapp_log
from conftest import _missing
from dsp_component import write_component
from libazahar import Emulator, NeedsLazpyCore, Rewind, _client, elf

pytestmark = pytest.mark.slow

REPO = Path(__file__).resolve().parents[2]
FAULT = os.environ.get("LAZPY_FAULT", "")

# what L1 sets; every value differs from the core's own (level 5, charging, adapter, slider 0, steps 0)
LEVEL, CHARGING, ADAPTER = 2, False, False
PAGE = int(ADAPTER) | int(CHARGING) << 1 | LEVEL << 2           # the shared page's battery byte
SLIDER, STEPS = 0.6, 4321
SET = {"batt": str(LEVEL), "chg": "0", "adp": "0", "page": f"{PAGE:02x}", "slider": "600", "steps": str(STEPS)}
CHEAT_WORD, AFTER_OFF_WORD = 0x0BADF00D, 0x11111111
NEW_CODE = struct.pack("<I", 0xE3A00052)                        # ARM "mov r0, #0x52"; the app's own is 0x51
CYCLES_PER_FRAME = 4481136                                      # CPU cycles from one VBlank to the next
ALLOW_AT = 120                                                  # the app frame L2's refusing app allows sleep again
VRAM_LAST = 0x185FFFFF
FACES = {face: bytes.fromhex(word) * 64 for face, word in enumerate(      # +X -X +Y -Y +Z -Z, 8x8, bytes A B G R
    ("ff0000ff", "ff00ff00", "ffff0000", "ff00ffff", "ffff00ff", "ffffff00"), start=1)}
TOP_VIEWPORT = (0, 0, 240, 400)                                 # the 3D scene's: the top screen, lying on its side

# rule of a run that may crash on purpose: the worker, which loads the core, ends quietly with the signal's number
_QUIET = """import ctypes, faulthandler
_enable = faulthandler.enable
def _quiet(*args, **kwargs):
    _enable(*args, **kwargs)
    libc = ctypes.CDLL(None)
    libc.signal.argtypes = [ctypes.c_int, ctypes.c_void_p]
    for number in (4, 5, 6, 10, 11):
        libc.signal(number, ctypes.cast(libc._exit, ctypes.c_void_p))
faulthandler.enable = _quiet
"""


class Got:
    """What a row's one boot saw: values by name, and the text of each step that raised."""

    def __init__(self) -> None:
        self.values: Dict[str, Any] = {}
        self.errors: Dict[str, str] = {}

    def __setitem__(self, key: str, value: Any) -> None:
        self.values[key] = value

    def __getitem__(self, key: str) -> Any:
        if key not in self.values:
            pytest.fail(f"the boot did not get as far as {key!r}; steps that raised: {self.errors or 'none'}")
        return self.values[key]

    @contextlib.contextmanager
    def step(self, name: str) -> Iterator[None]:
        try:
            yield
        except Exception as exc:                # kept, so that one broken part does not hide the others
            self.errors[name] = f"{type(exc).__name__}: {exc}"
            print(f"p25 step {name}: {self.errors[name]}", file=sys.stderr)


# ---- files and folders ----
def _folder(variable: str, default: str) -> Path:
    return Path(os.environ.get(variable) or REPO / default).resolve()


def _app(name: str) -> Path:
    given = os.environ.get("LAZ_P25_APPS")
    folders = [Path(given)] if given else [REPO / "runs" / "p25" / "H", REPO / "build"]
    for folder in folders:
        if (folder / f"{name}.3dsx").is_file() and (folder / f"{name}.elf").is_file():
            return (folder / f"{name}.3dsx").resolve()
    _missing(folders[0] / f"{name}.3dsx", "the source-built test app: run make testapp testapp-tone (needs devkitARM)",
             "source_app")
    raise AssertionError("unreachable")


@pytest.fixture(scope="module")
def core6(lazpy_core: Path) -> Path:
    if b"lazpy_lid_set" not in Path(lazpy_core).read_bytes():
        _missing(lazpy_core, "set LAZ_CORE to a lazpy.6 core", "lazpy_core")
    return lazpy_core


def _work(row: str) -> Path:
    base = _folder("LAZ_P25_RUN", "runs/p25/i")
    path = base / (f"fault-{FAULT.replace(',', '-')}" if FAULT else "live") / row
    shutil.rmtree(path, ignore_errors=True)
    path.mkdir(parents=True)
    return path


def _boot(app: Path, work: Path, core: Path, **kwargs: Any) -> Emulator:
    with pytest.MonkeyPatch.context() as patch:
        if FAULT and os.name == "posix":
            patch.setattr(_client, "_WORKER_SNIPPET", _QUIET + _client._WORKER_SNIPPET)
        return Emulator(app, work, core=core, elf=app.with_suffix(".elf"), **kwargs)


def _seed(work: Path, **keys: object) -> Path:
    testapp_log.write_control(work / "seed", **keys)
    return work / "seed"


# ---- reading the apps' logs ----
def _log(emu: Emulator, app: str = "testapp") -> Path:
    return emu.sd / app / "log.txt"


def _lines(emu: Emulator, app: str = "testapp") -> List[str]:
    """The log's lines. The app writes at its own offset, so a log cut short here starts with zero bytes."""
    return _log(emu, app).read_bytes().replace(b"\0", b"").decode("utf-8", "replace").splitlines()


def _cut(emu: Emulator, app: str = "testapp") -> None:
    """Empty the log, so that what is read next was written after now (a load does not take the file back)."""
    os.truncate(_log(emu, app), 0)


def _run(emu: Emulator, frames: int) -> List[str]:
    """Run and give the whole log: for the part of L1 where the log may not be cut (rewind sees a file that the script
    changed, and then cannot go back past that)."""
    emu.run(frames)
    return _lines(emu)


def _window(emu: Emulator, frames: int) -> List[str]:
    _cut(emu)
    emu.run(frames)
    return _lines(emu)


def _fields(line: str) -> Dict[str, str]:
    return dict(part.split("=", 1) for part in line.split()[1:] if "=" in part)


def _sys(lines: List[str]) -> Dict[str, str]:
    """The fields of the last ``sys`` line."""
    found = [line for line in lines if line.startswith("sys f=")]
    assert found, f"no sys line in {lines[-5:]}"
    return _fields(found[-1])


def _apt(lines: List[str], kind: str) -> List[int]:
    """The app frames of the ``sleep``, ``wake`` or ``exit`` lines."""
    return [int(_fields(line)["frame"]) for line in lines if line.startswith(f"{kind} frame=")]


def _app_frames(lines: List[str]) -> List[int]:
    return [int(line.split()[0][2:]) for line in lines if line.startswith("f=")]


def _values(found: Dict[str, str]) -> Dict[str, str]:
    return {key: found[key] for key in SET}


# ---- L1: one boot, seven parts ----
def _l1(core: Path) -> Got:
    got, work = Got(), _work("l1")
    app = _app("testapp")
    word = elf.symbols(app.with_suffix(".elf"))["g_cheat_word"].addr
    seed = _seed(work, sys=2, cheatword=1, ready_at=10)
    # a fault run must not write over the good state
    states = work / "states" if FAULT else _folder("LAZ_P25_STATES", "runs/p25/states")
    states.mkdir(parents=True, exist_ok=True)
    asleep = states / "asleep"
    got["asleep_path"] = asleep
    # one point only (the first frame of the first run): the next one is 10,000 frames away
    with _boot(app, work / "w", core, sd_seed=seed, cheats=[f"0{word:07X} {CHEAT_WORD:08X}"],
               rewind=Rewind(every=100_000, keep=2)) as emu:

        def set_all() -> None:
            for name, call in (("set_battery", lambda: emu.set_battery(LEVEL, charging=CHARGING, adapter=ADAPTER)),
                               ("set_slider", lambda: emu.set_slider(SLIDER)),
                               ("set_steps", lambda: emu.set_steps(STEPS))):
                with got.step(name):
                    call()

        with got.step("ready"):
            lines = _run(emu, 60)
            assert any(line.startswith("ready ") for line in lines), lines[-5:]
        with got.step("own"):
            lines = _run(emu, 40)                              # 40 frames: past a cheat line (every 30)
            got["own"] = _values(_sys(lines))
            got["cheat_on"] = [line for line in lines if line.startswith("cheat ")]
        # the rewind point is from before the sets; a state saved in memory would end what back() can reach
        with got.step("rewind"):
            before = emu.frame_total
            set_all()
            got["rewind_set"] = _values(_sys(_run(emu, 6)))
            emu.back(emu.frame_total - before)
            got["rewind_back"] = _values(_sys(_run(emu, 6)))    # the load put the older log back
        with got.step("ready_state"):
            ready = emu.save_raw_state()
        set_all()
        with got.step("set"):
            got["set"] = _values(_sys(_window(emu, 6)))
        with got.step("load"):
            emu.load_raw_state(ready)
            got["load"] = _values(_sys(_window(emu, 6)))
        with got.step("cheat_off"):
            emu.cheats[0].enabled = False
            got["cheat_enabled"] = emu.cheats[0].enabled
            emu.memory.write_u32("g_cheat_word", AFTER_OFF_WORD)
            got["cheat_off"] = [line for line in _window(emu, 60) if line.startswith("cheat ")]
        with got.step("cycles"):
            emu.run(2)
            frame, cycles = emu.frame_total, emu.cycles
            emu.run(60)
            got["cycles"] = (emu.cycles - cycles, emu.frame_total - frame)
        with got.step("code_write"):
            got["code_before"] = _sys(_window(emu, 6))["answer"]
            emu.memory.write("sys_answer", NEW_CODE)
            got["code_after"] = _sys(_window(emu, 6))["answer"]
        with got.step("sleep"):
            _cut(emu)
            emu.close_lid()
            emu.run(30)
            got["closed"] = _lines(emu)
            emu.save_state(asleep)
            (states / "asleep.recipe.txt").write_text(
                f"asleep: testapp asleep, lid closed, battery {LEVEL}/{CHARGING}/{ADAPTER}, slider {SLIDER}, "
                f"steps {STEPS}.\nMade by tests/python/test_p25_live.py (L1) on {time.strftime('%Y-%m-%d %H:%M')}: "
                f"boot with control.txt sys=2 cheatword=1 ready_at=10, set the values, close_lid(), 30 frames, "
                f"save_state.\nFits: core {Path(core).name}, app {app.name} ({app.stat().st_size} bytes). "
                f"Loads with its .sd folder and .meta.\n")
            got["saved"] = True
        with got.step("open"):
            _cut(emu)
            emu.open_lid()
            emu.run(30)
            got["opened"] = _lines(emu)
        with got.step("reset"):
            emu.reset()
            emu.run(60)
            got["reset"] = _values(_sys(_lines(emu)))
            got["reset_lid"] = emu.lid
    return got


@pytest.fixture(scope="module")
def l1(core6: Path) -> Got:
    return _l1(core6)


def _held(got: Got, keys: tuple) -> None:
    """The log shows the set values: after the set, after a load of the ready state and after a reset."""
    want = {key: SET[key] for key in keys}
    for when in ("set", "load", "reset"):
        assert {key: got[when][key] for key in keys} == want, f"after {when}"
    assert all(got["own"][key] != value for key, value in want.items() if key != "page"), got["own"]
    assert got["reset_lid"] == "open"
    assert {key: got["rewind_set"][key] for key in keys} == want
    assert {key: got["rewind_back"][key] for key in keys} == {key: got["own"][key] for key in keys}, "after back()"


def test_l1_battery(l1: Got) -> None:
    _held(l1, ("batt", "chg", "adp", "page"))


def test_l1_slider(l1: Got) -> None:
    _held(l1, ("slider",))


def test_l1_steps(l1: Got) -> None:
    _held(l1, ("steps",))


def test_l1_cheat(l1: Got) -> None:
    assert l1["cheat_on"] and l1["cheat_on"][-1].endswith(f"word={CHEAT_WORD:08x}"), l1["cheat_on"]
    assert l1["cheat_enabled"] is False
    words = [_fields(line)["word"] for line in l1["cheat_off"]]
    assert words and set(words) == {f"{AFTER_OFF_WORD:08x}"}, words


def test_l1_cycles(l1: Got) -> None:
    cycles, frames = l1["cycles"]
    assert frames == 60
    assert cycles == pytest.approx(frames * CYCLES_PER_FRAME, rel=0.01), cycles / frames


def test_l1_code_write(l1: Got) -> None:
    assert (l1["code_before"], l1["code_after"]) == ("51", "52")


def test_l1_sleep(l1: Got) -> None:
    closed, opened = l1["closed"], l1["opened"]
    assert len(_apt(closed, "sleep")) == 1 and not _apt(closed, "wake"), closed[-5:]
    assert len(_apt(opened, "wake")) == 1 and not _apt(opened, "sleep"), opened[:5]
    assert l1["saved"]


# ---- L2: the asleep state, and an app that refuses sleep for a while ----
def _l2(core: Path, asleep: Path) -> Got:
    got, work = Got(), _work("l2")
    app = _app("testapp")
    with _boot(app, work / "w", core, state=asleep) as emu:
        with got.step("asleep"):
            got["lid"] = emu.lid
            _cut(emu)
            emu.open_lid()
            emu.run(30)
            got["woke"] = _lines(emu)
        with got.step("allow"):
            testapp_log.write_control(emu.sd, sys=2, sys_refuse=1, sys_allow_at=ALLOW_AT)
            emu.reset()                                 # the app starts again, and its log with it
            emu.run(30)
            emu.close_lid()
            got["before"] = _window(emu, 30)
            got["after"] = _window(emu, 90)
            _cut(emu)
            emu.open_lid()
            emu.run(30)
            got["woke_again"] = _lines(emu)
        with got.step("power"):
            _cut(emu)
            emu.press_power()
            result = emu.run(60)
            got["power"] = (result.stopped_by, result.frames, _lines(emu))
    return got


@pytest.fixture(scope="module")
def l2(core6: Path, request: pytest.FixtureRequest) -> Got:
    given = os.environ.get("LAZ_P25_ASLEEP")
    if given:
        return _l2(core6, Path(given).resolve())
    first = request.getfixturevalue("l1")
    assert first.values.get("saved"), f"L1 saved no asleep state: {first.errors}"
    return _l2(core6, first["asleep_path"])


def test_l2_asleep_state(l2: Got) -> None:
    assert l2["lid"] == "closed", "the state does not hold the closed lid"
    woke = l2["woke"]
    assert len(_apt(woke, "wake")) == 1 and not _apt(woke, "sleep"), woke[:5]
    seen = _sys(woke)
    page = int(seen["page"], 16)
    assert (str(page >> 2 & 7), str(page >> 1 & 1), str(page & 1)) == (seen["batt"], seen["chg"], seen["adp"])
    assert page == PAGE, "the battery is not the one the state was saved with"


def test_l2_allow_again(l2: Got) -> None:
    before, after = l2["before"], l2["after"]
    assert not _apt(before, "sleep"), "the app slept although it refused"
    frames = _app_frames(before)
    assert len(frames) >= 20 and frames[-1] < ALLOW_AT, "frames did not go on with the lid closed"
    slept = _apt(after, "sleep")
    assert len(slept) == 1 and slept[0] >= ALLOW_AT, slept
    assert len(_apt(l2["woke_again"], "wake")) == 1


def test_l2_power(l2: Got) -> None:
    stopped_by, frames, lines = l2["power"]
    assert stopped_by == "guest_exited" and frames <= 60, (stopped_by, frames)
    assert len(_apt(lines, "exit")) == 1, lines[-5:]


# ---- L3: POWER with the HOME option on ----
@pytest.fixture(scope="module")
def l3(core6: Path) -> Got:
    got, work = Got(), _work("l3")
    app = _app("testapp")
    with _boot(app, work / "w", core6, sd_seed=_seed(work, sys=2), home=True) as emu:
        with got.step("power"):
            emu.run(40)
            _cut(emu)
            emu.press_power()
            result = emu.run(60)
            got["power"] = (result.stopped_by, result.frames, _lines(emu))
    return got


def test_l3_power_home(l3: Got) -> None:
    stopped_by, frames, lines = l3["power"]
    assert stopped_by == "guest_exited" and frames <= 60, (stopped_by, frames)
    assert len(_apt(lines, "exit")) == 1, lines[-5:]


# ---- L4: two voices, from one in-memory state ----
def _left(audio: Any) -> List[int]:
    if hasattr(audio, "ndim") and audio.ndim == 2:
        return audio[:, 0].astype(int).tolist()
    return list(audio[0::2])


def _level(samples: List[int], rate: float, hertz: float) -> float:
    """The amplitude of the tone at ``hertz`` in the samples (one bin of a Fourier transform)."""
    assert samples, "no sound"
    step = 2.0 * math.pi * hertz / rate
    real = sum(value * math.cos(step * n) for n, value in enumerate(samples))
    imag = sum(value * math.sin(step * n) for n, value in enumerate(samples))
    return 2.0 * math.hypot(real, imag) / len(samples)


@pytest.fixture(scope="module")
def l4(core6: Path) -> Got:
    got, work = Got(), _work("l4")
    app = _app("testapp-tone")
    seed = work / "seed"
    write_component(seed)
    (seed / "tone").mkdir(parents=True, exist_ok=True)
    (seed / "tone" / "control.txt").write_text("voices=2\n")

    def replay(emu: Emulator, state: bytes, mute: tuple) -> tuple:
        """60 frames from the state in two runs, 40 and 20; ``mute`` is off again for the second when it is (0,)."""
        emu.load_raw_state(state)
        emu.voices.unmute()
        if mute:
            emu.voices.mute(*mute)
        _cut(emu, "tone")
        first = emu.run(40, audio=True)
        said = _lines(emu, "tone")
        if mute == (0,):
            emu.voices.unmute()
        second = emu.run(20, audio=True)
        return first, second, said

    with _boot(app, work / "w", core6, sd_seed=seed) as emu:
        with got.step("state"):
            emu.run(100)
            for _ in range(20):                 # until the app is at its frame 120; the volume changes at 150
                if any(line.startswith("frame=120 ") for line in _lines(emu, "tone")):
                    break
                emu.run(5)
            else:
                raise AssertionError(_lines(emu, "tone"))
            state = emu.save_raw_state()
        for name, mute in (("all", ()), ("no1", (1,)), ("no0", (0,))):
            with got.step(name):
                first, second, said = replay(emu, state, mute)
                got[name] = (_left(first.audio), second.audio.tobytes(), first.audio_rate, said)
                if name == "all":
                    got["voices"] = sum(voice.enabled for voice in emu.voices.table())
        with got.step("sleep"):
            emu.voices.unmute()
            emu.close_lid()
            emu.run(30)
            emu.open_lid()
            result = emu.run(60, audio=True)
            got["woke"] = (_left(result.audio), result.audio_rate)
    return got


def test_l4_mute(l4: Got) -> None:
    every, _, rate, _ = l4["all"]
    without, _, _, _ = l4["no1"]
    assert l4["voices"] == 2
    high, low = _level(every, rate, 880.0), _level(every, rate, 440.0)
    assert high > 2000 and low > 4000, (high, low)
    assert _level(without, rate, 880.0) < 0.05 * high, "the muted voice is still heard"
    assert _level(without, rate, 440.0) > 0.7 * low, "the other voice is gone too"


def test_l4_ramp(l4: Got) -> None:
    changed = "frame=150 voices=2 volume=0.5"
    assert changed in l4["no0"][3], "the volume did not change inside the muted part"
    whole, muted = l4["all"][1], l4["no0"][1]
    assert whole and len(whole) == len(muted), (len(whole), len(muted))
    differ = [at // 4 for at in range(0, len(whole), 4) if whole[at:at + 4] != muted[at:at + 4]]
    assert not differ, f"{len(differ)} stereo samples differ after the unmute, the first at {differ[0]}"


def test_l4_after_sleep(l4: Got) -> None:
    samples, rate = l4["woke"]
    assert _level(samples, rate, 440.0) > 2000         # half volume by now: 6000, less the sleep's frames of silence


# ---- L5: the lists of a 3D frame and reads of physical memory ----
def _listed(emu: Emulator) -> tuple:
    rows, dropped = emu.gpu._list()             # both kinds, in the order of their first use
    return tuple(rows), dropped


@pytest.fixture(scope="module")
def l5(core6: Path) -> Got:
    got, work = Got(), _work("l5")
    app = _app("testapp")
    with _boot(app, work / "w", core6, sd_seed=_seed(work, draw="3d", cube=1)) as emu:
        with got.step("list"):
            emu.run(30)
            emu.gpu.watch()
            emu.run(5)
            got["first"] = _listed(emu)
            emu.run(5)
            got["second"] = _listed(emu)
        with got.step("faces"):
            rows = got["second"][0]
            got["faces"] = {row.face: emu.gpu.read(row.address, 8 * 8 * 4) for row in rows if row.kind == 1}
        with got.step("last_byte"):
            got["last_byte"] = len(emu.gpu.read(VRAM_LAST, 1))
        for name, size in (("past", 2), ("wrap", 0xFFFF_FFFF)):
            try:
                emu.gpu.read(VRAM_LAST, size)
                got[name] = "read"
            except NeedsLazpyCore as exc:
                got.errors[name] = str(exc)
            except ValueError:
                got[name] = "ValueError"
    return got


def test_l5_list(l5: Got) -> None:
    (first, dropped), (second, dropped_later) = l5["first"], l5["second"]
    assert first == second, "the list differs between two frames of one scene"
    assert dropped == dropped_later == 0
    faces = [row for row in first if row.kind == 1]
    assert sorted(row.face for row in faces) == [1, 2, 3, 4, 5, 6], faces
    assert all((row.width, row.height, row.format) == (8, 8, "RGBA8") for row in faces), faces


def test_l5_depth(l5: Got) -> None:
    rows = l5["second"][0]
    viewports = {kind: {row.viewport for row in rows if row.kind == kind} for kind in (3, 4)}
    assert TOP_VIEWPORT in viewports[3] and TOP_VIEWPORT in viewports[4], viewports
    assert all(row.format == "D16" for row in rows if row.kind == 4), rows


def test_l5_read(l5: Got) -> None:
    assert l5["faces"] == FACES
    assert l5["last_byte"] == 1
    assert (l5["past"], l5["wrap"]) == ("ValueError", "ValueError")
