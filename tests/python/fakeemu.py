"""A stand-in for ``libazahar.Emulator`` that the holder tests run without a core.

It keeps a frame counter, writes tiny PNGs, remembers ``frame_total`` in saved states and appends a line to
``host.log`` per run. Environment (read at run time): ``LAZ_FAKE_STOP`` = ``fault`` | ``guest_exited`` | ``sd_text`` (only with a stop file) (the run stops
there) | ``guest_error`` | ``host_timeout`` (the run advances to ``LAZ_FAKE_AT``, then raises GuestError, carrying its
RunResult, or HostTimeout) | ``raise:TEXT`` (a plain RuntimeError), ``LAZ_FAKE_BOOT_FAIL`` = 1 (the boot raises BootError), ``LAZ_FAKE_AT`` = the batch frame it stops at (default 1), ``LAZ_FAKE_BOOT_S`` = boot delay seconds,
``LAZ_FAKE_RUN_S`` = seconds each run takes, ``LAZ_FAKE_DRAIN`` = the k (frames) a save-state drains. ``memory.read`` is a stub (see FakeMemory).
"""
from __future__ import annotations

import base64
import json
import os
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

from libazahar.memory import Memory
from libazahar.errors import BootError, GuestError, GuestMemoryError, HostTimeout
from libazahar.results import MemoryFault, RunResult, SaveInfo, Shot, Stats

_PNG = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR4nGP4z8DwHwAFAAH/q842iQAAAABJRU5ErkJggg==")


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


class FakeEmu:
    """Same constructor keywords as ``Emulator``; no process, no core."""

    def __init__(self, app: Any, workdir: Any, *, sd_seed: Any = None, state: Any = None, core: Any = None,
                 options: Any = None, timeout: float = 60, boot_timeout: float = 300, fresh_sd: bool = False,
                 elf: Any = None, cheats: Any = None, keyboard_text: Any = None, motion: bool = False,
                 stereo: bool = False, mic: Any = None, **_: Any) -> None:
        time.sleep(float(os.environ.get("LAZ_FAKE_BOOT_S", "0")))
        if os.environ.get("LAZ_FAKE_BOOT_FAIL") == "1":
            raise BootError("fake boot failure")
        self.workdir = Path(workdir)
        self.pid = os.getpid()
        self.closed = False
        self.frame_total = 0
        self.memory = FakeMemory(self)
        self._log = self.workdir / "host.log"
        self._log.write_text("fake boot\n")
        seen = {"cheats": None if cheats is None else str(cheats), "keyboard_text": keyboard_text, "motion": bool(motion),
                "stereo": bool(stereo), "mic": None if mic is None else str(mic)}
        self.stereo = bool(stereo)
        if mic is not None:                                     # the real Emulator converts the WAV at boot: read it now
            seen["mic_bytes"] = Path(mic).stat().st_size
        if cheats is not None:                                  # what the real Emulator does at boot: read the file now
            seen["cheats_text"] = Path(cheats).read_text() if Path(cheats).is_file() else None
        (self.workdir / "fake-boot.json").write_text(json.dumps(seen))
        (self.workdir / "env.json").write_text(json.dumps(sorted(os.environ)))     # what the holder's environment holds
        if state is not None:
            self.load_state(state)

    def stats(self) -> Stats:
        return Stats(frames=self.frame_total, wall_s=0.0, user_s=0.0, sys_s=0.0, peak_rss=0, core_name="fake",
                     core_version="fake-lazpy.3", is_lazpy_core=True)

    def run(self, frames: int, inputs: Any = (), shots: Any = (), exact_inputs: bool = False,
            stop_on_fault: bool = False, stop_file: Any = None, stop_text: Any = None, audio: bool = False, **_: Any) -> RunResult:
        time.sleep(float(os.environ.get("LAZ_FAKE_RUN_S", "0")))
        stop = os.environ.get("LAZ_FAKE_STOP", "")
        at = int(os.environ.get("LAZ_FAKE_AT", "1"))
        if stop.startswith("raise:"):
            raise RuntimeError(stop[6:])
        if stop in ("guest_error", "host_timeout"):
            first = self.frame_total + 1
            self.frame_total += min(at, frames)
            if stop == "host_timeout":
                raise HostTimeout("run", 1.0)
            raise GuestError("fake guest error", RunResult(
                frames=min(at, frames), stopped_by="guest_error", first_frame=first, last_frame=self.frame_total,
                frame_total=self.frame_total, vblanks=min(at, frames), wall_s=0.0, message="", shots={}, fault=None))
        count, stopped, fault = frames, "frames", None
        if stop == "sd_text" and stop_file is not None and at <= frames:     # the text shows up at frame ``at``
            count, stopped = at, "sd_text"
        if stop in ("fault", "guest_exited") and at <= frames and (stop != "fault" or stop_on_fault):
            count, stopped = at, stop
            if stop == "fault":
                fault = MemoryFault(addr=4, pc=0x100000, kind="load", size=4, frame=self.frame_total + at, count=1)
        first = self.frame_total + 1
        self.frame_total += count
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
        return RunResult(frames=count, stopped_by=stopped, first_frame=first, last_frame=self.frame_total,
                         frame_total=self.frame_total, vblanks=count, wall_s=0.0, message="", shots=made, fault=fault,
                         audio=self._audio(count) if audio else None, audio_rate=32000 if audio else 0)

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

    def threads(self) -> Any:
        from libazahar.results import ThreadInfo
        return (ThreadInfo(tid=1, pid=0xFFFFFFFF, status=1, status_name="running", core=0, priority=48, is_current=True,
                           pc=0x100000, lr=0x100004, sp=0x0FFFF000, cpsr=0x30),)

    def set_input(self, **_: Any) -> None:
        return None

    def save_state(self, path: Any, timeout: Any = None) -> SaveInfo:
        k = int(os.environ.get("LAZ_FAKE_DRAIN", "0"))        # the frames a real save-state drains (k)
        self.frame_total += k
        Path(path).write_text(str(self.frame_total))
        return SaveInfo(path=Path(path), k=k, frame_total=self.frame_total)

    def load_state(self, path: Any, timeout: Any = None) -> None:
        self.frame_total = int(Path(path).read_text())

    def reset(self) -> None:
        """The core's reset: the frame counter keeps going, the log gets a line."""
        with self._log.open("a") as handle:
            handle.write(f"reset at frame {self.frame_total}\n")

    def close(self) -> None:
        self.closed = True
