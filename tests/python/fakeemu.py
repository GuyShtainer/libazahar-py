"""A stand-in for ``libazahar.Emulator`` that the holder tests run without a core.

It keeps a frame counter, writes tiny PNGs, remembers ``frame_total`` in saved states and appends a line to
``host.log`` per run. Environment (read at run time): ``LAZ_FAKE_STOP`` = ``fault`` | ``guest_exited`` | ``sd_text`` (only with a stop file) (the run stops
there) | ``guest_error`` | ``host_timeout`` (the run advances to ``LAZ_FAKE_AT``, then raises GuestError, carrying its
RunResult, or HostTimeout) | ``host_error`` (the run advances to ``LAZ_FAKE_AT``, then raises HostError) | ``film_error`` (while a film is on the run goes on to ``LAZ_FAKE_AT``, then the film fails) | ``film_end`` (the run ends as without it, by a stop text at ``LAZ_FAKE_AT`` too, runs ``LAZ_FAKE_TAIL`` drain frames, then the film fails) | ``raise:TEXT`` (a plain RuntimeError), ``LAZ_FAKE_BOOT_FAIL`` = 1 (the boot raises BootError), ``LAZ_FAKE_AT`` = the batch frame it stops at (default 1), ``LAZ_FAKE_BOOT_S`` = boot delay seconds,
``LAZ_FAKE_RUN_S`` = seconds each run takes, ``LAZ_FAKE_RUN_TOUCH`` = a file written when a run starts (before that delay), ``LAZ_FAKE_DRAIN`` = the k (frames) a save-state drains, ``LAZ_FAKE_SAVE_REFUSE`` = 1 (the save drains, then raises StateError), ``LAZ_FAKE_BREAK_AT`` = the batch frame a run stops at while a
breakpoint is set (one stop per ``breakpoints.add``; lane P's names: ``regs``, ``step``, ``breakpoints``, ``watchpoints``). ``memory.read`` is a stub (see FakeMemory).
The small controls of phase 25 go through the real ``_controls`` to ``_control``, which keeps their state (two cheats,
``one`` and ``two``) and notes every change in ``calls.json``; ``LAZ_FAKE_NO_CYCLES`` = 1 plays a core without ``cycles``,
``LAZ_FAKE_NO_APPS`` = 1 one older than lazpy.10 (see ``_app_step`` for the app calls).
With ``rewind=`` the fake calls its cutters as a run does (``before_part``, ``part_done``), keeps the held input of
every frame and has ``back`` and ``rewind_range``; ``LAZ_FAKE_REWIND_DRAIN`` = ``AT:K`` plays a point that drains K frames
after batch frame AT of a run.
``LAZ_FAKE_OPEN`` = 1 (opt-in) makes a breakpoint stop at batch frame N the way the host does (host/run.c): the frame it stops in is
left OPEN (``RunResult.frame_open`` 1), so the records of frames 1..N are applied and the run reports N - 1 frames. In this mode the fake keeps the held state the guest has
(the real ``fold``) and writes it to ``fake-held.json`` after every run.
"""
from __future__ import annotations

import base64
import functools
import json
import os
import struct
import time
from dataclasses import dataclass
from pathlib import Path
from types import SimpleNamespace
from typing import Any, Dict, List, Optional, Tuple

from libazahar import _controls, _split
from libazahar._stems import Stems
from libazahar.emulator import check_state_target
from libazahar.inputs import Buttons, Held, fold, held_after
from libazahar.memory import Memory
from libazahar._picture_in import load_picture
from libazahar.errors import ArgumentError, BootError, GuestError, GuestMemoryError, HostError, HostTimeout, NeedsLazpyCore, StateError
from libazahar.nfc import NfcState, check_tag
from libazahar._unwind import Frame
from libazahar.results import (AppEvent, Crash, MemoryFault, Picture, Running, RunResult, SaveInfo,
                               Shot, Stats)

_PNG = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR4nGP4z8DwHwAFAAH/q842iQAAAABJRU5ErkJggg==")


def _fake_tag(tag: Any) -> bytes:
    """The bytes of a tag file, checked as the real Emulator does (its error names the file)."""
    try:
        return check_tag(Path(tag).read_bytes())
    except ArgumentError as exc:
        raise ArgumentError(f"{tag}: {exc}") from None


@dataclass(frozen=True)
class FakeStop:
    """Lane P's ``StopInfo`` fields (the holder reads them by name)."""
    reason: str
    addr: int
    value: int
    size: int
    pc: int
    pc_exact: bool
    tid: int


@dataclass(frozen=True)
class FakeRegs:
    """Lane P's ``Registers``: ``r`` (16), ``cpsr``, ``fpscr``, ``fpexc``, ``vfp`` (64), ``tid``, ``pc``."""
    r: tuple
    cpsr: int
    fpscr: int
    fpexc: int
    vfp: tuple
    tid: int

    @property
    def pc(self) -> int:
        return self.r[15]


class FakePoints:
    """``Emulator.breakpoints`` / ``watchpoints``: records every call in ``emu.calls``."""

    def __init__(self, emu: Any, name: str) -> None:
        self._emu, self._name = emu, name
        self._rows: List[Any] = []

    def add(self, target: Any, length: int = 4, kind: str = "w") -> None:
        self._emu.note(self._name, "add", target, length, kind)
        self._rows.append(target if self._name == "breakpoints" else (target, length, kind))
        if self._name == "breakpoints":
            self._emu.armed = True

    def remove(self, target: Any) -> None:
        self._emu.note(self._name, "remove", target)
        self._rows = [row for row in self._rows if (row if self._name == "breakpoints" else row[0]) != target]

    def clear(self) -> None:
        self._emu.note(self._name, "clear")
        self._rows = []

    def __len__(self) -> int:
        return len(self._rows)

    def __iter__(self) -> Any:
        return iter(sorted(self._rows))


class FakeMemory:
    """``Emulator.memory`` for the holder tests: the byte at address A is ``(A + frame_total) & 0xFF`` (so a watch row
    changes between two ``do``s); pages from 0x10000000 to 0x10010000 are mapped, any other range raises
    GuestMemoryError."""

    def __init__(self, emu: Any) -> None:
        self._emu = emu
        # domains() and search() are the real Memory's, over this fake's read and a probe of the one mapped run
        self._real = Memory(lambda op, args: self.read(*args), None, self._probe)

    @staticmethod
    def _probe(addr: int, pages: int) -> bytes:
        bits = bytearray((pages + 7) // 8)
        for i in range(pages):
            if 0x10000000 <= addr + i * 4096 < 0x10010000:
                bits[i // 8] |= 1 << (i % 8)
        return bytes(bits)

    def domains(self) -> Any:
        return self._real.domains()

    def search(self, value: Any, **kwargs: Any) -> Any:
        return self._real.search(value, **kwargs)

    def read(self, addr: int, length: int) -> bytes:
        if not (0x10000000 <= addr and addr + length <= 0x10010000):
            raise GuestMemoryError(f"unmapped page in 0x{addr:08x}+{length}", addr, length)
        return bytes((addr + i + self._emu.frame_total) & 0xFF for i in range(length))

    def write(self, addr: int, data: bytes) -> None:
        self.read(addr, len(data))                          # the same mapped run
        self._emu.note("write", addr, data.hex())


class FakeRecording:
    """``Emulator.record``'s handle: no file is made."""

    def __init__(self, emu: Any, path: Any) -> None:
        self._emu, self.path, self.audio_path, self.frames = emu, Path(path), None, 0
        self._error: Any = None

    def __enter__(self) -> "FakeRecording":
        return self

    def __exit__(self, *exc: Any) -> None:
        self.stop()

    def stop(self) -> None:
        self._emu.note("record_stop", str(self.path))
        self._emu.film = None

    def fail(self) -> HostError:
        """The error of a film that cannot be written, kept as the real one keeps it."""
        self._error = HostError("the recording failed: fake")
        return self._error


class FakeEmu:
    """Same constructor keywords as ``Emulator``; no process, no core."""

    _rewind = None                                           # the fake keeps no points: see back()
    starts = 1
    _seen_frame: Optional[int] = None                        # the frame of the last picture() call

    def __init__(self, app: Any, workdir: Any, *, sd_seed: Any = None, state: Any = None, core: Any = None,
                 options: Any = None, timeout: float = 60, boot_timeout: float = 300, fresh_sd: bool = False,
                 elf: Any = None, cheats: Any = None, keyboard_text: Any = None, motion: bool = False,
                 stereo: bool = False, mic: Any = None, home: bool = False,
                 exact_watch: bool = False, camera: Any = None, nfc: Any = None, rewind: Any = None,
                 sd_links: Any = (), fixed_ids: bool = False, after_end: str = "close", net: str = "on",
                 app_memory: Any = None, **_: Any) -> None:
        time.sleep(float(os.environ.get("LAZ_FAKE_BOOT_S", "0")))
        if os.environ.get("LAZ_FAKE_BOOT_FAIL") == "1":
            raise BootError("fake boot failure")
        wanted = [name for name, on in (("home='hold'", home == "hold"), ("after_end='stay'", after_end == "stay"),
                                        ("net=", net != "on"), ("app_memory=", app_memory)) if on]
        if wanted and os.environ.get("LAZ_FAKE_NO_APPS") == "1":
            raise NeedsLazpyCore(f"{', '.join(wanted)} needs core lazpy.10 or newer")
        self._hold, self._stay = home == "hold", after_end == "stay"
        self._net = net
        self._app_state, self._closing, self._waiting = "running", False, []
        self.workdir = Path(workdir)
        self.pid = os.getpid()
        self.closed = False
        self.frame_total = 0
        self.memory = FakeMemory(self)
        self._log = self.workdir / "host.log"
        self._log.write_text("fake boot\n")
        seen = {"cheats": None if cheats is None else str(cheats), "keyboard_text": keyboard_text, "motion": bool(motion),
                "stereo": bool(stereo), "mic": None if mic is None else str(mic), "home": bool(home),
                "exact_watch": bool(exact_watch),
                **({} if not (self._hold or self._stay or net != "on" or app_memory) else
                   {"apps": {"home": home, "after_end": after_end, "net": net, "app_memory": app_memory}}),
                **({} if camera is None else {"camera": {which: str(path) for which, path in camera.items()}}),
                **({"sd_links": [rel for _, rel in sd_links]} if sd_links else {}),
                **({"fixed_ids": True} if fixed_ids else {})}
        self._links: tuple = tuple(SimpleNamespace(place=rel) for _, rel in sd_links)    # the linked files now
        self.film: Any = None                                   # the running FakeRecording
        self.rewinds = rewind is not None
        if rewind is not None:
            seen["rewind"] = [rewind.every, rewind.keep, rewind.max_mb]
        self._history: Dict[int, Held] = {}                     # rewind: frame_total -> the input held in that frame
        self._floor = 0                                         # rewind: nothing before the boot or the last load
        self.input_calls: List[Any] = []
        self.calls: List[Any] = []                              # every debug call, in order: (name, op, args...)
        self.breakpoints = FakePoints(self, "breakpoints")
        self.watchpoints = FakePoints(self, "watchpoints")
        self.armed = False
        self.held = Held()                                      # what the guest holds (LAZ_FAKE_OPEN mode only)
        self.pc = 0x1019DC
        self.stereo = bool(stereo)
        self.tag: Any = None if nfc is None else _fake_tag(nfc)  # the bytes on the reader
        for picture in (camera or {}).values():
            Path(picture).read_bytes()
        if mic is not None:                                     # the real Emulator converts the WAV at boot: read it now
            seen["mic_bytes"] = Path(mic).stat().st_size
        if cheats is not None:                                  # what the real Emulator does at boot: read the file now
            seen["cheats_text"] = Path(cheats).read_text() if Path(cheats).is_file() else None
        (self.workdir / "fake-boot.json").write_text(json.dumps(seen))
        (self.workdir / "env.json").write_text(json.dumps(sorted(os.environ)))     # what the holder's environment holds
        self._cutters: tuple = ()
        self._in_callback = self._in_group = False
        self._slider: Optional[float] = None
        self._switches: Dict[str, Any] = {"lid_get": 1, "battery_get": (5, 0, 0), "voice_mask": 0, "cheats": [0, 1]}
        self.voices = _controls.Voices(self._control, functools.partial(_split.changed, self), self._stems)
        if state is not None:
            placed = self._links
            self.load_state(state)
            self._links = placed                             # placed after the state boot, as the real one

    # ---- the small controls (phase 25) ----
    def _control(self, op: str, *args: Any) -> Any:
        state = self._switches
        if op == "cycles":
            if os.environ.get("LAZ_FAKE_NO_CYCLES") == "1":
                raise NeedsLazpyCore("cycles needs a newer core")
            return 1000 + self.frame_total
        if op == "cheat_count":
            return len(state["cheats"])
        if op == "cheat_get":
            return [b"one", b"two"][args[0]], state["cheats"][args[0]]
        if op in ("lid_get", "battery_get"):
            return state[op]
        if op == "tex_list":                        # one 8x8 RGBA8 texture and one 8x8 D16 depth target
            if not state.get("tex_watch"):
                raise StateError("azh_tex_list: textures are not watched (azh_tex_watch(1) first)")
            if self.frame_total == self._floor:     # no frame since the boot or a load
                return b"", 0
            rows = ((0, 0, 0x1800_0000, 8, 8, 0, 1, 8, 2), (4, 0, 0x1F00_0000, 8, 8, 0, 1, 8, 3))
            return b"".join(struct.pack("<16I", *row, *[0] * 7) for row in rows), 1
        if op == "draw_list":                       # one draw of four vertices into an RGBA8 240x400 target
            if not state.get("draw_watch"):
                raise StateError("azh_draw_list: draws are not watched (azh_draw_watch(1) first)")
            if self.frame_total == self._floor:     # no frame since the boot or a load
                return b"", 0
            return struct.pack("<32I", 0, 1, 4, 1, 0x1800_0000, 240, 400, 0, *[0] * 24), 0
        if op == "read_phys":
            return bytes(range(args[1]))
        self.note(op, *args)
        if op == "home_close":
            self._closing = True
        elif op == "home_resume":
            self.resume_app()
        elif op == "lid_set":
            state["lid_get"] = args[0]
        elif op == "battery_set":
            state["battery_get"] = tuple(old if new < 0 else new for old, new in zip(state["battery_get"], args))
        elif op == "cheat_set":
            state["cheats"][args[0]] = args[1]
        elif op == "tex_watch":
            state["tex_watch"] = args[0]
        elif op == "calls_watch":                   # (path, mode): no ring file is made here
            state["calls_watch"] = args[1]
        elif op == "draw_watch":
            state["draw_watch"] = args[0]
        return None

    def _stems(self, folder: str, frames: int, *, inputs: Any = (), voices: Any = None) -> Stems:
        """Files of one byte each; the state save's drain is ``LAZ_FAKE_DRAIN`` frames."""
        self.note("stems", folder, frames)
        self.frame_total += int(os.environ.get("LAZ_FAKE_DRAIN", "0"))
        out = Path(folder)
        out.mkdir(parents=True, exist_ok=True)
        files = {1: out / "voice-01.wav"}
        for path in (out / "mix.wav", *files.values()):
            path.write_bytes(b"x")
        return Stems(out, 32728, frames, out / "mix.wav", files, 1, 0)

    def _live(self) -> None:
        assert not self.closed

    def _address(self, spec: Any) -> int:
        try:
            return int(spec, 0) if isinstance(spec, str) else spec
        except ValueError:
            raise ArgumentError(f"symbol {spec}: no ELF given") from None

    def _frame_is_open(self) -> bool:
        return False

    @property
    def lid(self) -> str:
        return _controls.lid(self._control)

    @property
    def battery(self) -> _controls.Battery:
        return _controls.battery(self._control)

    @property
    def slider(self) -> Optional[float]:
        return self._slider

    @property
    def cycles(self) -> int:
        return _controls.cycles(self._control)

    @property
    def cheats(self) -> _controls.Cheats:
        return _controls.Cheats(self._control, functools.partial(_split.changed, self))

    @property
    def gpu(self) -> _controls.Gpu:
        return _controls.Gpu(self._control, functools.partial(_split.changed, self))

    @property
    def save_dir(self) -> Path:
        return self.workdir / "save"

    def record(self, path: Any, **options: Any) -> FakeRecording:
        self.note("record", str(path), options)
        self.film = FakeRecording(self, path)
        return self.film

    # ---- what runs (core lazpy.10); ``LAZ_FAKE_NO_APPS`` = 1 plays an older core ----
    def _apps(self, what: str) -> None:
        if os.environ.get("LAZ_FAKE_NO_APPS") == "1":
            raise NeedsLazpyCore(f"{what} needs core lazpy.10 or newer")

    @property
    def running(self) -> Optional[Running]:
        self._apps("running")
        return Running(0x000400000FF3FF00, "fake", None, self._app_state)

    @property
    def suspended(self) -> bool:
        return self.running.state == "suspended"

    def resume_app(self) -> None:
        self._apps("resume_app")
        if self._app_state != "suspended":
            raise StateError("no program is held: press HOME first")
        self.note("resume_app")
        self._app_state = "running"
        self._waiting.append("resume")

    def set_net(self, mode: str) -> None:
        self._apps("set_net")
        if mode not in ("on", "off", "loopback"):
            raise ArgumentError("set_net: the mode is 'on', 'off' or 'loopback'")
        self.note("set_net", mode)
        self._net = mode

    def _app_step(self, inputs: Any, stopped: str) -> Tuple[str, tuple, Optional[Crash]]:
        """The events of this run: HOME with ``home="hold"``, a resume, an asked-for close (unless ``LAZ_FAKE_NO_END``)
        and ``LAZ_FAKE_STOP`` = ``app_ended`` | ``app_crashed``."""
        kinds, self._waiting = self._waiting, []
        if self._hold and any(isinstance(item, Buttons) and int(item) & int(Buttons.HOME) for _, item in inputs):
            self._app_state = "suspended"
            kinds.append("suspend")
        stop = os.environ.get("LAZ_FAKE_STOP", "")
        ended = self._closing and os.environ.get("LAZ_FAKE_NO_END") != "1"
        if (ended or stop == "app_ended") and self._app_state != "ended":
            self._closing, self._app_state = False, "ended"
            kinds.append("end")
            stopped = "app_ended" if self._stay else stopped
        crash = None
        if stop == "app_crashed" and self._app_state != "crashed":
            self._app_state, stopped = "crashed", "app_crashed"
            kinds.append("crash")
            crash = Crash("data abort", 0x100004, 0x100105, 4, "main+0x4")
        events = tuple(AppEvent(self.frame_total, kind, 0x000400000FF3FF00, "fake") for kind in kinds)
        return stopped, events, crash

    def backtrace(self, tid: Any = None, *, limit: int = 64) -> Any:
        self.note("backtrace", tid, limit)
        return (Frame(pc=0x100000, function="main", file="a.c", line=3, how="pc", guessed=False),)

    def stats(self) -> Stats:
        return Stats(frames=self.frame_total, wall_s=0.0, user_s=0.0, sys_s=0.0, peak_rss=0, core_name="fake",
                     core_version="fake-lazpy.3", is_lazpy_core=True)

    def run(self, frames: int, inputs: Any = (), shots: Any = (), exact_inputs: bool = False,
            stop_on_fault: bool = False, stop_file: Any = None, stop_text: Any = None, audio: bool = False, **_: Any) -> RunResult:
        if os.environ.get("LAZ_FAKE_RUN_TOUCH"):
            Path(os.environ["LAZ_FAKE_RUN_TOUCH"]).write_text("x")
        time.sleep(float(os.environ.get("LAZ_FAKE_RUN_S", "0")))
        refuse = self.workdir / "argerr"                        # a file here makes the next run raise ArgumentError, once
        if refuse.exists():
            refuse.unlink()
            raise ArgumentError("planted: the emulator refused the run")
        self.note_input("run", *[f"{frame}:{item!r}" for frame, item in inputs])
        stop = os.environ.get("LAZ_FAKE_STOP", "")
        at = int(os.environ.get("LAZ_FAKE_AT", "1"))
        if stop.startswith("raise:"):
            raise RuntimeError(stop[6:])
        if stop in ("guest_error", "host_timeout", "host_error") or (stop == "film_error" and self.film is not None):
            first = self.frame_total + 1
            self.frame_total += min(at, frames)
            if stop == "film_error":
                if self.rewinds:
                    self._rewind_run(first, min(at, frames), list(inputs), frames)
                raise self.film.fail()
            if stop == "host_error":
                raise HostError("cannot read the SD file log.txt: fake")
            if stop == "host_timeout":
                raise HostTimeout("run", 1.0)
            raise GuestError("fake guest error", RunResult(
                frames=min(at, frames), stopped_by="guest_error", first_frame=first, last_frame=self.frame_total,
                frame_total=self.frame_total, vblanks=min(at, frames), wall_s=0.0, message="", shots={}, fault=None))
        count, stopped, fault = frames, "frames", None
        if stop in ("sd_text", "film_end") and stop_file is not None and at <= frames:     # the text shows up at frame ``at``
            count, stopped = at, "sd_text"
        if stop in ("fault", "guest_exited") and at <= frames and (stop != "fault" or stop_on_fault):
            count, stopped = at, stop
            if stop == "fault":
                fault = MemoryFault(addr=4, pc=0x100000, kind="load", size=4, frame=self.frame_total + at, count=1)
        first = self.frame_total + 1
        self.frame_total += count
        if self.rewinds:
            self._rewind_run(first, count, list(inputs), frames)
        if stop == "film_end" and self.film is not None:
            self.frame_total += int(os.environ.get("LAZ_FAKE_TAIL", "0"))
            raise self.film.fail()
        made: Dict[int, Shot] = {}
        for frame in shots:
            if frame <= count:
                made[frame] = self._write(self.workdir / "shots" / f"shot_{first - 1 + frame:06d}", first - 1 + frame)
        with open(self._log, "a") as handle:
            handle.write(f"run {first}..{self.frame_total} {stopped}\n")
            if stop_file is not None:
                handle.write(f"stop {stop_file}:{stop_text}\n")
        if stopped == "guest_exited":
            self.closed = True
        broke = os.environ.get("LAZ_FAKE_BREAK_AT")
        opened = os.environ.get("LAZ_FAKE_OPEN") == "1"
        if opened:
            records, _ = fold(list(inputs), frames, self.held, home=True)
            stop_here = bool(broke and self.armed and len(self.breakpoints) and int(broke) <= count and stopped == "frames")
            self.held = held_after(records, int(broke) if stop_here else count, self.held)     # an open frame's records are applied
            (self.workdir / "fake-held.json").write_text(json.dumps({"buttons": int(self.held.buttons),
                                                                     "touch_down": self.held.touch_down}))
            if stop_here:
                self.frame_total -= count - (int(broke) - 1)
                count = int(broke) - 1
                self.armed = False
                self.pc = self.breakpoints._rows[0]
                result = RunResult(frames=count, stopped_by="breakpoint", first_frame=first, last_frame=self.frame_total,
                                   frame_total=self.frame_total, vblanks=count, wall_s=0.0, message="", shots={}, fault=None,
                                   frame_open=1)
                object.__setattr__(result, "stop", FakeStop("breakpoint", 0, 0, 0, self.pc, True, 1))
                return result
        if broke and self.armed and len(self.breakpoints) and int(broke) <= count and stopped == "frames":
            at_stop = int(broke)
            self.frame_total -= count - at_stop
            self.armed = False
            self.pc = self.breakpoints._rows[0]
            made = {frame: shot for frame, shot in made.items() if frame <= at_stop}
            result = RunResult(frames=at_stop, stopped_by="breakpoint", first_frame=first, last_frame=self.frame_total,
                               frame_total=self.frame_total, vblanks=at_stop, wall_s=0.0, message="", shots=made,
                               fault=None)
            object.__setattr__(result, "stop", FakeStop("breakpoint", 0, 0, 0, self.pc, True, 1))
            return result
        stopped, events, crash = self._app_step(inputs, stopped)
        return RunResult(frames=count, stopped_by=stopped, first_frame=first, last_frame=self.frame_total,
                         frame_total=self.frame_total, vblanks=count, wall_s=0.0, message="", shots=made, fault=fault,
                         events=events, crash=crash,
                         audio=self._audio(count) if audio else None, audio_rate=32000 if audio else 0)

    def _rewind_run(self, first: int, count: int, inputs: list, frames: int) -> None:
        """The cutter calls of a run of ``count`` frames from ``first``, cut in two by a drain when one is asked for."""
        at, _, drain = os.environ.get("LAZ_FAKE_REWIND_DRAIN", "0:0").partition(":")
        parts = [(first, count)]
        if 0 < int(at) < count:
            parts = [(first, int(at)), (first + int(at) + int(drain), count - int(at))]
            self.frame_total += int(drain)
        records, after = fold(inputs, frames, self.held, home=True)
        done = 0
        for start, length in parts:
            for cutter in self._cutters:
                cutter.before_part(start - 1, False)
            for index in range(length):
                self._history[start + index] = held_after(records, done + index + 1, self.held)
            for cutter in self._cutters:
                cutter.part_done(_split.Part(start, length, 0, self.held, b"", (), True))
            done += length
        self._keep_held(held_after(records, count, self.held))

    def _keep_held(self, held: Held) -> None:
        self.held = held
        (self.workdir / "fake-held.json").write_text(json.dumps({"buttons": int(held.buttons),
                                                                 "touch_down": held.touch_down}))

    @property
    def rewind_range(self) -> "tuple[int, int]":
        return min(self._floor + 1, self.frame_total), self.frame_total

    def back(self, frames: int) -> int:
        self.note("back", frames)
        self.frame_total -= frames
        self._keep_held(self._history.get(self.frame_total, Held()))
        _split.changed(self, "load", ())
        return self.frame_total

    @staticmethod
    def _audio(count: int) -> Any:
        from array import array
        return array("h", [(i % 200) - 100 for i in range(count * 20)])      # 10 stereo frames per run frame

    def _write(self, stem: Path, total: int) -> Shot:
        stem.parent.mkdir(parents=True, exist_ok=True)
        top, bottom = Path(f"{stem}_top.png"), Path(f"{stem}_bottom.png")
        top.write_bytes(_PNG)
        bottom.write_bytes(_PNG)
        right = Path(f"{stem}_right.png") if self.stereo else None
        if right is not None:
            right.write_bytes(_PNG + b"right")
        return Shot(frame=0, top=top, bottom=bottom, frame_total=total, right=right)

    def shot(self, stem: Any) -> "tuple[Path, ...]":
        made = self._write(Path(stem), self.frame_total)
        return (made.top, made.bottom) + ((made.right,) if made.right is not None else ())

    def note_input(self, *row: Any) -> None:
        """Append one input-related call (run inputs, set_input, state ops) to ``input-calls.json`` (laz-1500 tests)."""
        self.input_calls.append([row[0], *[str(v) for v in row[1:]]])
        (self.workdir / "input-calls.json").write_text(json.dumps(self.input_calls))

    def note(self, *row: Any) -> None:
        """Record one debug call in ``calls`` and in ``calls.json`` (the holder is another process)."""
        self.calls.append(list(row))
        (self.workdir / "calls.json").write_text(json.dumps(self.calls))

    def regs(self, tid: Any = None) -> FakeRegs:
        self.note("regs", tid)
        return FakeRegs(r=tuple(range(15)) + (self.pc,), cpsr=0x30, fpscr=0, fpexc=0, vfp=(0,) * 64, tid=1 if tid is None else tid)

    def step(self, n: int = 1) -> FakeStop:
        self.note("step", n)
        self.pc += 4 * n
        return FakeStop("frames", 0, 0, 0, self.pc, True, 1)

    def _need_devices(self) -> None:
        """The refusals every camera and tag call shares: ``LAZ_FAKE_NO_DEVICES`` = 1 plays a core without the calls."""
        if os.environ.get("LAZ_FAKE_NO_DEVICES") == "1":
            raise NeedsLazpyCore("camera / nfc needs core lazpy.5")

    def set_camera(self, picture: Any, which: str = "all") -> None:
        self._need_devices()
        if picture is not None:
            load_picture(picture)
        self.note("set_camera", None if picture is None else str(picture), which, self.frame_total)

    def nfc_place(self, tag: Any) -> None:
        self._need_devices()
        data = _fake_tag(tag)
        if self.tag is not None:
            raise StateError("a tag is on the reader: nfc_remove() first")
        self.tag = data
        self.note("nfc_place", str(tag), self.frame_total)

    def nfc_read(self) -> bytes:
        self._need_devices()
        if self.tag is None:
            raise StateError("no tag on the reader")
        self.note("nfc_read", self.frame_total)
        return self.tag

    def nfc_remove(self) -> bytes:
        self._need_devices()
        if self.tag is None:
            raise StateError("no tag on the reader")
        data, self.tag = self.tag, None
        self.note("nfc_remove", self.frame_total)
        return data

    def nfc_state(self) -> NfcState:
        self._need_devices()
        self.note("nfc_state", self.frame_total)
        return NfcState("searching" if self.tag is None else "found", self.tag is not None)

    def threads(self) -> Any:
        from libazahar.results import ThreadInfo
        return (ThreadInfo(tid=1, pid=0xFFFFFFFF, status=1, status_name="running", core=0, priority=48, is_current=True,
                           pc=0x100000, lr=0x100004, sp=0x0FFFF000, cpsr=0x30),)

    def set_input(self, **kwargs: Any) -> None:
        self.note_input("set_input", *[f"{k}={v!r}" for k, v in sorted(kwargs.items())])

    def _replace_shadowed(self, seed: Any, skip: Any = ()) -> None:
        self.note("replace_shadowed", None if seed is None else str(seed), list(skip))

    def save_state(self, path: Any, timeout: Any = None, *, leave_links_out: bool = False) -> SaveInfo:
        check_state_target(Path(path))                        # the real one's first step
        self.note_input("save_state")
        if leave_links_out:
            assert self._links, "the real one refuses: no file is linked"
            self.note("leave_links_out", [link.place for link in self._links])
        k = int(os.environ.get("LAZ_FAKE_DRAIN", "0"))        # the frames a real save-state drains (k)
        self.frame_total += k
        if os.environ.get("LAZ_FAKE_SAVE_REFUSE") == "1":
            raise StateError("planted: the save is refused after its drain")
        Path(path).write_text(str(self.frame_total))
        return SaveInfo(path=Path(path), k=k, frame_total=self.frame_total)

    def load_state(self, path: Any, timeout: Any = None) -> None:
        self.note_input("load_state")
        self._links = ()                                      # the real one, for a whole state
        self.frame_total = self._floor = int(Path(path).read_text())

    def reboot(self) -> None:
        """A cold boot: the same card, frame counts from 0; it also brings a closed emulator back."""
        self.note_input("reboot")
        self.tag, self.closed, self.frame_total, self._seen_frame = None, False, 0, None
        self.starts += 1
        with self._log.open("a") as handle:
            handle.write("reboot\n")

    def picture(self) -> Picture:
        """The screens stand still until a frame has run."""
        changed = self._seen_frame != self.frame_total
        self._seen_frame = self.frame_total
        return Picture(b"", b"", b"" if self.stereo else None, self.frame_total, changed, changed)

    def inject(self, kind: str, *, tid: Any = None) -> Any:
        self.note("inject", kind, tid)
        return SimpleNamespace(kind=kind, tid=tid, undo=lambda: self.note("undo", kind))

    def sd_read_only(self, on: bool) -> None:
        self.note("sd_read_only", on)

    def reset(self) -> None:
        """The core's reset: the frame counter keeps going, the log gets a line."""
        self.note_input("reset")
        self.tag = None
        self.starts += 1
        self._seen_frame = None
        with self._log.open("a") as handle:
            handle.write(f"reset at frame {self.frame_total}\n")

    def close(self) -> None:
        self.closed = True
