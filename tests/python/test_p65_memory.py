# SPDX-License-Identifier: GPL-3.0-or-later
"""Free memory (``_memuse``) on made-up memory and made-up rows of looks: no emulator."""
from __future__ import annotations

import json
import math
import random
import struct
from types import SimpleNamespace

import pytest

from libazahar import _cli, _memuse, _split
from libazahar.errors import GuestError, GuestMemoryError, StateError

KB, MB = 1024, 1024 * 1024
VARS, AV = 0x00110000, 0x00111000
HEAP, HEAP_SIZE = 0x08000000, 0x00100000
LINEAR, LINEAR_SIZE = 0x30000000, 0x00100000
TAKEN, TOP_SIZE = 0x20000, 0x1000
VRAM = 0x1F000000
PIECE_A, PIECE_B, PIECE_C, TOP = HEAP + 0x100, HEAP + 0x400, HEAP + 0x800, HEAP + TAKEN - TOP_SIZE
NODE_1, NODE_2, NODE_V = HEAP + 0x2000, HEAP + 0x2100, HEAP + 0x2200
ADDRESSES = {"__ctru_heap": VARS, "__ctru_heap_size": VARS + 4, "__ctru_linear_heap": VARS + 8,
             "__ctru_linear_heap_size": VARS + 12, "__malloc_current_mallinfo": VARS + 16,
             "__malloc_recursive_mutex": VARS + 32, "_ZL11sLinearPool": VARS + 48, "_ZL10sVramPoolA": VARS + 56,
             "_ZL10sVramPoolB": VARS + 64, "__malloc_av_": AV}
BIN_SMALL, BIN_BIG = AV + 8 * 8, AV + 8 * 30


class Memory:
    """A sparse guest memory; a read of a page that was never written fails as the guest's would."""

    def __init__(self):
        self.pages = {}

    def put(self, addr, *words):
        for i, word in enumerate(words):
            at = addr + 4 * i
            page = self.pages.setdefault(at & ~0xFFF, bytearray(0x1000))
            struct.pack_into("<I", page, at & 0xFFF, word)

    def read(self, addr, length):
        if addr & ~0xFFF not in self.pages:
            raise GuestMemoryError("unmapped")
        return bytes(self.pages[addr & ~0xFFF][addr & 0xFFF:(addr & 0xFFF) + length])


class Emu:
    """What ``look`` and ``watch`` use of an Emulator."""

    def __init__(self, memory):
        self.memory = memory
        self.symbols = {name: SimpleNamespace(addr=addr) for name, addr in ADDRESSES.items()}
        self.frame_total = 100
        self._cutters, self._in_group, self._in_callback = (), False, False

    def _live(self):
        pass

    def step(self, frames=60):
        """Run on: ``frames`` more frames, then the cuts that are due."""
        self.frame_total += frames
        for cutter in self._cutters:
            cutter.at_cut(self.frame_total, False)


def chunk(memory, piece, size, ahead, back):
    memory.put(piece + 4, size | 1, ahead, back)


def made_up():
    """Two pieces of 64 bytes in one bin, one of 512 in another, a top piece; two linear pieces; one VRAM piece."""
    memory = Memory()
    for index in range(1, 128):
        head = AV + 8 * index
        memory.put(head + 8, head, head)
    memory.put(AV + 8, TOP)
    memory.put(TOP + 4, TOP_SIZE | 1)
    memory.put(BIN_SMALL + 8, PIECE_A, PIECE_B)
    chunk(memory, PIECE_A, 0x40, PIECE_B, BIN_SMALL)
    chunk(memory, PIECE_B, 0x40, BIN_SMALL, PIECE_A)
    memory.put(BIN_BIG + 8, PIECE_C, PIECE_C)
    chunk(memory, PIECE_C, 0x200, BIN_BIG, BIN_BIG)
    memory.put(VARS, HEAP, HEAP_SIZE, LINEAR, LINEAR_SIZE, TAKEN)
    memory.put(VARS + 32, 0, 0, 0)
    memory.put(VARS + 48, NODE_1, NODE_2)
    memory.put(NODE_1, 0, NODE_2, LINEAR + 0x100, 0x100)
    memory.put(NODE_2, NODE_1, 0, LINEAR + 0x400, 0x1000)
    memory.put(VARS + 56, NODE_V, NODE_V, 0, 0)
    memory.put(NODE_V, 0, 0, VRAM + 0x1000, 0x2000)
    return memory


def test_the_lists_are_read_right():
    use = _memuse.look(Emu(made_up()))
    free = 0x40 + 0x40 + 0x200 + TOP_SIZE
    assert use.heap == (HEAP_SIZE, TAKEN - free, HEAP_SIZE - TAKEN + free, HEAP_SIZE - TAKEN + TOP_SIZE, False)
    assert use.linear == (LINEAR_SIZE, LINEAR_SIZE - 0x1100, 0x1100, 0x1000, False)
    # the second half of VRAM has an empty list beside a used one: it is full
    assert use.vram == (6 * MB, 6 * MB - 0x2000, 0x2000, 0x2000, False)
    lines = _memuse.lines(use)
    assert [line.split(":")[0] for line in lines] == ["heap", "linear memory", "VRAM"]
    assert "4.2 KB free" in lines[1]


def test_an_empty_list_is_not_known_and_a_long_one_is_at_least():
    memory = made_up()
    memory.put(VARS + 48, 0, 0)
    memory.put(VARS + 56, 0, 0)
    use = _memuse.look(Emu(memory))
    assert use.linear == (LINEAR_SIZE, None, None, None, False)
    assert use.vram == (6 * MB, None, None, None, False)
    assert "never used, or no byte free" in _memuse.lines(use)[1]
    nodes = [HEAP + 0x40000 + 16 * i for i in range(_memuse.MAX_PIECES + 5)]
    memory.put(VARS + 48, nodes[0], nodes[-1])
    for i, node in enumerate(nodes):
        memory.put(node, nodes[i - 1] if i else 0, nodes[i + 1] if i + 1 < len(nodes) else 0, LINEAR + 32 * i, 16)
    use = _memuse.look(Emu(memory))
    assert use.linear.at_least and use.linear.free == 16 * _memuse.MAX_PIECES
    assert "at least 64.0 KB free" in _memuse.lines(use)[1]


DAMAGE = {
    "the lock is held": lambda m: m.put(VARS + 40, 1),
    "a wrong back link": lambda m: m.put(PIECE_B + 12, BIN_SMALL),
    "a loop": lambda m: m.put(PIECE_B + 8, PIECE_A),
    "a bin's own back link": lambda m: m.put(BIN_SMALL + 12, PIECE_A),
    "a link out of the heap": lambda m: m.put(PIECE_A + 8, VARS),
    "pieces that touch": lambda m: m.put(NODE_2 + 8, LINEAR + 0x200),
    "a wrong prev": lambda m: m.put(NODE_2, 0),
    "a wrong last": lambda m: m.put(VARS + 52, NODE_1),
    "a range outside its pool": lambda m: m.put(NODE_V + 12, 4 * MB),
    "a list piece outside the heap": lambda m: m.put(VARS + 48, LINEAR),
}


@pytest.mark.parametrize("damage", DAMAGE)
def test_a_damaged_or_half_changed_list_is_refused(damage):
    memory = made_up()
    DAMAGE[damage](memory)
    with pytest.raises(StateError, match="run one more frame"):
        _memuse.look(Emu(memory))


def test_a_missing_name_and_no_elf():
    emu = Emu(made_up())
    del emu.symbols["_ZL11sLinearPool"]
    with pytest.raises(StateError, match="_ZL11sLinearPool"):
        _memuse.look(emu)
    emu.symbols = {}
    with pytest.raises(StateError, match="give elf= for the free bytes"):
        _memuse.watch(emu)


def test_a_watch_counts_the_looks_it_leaves_out():
    memory = made_up()
    emu = Emu(memory)
    with _memuse.watch(emu) as watch:
        for look in range(80):
            memory.put(VARS + 40, 1 if look % 3 == 0 else 0)        # a third of the looks find the lock held
            emu.step()
        result = watch.result
    assert result.skipped == 27 and result.heap.looks == 54
    assert result.heap.trend == result.linear.trend == "cannot tell"
    assert any("looks left out: 27" in line for line in _memuse.lines(result))
    assert emu._cutters == ()
    watch.stop()
    watch.stop()


def test_a_load_starts_a_new_series():
    memory = made_up()
    emu = Emu(memory)
    with _memuse.watch(emu) as watch:
        for look in range(70):
            memory.put(VARS + 16, TAKEN + 4096 * look)              # rising before the load
            emu.step()
        memory.put(VARS + 16, TAKEN)
        emu.frame_total = 40
        _split.changed(emu, "load", ())
        for _ in range(61):
            emu.step()
        result = watch.result
    assert result.restarted == 1 and result.heap.looks == 62
    assert result.heap.trend == "steady" and result.heap.first == result.heap.last
    assert any("new series" in line for line in _memuse.lines(result))


def moved(by):
    """The names of an ELF that is not the running build's: each address ``by`` bytes further."""
    emu = Emu(made_up())
    emu.symbols = {name: SimpleNamespace(addr=addr + by) for name, addr in ADDRESSES.items()}
    return emu


@pytest.mark.parametrize("by, first", ((0x01000000, "a thread of the app"), (0x200, "has not set up its memory")))
def test_an_elf_of_another_build_is_named(by, first):
    stays = "if this stays so, the ELF does not belong to this build"
    with pytest.raises(StateError, match=f"{first}.*{stays}"):
        _memuse.look(moved(by))
    emu = moved(by)
    with _memuse.watch(emu) as watch:
        for _ in range(60):
            emu.step()
        text = "\n".join(_memuse.lines(watch.result))
    assert "none of 61 looks could be read" in text and stays in text
    assert "play longer" not in text


def test_an_app_that_has_ended_is_said_to_have_ended():
    emu = moved(0x01000000)
    emu.running = SimpleNamespace(state="ended")
    with pytest.raises(StateError, match="the app has ended"):
        _memuse.look(emu)


def watched(memory, looks=70, each=lambda look: None):
    emu = Emu(memory)
    with _memuse.watch(emu) as watch:
        for look in range(looks):
            each(look)
            emu.step()
        return watch.result


def test_an_empty_linear_list_does_not_stop_a_pass():
    memory = made_up()
    memory.put(VARS + 48, 0, 0)
    found = watched(memory)
    assert (found.heap.trend, found.linear.trend) == ("steady", "full all the time")
    assert found.check().answer == "pass"
    text = "\n".join(_memuse.lines(found))
    assert "linear memory: full all the time" in text and "play longer" not in text
    # a pool that could not be read still stops the pass
    unread = watched(memory, each=lambda look: memory.put(VARS + 40, look % 2))
    assert unread.linear.trend == "cannot tell" and unread.check().answer == "cannot tell"


def test_the_result_has_the_free_figures_of_the_last_good_look():
    memory = made_up()
    found = watched(memory, each=lambda look: memory.put(VARS + 40, 1 if look == 69 else 0))
    free = 0x40 + 0x40 + 0x200 + TOP_SIZE
    text = "\n".join(_memuse.lines(found))
    for line in _memuse.lines(_memuse.look(Emu(made_up()))):
        assert f"last look, {line}" in text
    assert found.to_dict()["last"]["heap"]["free"] == HEAP_SIZE - TAKEN + free
    assert found.to_dict()["last"]["linear"]["free"] == 0x1100


class Crashing(Emu):
    """A stand-in for ``command_run``: the heap rises for 100 looks, then the app crashes."""

    def __init__(self, *args, **kwargs):
        super().__init__(made_up())
        self.frame_total = 0

    def __enter__(self):
        return self

    def __exit__(self, *error):
        return None

    def watch_memory(self):
        return _memuse.watch(self)

    def crash(self, *args, **kwargs):
        for look in range(100):
            self.memory.put(VARS + 16, TAKEN + 4096 * look)
            self.step()
        raise GuestError("the app crashed")


def test_a_failed_run_still_shows_the_memory(monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(_cli, "Emulator", Crashing)
    monkeypatch.setattr(_cli, "_run_with_settings", lambda emu, *args, **kwargs: emu.crash())
    run = ["run", str(tmp_path / "app.3dsx"), "--frames", "6000", "--free-memory", "--workdir"]
    assert _cli.main([*run, str(tmp_path / "text")]) == 11
    printed = capsys.readouterr()
    assert "GuestError" in printed.err and "heap: keeps rising" in printed.out
    assert _cli.main([*run, str(tmp_path / "json"), "--json"]) == 11
    body = json.loads(capsys.readouterr().out)
    assert body["ok"] is False and body["free_memory"]["heap"]["trend"] == "keeps rising"


# ---- the words ----
NOISE = random.Random(65)
BASE = 2 * MB


def rows(use, looks=120, noise=0):
    """One look a second: ``use(t)`` bytes above the base at second ``t``."""
    return [(60 * t, BASE + int(use(t)) + (NOISE.randrange(noise) if noise else 0)) for t in range(looks)]


def spread(seed):
    """No leak: each look is 0 to 64 KB above a fixed base."""
    random_ = random.Random(seed)
    return [(60 * t, BASE + random_.randrange(64 * KB)) for t in range(120)]


def rounds(seconds, lost=64 * KB):
    return lambda t: lost * int(t // seconds)


TABLE = {
    "1 KB a second under noise": (rows(lambda t: KB * t, noise=256), "keeps rising", 59.8),
    "1 KB a second and a load at the start": (rows(lambda t: KB * t + (5 * MB if t < 15 else 0), noise=256),
                                              "keeps rising", 59.8),
    "1 KB a second and a load at second 25": (rows(lambda t: KB * t + (300 * KB if t >= 25 else 0), noise=256),
                                              "keeps rising", 59.8),
    "4 KB a round of 7.3 s": (rows(lambda t: 4 * KB * int(t / 7.3) + (300 * KB if t % 7.3 < 1 else 0)),
                              "keeps rising", None),
    "one look far too low": (rows(lambda t: 4 * KB * t - (512 * KB if t == 110 else 0)), "keeps rising", None),
    "64 KB a round of 25 s": (rows(rounds(25)), "cannot tell", None),           # under five rounds
    "1 KB a second from second 50": (rows(lambda t: KB * max(t - 50, 0)), "cannot tell", None),
    "64 KB a round of 30 s, 360 s": (rows(rounds(30), looks=360), "keeps rising", None),
    "64 KB a round of 30 s": (rows(rounds(30)), "cannot tell", None),
    "64 KB a round of 15 s, 60 s": (rows(rounds(15), looks=61), "cannot tell", None),
    "a load at second 90": (rows(lambda t: 2 * MB if t >= 90 else 0), "cannot tell", None),
    "a load at second 112": (rows(lambda t: 2 * MB if t >= 112 else 0), "cannot tell", None),
    "a cache full at second 55": (rows(lambda t: 32 * KB * min(t, 55)), "cannot tell", None),
    "a load at second 5": (rows(lambda t: 3 * MB if t >= 5 else 0), "rose, then flattened", None),
    "20 bytes a second": (rows(lambda t: 20 * t), "steady", None),
    "flat": (rows(lambda t: 0), "steady", None),
    "taken and freed each round": (rows(lambda t: 300 * KB if t % 10 >= 5 else 0), "steady", None),
    "a cache that fills evenly": (rows(lambda t: 2 * KB * t), "keeps rising", None),
    "a cache that fills ever slower": (rows(lambda t: 400_000 * math.sqrt(t)), "keeps rising", None),
    "100 bytes a second": (rows(lambda t: 100 * t), "keeps rising", 5.8),
    "up and down by 64 KB, no leak": (spread(56), "cannot tell", None),
    "29 looks": (rows(lambda t: 4 * KB * t, looks=29), "cannot tell", None),
    "under 3,600 frames": (rows(lambda t: 4 * KB * t, looks=60), "cannot tell", None),
}


@pytest.mark.parametrize("name", TABLE)
def test_the_word_the_rate_and_the_check(name):
    series, word, per_minute = TABLE[name]
    trend = _memuse.trend_of(series)
    assert trend.trend == word
    assert (trend.first, trend.last, trend.looks) == (series[0][1], series[-1][1], len(series))
    if per_minute is not None:
        assert trend.per_minute / KB == pytest.approx(per_minute, rel=0.01)
    if name in ("29 looks", "under 3,600 frames"):
        assert trend.per_minute is None
    flat = _memuse.trend_of(TABLE["flat"][0])
    result = _memuse.MemoryResult(trend, flat)
    answer = {"keeps rising": "fail", "cannot tell": "cannot tell"}.get(word, "pass")
    assert result.check().answer == answer
    assert _memuse.MemoryResult(flat, trend).check().answer == answer
    if word == "keeps rising":
        assert result.check(limit=trend.per_minute + 1).answer == "pass"
    text = " ".join(_memuse.lines(result))
    assert f"heap: {word}" in text
    assert (_memuse.FLOOR in text) and (("play longer" in text) == (word == "cannot tell"))
    assert result.to_dict()["heap"]["trend"] == word
