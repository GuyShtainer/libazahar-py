"""``Wireless``: local wireless between copies of the emulator, with no internet socket (docs/plans/phase-16-b.md 3).

    with Wireless.open(app, [dir_a, dir_b], each=[{"sd_seed": host_sd}, {"sd_seed": join_sd}]) as link:
        a, b = link.copies
        r = link.run(600, inputs={a: [(10, Buttons.A)], b: [(200, Buttons.A)]}, shots={a: [600]})
        r.frames, r.stopped_by, r.stopped, r.packets, r.shots[a][600]

One step runs ``step`` frames of every copy at the same time, each in its own worker, and waits for all of them. Then the
packets of the step are put in one fixed order and handed over at the start of the next step, so equal runs carry equal
packets whichever copy was faster.
"""
from __future__ import annotations

import re
from concurrent.futures import Future, ThreadPoolExecutor
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Any, Dict, Iterable, List, Mapping, Optional, Sequence, Set, Tuple, Union

from . import _abi, _slots
from . import _net_router as router
from ._client import Wait
from .emulator import MAX_FRAMES, Emulator, _Group, _index, _seconds
from .errors import ArgumentError, HostError, LibAzaharError, NeedsLazpyCore, StateError
from .inputs import Item, fold, held_after
from .results import AppEvent, Crash, Shot

__all__ = ["Wireless", "WirelessResult"]

MIN_COPIES = 2
MAX_STEP = 30
ALL_FRAMES = _abi.STOP_NAMES[_abi.AZH_STOP_FRAMES]
GUEST_EXITED = "guest_exited"
_TOO_MUCH_IN_FRAME = re.compile(r"wireless: sent more than 512 packets or 1 MiB in frame (\d+)")
_TOO_MUCH_IN_BATCH = re.compile(r"wireless: more than 8 MiB in one batch by frame (\d+)")

Inputs = Mapping[Emulator, Iterable[Tuple[int, Item]]]
Shots = Mapping[Emulator, Iterable[int]]


@dataclass(frozen=True)
class WirelessResult:
    """What one ``Wireless.run`` did.

    ``frames`` counts whole steps only. ``stopped_by`` is ``"frames"`` when all of them ran, else the reason of the copy whose
    index is ``stopped`` (``"breakpoint"``, ``"watchpoint"``, ``"guest_exited"``, or with ``after_end="stay"``
    ``"app_ended"`` or ``"app_crashed"``; the lowest index when two stopped). ``crash`` is that copy's crash, if any, and
    ``events[copy]`` what happened to each copy's program in this call, as in ``RunResult.events``.
    ``packets`` is every packet handed over in this call, in delivery order: ``(frame, copy, packet bytes)``, the frame
    counted in this call and ``copy`` the sender's index. ``shots[copy][frame]`` is the Shot of a frame of this call."""

    frames: int
    stopped_by: str
    stopped: Optional[int]
    packets: Tuple[Tuple[int, int, bytes], ...] = field(repr=False)
    shots: Dict[Emulator, Dict[int, Shot]]
    events: Dict[Emulator, Tuple[AppEvent, ...]] = field(default_factory=dict)
    crash: Optional[Crash] = None


@dataclass
class _Copy:
    """One copy of the link and what it still has to do in the step that is running.

    Frames here are counted in the step, from 1. ``start`` is the copy's ``frame_total`` at the step's first frame, so what a
    debug step ran by hand counts too. ``fed`` is the last frame whose inputs the guest already has."""

    emu: Emulator
    index: int
    start: int
    fed: int = 0
    inputs: Dict[int, List[Item]] = field(default_factory=dict)
    shots: List[int] = field(default_factory=list)
    sent: List[router.Packet] = field(default_factory=list)
    inbox: bytes = b""

    @property
    def done(self) -> int:
        """Finished frames of the step."""
        return self.emu.frame_total - self.start

    @property
    def name(self) -> str:
        return f"copy {self.index} ({self.emu.workdir.name})"

    def begin(self, inputs: Dict[int, List[Item]], shots: List[int]) -> None:
        """A new step, its packets from the others already in ``inbox``."""
        self.fed, self.inputs, self.shots, self.sent = 0, inputs, shots, []


@dataclass(frozen=True)
class _Part:
    """What one batch of one copy gave: how it ended, its shots by frame of the step, its events and its crash."""

    stopped_by: str
    shots: Dict[int, Shot]
    events: Tuple[AppEvent, ...] = ()
    crash: Optional[Crash] = None


def _run_part(copy: _Copy, length: int, wait: Wait) -> _Part:
    """Run what is left of a step of ``length`` frames on one copy (in that copy's thread)."""
    emu, done, frame_open = copy.emu, copy.done, copy.emu._frame_is_open()
    # A frame that a debug step entered did not get its inputs: they go in late, at the first frame of this batch.
    pairs = [(max(frame - done, 1), item) for frame in sorted(copy.inputs) if frame > copy.fed for item in copy.inputs[frame]]
    batch, shot_frames = emu._build_batch(length - done, [frame - done for frame in copy.shots if frame > done],
                                          None, None, 30, False, None, None)
    held, before = emu._held, emu.frame_total
    records, _ = fold(pairs, length - done, held, emu._home)
    packets = b"" if frame_open else copy.inbox         # the host takes no packet inside a frame: they wait for the next batch
    emu._drop_domains()
    stopped, emu._stop = emu._stop, None
    try:
        kind, payload = emu._client.request("net_run", (records.tobytes(), bytes(batch), packets), wait, frame_before=before)
    except HostError as exc:
        _raise_limit(exc, copy, done, records, held)
        raise
    except (StateError, ArgumentError, NeedsLazpyCore) as exc:
        emu._after_refusal(str(exc), records, held, stopped)        # nothing ran
        raise
    if kind == "exited":
        emu._held = held_after(records, payload["frames"], held)
        emu.close()
        return _Part(GUEST_EXITED, {})
    raw, sent = payload
    raw_result = _abi.Result.from_buffer_copy(raw)
    result = emu._result(raw_result, shot_frames, before)
    emu._count_frames(result.frames)
    emu._held = held_after(records, result.frames + result.frame_open, held)
    copy.fed = max(copy.fed, done + result.frames + result.frame_open)
    if not frame_open:
        copy.inbox = b""
    known = len(copy.sent)
    copy.sent += [replace(packet, frame=done + packet.frame, order=known + packet.order)
                  for packet in router.parse(copy.index, sent)]
    events = emu._take_events() if raw_result.app_events > 0 else ()
    if result.stopped_by in ("guest_error", "app_crashed"):
        emu._crashed = True
    if result.stopped_by == "guest_error":
        raise emu._guest_error(replace(result, events=events))
    if result.stopped_by == GUEST_EXITED:
        emu._close(min(emu.timeout, 5.0))
    return _Part(result.stopped_by, {done + frame: shot for frame, shot in result.shots.items()}, events,
                 result.crash)


class _SendLimit(Exception):
    """Internal: a copy sent more than the host keeps; ``frame`` is counted in the step."""

    def __init__(self, text: str, frame: int) -> None:
        super().__init__(text)
        self.text = text
        self.frame = frame


def _raise_limit(exc: HostError, copy: _Copy, done: int, records: Any, held: Any) -> None:
    """A _SendLimit when ``exc`` is one of the host's two send limits; the frames before it ran, so the held state follows."""
    text = str(exc.args[0]) if exc.args else ""
    for pattern, what in ((_TOO_MUCH_IN_FRAME, "512 packets or 1 MiB in frame"), (_TOO_MUCH_IN_BATCH, "8 MiB in one step by frame")):
        match = pattern.search(text)
        if match:
            frame = int(match.group(1))
            copy.emu._held = held_after(records, frame, held)
            raise _SendLimit(f"wireless: copy {copy.index} sent more than {what}", done + frame) from exc


def _check_step(step: object) -> int:
    text = f"step must be an integer 1..{MAX_STEP}"
    number = _index(step, text)
    if not 1 <= number <= MAX_STEP:
        raise ArgumentError(text)
    return number


def _check_count(count: int, what: str) -> None:
    if not MIN_COPIES <= count <= router.MAX_COPIES:
        raise ArgumentError(f"a link has {MIN_COPIES} to {router.MAX_COPIES} {what}, not {count}")


def _check_copies(copies: Sequence[Emulator]) -> None:
    """The argument rules of a join (plan 3.2), each error naming the copy."""
    _check_count(len(copies), "copies")
    for index, emu in enumerate(copies):
        if not isinstance(emu, Emulator):
            raise ArgumentError(f"copy {index} is not an Emulator")
        for other in range(index):
            if copies[other] is emu:
                raise ArgumentError(f"copy {index} is the same Emulator as copy {other}")
        if emu.closed:
            raise ArgumentError(f"copy {index} is closed")
        if emu._in_group:
            raise ArgumentError(f"copy {index} is already in a Wireless group")
    fixed = [index for index, emu in enumerate(copies) if emu._fixed_ids]
    if len(fixed) > 1:
        raise ArgumentError(f"copies {fixed[0]} and {fixed[1]} were both made with fixed_ids=True, so they have the same "
                            "wireless address: make them without it, or let Wireless.open make the copies")
    versions = [(stats.core_name, stats.core_version) for stats in (emu.stats() for emu in copies)]
    for index, version in enumerate(versions):
        if version != versions[0]:
            raise ArgumentError(f"copy {index} runs on core {' '.join(version)}, copy 0 on {' '.join(versions[0])}: "
                                "a link needs one core version")


def _by_index(asked: Optional[Mapping[Emulator, Any]], copies: Sequence[_Copy], name: str) -> List[Any]:
    """The values of a dict keyed by copy, in copy order (None where a copy has none)."""
    if asked is None:
        return [None] * len(copies)
    if not isinstance(asked, Mapping):
        raise ArgumentError(f"{name} must be a dict with the copies of this link as keys")
    values: List[Any] = [None] * len(copies)
    for key, value in asked.items():
        index = next((copy.index for copy in copies if copy.emu is key), None)
        if index is None:
            raise ArgumentError(f"{name}: {key!r} is not a copy of this link")
        values[index] = value
    return values


def _inputs_by_frame(copy: _Copy, asked: Optional[Iterable[Tuple[int, Item]]], frames: int) -> Dict[int, List[Item]]:
    """One copy's inputs by frame of the call, every one checked."""
    pairs = list(asked) if asked is not None else []
    fold(pairs, frames, copy.emu._held, copy.emu._home)
    by_frame: Dict[int, List[Item]] = {}
    for frame, item in pairs:
        by_frame.setdefault(int(frame), []).append(item)
    return by_frame


def _shot_frames(asked: Optional[Iterable[int]], frames: int) -> Set[int]:
    """One copy's shot frames of the call, every one checked."""
    wanted = {_index(frame, "shots must be integers") for frame in (asked if asked is not None else ())}
    if any(not 1 <= frame <= frames for frame in wanted):
        raise ArgumentError(f"shots: each frame must be within 1..{frames}")
    return wanted


def _with_prefix(exc: BaseException, prefix: str) -> BaseException:
    """The same exception with ``prefix`` in front of its text."""
    if isinstance(exc, LibAzaharError) and exc.args:
        exc.args = (f"{prefix}{exc.args[0]}", *exc.args[1:])
    return exc


class Wireless:
    """A local wireless link between 2 to 8 open copies.

    From the join on, only ``run`` runs their frames: a copy's own ``run``, ``load_state`` and ``reset`` raise StateError, and
    so does a save. ``close()`` lets the copies go. ``step`` (1 to 30) is how many frames all copies run before packets are
    handed over: bigger is faster, and a packet then waits longer. A run whose ``frames`` is no multiple of ``step`` ends in
    a short step, so only equal calls give equal packets.

    Join before the apps open local wireless. Raises ArgumentError for a wrong set of copies, NeedsLazpyCore below core
    lazpy.5, StateError when an app has wireless open or a frame is open; then nothing was changed on any copy."""

    def __init__(self, copies: Iterable[Emulator], *, step: int = 1) -> None:
        self._step = _check_step(step)
        emus = tuple(copies)
        _check_copies(emus)
        self._owned = False
        self._closed = False
        self._ended: Optional[str] = None       # why no more frames can run, or None
        self._cut = 0                           # the length of a step that a stop cut and that is not finished, else 0
        self._join(emus)
        self._members = [_Copy(emu, index, emu.frame_total) for index, emu in enumerate(emus)]
        self._threads = ThreadPoolExecutor(max_workers=len(emus), thread_name_prefix="libazahar-wireless")

    @classmethod
    def open(cls, app: Union[str, Path], workdirs: Iterable[Union[str, Path]], *,
             each: Optional[Sequence[Mapping[str, Any]]] = None, step: int = 1, **emulator_kwargs: Any) -> "Wireless":
        """Boot one copy of ``app`` per folder and join them; ``close()`` then closes the copies too.

        ``emulator_kwargs`` go to every Emulator; ``each`` has one dict per folder, whose keys win. All instance slots are
        taken before the first boot, so two links never wait for each other half open. A folder without a config file is
        booted twice, once in its life, to get fixed console ids. When anything fails, every copy opened so far is closed and
        every slot is free again. Raises what ``Emulator`` and ``Wireless`` raise, and SlotTimeout."""
        _check_step(step)
        folders = [Path(folder) for folder in workdirs]
        _check_count(len(folders), "folders")
        if len({folder.resolve() for folder in folders}) != len(folders):
            raise ArgumentError("every copy needs a folder of its own")
        own = [dict(one) for one in each] if each is not None else [{} for _ in folders]
        if len(own) != len(folders):
            raise ArgumentError(f"each has {len(own)} dicts for {len(folders)} folders")
        slots = _slots.acquire_many(len(folders))
        copies: List[Emulator] = []
        try:
            for index, folder in enumerate(folders):
                kwargs = {**emulator_kwargs, **own[index], "_group": _Group(index, slots[index])}
                copies.append(Emulator(app, folder, **kwargs))
                slots[index].release()                      # the worker holds it from here on
            link = cls(copies, step=step)
        except BaseException:
            try:
                _close_all(copies)
            finally:
                for slot in slots:
                    slot.release()
            raise
        link._owned = True
        return link

    @property
    def copies(self) -> Tuple[Emulator, ...]:
        """The copies of the link; a copy's place is its index in ``WirelessResult``."""
        return tuple(copy.emu for copy in self._members)

    def _join(self, emus: Sequence[Emulator]) -> None:
        """Switch wireless on for every copy, or for none."""
        for index, emu in enumerate(emus):
            if emu._cutters:
                raise emu._client.annotate(StateError(f"copy {index} has a hook, freeze, recording or rewind=: remove "
                                                      "it before joining"))
            if emu._thumb is not None:
                raise emu._client.annotate(StateError(f"copy {index} has a thumb: take it off (emu.thumb = None) "
                                                      "before joining"))
        for index, emu in enumerate(emus):
            is_open, by_guest, *_ = self._ask(emu, "net_state")
            if is_open or by_guest:
                raise emu._client.annotate(StateError(f"copy {index} already has local wireless open: "
                                                      "join before the app opens it"))
        for index, emu in enumerate(emus):
            if emu._frame_is_open():
                raise emu._client.annotate(StateError(f"copy {index}: a frame is open: run on first"))
        try:
            for index, emu in enumerate(emus):
                self._ask(emu, "net_enable", router.address(index))
        except BaseException:
            self._switch_off(emus)
            raise
        for emu in emus:
            emu._set_group_member(True)

    @staticmethod
    def _ask(emu: Emulator, op: str, *args: Any) -> Any:
        _, payload = emu._client.request(op, args, Wait(total=emu.timeout))
        return payload

    def _switch_off(self, emus: Sequence[Emulator]) -> Optional[LibAzaharError]:
        """Wireless off on every copy that still lives; the first error of one that is still open afterwards, or None."""
        first: Optional[LibAzaharError] = None
        for emu in emus:
            if emu.closed:
                continue
            try:
                self._ask(emu, "net_enable", None)
            except LibAzaharError as exc:
                if not emu.closed and first is None:
                    first = exc
        return first

    # ---- running ----
    def run(self, frames: int, *, inputs: Optional[Inputs] = None, shots: Optional[Shots] = None,
            timeout: Optional[float] = None) -> WirelessResult:
        """Run ``frames`` frames of every copy and return a WirelessResult.

        ``inputs`` and ``shots`` are dicts keyed by copy, their values as in ``Emulator.run``; frames count from 1 in this
        call. ``timeout`` is as there: seconds with no new frame.

        A breakpoint or watchpoint of one copy ends the call after the others finished the step; the link stays, and the
        stopped copy may be read and stepped. The next call first finishes that step: it is frames 1 to L of the new call (L is
        the step's length), keeps the inputs and shots it was given, and takes no new ones. A frame that ``Emulator.step``
        finished by hand has no shot. A guest exit also returns, and is the end of the link.

        Raises ArgumentError before anything runs; StateError on a link that has ended or with a copy closed in between;
        HostError when a copy sent more than 512 packets or 1 MiB in one frame, or 8 MiB in one step; and the usual HostCrashed,
        HostTimeout or GuestError of one copy, its text starting ``copy 1 (folder), step from frame 121: ``. After an error the
        link has ended and the other copies stay open."""
        self._check_running()
        frames, by_frame, shot_frames = self._check_call(frames, inputs, shots)
        wait_s = None if timeout is None else _seconds(timeout, "timeout")
        packets: List[Tuple[int, int, bytes]] = []
        taken: Dict[Emulator, Dict[int, Shot]] = {copy.emu: {} for copy in self._members}
        events: Dict[Emulator, Tuple[AppEvent, ...]] = {copy.emu: () for copy in self._members}
        base = 0
        while base < frames:
            length = self._cut or min(self._step, frames - base)
            if not self._cut:
                self._begin_step(base, length, by_frame, shot_frames)
            stops, whole, parts = self._run_step(base, length, wait_s, packets, taken)
            for at, part in parts.items():
                events[self._members[at].emu] += part.events
            base += length if whole else 0
            if stops:
                index, reason = stops[0]
                return WirelessResult(base, reason, index, tuple(packets), taken, events, parts[index].crash)
        return WirelessResult(base, ALL_FRAMES, None, tuple(packets), taken, events)

    def _check_running(self) -> None:
        if self._closed:
            raise StateError("the link is closed")
        if self._ended is not None:
            raise StateError(f"the link has ended ({self._ended}): close it; a new one needs apps with wireless closed")
        for copy in self._members:
            if copy.emu.closed:
                self._ended = f"{copy.name} was closed"
                raise StateError(f"{copy.name} is closed: the link has ended")

    def _check_call(self, frames: int, inputs: Optional[Inputs], shots: Optional[Shots]
                    ) -> Tuple[int, List[Dict[int, List[Item]]], List[Set[int]]]:
        """Every argument of ``run``, checked before the first step."""
        text = f"frames must be an integer 1..{MAX_FRAMES}"
        frames = _index(frames, text)
        if not 1 <= frames <= MAX_FRAMES:
            raise ArgumentError(text)
        if frames < self._cut:
            raise ArgumentError(f"frames must be at least {self._cut}: the next run first finishes the step that a stop cut")
        by_frame = [_inputs_by_frame(copy, asked, frames)
                    for copy, asked in zip(self._members, _by_index(inputs, self._members, "inputs"))]
        shot_frames = [_shot_frames(asked, frames) for asked in _by_index(shots, self._members, "shots")]
        for copy, own_inputs, own_shots in zip(self._members, by_frame, shot_frames):
            early = [frame for frame in (*own_inputs, *own_shots) if frame <= self._cut]
            if early:
                raise ArgumentError(f"copy {copy.index}, frame {min(early)}: frames 1..{self._cut} finish the step that a stop "
                                    "cut, with the inputs and shots of the call before")
        return frames, by_frame, shot_frames

    def _begin_step(self, base: int, length: int, by_frame: List[Dict[int, List[Item]]], shots: List[Set[int]]) -> None:
        for copy in self._members:
            own, wanted = by_frame[copy.index], shots[copy.index]
            span = range(1, length + 1)
            copy.begin({frame: own[base + frame] for frame in span if base + frame in own},
                       [frame for frame in span if base + frame in wanted])

    def _run_step(self, base: int, length: int, wait_s: Optional[float], packets: List[Tuple[int, int, bytes]],
                  taken: Dict[Emulator, Dict[int, Shot]]) -> Tuple[List[Tuple[int, str]], bool, Dict[int, _Part]]:
        """Run the step (or the rest of a cut one) on every copy, then hand its packets over when it is whole.
        ``(stops as (copy index, reason), whether the step is whole, what each copy's batch gave)``."""
        self._ended = "its last run was interrupted"        # stands only if the lines below do not get to their end
        futures: Dict[int, "Future[_Part]"] = {}
        for copy in self._members:
            if copy.done < length:
                wait = Wait(heartbeat=copy.emu.timeout if wait_s is None else wait_s, first_heartbeat=copy.emu.boot_timeout)
                futures[copy.index] = self._threads.submit(_run_part, copy, length, wait)
        interrupt = _wait_for_all(futures.values())
        failure = self._first_failure(futures, base)
        if failure is not None:
            if interrupt is not None:
                raise interrupt from failure
            raise failure
        parts = {index: future.result() for index, future in futures.items()}
        for index, part in parts.items():
            taken[self._members[index].emu].update(
                {base + frame: replace(shot, frame=base + frame) for frame, shot in part.shots.items()})
        stops = [(index, part.stopped_by) for index, part in parts.items() if part.stopped_by != ALL_FRAMES]
        exited = [index for index, reason in stops if reason == GUEST_EXITED]
        whole = all(copy.done >= length for copy in self._members)
        self._cut = 0 if whole or exited else length
        if whole or exited:
            packets += self._hand_over(base)
        if whole:
            for copy in self._members:
                copy.start += length
        self._ended = f"the app of {self._members[exited[0]].name} exited" if exited else None
        if interrupt is not None:
            raise interrupt
        return stops, whole, parts

    def _hand_over(self, base: int) -> List[Tuple[int, int, bytes]]:
        """Sort the step's packets into the inboxes; what was delivered, with frames of the call."""
        inboxes, ordered = router.route([packet for copy in self._members for packet in copy.sent], len(self._members))
        for copy, inbox in zip(self._members, inboxes):
            copy.inbox += inbox
        return [(base + packet.frame, packet.copy, packet.raw) for packet in ordered]

    def _first_failure(self, futures: Mapping[int, "Future[_Part]"], base: int) -> Optional[BaseException]:
        """The error of the lowest copy that failed, with its text for the caller; the link has then ended."""
        for index, future in futures.items():
            exc = future.exception()
            if exc is None:
                continue
            copy = self._members[index]
            self._ended = f"{copy.name} failed"
            if isinstance(exc, _SendLimit):
                error = copy.emu._client.annotate(HostError(f"{exc.text} {base + exc.frame}"))
                error.__cause__ = exc.__cause__
                return error
            return _with_prefix(exc, f"{copy.name}, step from frame {base + 1}: ")
        return None

    # ---- closing ----
    def close(self) -> None:
        """Let the copies go: queued packets are dropped, wireless is switched off in every copy that still lives, and each may
        run on alone. Copies that ``Wireless.open`` made are closed. Always allowed, twice too. When Ctrl-C (or another error)
        interrupts it, call it again: the second call finishes the job, and ``run`` refuses in between."""
        if self._closed:
            return
        self._ended = "its close was interrupted"           # ``run`` refuses until a close gets to its end
        emus = self.copies
        try:
            self._threads.shutdown(wait=True)
            error = self._switch_off(emus)
            for copy in self._members:
                copy.inbox, copy.sent = b"", []
                copy.emu._set_group_member(False)
        finally:
            if self._owned:
                _close_all(emus)
        self._closed = True
        if error is not None and not self._owned:
            raise error

    def __enter__(self) -> "Wireless":
        return self

    def __exit__(self, *exc_info: object) -> None:
        self.close()


def _close_all(emus: Iterable[Emulator]) -> None:
    """Close every copy, also when one ``close()`` raises (KeyboardInterrupt included), then raise the first error. A close
    that raised is tried once more, so that no worker stays behind."""
    first: Optional[BaseException] = None
    for emu in emus:
        for _ in range(2):
            try:
                emu.close()
                break
            except BaseException as exc:
                first = first or exc
    if first is not None:
        raise first


def _wait_for_all(futures: Iterable["Future[_Part]"]) -> Optional[KeyboardInterrupt]:
    """Wait until every copy's part has ended, also when one failed or Ctrl-C was pressed; the Ctrl-C, or None."""
    interrupt: Optional[KeyboardInterrupt] = None
    for future in futures:
        while not future.done():
            try:
                future.exception()
            except KeyboardInterrupt as exc:
                interrupt = exc
    return interrupt
