"""The system controls of core lazpy.6: lid, battery, POWER, 3D slider, steps, cycle counter, voices, GPU and cheats.

The plan is docs/plans/phase-25.md section 1. Nothing here knows ``Emulator``. A function or class gets ``request(op,
*args)``, which runs one worker op and returns its reply, and ``changed(kind, args)``, which is told of every change
that succeeded (``kind`` and ``args`` are the op and its arguments). Values are checked here before anything is sent:
a bad one raises ``ArgumentError`` (a ``ValueError``). What the host or the core refuses is raised by ``request``.
Whether a call is allowed now (a callback, a Wireless link) is the caller's business.
"""
from __future__ import annotations

import operator
import struct
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Any, Callable, Iterable, Iterator, List, Optional, Tuple, Union

from . import _draws, _sheet, _textures
from .errors import ArgumentError, NeedsLazpyCore, StateError

__all__ = ["Battery", "Voice", "Texture", "Target", "Voices", "Gpu", "Cheats", "Cheat", "set_lid", "lid", "set_battery",
           "battery", "press_power", "set_slider", "set_steps", "cycles"]

if TYPE_CHECKING:
    from ._stems import Stems

Request = Callable[..., Any]
Changed = Callable[[str, tuple], None]

VOICE_COUNT = 24
_ALL_VOICES = (1 << VOICE_COUNT) - 1
_VOICE_ROW = struct.Struct("<40I")
_TEXTURE_ROW = struct.Struct("<16I")
_TARGET_KINDS = (3, 4)                  # colour and depth target; 0..2 are textures
_DEPTH = 4
_SCREEN_LINES = 240                     # a target this wide holds a screen on its side
_READ_MAX = 0x1000_0000                 # the largest memory region (FCRAM): no longer read can lie inside one
_STEPS_MAX = 0x7FFF_FFFF
_PER_HOUR_MAX = 0xFFFF                  # the core's history holds 16 bits an hour

_TEXTURE_FORMATS = dict(enumerate(("RGBA8", "RGB8", "RGB5A1", "RGB565", "RGBA4", "IA8", "RG8", "I8", "A8", "IA4", "I4",
                                   "A4", "ETC1", "ETC1A4")))
_COLOUR_FORMATS = {number: _TEXTURE_FORMATS[number] for number in range(5)}
_DEPTH_FORMATS = {0: "D16", 2: "D24", 3: "D24S8"}


def _integer(name: str, value: Any, low: int, high: int) -> int:
    try:
        number = operator.index(value)
    except TypeError:
        raise ArgumentError(f"{name} must be an integer, not {value!r}") from None
    if not low <= number <= high:
        raise ArgumentError(f"{name} must be {low}..{high}, not {number}")
    return number


def _send(request: Request, changed: Changed, op: str, *args: Any) -> None:
    request(op, *args)
    changed(op, args)


# ---- lid, battery, POWER, slider, steps, cycles ----
@dataclass(frozen=True)
class Battery:
    """What the app is told: ``level`` 0..5, whether it is charging, whether the adapter is in."""

    level: int
    charging: bool
    adapter: bool


def set_lid(request: Request, changed: Changed, is_open: bool) -> None:
    """Close or open the lid; a second close or open does nothing."""
    _send(request, changed, "lid_set", int(bool(is_open)))


def lid(request: Request) -> str:
    """``"open"`` or ``"closed"``."""
    return "open" if request("lid_get") else "closed"


def set_battery(request: Request, changed: Changed, level: Optional[int] = None, *, charging: Optional[bool] = None,
                adapter: Optional[bool] = None) -> None:
    """Set what the app is told about the battery; None leaves that value. ``level`` is 0..5."""
    values = [-1 if value is None else _integer(name, value, 0, high)
              for name, value, high in (("level", level, 5), ("charging", charging, 1), ("adapter", adapter, 1))]
    _send(request, changed, "battery_set", *values)


def battery(request: Request) -> Battery:
    level, charging, adapter = request("battery_get")
    return Battery(level, bool(charging), bool(adapter))


def press_power(request: Request, changed: Changed) -> None:
    """One press of POWER."""
    _send(request, changed, "power_press")


def set_slider(request: Request, changed: Changed, value: Optional[float]) -> Optional[float]:
    """Move the 3D slider to ``value`` (0.0..1.0, kept in whole percents); None goes back to the option's value. Returns
    what is now set: the host has no call that reads it, so the caller keeps this."""
    if value is None:
        percent = -1
    elif isinstance(value, (int, float)) and 0.0 <= value <= 1.0:         # false for NaN too
        percent = round(value * 100)
    else:
        raise ArgumentError(f"the slider is a number 0.0..1.0 or None, not {value!r}")
    _send(request, changed, "slider", percent)
    return None if percent < 0 else percent / 100


def set_steps(request: Request, changed: Changed, total: Optional[int], *, per_hour: Optional[int] = 0) -> None:
    """Set the step counter: ``total`` 0..2147483647 and ``per_hour`` 0..65535 (the core refuses more), the steps of
    each past hour. None or -1 leaves that one to the core."""
    sent_total = -1 if total is None else _integer("total", total, -1, _STEPS_MAX)
    sent_per_hour = -1 if per_hour is None else _integer("per_hour", per_hour, -1, _PER_HOUR_MAX)
    _send(request, changed, "steps", sent_total, sent_per_hour)


def cycles(request: Request) -> int:
    """The guest's CPU cycles so far; 268,111,856 are one second."""
    return int(request("cycles"))


# ---- voices ----
def _signed16(value: int) -> int:
    return value - 0x10000 if value & 0x8000 else value


def _float32(word: int) -> float:
    return struct.unpack("<f", struct.pack("<I", word))[0]


@dataclass(frozen=True)
class Voice:
    """One of the DSP's 24 voices at the end of the last audio frame. ``format`` (0 PCM8, 1 PCM16, 2 ADPCM) and
    ``mono_or_stereo`` are the current buffer's; ``buffer_address`` is physical; ``gains`` is 3 mixes of 4.
    ``adpcm_yn1``, ``adpcm_yn2`` and ``last_buffer_id`` read 0 after a load until the voice decodes again."""

    enabled: bool
    sync_count: int
    format: int
    mono_or_stereo: int
    looping: bool
    gains: Tuple[Tuple[float, ...], ...]
    rate: float
    interpolation: int
    sample_number: int
    buffer_address: int
    buffer_length: int
    buffer_id: int
    queue_length: int
    adpcm_coeffs: Tuple[int, ...]
    adpcm_yn1: int
    adpcm_yn2: int
    last_buffer_id: int


def _voice(words: Tuple[int, ...]) -> Voice:
    gains = tuple(tuple(_float32(word) for word in words[at:at + 4]) for at in (5, 9, 13))
    coeffs = tuple(_signed16(half) for word in words[24:32] for half in (word & 0xFFFF, word >> 16))
    return Voice(bool(words[0]), words[1], words[2], words[3], bool(words[4]), gains, _float32(words[17]), words[18],
                 words[19], words[20], words[21], words[22], words[23], coeffs, _signed16(words[32] & 0xFFFF),
                 _signed16(words[32] >> 16), words[33])


class Voices:
    """Mute, solo and read the voices. Voice ids are 0..23."""

    def __init__(self, request: Request, changed: Changed, stems: Optional[Callable[..., "Stems"]] = None) -> None:
        """``stems`` does the work of :meth:`stems`: it needs the whole emulator, which this module does not know."""
        self._request, self._changed, self._stems = request, changed, stems
        self._muted = 0

    @property
    def muted(self) -> int:
        """The mask this object last set: bit n is voice n. A load or a reset keeps it."""
        return self._muted

    def mute(self, *ids: int) -> None:
        """Mute these voices; none named: all."""
        self._set(self._muted | self._mask(ids))

    def unmute(self, *ids: int) -> None:
        """Unmute these voices; none named: all."""
        self._set(self._muted & ~self._mask(ids))

    def solo(self, voice: int) -> None:
        """Mute every voice but this one."""
        self._set(_ALL_VOICES & ~self._mask((voice,)))

    def table(self) -> Tuple[Voice, ...]:
        """The 24 voices, in id order."""
        return tuple(_voice(words) for words in _VOICE_ROW.iter_unpack(self._request("voice_table")))

    def stems(self, folder: Union[str, Path], frames: int = 600, *, inputs: Iterable[tuple] = (),
              voices: Optional[Iterable[int]] = None) -> "Stems":
        """Write one WAV file per voice into ``folder``: the same ``frames`` frames are run once per voice heard, each
        time from this moment. ``inputs`` are played in every pass, ``voices`` limits the ids. Afterwards the app is
        back at this moment."""
        if self._stems is None:
            raise StateError("these voices belong to no emulator: use emu.voices.stems()")
        return self._stems(folder, frames, inputs=inputs, voices=voices)

    def _mask(self, ids: Tuple[int, ...]) -> int:
        mask = 0
        for voice in ids:
            mask |= 1 << _integer("a voice id", voice, 0, VOICE_COUNT - 1)
        return mask if ids else _ALL_VOICES

    def _set(self, mask: int) -> None:
        _send(self._request, self._changed, "voice_mask", mask)
        self._muted = mask


# ---- textures, targets and physical memory ----
@dataclass(frozen=True)
class Texture:
    """One texture (``kind`` 0 2D, 1 cube face, 2 shadow) that the last listed frame's draws used. ``face`` is 1..6 (+X
    -X +Y -Y +Z -Z) for a cube face, may be set for a shadow, else 0. ``address`` is physical, ``stride`` counts pixels,
    ``format`` is a name, or ``"0x.."`` for an unknown number. ``viewport`` is ``(left, bottom, width, height)``, all 0 for a texture."""

    kind: int
    face: int
    address: int
    width: int
    height: int
    format: str
    levels: int
    stride: int
    uses: int
    flipped: bool
    viewport: Tuple[int, int, int, int]


@dataclass(frozen=True)
class Target(Texture):
    """A render target (``kind`` 3 colour, 4 depth); the fields are a texture's, ``viewport`` the last draw's."""


def _row(words: Tuple[int, ...]) -> Texture:
    kind, face, address, width, height, number, levels, stride, uses, flags, corner, size = words[:12]
    names = _DEPTH_FORMATS if kind == 4 else _COLOUR_FORMATS if kind == 3 else _TEXTURE_FORMATS
    cls = Target if kind in _TARGET_KINDS else Texture
    viewport = (corner & 0xFFFF, corner >> 16, size & 0xFFFF, size >> 16)
    return cls(kind, face, address, width, height, names.get(number, f"0x{number:02x}"), levels, stride, uses,
               bool(flags & 1), viewport)


class Gpu:
    """The textures and targets of a frame, and guest memory by physical address."""

    def __init__(self, request: Request, changed: Changed) -> None:
        self._request, self._changed = request, changed

    def watch(self, on: bool = True, draws: bool = False, pixels: bool = False) -> None:
        """Start or stop listing what each frame's draws use. ``draws=True`` also keeps the list of the draws
        themselves (:meth:`draws`; core lazpy.7); ``watch(False)`` stops both. ``pixels=True`` keeps that list and counts
        the pixels of every draw too (:meth:`load`; core lazpy.14), which costs time on this computer."""
        draws = draws or pixels
        if draws:                           # first: a core that cannot do it changes nothing
            _send(self._request, self._changed, "draw_watch", (3 if pixels else 1) if on else 0)
        _send(self._request, self._changed, "tex_watch", int(bool(on)))
        if not on and not draws:
            try:
                _send(self._request, self._changed, "draw_watch", 0)
            except NeedsLazpyCore:          # an older core has no draw list to stop
                pass

    def draws(self) -> _draws.Draws:
        """What the last frame drew, filled and copied, in order; needs ``watch(draws=True)`` before that frame. A
        frame that draws nothing (an app at 30 frames a second) gives an empty list: run one more frame. StateError
        inside an open frame."""
        data, dropped = self._request("draw_list")
        return _draws.rows(data, dropped, _TEXTURE_FORMATS, _COLOUR_FORMATS)

    def load(self) -> _draws.GpuLoad:
        """The command words and, with ``watch(pixels=True)``, the pixels of the last frame; needs ``watch(draws=True)``
        before that frame (core lazpy.14)."""
        return _draws.load(self._request("gpu_load"))

    def textures(self) -> Tuple[Texture, ...]:
        """The textures of the list, in the order of their first use."""
        return tuple(row for row in self._list()[0] if not isinstance(row, Target))

    def targets(self) -> Tuple[Target, ...]:
        """The colour and depth targets of the list, in the order of their first use."""
        return tuple(row for row in self._list()[0] if isinstance(row, Target))

    def read(self, address: int, size: int) -> bytes:
        """``size`` bytes (1 to 256 MiB) at the physical ``address``, as memory is now. Raises ``ArgumentError`` when
        the range is not inside one memory region."""
        address = _integer("address", address, 0, 0xFFFF_FFFF)
        size = _integer("size", size, 1, min(_READ_MAX, (1 << 32) - address))
        return self._request("read_phys", address, size)

    def picture(self, row: Texture) -> _sheet.Picture:
        """The texture or target as a picture, from memory as it is now. A target 240 wide holds a screen on its side
        and is turned upright."""
        rgba = _textures.decode(self._bytes(row), row.width, row.height, row.stride, row.format, row.kind)
        if row.kind in _TARGET_KINDS and row.width == _SCREEN_LINES:
            return _sheet.Picture(row.height, row.width, _textures.upright(row.width, row.height, rgba, 4))
        return _sheet.Picture(row.width, row.height, rgba)

    def save_textures(self, path: Union[str, Path], *, limit: int = 256, alpha: bool = False) -> _sheet.Sheet:
        """Write one PNG with up to ``limit`` textures of the list, each with a label. A texture that cannot be drawn
        is named in ``skipped``. ``alpha`` keeps the transparency. Raises ``StateError`` when the list is empty."""
        rows, dropped = self._list()
        return _sheet.draw([row for row in rows if not isinstance(row, Target)], self.read, path, limit=limit,
                           alpha=alpha, dropped=dropped)

    def depth_image(self, target: Optional[Target] = None, *, turn: Optional[bool] = None) -> _sheet.DepthImage:
        """The raw values of a depth target; without one, of the depth target most draws used. ``turn`` turns it
        upright, by default when it is 240 wide. Raises ``StateError`` when the list has no depth target."""
        if target is None:
            depths = [row for row in self.targets() if row.kind == _DEPTH]
            if not depths:
                raise StateError("no depth target was used in the last frame that drew")
            target = max(depths, key=lambda row: row.uses)         # the first one when equal
        if target.kind != _DEPTH:
            raise ArgumentError("depth_image() needs a depth target (kind 4)")
        width, height = target.width, target.height
        values = _textures.depth_values(self._bytes(target), width, height, target.stride, target.format)
        if turn is None:
            turn = width == _SCREEN_LINES
        if turn:
            values = _textures.upright(width, height, values, 4)
            width, height = height, width
        return _sheet.DepthImage(width, height, _textures.bits_of(target.format), values)

    def _bytes(self, row: Texture) -> bytes:
        return self.read(row.address, _textures.size_of(row.width, row.height, row.stride, row.format, row.kind))

    def _list(self) -> Tuple[List[Texture], int]:
        """``(rows, dropped)``: every row, and the count of uses the core had no room for."""
        data, dropped = self._request("tex_list")
        return [_row(words) for words in _TEXTURE_ROW.iter_unpack(data)], dropped


# ---- cheats ----
class Cheat:
    """One loaded cheat: ``index``, ``name`` and its switch ``enabled``. The cheat file is never written."""

    def __init__(self, request: Request, changed: Changed, index: int, name: str) -> None:
        self._request, self._changed = request, changed
        self.index, self.name = index, name

    @property
    def enabled(self) -> bool:
        return bool(self._request("cheat_get", self.index)[1])

    @enabled.setter
    def enabled(self, value: bool) -> None:
        _send(self._request, self._changed, "cheat_set", self.index, _integer("enabled", value, 0, 1))

    def __repr__(self) -> str:
        return f"Cheat({self.index}, {self.name!r})"


class Cheats:
    """The loaded cheats: iterating gives their names, ``[name or index]`` gives a :class:`Cheat`."""

    def __init__(self, request: Request, changed: Changed) -> None:
        self._request, self._changed = request, changed

    def __len__(self) -> int:
        return int(self._request("cheat_count"))

    def __iter__(self) -> Iterator[str]:
        for index in range(len(self)):
            yield self._name(index)

    def __getitem__(self, key: Union[str, int]) -> Cheat:
        """A name takes the first cheat of that name (``KeyError`` when none has it); an int is an index from 0
        (``IndexError`` outside the list)."""
        count = len(self)
        if isinstance(key, str):
            for index in range(count):
                if self._name(index) == key:
                    return Cheat(self._request, self._changed, index, key)
            raise KeyError(key)
        index = operator.index(key)
        if not 0 <= index < count:
            raise IndexError(f"cheat {index}: there are {count}")
        return Cheat(self._request, self._changed, index, self._name(index))

    def __repr__(self) -> str:
        return f"Cheats({list(self)!r})"

    def _name(self, index: int) -> str:
        return self._request("cheat_get", index)[0].decode("utf-8", "replace")
