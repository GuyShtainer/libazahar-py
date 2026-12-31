"""``emu.hot``: the ticks each function of the app used, by thread and core (docs/USING.md 22).

The core counts every tick of every translated block; this module names the blocks. The ticks are the emulator's:
they are not the time of a console.
"""
from __future__ import annotations

import contextlib
import json
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Any, Dict, Iterator, List, Optional, Sequence, Tuple, Union

from . import _abi, _paths
from ._client import Wait
from ._pace import TICKS_PER_FRAME
from .errors import ArgumentError

if TYPE_CHECKING:
    from .emulator import Emulator

__all__ = ["Hot", "Spot"]

FORMAT = 1                                  # of the saved file
OUTSIDE = "(outside)"                       # a block in no function of the ELF
OVERFLOW = "(did not fit)"                  # more blocks than the core has columns for
_OVERFLOW_BLOCK = 0xFFFFFFFF
NOT_BOOKED = "(not booked)"                 # ticks of no function: the system calls' own time
NOT_CONSOLE_TIME = "this is emulated time, not console time"

PathLike = Union[str, "Path"]


@dataclass(frozen=True)
class Spot:
    """One function on one core and thread: all its ticks, and the ticks of one frame and their share of it.
    The row ``(not booked)`` is of no function, core or thread: its ``core`` and ``thread`` are -1."""

    function: str
    core: int
    thread: int
    ticks: int
    ticks_a_frame: float
    share: float


def spots(rows: Sequence[Tuple[int, int, int, int]], frames: int, name_of: Any,
          total: int = 0) -> List[Spot]:
    """The core's ``(block, thread, core, ticks)`` rows as one :class:`Spot` per function, core and thread, most
    ticks first. ``name_of`` gives the function of a block's address, or None. When ``total``, all the ticks the
    core counted, is more than the rows hold, a last Spot ``(not booked)`` has the rest."""
    sums: Dict[Tuple[str, int, int], int] = {}
    for block, thread, core, ticks in rows:
        name = OVERFLOW if block == _OVERFLOW_BLOCK else name_of(block) or OUTSIDE
        key = (name, core, thread)
        sums[key] = sums.get(key, 0) + ticks
    per = 1 / frames if frames else 0.0
    found = [Spot(name, core, thread, ticks, ticks * per, ticks * per / TICKS_PER_FRAME)
             for (name, core, thread), ticks in sums.items()]
    found.sort(key=lambda spot: (-spot.ticks, spot.function, spot.core, spot.thread))
    rest = total - sum(sums.values())
    if rest > 0:
        found.append(Spot(NOT_BOOKED, -1, -1, rest, rest * per, rest * per / TICKS_PER_FRAME))
    return found


def table_text(found: Sequence[Spot]) -> str:
    """The table as text, with the line that says what the ticks are."""
    width = max([16, *(len(spot.function) for spot in found)])
    lines = [f"{'function':<{width}}  ticks a frame   share   core  thread"]
    lines += [f"{spot.function:<{width}}  {round(spot.ticks_a_frame):>13,}  {spot.share * 100:>5.1f} %"
              f"  {'-' if spot.core < 0 else spot.core:>5}  {'-' if spot.thread < 0 else spot.thread:>6}"
              for spot in found]
    lines.append(NOT_CONSOLE_TIME)
    return "\n".join(lines)


class Hot:
    """``emu.hot``. Needs ``elf=``, the CPU JIT and core lazpy.15. StateError in a Wireless link; allowed inside a
    callback."""

    def __init__(self, emu: "Emulator") -> None:
        self._emu = emu

    def start(self) -> None:
        """Forget what was counted and count from here on. A state load or a reset keeps the counts."""
        emu = self._emu
        self._code()                                        # no ELF: refused before the core is told
        changed = emu._part_of_controls()
        emu._control("hot", _abi.AZH_HOT_START)             # first: a core that cannot do it refuses here
        emu._control("hot_own", _abi.AZH_HOT_CLEAR)         # unrecorded: a replay must not forget the counts
        emu._used_hot = emu._hot_on = True
        emu._hot_frames = 0
        changed("hot", (_abi.AZH_HOT_START,))

    def stop(self) -> None:
        """Stop counting; what was counted stays."""
        emu = self._emu
        changed = emu._part_of_controls()
        emu._control("hot", _abi.AZH_HOT_STOP)
        emu._used_hot, emu._hot_on = True, False
        changed("hot", (_abi.AZH_HOT_STOP,))

    def spots(self) -> List[Spot]:
        """Every function, core and thread that used a tick, most ticks first."""
        rows, total = self._emu._control_alone("hot_read")[:2]
        return spots(rows, self._emu._hot_frames, self._name_of(), total)

    @property
    def frames(self) -> int:
        """The frames run while counting; frames run again by ``back()`` or ``past`` are not."""
        return self._emu._hot_frames

    def table(self, rows: Optional[int] = None) -> str:
        """The first ``rows`` lines (all with None) as text."""
        if rows is not None and rows < 0:
            raise ArgumentError(f"rows must be 0 or more, got {rows}")
        return table_text(self.spots()[:rows])

    def saved(self) -> Dict[str, Any]:
        """What :meth:`save` writes."""
        emu = self._emu
        return {"format": FORMAT, "note": NOT_CONSOLE_TIME, "times": list(emu._times), "model": emu.model,
                "clock": 804 if emu._speedup else 268, "frames": emu._hot_frames,
                "rows": [{"function": spot.function, "core": spot.core, "thread": spot.thread, "ticks": spot.ticks}
                         for spot in self.spots()]}

    def save(self, path: PathLike) -> None:
        """Write the counts as JSON, whole or not at all."""
        _paths.write_whole(Path(path), json.dumps(self.saved(), indent=1).encode("utf-8"))

    def _code(self) -> Any:
        code = self._emu._code_map()
        if code is None:
            raise ArgumentError("hot: no ELF given (Emulator(elf=...))")
        return code

    def _name_of(self) -> Any:
        code = self._code()

        def name_of(address: int) -> Optional[str]:
            function = code.function_at(address)
            return None if function is None else function.name
        return name_of


def hold(emu: "Emulator", held: bool) -> None:
    """Hold (or resume) the counting, around frames that are run again. After resuming, the on switch is read back:
    going back may have crossed a start or a stop."""
    client = emu._client
    if not emu._used_hot or client.closed or client.reply_pending:
        return
    wait = Wait(total=emu.timeout)
    client.request("hot_own", (_abi.AZH_HOT_HOLD if held else _abi.AZH_HOT_RESUME,), wait)
    emu._hot_held = held
    if not held:
        emu._hot_on = client.request("hot_read", (), wait)[1][2]


@contextlib.contextmanager
def held(emu: "Emulator") -> Iterator[None]:
    """:func:`hold` for the block, resumed also when it fails."""
    hold(emu, True)
    try:
        yield
    finally:
        hold(emu, False)
