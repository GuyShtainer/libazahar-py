"""The crash hunter: play an app at random from its saved states and report what broke (docs/USING.md, plan
docs/plans/phase-39.md). Standard library only.

A session is a list of events. An event is a piece of step text (``_live_steps``), so a finding's ``steps.txt`` is
ordinary step text. Sessions, shrinking and ``--replay`` all go through one runner (:class:`EmulatorRunner`). Moves,
keys and shrinking are pure functions; those that need to run something take the runner as an argument.
"""
from __future__ import annotations

import bisect
import contextlib
import functools
import hashlib
import random
import re
import shutil
import tempfile
from concurrent.futures import ThreadPoolExecutor, as_completed, wait
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Any, Callable, Dict, Iterator, List, Mapping, Optional, Sequence, Tuple, Union

from . import _huntmap
from ._live_steps import KEY_NAMES, MAX_FRAMES, compile_steps
from .elf import Symbol, symbols as read_symbols
from .emulator import Emulator
from .errors import (ArgumentError, GuestError, HostCrashed, HostError, HostTimeout, LibAzaharError, SlotTimeout)
from .inputs import Buttons, CStick, Circle, Touch
from .library import StateLibrary

__all__ = ["make_events", "shrink", "settle", "EmulatorRunner", "Outcome", "hunt", "replay", "KEY_WEIGHTS"]

KEY_WEIGHTS = {"A": 6, "B": 5, "X": 3, "Y": 3, "L": 2, "R": 2, "ZL": 1, "ZR": 1, "START": 2, "SELECT": 2,
               "UP": 4, "DOWN": 4, "LEFT": 4, "RIGHT": 4}
MOVE_WEIGHTS = {"press": 8, "chord": 2, "mash": 2, "circle": 4, "touch": 5, "drag": 2}
HOLDS = (2, 4, 8, 20, 50)
WAITS = (1, 2, 6, 15, 40)
LOOK = 300                      # frames between two looks at the screens
STILL = 4                       # equal looks in a row that make the picture "stuck"
PROBE = 30                      # frames of one extra press
PROBE_HELD = 6
PROBE_KEYS = ("B", "A", "START", "UP", "DOWN", "LEFT", "RIGHT")
SHRINK_RUNS = 60
SHRINK_KINDS = ("fault", "guest_error", "guest_break")
FINDING_KINDS = SHRINK_KINDS + ("stuck", "HostTimeout", "HostCrashed")
_REGS = re.compile(r"\bLR\s+0x([0-9A-Fa-f]{1,8})\s+PC\s+0x([0-9A-Fa-f]{1,8})")
_NUMBERS = re.compile(r"0x[0-9A-Fa-f]+|[0-9]+")
_HEAD = re.compile(r"^# ([a-z]+): (.*)$")
_TITLE = "# libazahar hunt finding"
OLD_SPEED = "A pass on the Old model is no proof of real Old 3DS speed."
NOT_AGAIN = "it did not fail again in a new emulator"
NOT_TRIED = "not tried again, the hunt ended early"


# ---- moves ----
def _key(rng: random.Random, keys: Sequence[str]) -> str:
    return rng.choices(keys, [KEY_WEIGHTS[k] for k in keys])[0]


def _point(rng: random.Random) -> str:
    return f"{rng.randrange(320)} {rng.randrange(240)}"


def _move(rng: random.Random, kind: str, keys: Sequence[str]) -> str:
    """The step text of one move, without its wait."""
    held = rng.choice(HOLDS)
    if kind == "press":
        return f"press {_key(rng, keys)} {held}"
    if kind == "chord":
        return f"press {'+'.join(rng.sample(list(keys), 2))} {held}"
    if kind == "mash":
        key = _key(rng, keys)
        return "; ".join([f"press {key} 2"] * rng.randint(3, 10))
    if kind == "circle":
        return f"circle {rng.randint(-32767, 32767)} {rng.randint(-32767, 32767)} {held}"
    if kind == "touch":
        return f"touch {_point(rng)} {min(held, 20)}"
    return f"drag {_point(rng)} {_point(rng)} {min(held, 20)}"


def event_frames(event: str) -> int:
    """The frames an event runs."""
    return compile_steps(event, auto_shot=False).frames


def make_events(seed: int, frames: int, keys: Sequence[str] = tuple(KEY_WEIGHTS), touch: bool = True) -> List[str]:
    """The events of one session: exactly ``frames`` frames, the same for the same arguments. ``keys`` are the only
    buttons used (HOME and POWER are never among them); without ``touch`` there are no taps and drags."""
    keys = [k for k in KEY_WEIGHTS if k in keys]           # one order, whatever the caller's
    need = {"press": 1, "mash": 1, "chord": 2}
    kinds = [k for k in MOVE_WEIGHTS if len(keys) >= need.get(k, 0) and (touch or k not in ("touch", "drag"))]
    rng = random.Random(seed)
    events: List[str] = []
    used = 0
    while True:
        kind = rng.choices(kinds, [MOVE_WEIGHTS[k] for k in kinds])[0]
        event = f"{_move(rng, kind, keys)}; wait {rng.choice(WAITS)}"
        length = event_frames(event)
        if used + length > frames:
            break
        events.append(event)
        used += length
    if used < frames:
        events.append(f"wait {frames - used}")
    return events


def is_wait(event: str) -> bool:
    return event.startswith("wait ") and ";" not in event


def _merge(events: Sequence[str]) -> List[str]:
    """Neighbouring waits as one."""
    out: List[str] = []
    for event in events:
        if out and is_wait(event) and is_wait(out[-1]):
            out[-1] = f"wait {event_frames(out[-1]) + event_frames(event)}"
        else:
            out.append(event)
    return out


def blank(events: Sequence[str], picks: Sequence[int]) -> List[str]:
    """``events`` with those at ``picks`` turned into waits of the same length."""
    drop = set(picks)
    return _merge([f"wait {event_frames(e)}" if i in drop else e for i, e in enumerate(events)])


def cut_after(events: Sequence[str], frame: int) -> List[str]:
    """The events that begin before movie frame ``frame`` is over (the one that holds it is kept whole)."""
    out: List[str] = []
    start = 0
    for event in events:
        if start >= frame:
            break
        out.append(event)
        start += event_frames(event)
    return out


# ---- keys: what makes two findings the same ----
def symbol_at(symbols: Mapping[str, Symbol], addr: int) -> Optional[str]:
    """The function that holds ``addr`` (a symbol without a size reaches up to the next one), else None."""
    funcs = sorted((s for s in symbols.values() if s.kind == "func"), key=lambda s: (s.addr, s.name))
    at = bisect.bisect_right([s.addr for s in funcs], addr) - 1
    if at < 0 or (funcs[at].size and addr >= funcs[at].addr + funcs[at].size):
        return None
    return funcs[at].name


def _name(symbols: Mapping[str, Symbol], addr: int) -> str:
    return symbol_at(symbols, addr) or f"0x{addr:08X}"


def log_key(kind: str, log_text: str, symbols: Mapping[str, Symbol], message: str) -> str:
    """The key of a ``guest_error`` or ``guest_break``: the function at PC of the first crash report in ``log_text``
    (what ``host.log`` got in this run), at LR when PC is in an ``svc...`` wrapper. Without a report: the first line
    of ``message`` with its numbers removed."""
    report = _REGS.search(log_text)
    if report is None:
        first = (message.splitlines() or [""])[0]
        return f"{kind}:{_NUMBERS.sub('N', first)}"
    lr, pc = int(report.group(1), 16), int(report.group(2), 16)
    name = _name(symbols, pc)
    if name.startswith("svc"):
        name = _name(symbols, lr & ~1)
    return f"{kind}:{name}"


# ---- shrinking ----
@dataclass(frozen=True)
class Outcome:
    """How one run ended. ``kind`` is ``ok``, ``guest_exited`` or one of FINDING_KINDS; ``key`` says which findings are
    the same; ``frame`` is the movie frame of the failure (of the first equal look for ``stuck``); ``workdir`` holds
    the run's ``host.log`` and pictures."""

    kind: str
    key: str = ""
    frame: int = 0
    text: str = ""
    place: Tuple[str, ...] = ()
    workdir: Optional[Path] = None
    probes: Tuple[str, ...] = ()        # one line per round of extra presses: they are not among the events


Runner = Callable[[Sequence[str]], Outcome]


class _Trier:
    """Runs candidates against one key: none twice, ``SHRINK_RUNS`` at most."""

    def __init__(self, run: Runner, key: str) -> None:
        self.run, self.key, self.runs = run, key, 0
        self.seen: Dict[Tuple[str, ...], bool] = {}

    def __call__(self, events: Sequence[str]) -> bool:
        probe = tuple(events)
        if probe not in self.seen:
            if self.runs >= SHRINK_RUNS:
                return False
            self.runs += 1
            self.seen[probe] = self.run(list(events)).key == self.key
        return self.seen[probe]


def _real(events: Sequence[str]) -> List[int]:
    return [i for i, e in enumerate(events) if not is_wait(e)]


def _drop_events(events: List[str], same: _Trier) -> List[str]:
    """ddmin: drop halves, quarters ... single events while the key stays."""
    parts = 2
    while _real(events):
        real = _real(events)
        parts = min(parts, len(real))
        size = -(-len(real) // parts)
        for start in range(0, len(real), size):
            candidate = blank(events, real[start:start + size])
            if same(candidate):
                events, parts = candidate, max(parts - 1, 2)
                break
        else:
            if parts >= len(real):
                break
            parts = min(parts * 2, len(real))
    return events


def _drop_waits(events: List[str], same: _Trier) -> List[str]:
    """Remove all waits at once, else one at a time from the end."""
    without = [e for e in events if not is_wait(e)]
    if without and len(without) < len(events) and same(without):
        return without
    for i in range(len(events) - 1, -1, -1):
        if i < len(events) and is_wait(events[i]) and len(events) > 1:
            candidate = _merge(events[:i] + events[i + 1:])
            if same(candidate):
                events = candidate
    return events


def shrink(events: Sequence[str], found: Outcome, run: Runner) -> Tuple[List[str], int]:
    """The shortest list found that still ends with ``found.key``, and the runs it cost. First no events at all, then
    nothing after the failure, then fewer events (each dropped one becomes a wait), then fewer waits."""
    same = _Trier(run, found.key)
    total = sum(event_frames(e) for e in events)
    empty = [f"wait {total}"]
    if same(empty):
        upto = [f"wait {found.frame}"]                  # nothing after the failure
        return (upto if 0 < found.frame < total and same(upto) else empty), same.runs
    best = list(events)
    cut = cut_after(best, found.frame)
    if len(cut) < len(best) and same(cut):
        best = cut
    best = _drop_events(_merge(best), same)
    return _drop_waits(best, same), same.runs


@dataclass(frozen=True)
class Settled:
    """A finding after shrinking: ``events`` to repeat it, ``outcome`` of the run whose evidence is kept, and
    ``unconfirmed`` when the short list did not fail in a new emulator (``events`` is then the uncut list)."""

    events: Tuple[str, ...]
    outcome: Outcome
    unconfirmed: str = ""       # why, for people


def settle(events: Sequence[str], found: Outcome, run: Runner, fresh: Runner) -> Settled:
    """Shorten one finding and prove it once in a new emulator (``fresh``). ``stuck`` is only cut after the first
    equal look (and given the frames to look again); a hang of the host or a crash is only confirmed."""
    if found.kind in SHRINK_KINDS:
        short, _ = shrink(events, found, run)
    elif found.kind == "stuck":
        short = _merge(cut_after(events, found.frame) + [f"wait {(STILL - 1) * LOOK}"])
    else:
        short = list(events)
    proof = fresh(short)
    if proof.key != found.key:
        return Settled(tuple(events), found, unconfirmed=NOT_AGAIN)
    return Settled(tuple(short), proof)


# ---- the runner ----
def _probes(keys: Sequence[str], touch: bool) -> Iterator[Tuple[str, Tuple[Tuple[int, Any], Tuple[int, Any]]]]:
    """The extra presses that test a still picture: only what the caller allows."""
    for key in PROBE_KEYS:
        if key in keys:
            yield key, ((1, Buttons[key]), (1 + PROBE_HELD, Buttons(0)))
    if touch:
        yield "tap", ((1, Touch(160, 120)), (1 + PROBE_HELD, Touch.up))


def _digest(emu: Any) -> str:
    pixels = b"".join(bytes(memoryview(screen).tobytes()) for screen in emu.screens())
    return hashlib.sha1(pixels).hexdigest()[:12]


class EmulatorRunner:
    """``runner(events) -> Outcome``: from the start state, the events in pieces of ``LOOK`` frames with
    ``exact_inputs`` and ``stop_on_fault``. One emulator is used again by loading the state; when it is closed or the
    load fails a new one is opened. SlotTimeout and errors of opening come out; they are not findings."""

    def __init__(self, app: Path, state: Path, state_name: str, workdir: Path, *, elf: Optional[Path] = None,
                 keys: Sequence[str] = tuple(KEY_WEIGHTS), touch: bool = True,
                 factory: Callable[..., Any] = Emulator) -> None:
        self.app, self.state, self.state_name, self.workdir = app, state, state_name, Path(workdir)
        self.elf, self.keys, self.touch, self.factory = elf, tuple(keys), touch, factory
        self._emu: Optional[Any] = None
        self._done = 0                          # movie frames of the run in progress
        self._probed: List[str] = []
        self.eye: Optional[_huntmap.Looker] = None      # takes the pictures of ``--map``

    def close(self) -> None:
        if self._emu is not None:
            self._emu.close()
            self._emu = None

    def __enter__(self) -> "EmulatorRunner":
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()

    def _start(self) -> Any:
        """The emulator at the start state with no input held."""
        if self._emu is not None and not self._emu.closed:
            try:
                # released first: load_state keeps the held input, so the keys of a failure would fail every candidate
                self._emu.set_input(buttons=Buttons(0), touch=Touch.up, circle=Circle(0, 0), cstick=CStick(0, 0))
                self._emu.load_state(self.state)
                return self._emu
            except SlotTimeout:
                raise
            except LibAzaharError:
                pass                                # this instance is no good; a new one decides
        self.close()
        self._emu = self.factory(self.app, self.workdir, state=self.state, elf=self.elf)
        return self._emu

    def _picture(self, name: str, failed: bool = False) -> None:
        """Keep both screens as ``<workdir>/<name>_*.png``; no picture is no reason to lose a finding. A picture that
        takes the emulator with it ends the run, unless the run has ``failed`` already."""
        try:
            self._emu.shot(self.workdir / name)
        except LibAzaharError:
            if self._emu.closed and not failed:
                raise
        except OSError:
            pass

    def _log_from(self, offset: int) -> str:
        try:
            return (self.workdir / "host.log").read_bytes()[offset:].decode("utf-8", "replace")
        except OSError:
            return ""

    def __call__(self, events: Sequence[str]) -> Outcome:
        emu = self._start()
        for old in (*self.workdir.glob("before_*.png"), *self.workdir.glob("at_*.png")):
            old.unlink()
        log = self.workdir / "host.log"
        offset = log.stat().st_size if log.is_file() else 0
        self._done, self._probed = 0, []
        try:
            outcome = self._play(emu, events, offset)
        except SlotTimeout:
            raise
        except HostTimeout as exc:
            outcome = Outcome("HostTimeout", f"HostTimeout:{self.state_name}", self._done, str(exc), (), self.workdir)
        except HostCrashed as exc:
            how = f"signal {exc.signal}" if exc.signal else f"exit code {exc.returncode}"
            outcome = Outcome("HostCrashed", f"HostCrashed:{how}", self._done, str(exc), (), self.workdir)
        except HostError as exc:
            if not emu.closed:
                raise
            outcome = Outcome("HostCrashed", "HostCrashed:closed", self._done, str(exc), (), self.workdir)
        return replace(outcome, probes=tuple(self._probed))

    def _play(self, emu: Any, events: Sequence[str], offset: int) -> Outcome:
        movie = compile_steps("\n".join(events), auto_shot=False)
        sent = next((sum(event_frames(e) for e in events[:i]) for i in _real(events)), None)
        looks: List[str] = []
        done = 0
        while done < movie.frames:
            # One frame goes first: the picture "before" needs a frame after the load.
            count = 1 if done == 0 else min(LOOK - done % LOOK, movie.frames - done)
            picture_at = self.eye.after(done) if self.eye is not None else None
            if picture_at is not None:
                count = min(count, picture_at - done)
            part = [(f - done, item) for f, item in movie.items if done < f <= done + count]
            self._done = done + count
            ended = self._batch(emu, count, part, done, offset)
            if ended is not None:
                return ended
            done += count
            # An extra press on a still picture is not among the events: after one, nothing seen can be reached again.
            if self.eye is not None and not self._probed:
                self.eye.see(done, emu.screens)
            if done % LOOK:
                if done == 1:
                    self._picture("before")
                continue
            looks.append(_digest(emu))
            self._picture("before")
            still = len(looks) >= STILL and len(set(looks[-STILL:])) == 1
            if still and sent is not None and sent < done:
                ended = self._test_still(emu, looks[-1], done, offset)
                if ended is not None:
                    return ended
                looks.clear()
        return Outcome("ok", frame=done, workdir=self.workdir)

    def _test_still(self, emu: Any, picture: str, done: int, offset: int) -> Optional[Outcome]:
        """Try the extra presses on a still picture: ``stuck`` when none changes it, None when one does."""
        tried: List[str] = []
        self._probed.append("")
        for name, items in _probes(self.keys, self.touch):
            tried.append(name)
            self._probed[-1] = f"extra presses at frame {done}: {', '.join(tried)}"
            ended = self._batch(emu, PROBE, items, done, offset)
            if ended is not None:
                return ended
            if _digest(emu) != picture:
                return None
        first = done - (STILL - 1) * LOOK
        place = self._place(emu)
        self._picture("at", failed=True)
        return Outcome("stuck", f"stuck:{self.state_name}:{picture}", first,
                       f"looks stuck: the picture of frame {first} stayed", place, self.workdir)

    def _batch(self, emu: Any, count: int, items: Sequence[Tuple[int, Any]], done: int,
               offset: int) -> Optional[Outcome]:
        """Run ``count`` frames; the Outcome when the run ends there, else None."""
        try:
            result = emu.run(count, inputs=items, exact_inputs=True, stop_on_fault=True)
        except GuestError as exc:
            frames = getattr(exc.result, "frames", count)
            return self._failed(emu, "guest_error", done + frames, str(exc), offset)
        frame = done + result.frames
        if result.stopped_by == "frames":
            return None
        if result.stopped_by == "guest_exited":
            return Outcome("guest_exited", "guest_exited", frame, "the app closed itself", (), self.workdir)
        if result.stopped_by == "fault":
            fault = result.fault
            name = _name(emu.symbols, fault.pc)
            text = f"unmapped {fault.kind} of {fault.size} bytes at 0x{fault.addr:08X}, pc {name} (0x{fault.pc:08X})"
            place = self._place(emu, fault.pc)
            self._picture("at", failed=True)
            return Outcome("fault", f"fault:{name}", frame, text, place, self.workdir)
        return self._failed(emu, result.stopped_by, frame, result.message, offset)

    def _failed(self, emu: Any, kind: str, frame: int, message: str, offset: int) -> Outcome:
        """The Outcome of a guest error or break."""
        key = log_key(kind, self._log_from(offset), emu.symbols, message)
        place = self._place(emu)
        self._picture("at", failed=True)
        return Outcome(kind, key, frame, message, place, self.workdir)

    def _place(self, emu: Any, pc: Optional[int] = None) -> Tuple[str, ...]:
        """Where the code is: the failing function, then every thread (with its calls when there are symbols)."""
        lines = [] if pc is None else [f"failing code: {_name(emu.symbols, pc)} (0x{pc:08X})"]
        if emu.closed:
            return tuple(lines)
        try:
            for thread in emu.threads():
                lines.append(f"thread {thread.tid} (pid {thread.pid}, {thread.status_name}): pc "
                             f"{_name(emu.symbols, thread.pc)}, lr {_name(emu.symbols, thread.lr)}")
                if emu.symbols:
                    lines += [f"    {f.function or hex(f.pc)} {f.file or ''}:{f.line or ''}{' ?' if f.guessed else ''}"
                              for f in emu.backtrace(thread.tid, limit=8)]
        except LibAzaharError as exc:
            lines.append(f"threads cannot be read: {exc}")
        return tuple(lines)


# ---- the finding's folder and the report ----
@dataclass(frozen=True)
class Session:
    number: int
    state: str
    seed: int
    events: Tuple[str, ...]
    outcome: Outcome
    looks: Tuple[_huntmap.Seen, ...] = field(default=(), compare=False)


@dataclass(frozen=True)
class Plan:
    """What one hunt plays: the library's app, its states' files and the move rules."""

    app: Path
    states: Mapping[str, Path]
    out: Path
    work: Path                  # made by this hunt, and removed by it
    elf: Optional[Path] = None
    keys: Tuple[str, ...] = tuple(KEY_WEIGHTS)
    touch: bool = True
    factory: Optional[Callable[..., Any]] = field(default=None, compare=False)     # None: Emulator
    model: Optional[str] = None                 # the library's console when one was written: "old" or "new"
    mapping: bool = False                       # the sessions look, for the map of screens
    speedup: bool = False                       # the library's states are for the New 3DS's fast mode
    strict: bool = False                        # the library's strict = yes
    times: Optional[str] = None                 # the library's times =

    def runner(self, state: str, work: str) -> EmulatorRunner:
        factory = self.factory or Emulator
        if self.model is not None:
            factory = functools.partial(factory, model=self.model)
        if self.speedup:
            factory = functools.partial(factory, speedup=True)
        if self.strict:
            factory = functools.partial(factory, strict=True)
        if self.times is not None:
            factory = functools.partial(factory, times=self.times)
        return EmulatorRunner(self.app, self.states[state], state, self.work / work, elf=self.elf,
                              keys=self.keys, touch=self.touch, factory=factory)


def write_finding(folder: Path, plan: Plan, session: Session, settled: Settled) -> None:
    """One finding's folder: ``steps.txt``, ``host.log``, the pictures and ``place.txt``."""
    folder.mkdir(parents=True, exist_ok=True)
    outcome = settled.outcome
    head = [_TITLE, *(["# model: old"] if plan.model == "old" else []), f"# state: {session.state}",
            f"# key: {outcome.key}", f"# keys: {','.join(plan.keys)}",
            f"# touch: {'yes' if plan.touch else 'no'}", f"# seed: {session.seed}"]
    if settled.unconfirmed:
        head.append(f"# unconfirmed: {settled.unconfirmed}; this is the uncut session")
    head += [f"# {line}" for line in outcome.probes]
    (folder / "steps.txt").write_text("\n".join([*head, *settled.events]) + "\n", encoding="utf-8")
    place = [outcome.text, *outcome.probes, "", *outcome.place]
    (folder / "place.txt").write_text("\n".join(place) + "\n", encoding="utf-8")
    if outcome.workdir is not None:
        for source in [outcome.workdir / "host.log", *sorted(outcome.workdir.glob("*.png"))]:
            if source.is_file():
                shutil.copyfile(source, folder / source.name)


def read_finding(folder: Union[str, Path]) -> Tuple[Dict[str, str], List[str]]:
    """The head and the events of a finding's ``steps.txt``; ArgumentError when it is not one."""
    path = Path(folder) / "steps.txt"
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeError) as exc:
        raise ArgumentError(f"cannot read {path}: {exc}") from exc
    head = dict(m.groups() for m in map(_HEAD.match, lines) if m)
    events = [line for line in lines if line and not line.startswith("#")]
    missing = [key for key in ("state", "key", "keys", "touch") if key not in head]
    if missing or not events or lines[0] != _TITLE:
        raise ArgumentError(f"{path} is not the steps of a hunt finding")
    return head, events


def _summary(session: Session) -> str:
    outcome = session.outcome
    if outcome.kind == "ok":
        what = "ok"
    else:
        what = f"{outcome.kind if outcome.kind == 'guest_exited' else outcome.key} at frame {outcome.frame}"
    return f"session {session.number:02d}  state {session.state}  seed {session.seed}: {what}"


def _report(plan: Plan, sessions: Sequence[Session], found: Sequence[Tuple[str, Session, Settled]],
            notes: Sequence[str] = ()) -> str:
    console = {"old": ["Model: Old 3DS", OLD_SPEED], "new": ["Model: New 3DS"]}.get(plan.model or "", [])
    lines = ["# Hunt report", "", f"App: {plan.app.name}", *console,
             f"Symbols: {plan.elf.name}" if plan.elf else "Symbols: none, so places are addresses",
             f"Keys: {' '.join(plan.keys)}; touch: {'yes' if plan.touch else 'no'}", *notes, "",
             f"## Findings: {len(found)}", ""]
    for folder, session, settled in found:
        same = sum(1 for s in sessions if s.outcome.key == session.outcome.key)
        note = f" (unconfirmed: {settled.unconfirmed}; steps.txt is the uncut session)" if settled.unconfirmed else ""
        lines += [f"- `{folder}/`: {settled.outcome.key}; {same} session(s); first from state {session.state}, seed "
                  f"{session.seed}{note}", f"  {settled.outcome.text.splitlines()[0]}"]
    if any(s.outcome.kind == "stuck" for s in sessions):
        lines += ["", '"Looks stuck": a still screen that ignores every extra press reads the same as a hang.']
    closed = sum(1 for s in sessions if s.outcome.kind == "guest_exited")
    if closed and "START" in plan.keys:
        others = ",".join(k for k in plan.keys if k != "START")
        lines += ["", f"{closed} session(s) ended because the app closed itself. If START does that, run again with "
                  f"--keys {others}"]
    lines += ["", "## Sessions", "", *[f"    {_summary(s)}" for s in sessions]]
    lines += ["", "Random play shows that a fault is there, never that there is none."]
    return "\n".join(lines) + "\n"


def _trim(workdir: Path, keep: bool) -> None:
    """An SD card per session adds up: a session's folder goes, or keeps only its log and pictures."""
    if not keep:
        shutil.rmtree(workdir, ignore_errors=True)
        return
    for path in list(workdir.iterdir()) if workdir.is_dir() else []:
        if path.name != "host.log" and path.suffix != ".png":
            if path.is_dir() and not path.is_symlink():
                shutil.rmtree(path, ignore_errors=True)
            else:
                with contextlib.suppress(OSError):
                    path.unlink()


def _play(plan: Plan, number: int, state: str, seed: int, frames: int) -> Session:
    events = make_events(seed, frames, plan.keys, plan.touch)
    eye = None
    if plan.mapping:
        events, marks = _huntmap.with_looks(events)
        eye = _huntmap.Looker(marks)
    with plan.runner(state, f"s{number:02d}") as runner:
        runner.eye = eye
        outcome = runner(events)
    _trim(runner.workdir, keep=outcome.kind in FINDING_KINDS)
    return Session(number, state, seed, tuple(events), outcome, tuple(eye.seen) if eye else ())


def _play_all(plan: Plan, sessions: int, frames: int, seed: int, copies: int, say: Callable[[str], None],
              played: List[Session]) -> None:
    """Fill ``played`` with the finished sessions, also when one raises and the hunt ends early."""
    names = list(plan.states)
    with ThreadPoolExecutor(max_workers=copies) as pool:
        jobs = [pool.submit(_play, plan, i, names[i % len(names)], seed + i, frames) for i in range(sessions)]
        try:
            for job in as_completed(jobs):
                played.append(job.result())
                say(_summary(played[-1]))
        except BaseException as exc:
            for job in jobs:
                job.cancel()
            if isinstance(exc, Exception):              # an interrupt keeps what it has
                wait(jobs)
                played += [j.result() for j in jobs
                           if not j.cancelled() and j.exception() is None and j.result() not in played]
            raise
        finally:
            played.sort(key=lambda s: s.number)


def _first_of_each_key(sessions: Sequence[Session]) -> List[Session]:
    first: Dict[str, Session] = {}
    for session in sessions:
        if session.outcome.kind in FINDING_KINDS:
            first.setdefault(session.outcome.key, session)
    return list(first.values())


def _keep(plan: Plan, session: Session, settled: Settled, found: List[Tuple[str, Session, Settled]]) -> None:
    name = f"finding-{len(found) + 1:02d}-{session.outcome.kind}"
    write_finding(plan.out / name, plan, session, settled)
    found.append((name, session, settled))


def _settle_all(plan: Plan, sessions: Sequence[Session], say: Callable[[str], None],
                found: List[Tuple[str, Session, Settled]]) -> None:
    """One finding per key (the first session of it), shortened and written into ``found``."""
    for number, session in enumerate(_first_of_each_key(sessions), 1):
        say(f"finding {number}: {session.outcome.key}, shortening")
        with plan.runner(session.state, f"f{number:02d}-shrink") as run:
            fresh_work = f"f{number:02d}-proof"

            def fresh(events: Sequence[str]) -> Outcome:
                run.close()                                   # its slot is free for the new one
                with plan.runner(session.state, fresh_work) as proof:
                    return proof(events)

            settled = settle(session.events, session.outcome, run, fresh)
        _keep(plan, session, settled, found)


def _write_map(plan: Plan, lib: StateLibrary, played: Sequence[Session], say: Callable[[str], None]) -> None:
    count, whole = _huntmap.write_map(lib, list(plan.states), plan.out, played)
    say(f"{count} screen(s); map: {plan.out / 'map.md'}")
    if whole:
        say(f"map.ini holds {len(whole)} full path(s) of this machine: look at it before you share it")


def _hunt_in(plan: Plan, sessions: int, frames: int, seed: int, copies: int, say: Callable[[str], None],
             notes: Sequence[str], lib: StateLibrary) -> int:
    """Play, shorten and report; the report is written however it ends. Returns the number of findings."""
    played: List[Session] = []
    found: List[Tuple[str, Session, Settled]] = []
    ended: List[str] = []
    try:
        _play_all(plan, sessions, frames, seed, copies, say, played)
        _settle_all(plan, played, say, found)
    except BaseException as exc:
        first = (str(exc).splitlines() or [""])[0]
        ended = [f"Ended early: {type(exc).__name__} {first}".rstrip() +
                 f" ({len(played)} of {sessions} sessions finished)"]
        for session in _first_of_each_key(played)[len(found):]:          # not shortened: the whole session
            _keep(plan, session, Settled(session.events, session.outcome, unconfirmed=NOT_TRIED), found)
        raise
    finally:
        (plan.out / "report.md").write_text(_report(plan, played, found, [*notes, *ended]), encoding="utf-8")
        shutil.rmtree(plan.work, ignore_errors=True)
        if plan.mapping:
            try:
                _write_map(plan, lib, played, say)
            except (LibAzaharError, OSError) as exc:        # must not hide the hunt's own error or the report's path
                say(f"no map: {type(exc).__name__}: {exc}")
        say(f"{len(found)} finding(s); report: {plan.out / 'report.md'}")
    return len(found)


def _symbols_file(app: Path, elf: Union[str, Path, None]) -> Tuple[Optional[Path], List[str]]:
    """(the ELF with the symbols or None, lines for the report). A named one that cannot be read is an error; the one
    that only happens to lie beside the app is then left out."""
    if elf is not None:
        path = Path(elf).resolve()
        read_symbols(path)
        return path, []
    beside = app.with_suffix(".elf")
    if not beside.is_file():
        return None, []
    try:
        read_symbols(beside)
    except ArgumentError as exc:
        why = (str(exc).splitlines() or [""])[0].replace(str(beside), beside.name)      # a report may be shared
        return None, [f"Note: {beside.name} beside the app is not used: {why}"]
    return beside, []


def _written_model(lib: Any) -> Optional[str]:
    """The console that was written for the library (``model=``, ``--model`` or the file's key), or None."""
    return getattr(getattr(lib, "_settings", None), "model", None)


def _written_settings(lib: Any) -> Dict[str, Any]:
    """The library's ``strict`` and ``times``, for a Plan."""
    settings = getattr(lib, "_settings", None)
    return {"strict": bool(getattr(settings, "strict", False)), "times": getattr(settings, "times", None)}


def _written_speedup(lib: Any) -> bool:
    return bool(getattr(getattr(lib, "_settings", None), "speedup", False))


def _out_folder(lib_file: Path, out: Union[str, Path, None], old: bool = False) -> Path:
    """``out``, which must hold no earlier report; by default the first free ``<library>-hunt[-N]`` beside the file.
    A hunt on the Old 3DS (``old``) takes ``<out>-old`` and ``<library>-hunt-old[-N]``."""
    suffix = "-old" if old else ""
    if out is not None:
        folder = Path(out).resolve()
        folder = folder.with_name(folder.name + suffix)
        if (folder / "report.md").exists() or any(folder.glob("finding-*")):
            raise ArgumentError(f"{folder} holds an earlier hunt: name another folder")
        return folder
    base = lib_file.resolve().parent / f"{lib_file.stem}-hunt{suffix}"
    folder, number = base, 1
    while folder.exists():
        number += 1
        folder = base.with_name(f"{base.name}-{number}")
    return folder


def _no_map(folder: Path) -> None:
    """A map already there is never written over."""
    there = [name for name in _huntmap.FILES if (folder / name).exists()]
    if there:
        raise ArgumentError(f"{folder} holds {', '.join(there)}: name another folder for the map")


def hunt(lib: StateLibrary, lib_file: Union[str, Path], names: Sequence[str] = (), *, sessions: int = 24,
         frames: int = 3600, seed: int = 1, copies: int = 2, keys: Sequence[str] = tuple(KEY_WEIGHTS),
         touch: bool = True, elf: Union[str, Path, None] = None, out: Union[str, Path, None] = None,
         say: Callable[[str], None] = print, map_screens: bool = False) -> Tuple[int, Path]:
    """Play ``sessions`` random sessions from the states ``names`` (all when empty; session i takes state i mod n and
    seed ``seed + i``) and write ``report.md`` and a folder per finding. Returns (findings, the output folder). An old
    state is made again first; SlotTimeout, or a state that cannot be made, ends the hunt with that error.

    With ``map_screens`` the sessions also look at the screens (which adds frames to them), and ``map.png``, ``map.md``
    and ``map.ini`` are written beside the report."""
    if sessions < 1 or copies < 1:
        raise ArgumentError("sessions and copies must be 1 or more")
    if not 1 <= frames <= MAX_FRAMES:
        raise ArgumentError(f"frames must be 1..{MAX_FRAMES}")
    unknown = [k for k in keys if k not in KEY_NAMES]
    if unknown or not keys:
        raise ArgumentError(f"unknown or no keys {unknown} (keys: {' '.join(KEY_NAMES)})")
    chosen = list(names) or [row.name for row in lib.status()]
    if not chosen:
        raise ArgumentError("the library has no states")
    folder = _out_folder(Path(lib_file), out, old=_written_model(lib) == "old")
    if map_screens:
        longest = frames + (frames // _huntmap.EVERY + 1) * _huntmap.LOOK_FRAMES
        if longest > MAX_FRAMES:
            raise ArgumentError(f"with a map a session runs up to {longest} frames, over {MAX_FRAMES}: use fewer frames")
        _no_map(folder)
    symbols_file, notes = _symbols_file(lib.app, elf)
    for note in notes:
        say(note)
    states = {name: lib.path(name, make=True) for name in chosen}
    if map_screens:
        notes = [*notes, "Map of the screens met: map.md, map.png and map.ini"]
    folder.mkdir(parents=True, exist_ok=True)
    work = Path(tempfile.mkdtemp(prefix="work-", dir=folder))       # only this is removed, never a folder found here
    plan = Plan(lib.app, states, folder, work, symbols_file, tuple(k for k in KEY_WEIGHTS if k in keys), touch,
                model=_written_model(lib), mapping=map_screens, speedup=_written_speedup(lib),
                **_written_settings(lib))
    return _hunt_in(plan, sessions, frames, seed, copies, say, notes, lib), folder


def replay(lib: StateLibrary, finding: Union[str, Path], *, elf: Union[str, Path, None] = None,
           say: Callable[[str], None] = print) -> bool:
    """Play a finding's ``steps.txt`` once in a new emulator. False only when the whole list ran with no failure;
    ``say`` tells what happened."""
    head, events = read_finding(finding)
    name = head["state"]
    if "unconfirmed" in head:
        say(f"this finding was never confirmed: {head['unconfirmed']}")
    symbols_file, notes = _symbols_file(lib.app, elf)
    for note in notes:
        say(note)
    states = {name: lib.path(name, make=True)}
    folder = Path(finding).resolve()
    work = Path(tempfile.mkdtemp(prefix="replay-", dir=folder))
    plan = Plan(lib.app, states, folder, work, symbols_file, tuple(head["keys"].split(",")), head["touch"] == "yes",
                model=_written_model(lib), speedup=_written_speedup(lib), **_written_settings(lib))
    try:
        with plan.runner(name, "run") as runner:
            outcome = runner(events)
    finally:
        shutil.rmtree(work, ignore_errors=True)
    if outcome.kind == "ok":
        say(f"nothing fails (was {head['key']})")
        return False
    if outcome.kind == "guest_exited":
        say(f"the app closed itself at frame {outcome.frame}, the failure was not reached (was {head['key']})")
    elif outcome.key == head["key"]:
        say(f"still fails: {outcome.key} at frame {outcome.frame}")
    else:
        say(f"fails differently: {outcome.key} at frame {outcome.frame} (was {head['key']})")
    return True
