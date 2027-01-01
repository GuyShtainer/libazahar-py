"""The scene player (phases 42 and 46): a saved state, the same input, and what was seen and drawn on the way.

A *scene* is one play of a *piece*: from a state loaded in place, ``frames`` frames with ``exact_inputs``. At every look
it keeps the digests and the 432 cells (``_screens``) of the last few frames; for every frame it keeps the counters of
the draw list. ``Scene.to_json`` holds all of it, so two plays can be compared later. Digests are per machine: input
timing differs between systems, so both sides of a comparison are played on one machine.
"""
from __future__ import annotations

import base64
import hashlib
import json
import zlib
from array import array
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Iterable, List, Optional, Sequence, Tuple, Union

from . import _memuse, _paths, _screens
from ._draws import texture_changes
from ._live_steps import compile_steps
from .emulator import Emulator
from .errors import ArgumentError, LibAzaharError, NeedsLazpyCore, StateError
from .inputs import Buttons, Circle, CStick, Touch
from .library import _SUMS, StateLibrary, _system

FRAMES = 300            # a piece
LOOK_EVERY = 100        # frames between two looks
WINDOW = 9              # frames a look keeps
_DIGEST = 16            # hex characters of a frame's digest

Event = Tuple[int, Any]         # (frame, item), as Emulator.run(inputs=) takes it


@dataclass(frozen=True)
class Look:
    """``frame`` of the piece the look was taken at; ``digests`` and ``cells`` of its last frames, oldest first (the
    last entry is ``frame`` itself)."""
    frame: int
    digests: Tuple[str, ...]
    cells: Tuple[_screens.Cells, ...]


@dataclass(frozen=True)
class Count:
    """One frame's draw list: draws and their vertices, fills, copies, and all rows (0: the app drew nothing).
    ``texture_changes`` is None in a scene saved before the figure. ``words`` (of the command lists), ``pixels`` and
    ``not_followed`` (draws whose pixels are not known) are None where not counted: before core lazpy.14, in a scene
    saved before them and, for the last two, without ``pixels=True``."""
    draws: int
    vertices: int
    fills: int
    copies: int
    rows: int
    dropped: int = 0            # rows over what the core keeps of one frame: the counts above are then too low
    texture_changes: Optional[int] = None
    words: Optional[int] = None
    pixels: Optional[int] = None
    not_followed: Optional[int] = None


@dataclass(frozen=True)
class Scene:
    """One play. ``wait`` frames without input ran before frame 1 of the piece. ``counts`` has one :class:`Count` per frame of the piece, or is None when the core has no draw list.
    ``text_frame`` is the frame the text of ``until=`` came in, or None. ``ended`` is "" or why the run stopped.
    ``busy`` is the ticks each core was busy in the frames of the piece (``Emulator.busy``), or None when not counted."""
    app: str
    app_sha256: str
    core_sha256: str
    system: str
    model: Optional[str]
    frames: int
    wait: int
    looks: Tuple[Look, ...]
    counts: Optional[Tuple[Count, ...]]
    text_frame: Optional[int]
    ended: str
    busy: Optional[Tuple[int, ...]] = None
    # (comparisons, new top, new bottom, longest still top, longest still bottom) from frame 1 of the piece on,
    # or None when not counted (``Emulator.count_pictures``)
    pictures: Optional[Tuple[int, ...]] = None
    # the piece's card work (``Emulator.card_work``): SD card opens, reads and bytes read, RomFS reads, SD card reads in
    # the worst frame. () when the core counts none (before lazpy.17); None when not asked or saved before the figure
    card: Optional[Tuple[int, ...]] = None
    # (heap, linear memory) bytes used at the end of the piece (``Emulator.memory_use``), each None when not known;
    # None when not asked, not readable or saved before the figure
    memory: Optional[Tuple[Optional[int], Optional[int]]] = None

    def total(self, name: str) -> int:
        """The sum of one counter (``"draws"``, ``"vertices"``, ...) over the piece; 0 without a draw list."""
        return sum(getattr(count, name) for count in self.counts or ())

    @property
    def drawn_frames(self) -> int:
        """In how many frames of the piece the app drew anything."""
        return sum(1 for count in self.counts or () if count.rows)

    def to_json(self) -> str:
        """The scene as one JSON object (cells packed)."""
        data = {name: getattr(self, name) for name in self.__dataclass_fields__ if name not in ("looks", "counts")}
        data["looks"] = [{"frame": look.frame, "digests": list(look.digests), "cells": _pack(look.cells)}
                         for look in self.looks]
        data["counts"] = None if self.counts is None else [
            [c.draws, c.vertices, c.fills, c.copies, c.rows, c.dropped, c.texture_changes, c.words, c.pixels,
             c.not_followed] for c in self.counts]
        return json.dumps(data)

    @classmethod
    def from_json(cls, text: str) -> "Scene":
        """The reverse of :meth:`to_json`. Names and counters of a later version are skipped."""
        data = {name: value for name, value in json.loads(text).items() if name in cls.__dataclass_fields__}
        data["looks"] = tuple(Look(look["frame"], tuple(look["digests"]), _unpack(look["cells"]))
                              for look in data["looks"])
        if data["counts"] is not None:
            data["counts"] = tuple(Count(*row[:len(Count.__dataclass_fields__)]) for row in data["counts"])
        if data.get("busy") is not None:
            data["busy"] = tuple(data["busy"])
        if data.get("pictures") is not None:
            data["pictures"] = tuple(data["pictures"])
        if data.get("card") is not None:
            data["card"] = tuple(data["card"])
        if data.get("memory") is not None:
            data["memory"] = tuple(data["memory"])
        return cls(**data)


def _busy(emu: Any) -> Optional[Tuple[int, ...]]:
    try:
        return emu.busy
    except NeedsLazpyCore:
        return None


def _card(emu: Any) -> Any:
    try:
        return emu.card_work
    except NeedsLazpyCore:
        return None


def _memory(emu: Any) -> Optional[Tuple[Optional[int], Optional[int]]]:
    """The heap and linear bytes in use, or None: no ELF, a name missing from it, or a thread was changing the lists."""
    try:
        use = _memuse.look(emu)
    except StateError:
        return None
    return use.heap.used, use.linear.used


def _pack(frames: Sequence[_screens.Cells]) -> str:
    flat = array("H", (value for cells in frames for value in cells))
    return base64.b64encode(zlib.compress(flat.tobytes())).decode("ascii")


def _unpack(text: str) -> Tuple[_screens.Cells, ...]:
    flat = array("H")
    flat.frombytes(zlib.decompress(base64.b64decode(text)))
    size = _screens.CELLS * 3
    return tuple(tuple(flat[i:i + size]) for i in range(0, len(flat), size))


def events_of(steps: Union[str, Iterable[Event]], frames: int) -> List[Event]:
    """``steps`` (the text of the step language, or ``(frame, item)`` pairs) as events. ArgumentError when a text runs
    longer than the piece."""
    if not isinstance(steps, str):
        return list(steps)
    if not steps:                       # no input at all
        return []
    movie = compile_steps(steps, auto_shot=False)
    if movie.frames > frames:
        raise ArgumentError(f"the steps run {movie.frames} frames, the piece has {frames}")
    return list(movie.items)


def look_frames(frames: int, look_every: int) -> List[int]:
    """The frames of a piece that are looked at: every ``look_every``-th and the last."""
    return sorted({*range(look_every, frames + 1, look_every), frames})


def _digest(screens: Tuple[Any, Any]) -> str:
    total = hashlib.sha1()
    for screen in screens:
        total.update(memoryview(screen).tobytes())
    return total.hexdigest()[:_DIGEST]


def _count(rows: Any, load: Any = None) -> Count:
    draws = [row for row in rows if row.kind == "draw"]
    return Count(len(draws), sum(row.vertices for row in draws), sum(row.kind == "fill" for row in rows),
                 sum(row.kind in ("copy", "texture copy") for row in rows), len(rows) + rows.dropped, rows.dropped,
                 texture_changes(rows), None if load is None else load.words,
                 None if load is None else load.pixels,
                 None if load is None or load.pixels is None else load.not_followed)


def _watch_draws(emu: Any, pixels: bool) -> bool:
    if pixels:
        try:
            emu.gpu.watch(pixels=True)
            return True
        except NeedsLazpyCore:      # no pixels from this core: the other counters are still taken
            pass
    try:
        emu.gpu.watch(draws=True)
    except NeedsLazpyCore:          # an older core: the pictures are still compared, the counters are not there
        return False
    return True


def _load(emu: Any) -> Any:
    try:
        return emu.gpu.load()
    except NeedsLazpyCore:
        return None


def play(emu: Any, state: Union[str, Path], steps: Union[str, Iterable[Event]] = (), frames: int = FRAMES,
         look_every: int = LOOK_EVERY, *, window: int = WINDOW, wait: int = 0,
         until: Optional[Tuple[str, str]] = None, core: Union[str, Path, None] = None, count: bool = True, pictures: Sequence[int] = (),
         on_picture: Optional[Callable[[int, bytes, bytes], None]] = None, pixels: bool = False,
         memory: bool = False) -> Scene:
    """Let go of all input, load ``state`` in place and play ``frames`` frames of ``steps``.

    ``wait`` frames without input run first. ``on_picture(frame, top, bottom)`` gets the RGBA bytes of both screens at
    each frame of the piece named in ``pictures``. A look keeps its last ``window`` frames. ``until=(sd_file, text)`` notes the frame the text was written in.
    ``core`` is the core the emulator was made with (None: the default one), for its sum in the result.
    ``count=False`` leaves the draw watch off: the pictures only, ``Scene.counts`` is None. With the watch on,
    core lazpy.8 dies (signal 11) after a state load in a scene that has a cube map texture (the test app's cube=1).
    ``pixels=True`` also counts the pixels of each frame (core lazpy.14; without it ``Count.pixels`` stays None).
    ``memory=True`` reads the app's heap and linear memory after the last frame of the piece (``emu`` needs the ELF).
    ``emu`` stays open unless the app exits. GuestError and host errors pass through."""
    if frames < 1 or look_every < 1 or window < 1 or wait < 0:
        raise ArgumentError("frames, look_every and window are at least 1, wait at least 0")
    held: dict = {}
    for frame, item in events_of(steps, frames):
        held.setdefault(frame + wait, []).append(item)
    emu.set_input(buttons=Buttons(0), touch=Touch.up, circle=Circle(0, 0), cstick=CStick(0, 0))
    counting = count and _watch_draws(emu, pixels)      # before the load, the order tests/python/test_p30_draws_live.py proves
    emu.load_state(state)           # load_state keeps the held input, hence the release before it
    looks: List[Look] = []
    counts: List[Count] = []
    text_frame: Optional[int] = None
    ended = ""
    todo = look_frames(frames, look_every)
    digests: List[str] = []
    cells: List[_screens.Cells] = []
    began: Optional[Tuple[int, ...]] = None
    loads = counting                            # False once the core has said that it has no load
    card_began: Any = None                      # the card work before the piece, None when the core counts none
    card_last: Any = None
    card_worst = 0
    counted: Any = None                         # the picture count, from the end of the piece's first frame
    for batch in range(1, wait + frames + 1):
        frame = batch - wait                    # the frame of the piece; <= 0 while waiting
        watch = dict(stop_file=until[0], stop_text=until[1], stop_every=1, stop_new=True) \
            if until and text_frame is None else {}
        if counting and frame == 1:
            began = _busy(emu)
            card_began = card_last = _card(emu)
        result = emu.run(1, inputs=[(1, item) for item in held.get(batch, ())], exact_inputs=True, **watch)
        if result.stopped_by == "sd_text":
            text_frame = frame
        elif result.stopped_by != "frames":
            ended = result.stopped_by
            break
        if frame < 1:
            continue
        if counting and frame == 1:
            counted = emu.count_pictures()
        if card_last is not None:
            now = _card(emu)
            card_worst, card_last = max(card_worst, now.sd.reads - card_last.sd.reads), now
        if counting:
            load = _load(emu) if loads else None
            loads = load is not None
            counts.append(_count(emu.gpu.draws(), load))
        if on_picture is not None and frame in pictures:
            on_picture(frame, *(memoryview(screen).tobytes() for screen in emu.screens()))
        if todo and frame > todo[0] - window:
            screens = emu.screens()
            digests.append(_digest(screens))
            cells.append(_screens.cells(*screens))
            if frame == todo[0]:
                looks.append(Look(todo.pop(0), tuple(digests[-window:]), tuple(cells[-window:])))
                if not todo or todo[0] - window >= frame:       # the next window does not reach back this far
                    digests, cells = [], []
    busy = None
    if began is not None and not ended:
        busy = tuple(after - before for after, before in zip(_busy(emu) or (), began))
    card = None
    if counting and not ended:
        card = ()
        if card_began is not None:
            done = card_last - card_began
            card = (done.sd.opens, done.sd.reads, done.sd.read_bytes, done.romfs.reads, card_worst)
    shown = None
    if counted is not None:
        counted.stop()
        if not ended:
            shown = (counted.frames, counted.top, counted.bottom, counted.longest_top[0], counted.longest_bottom[0])
    return Scene(app=str(emu.app), app_sha256=_SUMS.sha(emu.app), core_sha256=_SUMS.sha(_paths.core_path(
        None if core is None else str(core))), system=_system(), model=emu.model, frames=frames, wait=wait,
        looks=tuple(looks), counts=tuple(counts) if counting else None, text_frame=text_frame,
        ended=ended, busy=busy, pictures=shown, card=card,
        memory=_memory(emu) if memory and not ended else None)


class Build:
    """One build of an app with the states of its library: one emulator, opened at the first play and again after a
    play that left it unusable. ``elf`` is that build's ELF. ``close()`` it, or use it as a context manager."""

    def __init__(self, lib: StateLibrary, work: Union[str, Path], elf: Union[str, Path, None] = None) -> None:
        self.lib, self.work, self.elf = lib, Path(work), elf
        self._emu: Any = None

    def state(self, name: str) -> Path:
        return self.lib.path(name)

    def play(self, name: str, steps: Union[str, Iterable[Event]] = (), frames: int = FRAMES,
             look_every: int = LOOK_EVERY, **options: Any) -> Scene:
        """:func:`play` from the state ``name``."""
        state = self.state(name)
        if self._emu is None:
            settings = self.lib._settings
            given: dict = {"sd_links": list(settings.links)} if settings.links else {}
            if settings.model is not None:
                given["model"] = settings.model
            if settings.speedup:
                given["speedup"] = True
            if settings.strict:
                given["strict"] = True
            if settings.times is not None:
                given["times"] = settings.times
            if self.elf is not None:
                given["elf"] = self.elf
            self._emu = Emulator(settings.app, self.work, **given)
        try:
            scene = play(self._emu, state, steps, frames, look_every, **options)
        except LibAzaharError:
            self.close()
            raise
        if scene.ended:
            self.close()
        return scene

    def close(self) -> None:
        emu, self._emu = self._emu, None
        if emu is not None:
            emu.close()

    def __enter__(self) -> "Build":
        return self

    def __exit__(self, *exc: Any) -> None:
        self.close()
