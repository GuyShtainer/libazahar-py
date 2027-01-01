"""Result types returned by the Emulator."""
from __future__ import annotations

from dataclasses import dataclass, field
import struct
from pathlib import Path
from typing import TYPE_CHECKING, Any, Dict, Optional, Tuple

if TYPE_CHECKING:
    from ._sound import SoundResult

__all__ = ["Picture", "Shot", "WatchRow", "MemoryFault", "StopInfo", "Registers", "RunResult", "SaveInfo", "Stats", "ThreadInfo",
           "MicInfo"]


@dataclass(frozen=True)
class Shot:
    """Paths of the PNGs of one shot frame. ``frame`` is the batch frame (the key in ``RunResult.shots``);
    ``frame_total`` is the frame counted since boot, the number in the file names. ``top`` is the left eye under
    ``stereo=True``, where ``right`` is the right eye's PNG; otherwise ``right`` is None."""

    frame: int
    top: Path
    bottom: Path
    frame_total: int
    right: Optional[Path] = None


@dataclass(frozen=True)
class WatchRow:
    """One row of a batch's watch list: the absolute frame it was read after, the row status (0, or an AZH_E_* code of
    the first entry that failed), and one ``bytes`` per watch entry in list order (a failed entry reads as zeros).
    The guest may be part-way into a frame when a row is read, so a multi-field record can be torn."""

    frame: int
    status: int
    data: Tuple[bytes, ...]

    def u32(self, entry: int, word: int = 0) -> int:
        """The little-endian u32 at ``word`` of watch entry ``entry``."""
        return int(struct.unpack_from("<I", self.data[entry], 4 * word)[0])


@dataclass(frozen=True)
class MemoryFault:
    """The first unmapped CPU load or store of a ``stop_on_fault`` batch (core lazpy.3). ``addr`` is the guest virtual
    address; ``pc`` is approximate: the JIT block's PC when the access ran, not always the faulting instruction's;
    ``kind`` is ``"load"`` or ``"store"``; ``size`` the access width in bytes; ``frame`` the frames since boot of the
    frame that made the access (``WatchRow.frame``'s numbering); ``count`` the unmapped accesses seen in the batch up to
    the stop (at least 1). The access itself behaved as stock: a load read 0, a store was dropped."""

    addr: int
    pc: int
    kind: str
    size: int
    frame: int
    count: int


@dataclass(frozen=True)
class StopInfo:
    """Where a debug stop (breakpoint, watchpoint, call stop, thread switch, or the end of ``step()``) ended. ``reason`` is
    ``"breakpoint"``, ``"watchpoint"``, ``"call"``, ``"thread_switch"``, or ``"frames"`` when all the steps of a ``step()``
    ran. ``addr`` is the breakpoint address or the watched address that was touched, for ``"call"`` the number of the
    system call (the call is not made yet); ``value`` and ``size`` are the value and width of a watch access (``value``
    of a ``"call"`` stop: the first word of the request); ``pc`` is the program counter of the stopped thread; ``pc_exact`` is True when ``pc`` is the
    accessing instruction itself (a watch stop on an ``Emulator(exact_watch=True)``; otherwise the stop lands after the
    access); ``tid`` is the stopped guest thread. There is no read/write kind field: the core does not export one."""

    reason: str
    addr: int
    value: int
    size: int
    pc: int
    pc_exact: bool
    tid: int


@dataclass(frozen=True)
class Change:
    """What ``emu.past.changed()`` found. ``by``: "store" (the app's code wrote it in ``frame``), "unseen" (it changed
    in ``frame`` with no write by the app's code at that address), "script" (your own write after ``frame``) or "none"
    (not changed since ``frame``). ``old`` and ``new`` are the bytes before and at the end of ``frame``. ``sure`` is True
    only for one write in the frame, seen at the instruction itself, whose value is the value now; ``hits`` is the
    number of writes in the frame. ``pc``, ``function``, ``thread`` and ``stack`` are of the last write."""

    frame: int
    addr: int
    old: Optional[bytes]
    new: Optional[bytes]
    by: str
    sure: bool
    hits: int
    pc: Optional[int] = None
    function: Optional[str] = None
    thread: Optional[int] = None
    stack: tuple = ()
    note: str = ""


@dataclass(frozen=True)
class PastFault:
    """What ``emu.past.fault()`` found: the first access to memory that is not there. ``pc`` is the start of the block
    of code that made it, not the instruction, when ``pc_exact`` is False."""

    frame: int
    addr: int
    kind: str
    size: int
    pc: int
    function: Optional[str] = None
    pc_exact: bool = False
    note: str = ""                          # set when ``go=True`` did not move the guest


@dataclass(frozen=True)
class Place:
    """Where ``emu.past`` came to going backwards. ``reason`` is "breakpoint", "watchpoint", "step" or "history_start".
    The guest stands (or, for ``last(go=False)``, would stand) before the instruction at ``pc``, so ``value``, the
    watched bytes at ``addr``, is what they held before that instruction."""

    frame: int
    reason: str
    pc: Optional[int]
    function: Optional[str]
    thread: Optional[int]
    addr: Optional[int] = None
    value: Optional[bytes] = None
    stack: Optional[Tuple[Any, ...]] = None
    note: Optional[str] = None


@dataclass(frozen=True)
class Registers:
    """The registers of one guest thread (``Emulator.regs``): ``r`` is r0-r15 (16 ints, ``r[15]`` is the pc), ``cpsr``,
    ``fpscr``, ``fpexc`` and ``vfp`` (64 ints, the VFP words). ``tid`` is the thread the core read (its word 83); with an older
    core it is the stop's thread or core 0's current one, None only when neither exists. The ``set_reg`` index is the core's order: 0-15 r0-r15, 16
    cpsr, 17-80 the 64 VFP words, 81 fpscr, 82 fpexc."""

    r: Tuple[int, ...]
    cpsr: int
    fpscr: int
    fpexc: int
    vfp: Tuple[int, ...]
    tid: Optional[int] = None

    @property
    def pc(self) -> int:
        """The program counter, ``r[15]``."""
        return self.r[15]


@dataclass(frozen=True)
class AppEvent:
    """One thing the program did (core lazpy.10). ``frame`` counts from boot (1-based); ``kind`` is ``"start"``,
    ``"end"``, ``"jump"``, ``"suspend"``, ``"resume"`` or ``"crash"``; ``title_id`` and ``name`` are the program's.
    ``detail`` says more (for a jump to a title that is not there: ``"not found, same title again"``). ``pc``, ``lr``
    and ``tid`` belong to a crash; 0, 0 and -1 when unknown."""

    frame: int
    kind: str
    title_id: int
    name: str = ""
    detail: str = ""
    pc: int = 0
    lr: int = 0
    tid: int = -1


@dataclass(frozen=True)
class Running:
    """What runs now (:attr:`~libazahar.Emulator.running`). ``state`` is ``"running"``, ``"suspended"`` (held by HOME),
    ``"ended"`` or ``"crashed"``; ``file`` is the booted app or the ``installed=`` file of this title, else None."""

    title_id: int
    name: str
    file: Optional[Path]
    state: str


@dataclass(frozen=True)
class Crash:
    """The crash a batch ended on, the fields :class:`~libazahar.GuestError` has: a None is unknown."""

    exception: str
    pc: Optional[int] = None
    lr: Optional[int] = None
    thread: Optional[int] = None
    where: Optional[str] = None             # function + offset, when the ELF's symbols are loaded


@dataclass(frozen=True)
class RunResult:
    """What one batch did. ``frames`` counts the frame that triggered a stop; ``first_frame`` and ``last_frame`` are
    absolute (1-based since boot); ``shots`` maps a batch frame to its Shot. ``audio`` and ``audio_rate`` are filled
    only by ``run(..., audio=True)``: ``audio`` is the batch's int16 stereo samples (a numpy array of shape
    ``(n, 2)`` when numpy is present, else an ``array.array('h')`` of interleaved left, right values) and
    ``audio_rate`` the core's rate in Hz; otherwise ``None`` and 0. ``fault`` is a MemoryFault when a ``stop_on_fault``
    batch stopped on one (``stopped_by == "fault"``), else ``None``. ``stop`` is a StopInfo when the batch ended on a breakpoint, a watchpoint or a thread switch
    (``stopped_by`` is then ``"breakpoint"``, ``"watchpoint"``, ``"call"`` or ``"thread_switch"``), else ``None``; the guest is
    stopped there until the next ``run()`` or ``step()``. ``frame_open`` is 1 when the batch ended inside frame
    ``frames + 1`` (a debug stop): that frame is not counted, but the guest already has its inputs, and the next ``run()``
    finishes it as its frame 1. It is 0 when the batch ended between two frames.

    ``events`` are the AppEvent rows of the batch (core lazpy.10; else empty). With ``Emulator(after_end="stay")`` the
    batch ends with ``stopped_by`` ``"app_ended"`` or ``"app_crashed"`` at the frame of the end; ``crash`` then holds what
    is known of a crash.

    ``stopped_by`` ``"keyboard"``: the app refused the answer a keyboard script gave it; ``message`` says why, and
    ``run()`` raises it as KeyboardError with this result in ``error.result``.

    A run with callbacks can also end with ``stopped_by`` ``"callback"`` (a callback asked for it), ``"closed"`` (a
    callback closed the Emulator) or ``"interrupt"`` (a GDB client pressed Ctrl-C)."""

    frames: int
    stopped_by: str
    first_frame: int
    last_frame: int
    frame_total: int
    vblanks: int
    wall_s: float
    message: str = ""
    shots: Dict[int, Shot] = field(default_factory=dict)
    watch: Tuple[WatchRow, ...] = ()
    audio: Any = field(default=None, compare=False, repr=False)     # an array: left out of ==, hash and repr
    audio_rate: int = 0
    fault: Optional[MemoryFault] = None                     # set only when ``stop_on_fault`` saw an unmapped access
    stop: Optional[StopInfo] = None                         # set on a breakpoint, watchpoint or thread-switch stop
    frame_open: int = 0                                     # 1: the batch ended inside frame ``frames + 1``
    events: Tuple[AppEvent, ...] = ()
    crash: Optional[Crash] = None

    def sound(self) -> "SoundResult":
        """Silence, clipping and gaps of this batch's samples, as :func:`libazahar.sound_of` (docs/USING.md); nothing
        is judged until ``check()``. ArgumentError for a run without ``audio=True``."""
        from ._sound import sound_of
        return sound_of(self)


@dataclass(frozen=True)
class Picture:
    """Both screens as :meth:`~libazahar.Emulator.picture` found them: copies, (240, 400, 4) and (240, 320, 4) arrays
    or bytes without numpy. ``right`` is the right eye with ``stereo=True``, else None; ``frame`` is ``frame_total``;
    ``top_changed`` and ``bottom_changed`` compare with the previous ``picture()``."""

    top: Any
    bottom: Any
    right: Any
    frame: int
    top_changed: bool
    bottom_changed: bool


@dataclass(frozen=True)
class SaveInfo:
    """A saved state: ``k`` guest VBlanks the save's drain ran; a state at frame N is at N + k."""

    path: Path
    k: int
    frame_total: int
    thumbnail: Optional[Path] = None        # <path>.png when save_state(thumbnail=True) wrote it


@dataclass(frozen=True)
class Stats:
    """The host's counters (azh_stats)."""

    frames: int
    wall_s: float
    user_s: float
    sys_s: float
    peak_rss: int
    core_name: str
    core_version: str
    is_lazpy_core: bool


@dataclass(frozen=True)
class ThreadInfo:
    """One guest thread from ``Emulator.threads()`` (core lazpy.2). ``status`` is Azahar's ThreadStatus number and
    ``status_name`` its name; ``is_current`` marks the thread a core was running (its registers come from the live
    CPU, every other thread's from its saved context); ``pid`` is 0xFFFFFFFF for a thread with no owner process.
    Bit 5 of ``cpsr`` is the Thumb bit."""

    tid: int
    pid: int
    status: int
    status_name: str
    core: int
    priority: int
    is_current: bool
    pc: int
    lr: int
    sp: int
    cpsr: int


@dataclass(frozen=True)
class MicInfo:
    """The microphone feed's counters (``Emulator.mic_info``): ``delivered`` samples handed to the core since the feed
    last restarted at sample 0, ``due`` samples available by frame count (the host's pacing, 802.257 per frame), ``state``
    1 while the guest samples and 0 otherwise, and ``bytes`` the live allocated feed size (0 with no feed)."""

    delivered: int
    due: int
    state: int
    bytes: int
