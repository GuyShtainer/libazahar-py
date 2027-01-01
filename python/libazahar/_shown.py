"""``emu.count_pictures()``: how many new pictures each screen showed, counted in the host (docs/USING.md 9).

Nothing is copied to Python and no frame is asked for: the host looks at each frame as it ends."""
from __future__ import annotations

from typing import TYPE_CHECKING, Any, Optional, Tuple

from . import _abi, _split
from .errors import StateError

if TYPE_CHECKING:
    from .emulator import Emulator

__all__ = ["PictureCount", "start"]


class PictureCount:
    """One count, from :meth:`Emulator.count_pictures` to :meth:`stop` (or the end of the ``with`` block).

    A comparison is one frame looked at beside the frame before it; a state load or ``back()`` starts the row over
    (``cuts``) and keeps the numbers. Right-eye pictures are not looked at. The numbers stay readable after
    :meth:`stop`."""

    def __init__(self, emu: "Emulator") -> None:
        self._emu = emu
        self._kept: Optional[Tuple[int, ...]] = None

    def _read(self) -> Tuple[int, ...]:
        """(compared, new top, new bottom, still top, its first frame, still bottom, its first frame, on, cuts)."""
        if self._kept is not None:
            return self._kept
        emu = self._emu
        if not emu.closed and emu._counting is not self:
            raise emu._client.annotate(StateError("this count ended: the emulator was booted again, or stop() failed"))
        return tuple(emu._control_alone("pictures_read"))

    @property
    def frames(self) -> int:
        """The comparisons: what :attr:`top` and :attr:`bottom` are out of."""
        return self._read()[0]

    @property
    def top(self) -> int:
        """In how many comparisons the top screen was new."""
        return self._read()[1]

    @property
    def bottom(self) -> int:
        """In how many comparisons the bottom screen was new."""
        return self._read()[2]

    @property
    def longest_top(self) -> Tuple[int, int]:
        """The longest stretch in which the top screen stayed the same: ``(frames, first frame)``, both 0 for none."""
        row = self._read()
        return row[3], row[4]

    @property
    def longest_bottom(self) -> Tuple[int, int]:
        """:attr:`longest_top` of the bottom screen."""
        row = self._read()
        return row[5], row[6]

    @property
    def cuts(self) -> int:
        """How often the row of frames was broken: a state load, ``back()``, a reset."""
        return self._read()[8]

    def stop(self) -> None:
        """Stop counting. A second call does nothing, as does one after the emulator closed or was booted again. When the
        host fails the count is over all the same: a new one can start."""
        emu = self._emu
        if self._kept is not None or emu._counting is not self or emu._client.closed or emu._client.reply_pending:
            return
        try:
            emu._control_alone("pictures", _abi.AZH_PICTURES_STOP)
            self._kept = tuple(emu._control_alone("pictures_read"))
        finally:
            emu._counting = None

    def __enter__(self) -> "PictureCount":
        return self

    def __exit__(self, *exc: Any) -> None:
        self.stop()


def start(emu: "Emulator") -> PictureCount:
    """:meth:`Emulator.count_pictures`."""
    from ._record import check_resolution           # _record imports the emulator class; here there is one
    emu._live()
    if emu._in_group:
        raise emu._client.annotate(StateError("this copy is in a Wireless group: pictures cannot be counted, call "
                                              "link.close() first"))
    _split.refuse_in_callback(emu, "count_pictures")
    check_resolution(getattr(emu, "_option_pairs", ()), "count_pictures")
    if emu._counting is not None:
        raise emu._client.annotate(StateError("a picture count runs already: call its stop() first"))
    emu._control("pictures", _abi.AZH_PICTURES_START)
    emu._counting = PictureCount(emu)
    return emu._counting
