"""Phase 60, the core and host half of the keyboard answers (0076), the card failures (0077) and `accept` with the
network off (0079): rows K1, K2, K3, K5, S1, S2, S3, S4, S5, C6, C7 and N1 of the phase plan, through the host's own calls
(the public methods come later). Our own test apps only; no window, no sound, one copy at a time.

Needs LAZ_CORE (the core under test). LAZ_P60_BASE is the core before the three patches (C6), LAZ_P60_OLD a lazpy.12
core (C7 a); LAZ_P60_RUN is the folder the runs are made in. A core built with faults turns one row red per fault named
in LAZPY_FAULT: kbd_repeat, kbd_button (K1), kbd_today, kbd_size (K2), kbd_press (K5), sd_code, sd_flush (S1),
sd_after (S2), sd_all (S3), sd_alive (S4), sd_room (S5), net_accept (N1), kbd_rows_stay and sd_stays (the public K4 and S4)."""
from __future__ import annotations

import ctypes
import hashlib
import os
import shutil
import struct
import sys
import tempfile
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Dict, Iterator, List, Optional, Tuple

import pytest

import libazahar._client as _client
from core_kind import is_lazpy_core
from libazahar import Emulator, KeyboardError

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import testapp_log  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
BUILD = REPO / "build"
CORE = os.environ.get("LAZ_CORE", "")
SYNC_FS = {"citra_async_fs_operations": "disabled"}

pytestmark = [pytest.mark.slow, pytest.mark.skipif(not is_lazpy_core(CORE),
                                                   reason="needs LAZ_CORE (a lazpy core)")]

# the worker operation of this test: the host's new calls, which no Emulator method reaches yet
_OP = """
def _p60_install():
    import ctypes
    from libazahar import _abi, _host, _worker

    def plain(value):
        return value if isinstance(value, int) else value.decode("utf-8", "replace")

    def p60(lib, args):
        what = args[0]
        if what == "answer":
            return _host.call(lib, "azh_keyboard_answer", args[1].encode("utf-8"), args[2])
        if what == "clear":
            return _host.call(lib, "azh_keyboard_clear")
        if what == "rows":
            rows, info = (_abi.KeyboardRow * 64)(), _abi.KeyboardInfo()
            count = _host.call(lib, "azh_keyboard_rows", rows, 64, ctypes.byref(info))
            said = []
            for row in rows[:count]:
                one = {name: plain(getattr(row, name)) for name, _ in row._fields_ if name != "button_text"}
                said.append(one)
            return said, {name: getattr(info, name) for name, _ in info._fields_}
        if what == "sd":
            return _host.call(lib, "azh_sd_fault", *args[1:])
        raise ValueError(what)

    _worker._OPS["p60"] = p60


_p60_install()
"""
_HEAD = "import sys\nsys.path.insert(0, sys.argv[2])\n"


@pytest.fixture(scope="module", autouse=True)
def _worker_op() -> Iterator[None]:
    before = _client._WORKER_SNIPPET
    _client._WORKER_SNIPPET = _HEAD + _OP + before
    yield
    _client._WORKER_SNIPPET = before


def _host(emu: Emulator, *args: Any) -> Any:
    _, said = emu._client.request("p60", args, _client.Wait(total=30.0))
    return said


def _answer(emu: Emulator, text: str, button: int = 0) -> None:
    assert _host(emu, "answer", text, button) == 0


def _run(emu: Emulator, frames: int) -> Any:
    """The result of a run; one that ends at a refused answer raises it in KeyboardError."""
    try:
        return emu.run(frames)
    except KeyboardError as exc:
        return exc.result


def _rows(emu: Emulator) -> Tuple[List[Dict[str, Any]], Dict[str, int]]:
    return _host(emu, "rows")


FULL, WRITE, LOCKED, OUT, OK = 1, 2, 3, 4, 0


def _card(emu: Emulator, kind: int, after: int = 0, code: int = 0) -> None:
    assert _host(emu, "sd", kind, after, code, 0) == 0


def _need(*paths: Path) -> None:
    missing = [str(p.name) for p in paths if not p.is_file()]
    if missing and os.environ.get("LAZ_REQUIRE_EMULATOR") == "1":
        pytest.fail(f"not built: {', '.join(missing)}")
    if missing:
        pytest.skip(f"not built: {', '.join(missing)}")


@pytest.fixture(scope="module")
def runs() -> Iterator[Path]:
    folder = Path(tempfile.mkdtemp(prefix="p60-", dir=os.environ.get("LAZ_P60_RUN")))
    yield folder
    shutil.rmtree(folder, ignore_errors=True)


@contextmanager
def _boot(app: str, work: Path, keys: Optional[Dict[str, object]] = None, core: Optional[str] = None,
          suffix: str = ".3dsx", **kwargs: Any) -> Iterator[Emulator]:
    """``app`` of build/ in a new working folder ``work``; ``keys`` are testapp's control lines."""
    path, elf = BUILD / (app + suffix), BUILD / (app + ".elf")
    _need(path, elf)
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir(parents=True)
    if keys is not None:
        testapp_log.write_control(work / "seed", **keys)
        kwargs["sd_seed"] = work / "seed"
    with Emulator(path, work / "w", core=core or CORE, elf=elf, **kwargs) as emu:
        yield emu


def _lines(emu: Emulator, start: str) -> List[str]:
    log = emu.sd / "testapp" / "log.txt"
    text = log.read_bytes().decode("ascii", "replace") if log.is_file() else ""
    return [line.strip("\x00") for line in text.split("\n")[:-1] if line.strip("\x00").startswith(start)]


def _scenes(emu: Emulator) -> List[Dict[str, str]]:
    """The app's own lines of the keyboards it saw close, as dicts."""
    said = []
    for line in _lines(emu, "kbds "):
        head, text = line.split(" text=", 1)
        row = dict(part.split("=", 1) for part in head.split()[1:])
        row["text"] = text
        said.append(row)
    return said


# ---- the keyboard ----
def test_k1_each_answer_another_text_and_button(runs: Path) -> None:
    with _boot("testapp", runs / "k1", {"kbds": 1}) as emu:
        for text, button in (("ASH", 0), ("1234", 1), ("one", 0), ("two", 0), ("x" * 100, 0)):
            _answer(emu, text, button)
        result = emu.run(600)
        rows, info = _rows(emu)
        scenes = _scenes(emu)
    print("K1", result.stopped_by, scenes, rows, info)
    assert result.stopped_by == "frames", result.message
    assert [(s["n"], s["text"]) for s in scenes] == [("1", "ASH"), ("2", ""), ("3", "two"), ("4", "x" * 63)]
    assert [s.get("button") for s in scenes] == ["2", "0", "2", None]
    assert scenes[3]["len"] == "100" and scenes[3]["guard"] == "ok"
    assert [r["answer"] for r in rows] == [1, 2, 3, 4, 5] and [r["flags"] for r in rows] == [3, 3, 3 | 8, 3, 3]
    assert [r["text"] for r in rows] == ["ASH", "", "one", "two", "x" * 100]
    assert [r["button"] for r in rows] == [0, 1, 0, 0, 0]
    assert [r["buttons"] for r in rows] == [1, 3, 2, 2, 1]
    assert [r["max_length"] for r in rows] == [8, 8, 16, 16, 3000]
    assert rows[0]["hint"] == "name" and rows[1]["password_mode"] != 0 and rows[0]["password_mode"] == 0
    assert rows[4]["memory_chars"] == 2047 and rows[2]["app_said"] == "again please"
    frames = [r["frame"] for r in rows]
    assert frames == sorted(frames) and 0 < frames[0] and frames[-1] <= 600, frames
    assert frames[1] - frames[0] >= 30 and frames[2] - frames[1] >= 30 and frames[4] - frames[2] >= 30, frames
    assert info == {"total": 5, "missed": 0, "waiting": 0, "refused": 0}


def test_k2_a_refused_answer_ends_the_batch_and_the_next_one_goes_in(runs: Path) -> None:
    with _boot("testapp", runs / "k2", {"kbds": 1}) as emu:
        _answer(emu, "123456789")
        first = _run(emu, 600)
        rows, info = _rows(emu)
        assert first.stopped_by == "keyboard" and first.frames < 600, first
        assert first.message == 'keyboard answer 1 "123456789": the app allows 8 characters', first.message
        assert rows[-1]["frame"] == first.last_frame and info["waiting"] == 1, (rows, first)
        assert rows[-1]["flags"] == 5 and rows[-1]["rule"] == 1 and _scenes(emu) == [], rows
        _answer(emu, "RED")
        assert emu.run(10).stopped_by == "frames"
        assert [s["text"] for s in _scenes(emu)] == ["RED"]
        _answer(emu, "987654321")                         # scene 2: a password of at most 8
        second = _run(emu, 600)
        assert second.stopped_by == "keyboard" and "(a password)" in second.message, second.message
        assert "987654321" not in second.message
        for text in ("1234", "one", "two", "x" * 2100):
            _answer(emu, text)
        third = _run(emu, 600)
        rows, _ = _rows(emu)
        assert third.stopped_by == "keyboard", third
        assert third.message.endswith("the app's memory holds 2047 characters"), third.message
        assert rows[-1]["rule"] == 2 and rows[-1]["frame"] == third.last_frame, rows[-1]
        assert len(_scenes(emu)) == 3, _scenes(emu)
        _answer(emu, "yyyyy")
        assert emu.run(10).stopped_by == "frames"
        last = _scenes(emu)[-1]
    assert (last["n"], last["text"], last["guard"]) == ("4", "yyyyy", "ok"), last


def test_k3_close_shuts_the_keyboard(runs: Path) -> None:
    with _boot("testapp", runs / "k3", {"kbds": 1}) as emu:
        for text in ("a", "1", "CLOSE", "z"):
            _answer(emu, text)
        result = _run(emu, 600)
        rows, _ = _rows(emu)
        scenes = _scenes(emu)
    print("K3", scenes, rows[2])
    assert result.stopped_by == "frames", result.message
    assert rows[2]["app_said"] == "closed by the app" and rows[2]["flags"] == 3 | 16, rows[2]
    assert scenes[2]["text"] == "" and scenes[2]["len"] == "0", scenes
    assert scenes[3]["text"] == "z", scenes               # the answer after it went to the next keyboard


def test_k5_an_app_that_refuses_everything_does_not_hang_us(runs: Path) -> None:
    with _boot("testapp", runs / "k5", {"kbds": 2}) as emu:
        _answer(emu, "x")
        first = _run(emu, 600)
        assert first.stopped_by == "keyboard" and first.frames < 600, first
        assert first.message == 'keyboard answer 1 "x": the app said: no; no answer is left', first.message
        with pytest.raises(Exception, match="waiting for an answer"):
            emu.save_state(runs / "k5" / "no.state")
        with pytest.raises(Exception, match="waiting for an answer"):
            emu.save_raw_state()
        again = _run(emu, 60)
        assert (again.stopped_by, again.frames) == ("keyboard", 1), again
        assert _rows(emu)[1]["total"] == 1
        assert _host(emu, "clear") == 0
        after = emu.run(60)
        assert after.stopped_by == "frames" and after.frames == 60, after
        assert _scenes(emu) == []


# ---- the card ----
KIND = {20: "open_w", 21: "open_r", 22: "append", 23: "flush", 24: "close", 25: "fsync", 26: "truncate",
        27: "size", 28: "shut", 29: "nand", 30: "free_archive", 31: "free_sdmc", 32: "free_bytes", 33: "there",
        34: "writable", 35: "buf_write", 36: "buf_close", 37: "start_open", 38: "start_write", 39: "start_close",
        40: "prepare", 41: "over", 42: "raw_write", 43: "raw_close", 44: "buf_open", 45: "raw_open"}
_HEADER, _REC = 16, 24


class _Card:
    """testapp-sdopen's card presses: press a button, read what each call gave."""

    def __init__(self, emu: Emulator) -> None:
        self.emu = emu
        self.addr = emu.symbols["g_sd60"].addr
        self.seen = 0

    def press(self, key: str) -> Dict[str, List[Tuple[int, int, int]]]:
        self.emu.press(key)
        self.emu.run(8)
        self.emu.release()
        self.emu.run(8)
        magic, count, _ = struct.unpack("<III", self.emu.memory.read(self.addr, 12))
        assert magic == 0x30364453
        if count < self.seen:                   # a loaded state goes back
            self.seen = 0
        said: Dict[str, List[Tuple[int, int, int]]] = {}
        for i in range(self.seen, count):
            kind, rc, n, _, val = struct.unpack("<IIIIQ", self.emu.memory.read(self.addr + _HEADER + (i % 64) * _REC, _REC))
            said.setdefault(KIND[kind], []).append((rc, n, val))
        self.seen = count
        print(key, said)
        return said

    def size(self, value: int) -> None:
        self.emu.memory.write(self.addr + 8, struct.pack("<I", value))


def _held(folder: Path) -> List[str]:
    """The files under ``folder`` that some process of this computer holds open (Linux only)."""
    found = []
    for fd in Path("/proc").glob("[0-9]*/fd/*"):
        try:
            target = os.readlink(fd)
        except OSError:
            continue
        if target.startswith(str(folder)):
            found.append(target)
    return found


FREE = ("free_archive", "free_sdmc", "free_bytes")
# rc != 0 ("bad") or rc == 0 for each call, per kind: the table of the plan's 5.4
BAD = {OK: (), FULL: ("append", "flush", "close", "truncate"),
       WRITE: ("over", "append", "flush", "close", "fsync", "truncate"),
       LOCKED: ("open_w", "over", "append", "flush", "close", "fsync", "truncate"),
       OUT: ("open_w", "open_r", "over", "append", "flush", "close", "fsync", "truncate")}
CALLS = ("open_w", "open_r", "over", "append", "flush", "close", "fsync", "truncate")
CODE = {FULL: 0xC86044D2, WRITE: 0xC8804465, LOCKED: 2, OUT: 0xC8804465}


@pytest.mark.parametrize("fs", ["async", "sync"])
def test_s1_the_four_kinds_at_every_call(runs: Path, fs: str) -> None:
    options = SYNC_FS if fs == "sync" else None
    with _boot("testapp-sdopen", runs / f"s1-{fs}", options=options) as emu:
        emu.run(60)
        card = _Card(emu)
        ready = card.press("SELECT")
        assert ready["prepare"] == [(0, 0, 0)], ready
        state = runs / f"s1-{fs}" / "ready.state"
        emu.save_state(state)
        seen = card.seen
        wrong = []
        for kind in (OK, FULL, WRITE, LOCKED, OUT):
            _card(emu, OK)
            emu.load_state(state)
            card.seen = seen
            _card(emu, kind)
            said = card.press("UP")
            for call in CALLS:
                rc = said[call][0][0]
                if bool(rc) != (call in BAD[kind]):
                    wrong.append((kind, call, hex(rc)))
                elif rc and kind != OUT and rc != CODE[kind]:
                    wrong.append((kind, call, "errno", hex(rc)))
            if kind in (FULL, WRITE, LOCKED) and said["size"][0][1] != 100:
                wrong.append((kind, "size", said["size"][0][1]))
            free = [said[name][0][2] for name in FREE]
            if kind == FULL and free != [0, 0, 0]:
                wrong.append((kind, "free", free))
            if said["there"][0][1] != (0 if kind == OUT else 1):
                wrong.append((kind, "there", said["there"][0][1]))
            if said["writable"][0][1] != (0 if kind in (LOCKED, OUT) else 1):
                wrong.append((kind, "writable", said["writable"][0][1]))
            if kind == OUT:
                if sys.platform == "linux":
                    assert len(_held(emu.sd / "sd60")) >= 3, _held(emu.sd / "sd60")   # the check sees open files
                shut = card.press("DOWN")["shut"]
                if not all(rc for rc, _, _ in shut):
                    wrong.append((kind, "shut", shut))
                if sys.platform == "linux":
                    assert _held(emu.sd / "sd60") == []
                else:
                    for name in ("old.bin", "buffered.bin", "sync.bin"):
                        os.remove(emu.sd / "sd60" / name)                             # refused while held
        _card(emu, OK)
    assert wrong == []


def test_s2_half_a_write_is_really_half_and_s5_room_comes_back(runs: Path) -> None:
    with _boot("testapp-sdopen", runs / "s2") as emu:
        emu.run(60)
        card = _Card(emu)
        base = card.press("SELECT")
        state = runs / "s2" / "ready.state"
        emu.save_state(state)
        seen = card.seen
        old = emu.sd / "sd60" / "old.bin"

        _card(emu, WRITE, after=1000)
        said = card.press("RIGHT")
        assert said["raw_open"][0][0] == 0 and said["raw_write"][0][:2] == (CODE[WRITE], 0), said
        assert (emu.sd / "sd60" / "raw4k.bin").read_bytes() == b"n" * 1000
        said = card.press("LEFT")
        assert said.get("buf_write", [(1,)])[0][0] or said.get("buf_close", [(1,)])[0][0], said

        _card(emu, OK)
        emu.load_state(state)
        card.seen = seen
        _card(emu, FULL)
        said = card.press("START")
        assert [said[k][0][0] for k in ("start_open", "start_write", "start_close")] == [0, 0, 0], said
        assert old.read_bytes() == b"n" * 4096
        assert [said[name][0][2] for name in FREE] == [0, 0, 0], said
        assert said["nand"][0] == base["nand"][0] and base["nand"][0][2] > 0, (said, base)
        card.size(8192)
        said = card.press("START")
        assert said["start_open"][0][0] == 0 and said["start_write"][0][:2] == (CODE[FULL], 0), said
        assert old.read_bytes() == b""
        # two of the calls count whole 16 KiB clusters (archive.cpp, GetArchiveResource): 4,096 free bytes are none
        assert [said[name][0][2] for name in FREE] == [0, 0, 4096], said
        _card(emu, FULL, after=40000)                 # room for two clusters; 8,192 of it are taken by the write
        said = card.press("START")
        assert said["start_write"][0][0] == 0, said
        assert [said[name][0][2] for name in FREE] == [16384, 16384, 40000 - 8192], said
        _card(emu, OK)


def test_s4_a_file_held_open_dies_with_the_card(runs: Path) -> None:
    seed = runs / "s4-seed" / "sd530"
    seed.mkdir(parents=True, exist_ok=True)
    (seed / "held.bin").write_bytes(bytes(range(65, 91)) * 8)
    (seed / "rd_4.txt").write_bytes(b"SEED4")             # three presses of Y come first
    with _boot("testapp-sdopen", runs / "s4", sd_seed=seed.parent) as emu:
        emu.run(60)
        addr = emu.symbols["g_sd530"].addr

        def held() -> Tuple[int, int]:
            emu.press("Y")
            emu.run(8)
            emu.release()
            emu.run(8)
            count = struct.unpack("<I", emu.memory.read(addr + 4, 4))[0]
            _, _, kind, rc, n = struct.unpack("<IIIII", emu.memory.read(addr + 16 + (count - 1) % 64 * 52, 20))
            assert kind == 19
            return rc, n

        assert held() == (0, 16)
        _card(emu, OUT)
        assert held()[1] == 0
        _card(emu, OK)
        assert held()[1] == 0, "a file opened before the card went out reads again"
        emu.press("A")                                    # a new open works
        emu.run(8)
        emu.release()
        emu.run(8)
        count = struct.unpack("<I", emu.memory.read(addr + 4, 4))[0]
        opened = [struct.unpack("<IIIII", emu.memory.read(addr + 16 + (count - back) % 64 * 52, 20))[2:] for back in (2, 1)]
        assert opened == [(1, 0, 5), (2, 0, 5)], opened       # fopen and FSUSER_OpenFile of a new file


@pytest.mark.parametrize("card", [OK, OUT])
def test_s3_save_data_does_not_notice(runs: Path, card: int) -> None:
    with _boot("testapp-files", runs / f"s3-{card}", suffix=".cia") as emu:
        _card(emu, card)
        emu.run(120)
        addr = emu.symbols["g_files"].addr
        magic, _, _, _, save_result = struct.unpack("<IIIII", emu.memory.read(addr, 20))
        saved = emu.save_dir
        _card(emu, OK)
        assert magic == 0x454C4946 and save_result == 0, hex(save_result)
        assert saved is not None and (saved / "save.txt").read_bytes() == b"saved"


# ---- nothing used, and old states ----
_END = b"libazahar B7: the end of guest memory"


def _everything(emu: Emulator, state: Path) -> Dict[str, Any]:
    """Cycles, the app's memory and a saved state. The state is compared as test_p57's B7 does: without the time of
    saving, unpacked, and up to the end of guest memory (the mark at the end of DSP memory); what follows holds
    leftovers of the host process, so that one core differs there from itself."""
    zstd = pytest.importorskip("compression.zstd", reason="unpacking a state needs Python 3.14's compression.zstd")
    end = emu.symbols["__end__"].addr
    memory = hashlib.sha256(emu.memory.read(0x00100000, end - 0x00100000)).hexdigest()
    dsp = next(d for d in emu.memory.domains() if d.name.startswith("dsp"))
    emu.memory.write(dsp.base + dsp.size - len(_END), _END)
    emu.save_state(state)
    raw = state.read_bytes()
    whole = raw[:32] + raw[40:256] + zstd.ZstdDecompressor().decompress(raw[256:])
    mark = whole.rfind(_END)
    assert mark >= 0 and len(whole) - mark < 4 << 20, (mark, len(whole))
    kept = whole[:mark + len(_END)]
    return {"cycles": emu.cycles, "memory": memory, "state": hashlib.sha256(kept).hexdigest(), "bytes": len(kept)}


def test_c6_not_used_is_not_there(runs: Path) -> None:
    base = os.environ.get("LAZ_P60_BASE", "")
    if not base:
        pytest.skip("needs LAZ_P60_BASE, the core before these patches")
    said = []
    for core in (base, base, CORE):
        with _boot("testapp", runs / "c6", {"draw": "3d"}, core=core, fixed_ids=True) as emu:
            assert emu.run(300).stopped_by == "frames"
            said.append(_everything(emu, runs / "c6.state"))
            if len(said) == 3:                        # the check notices one changed word
                emu.memory.write("g_cheat_word", struct.pack("<I", 0x12345678))
                changed = _everything(emu, runs / "c6.state")
    print("C6", said, changed)
    assert said[0] == said[1], "two runs of one core differ: the comparison says nothing"
    assert said[2] == said[0]
    assert changed["memory"] != said[2]["memory"] and changed["state"] != said[2]["state"]


def _run_on(emu: Emulator, state: Path) -> Dict[str, Any]:
    emu.load_state(state)
    assert emu.run(120).stopped_by == "frames"
    return {"cycles": emu.cycles, "log": _lines(emu, "f=")[-60:], "picture": emu.picture().top.tobytes()}


@pytest.mark.parametrize("case", ["lazpy12", "script-and-fault"])
def test_c7_an_old_state_on_the_new_core(runs: Path, case: str) -> None:
    old = os.environ.get("LAZ_P60_OLD", "")
    if case == "lazpy12" and not old:
        pytest.skip("needs LAZ_P60_OLD, a lazpy.12 core")
    maker = old if case == "lazpy12" else CORE
    state = runs / f"c7-{case}.state"
    with _boot("testapp", runs / "c7", {"draw": "3d"}, core=maker, fixed_ids=True) as emu:
        assert emu.run(100).stopped_by == "frames"
        if case != "lazpy12":
            _answer(emu, "left over")
            _card(emu, FULL)
        emu.save_state(state)
        if case != "lazpy12":
            _card(emu, OK)
        straight = _run_on(emu, state)
    with _boot("testapp", runs / "c7", {"draw": "3d"}, fixed_ids=True) as emu:
        loaded = _run_on(emu, state)
        if case != "lazpy12":
            assert _rows(emu)[1] == {"total": 0, "missed": 0, "waiting": 0, "refused": 0}
    assert len(loaded["log"]) == 60 and loaded == straight


# ---- the network ----
def _accept(runs: Path, mode: str) -> Dict[str, str]:
    seed = runs / f"n1-seed-{mode}" / "connect"
    seed.mkdir(parents=True, exist_ok=True)
    (seed / "control.txt").write_text("port=1\nmode=walk\nevery=30\naccept=1\n")
    with _boot("testapp-connect", runs / f"n1-{mode}", sd_seed=seed.parent, net=mode) as emu:
        emu.run(300)
        lines = [l for l in (emu.sd / "connect" / "log.txt").read_text().split("\n")[:-1] if l.startswith("net ")]
    assert lines, "testapp-connect wrote no net line"
    words = dict(part.split("=", 1) for part in lines[-1].split()[2:])
    print("N1", mode, words)
    return words


def test_n1_accept_with_the_network_off(runs: Path) -> None:
    on, off = _accept(runs, "on"), _accept(runs, "off")
    assert on["accept"] == "EAGAIN", on
    assert off["accept"] == off["connect"] and off["accept"] != "EAGAIN", off
