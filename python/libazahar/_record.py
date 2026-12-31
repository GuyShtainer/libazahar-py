"""Video recording: ``Emulator.record`` (docs/plans/phase-20.md sections 1 and 3, steps 2.2 and 2.3).

A :class:`Recorder` is a cutter of the batch splitter: at each frame that is a multiple of ``every`` it takes a raw shot
and hands the picture to the user's own ffmpeg (``.mp4 .mkv .mov .webm``) or to our animated PNG writer (``.png``, with
the sound in ``<name>.wav`` beside it). Sound stays in step with the picture: the core gives no samples while the app's
sound is off, so silence is written there, and also for frames that ran outside ``run`` or whose sound was lost.
Everything is written under temporary names beside the target and takes its name only when it is whole.
"""
from __future__ import annotations

import contextlib
import os
import queue
import signal
import subprocess
import sys
import threading
import time
import uuid
import warnings
import wave
from pathlib import Path
from typing import TYPE_CHECKING, Any, List, Optional, Sequence, Tuple, Union

from . import _abi, _job, _split, _wav
from ._apng import FPS_DEN, FPS_NUM, ApngWriter
from ._client import Wait
from .emulator import DEFAULT_EVERY, MAX_EVERY, _flag, _index, _seconds
from .errors import ArgumentError, HostError, LibAzaharError, StateError
from .results import RunResult

if TYPE_CHECKING:
    from .emulator import Emulator

__all__ = ["Recording", "record"]

VIDEO_SUFFIXES = (".mp4", ".mkv", ".mov", ".webm")
RATE_FALLBACK = 32728                   # the core's sound rate, used when no run has told it
MISSING_FRAMES = 1.5                    # sound missing between two looks up to this many frames is jitter, not silence
QUEUE_FRAMES = 32                       # pictures that may wait for the encoder (24 MB at both screens)
POLL_S = 0.05
TAIL_BYTES = 2000                       # of ffmpeg's error output, quoted in the HostError
TOP_W, BOTTOM_W, SCREEN_H = 400, 320, 240
SIZES = {"both": (TOP_W, 2 * SCREEN_H), "top": (TOP_W, SCREEN_H), "bottom": (BOTTOM_W, SCREEN_H)}
_SIDE = b"\x00\x00\x00\xff" * ((TOP_W - BOTTOM_W) // 2)        # opaque black left and right of the bottom screen


def find_ffmpeg(ffmpeg: Union[str, Path, None]) -> List[str]:
    """The ffmpeg to start: ``ffmpeg``, else ``LAZ_FFMPEG``, else the first on ``PATH``. A name without a folder is
    looked up on ``PATH``; one with a folder is taken as it is. HostError when there is none.

    The search is our own: only absolute ``PATH`` entries, so a program in the current folder is never picked up."""
    given = ffmpeg if ffmpeg is not None else os.environ.get("LAZ_FFMPEG")
    if given:
        if not os.path.dirname(given):
            found = _on_path(str(given))
            if found is not None:
                return [found]
            raise HostError(f"record(): no {given} on PATH; name your ffmpeg with ffmpeg= or LAZ_FFMPEG, or record to "
                            "a .png file, which needs none")
        path = Path(given).resolve()
        if path.is_file() and os.access(path, os.X_OK):
            return [str(path)]
        raise HostError(f"record(): {path} is not a program; name your ffmpeg with ffmpeg= or LAZ_FFMPEG, or record to "
                        "a .png file, which needs none")
    found = _on_path("ffmpeg")
    if found is not None:
        return [found]
    raise HostError("record(): no ffmpeg found (ffmpeg=, LAZ_FFMPEG, PATH); install it, or record to a .png file, "
                    "which needs none")


def _on_path(name: str) -> Optional[str]:
    """The first program ``name`` in an absolute ``PATH`` entry, else None. ``shutil.which`` would also look in the
    current folder on Windows."""
    if sys.platform == "win32" and not os.path.splitext(name)[1]:
        name += ".exe"
    for folder in os.environ.get("PATH", os.defpath).split(os.pathsep):
        candidate = os.path.join(folder, name)
        if os.path.isabs(folder) and os.path.isfile(candidate) and os.access(candidate, os.X_OK):
            return candidate
    return None


def check_resolution(options: Sequence[Tuple[str, str]], who: str = "record") -> None:
    """``options``: the core's (key, value) pairs of this boot, in the order they were set (the last one wins).
    ArgumentError for a resolution factor other than 1 without side-by-side stereo: no raw picture can be taken there.
    ``who`` names the refused call."""
    last = dict(options)
    factor = last.get("citra_resolution_factor", "1")
    if factor != "1" and last.get("citra_render_3d") != "side-by-side-full":
        raise ArgumentError(f"{who}(): citra_resolution_factor={factor} cannot be filmed; use 1, or stereo=True")


class _Failed(Exception):
    """ffmpeg did not do its job; the text says how."""


def _spawn(argv: Sequence[str], stderr: Path, stdin: int) -> subprocess.Popen:
    """Start ffmpeg away from our terminal: a Ctrl-C must not reach it, and on Windows it dies with us."""
    options: dict = {"stdin": stdin, "stdout": subprocess.DEVNULL}
    if sys.platform == "win32":
        options["creationflags"] = subprocess.CREATE_NO_WINDOW
    else:
        options["start_new_session"] = True
    try:
        with open(stderr, "wb") as log:
            proc = subprocess.Popen(list(argv), stderr=log, **options)
    except OSError:
        _unlink([stderr])
        raise
    _job.assign(proc)
    return proc


def _kill(proc: subprocess.Popen) -> None:
    """End ffmpeg (on POSIX with whatever it started) and reap it."""
    if proc.poll() is None:
        if sys.platform == "win32":
            proc.kill()
        else:
            try:
                os.killpg(proc.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
    proc.wait()


def _failure(proc: subprocess.Popen, what: str, stderr: Path) -> _Failed:
    """Kill ``proc`` if it still runs and describe what happened, with its exit code and last error lines."""
    _kill(proc)
    try:
        tail = stderr.read_bytes()[-TAIL_BYTES:].decode("utf-8", "replace").strip()
    except OSError:
        tail = ""
    return _Failed(f"ffmpeg {what} (exit code {proc.returncode}): {tail or 'it wrote no error text'}")


def _wait_growing(proc: subprocess.Popen, output: Path, timeout: float, stderr: Path) -> None:
    """Wait for ffmpeg to finish ``output``. The time limit counts from the last growth of that file."""
    size, grown = -1, time.monotonic()
    while True:
        try:
            code = proc.wait(POLL_S)
            break
        except subprocess.TimeoutExpired:
            now_size = output.stat().st_size if output.exists() else 0
            if now_size > size:
                size, grown = now_size, time.monotonic()
            elif time.monotonic() - grown > timeout:
                raise _failure(proc, f"wrote nothing for {timeout:g} s and was killed", stderr) from None
    if code != 0 or not output.is_file() or output.stat().st_size == 0:
        raise _failure(proc, "could not finish the file", stderr)


def _unlink(paths: Sequence[Path]) -> None:
    """Remove temporary files. One that cannot be removed stays; no error replaces the one that brought us here."""
    for path in paths:
        with contextlib.suppress(OSError):
            path.unlink(missing_ok=True)


class _Encoder:
    """One ffmpeg that takes raw pictures on its input, fed by a thread so that a full pipe cannot block us for ever."""

    def __init__(self, argv: Sequence[str], output: Path, stderr: Path, timeout: float) -> None:
        self._output, self._stderr, self._timeout = output, stderr, timeout
        self._proc = _spawn(argv, stderr, subprocess.PIPE)
        self._queue: "queue.Queue[Optional[bytes]]" = queue.Queue(QUEUE_FRAMES)
        self._progress = time.monotonic()           # when ffmpeg last took a picture
        self._broken = False                        # the pipe is gone
        self._thread = threading.Thread(target=self._feed, name="lazpy-ffmpeg", daemon=True)
        self._thread.start()

    def _feed(self) -> None:
        assert self._proc.stdin is not None
        try:
            while True:
                picture = self._queue.get()
                if picture is None:
                    self._proc.stdin.close()
                    return
                self._proc.stdin.write(picture)
                self._proc.stdin.flush()
                self._progress = time.monotonic()
        except (OSError, ValueError):               # ffmpeg is gone (EPIPE; EINVAL on Windows)
            self._broken = True

    def _check(self) -> None:
        if self._broken or self._proc.poll() is not None:
            try:
                self._proc.wait(1.0)                # a broken pipe comes just before the exit: take its own code
            except subprocess.TimeoutExpired:
                pass
            raise _failure(self._proc, "stopped taking pictures", self._stderr)

    def _check_stall(self, since: float) -> None:
        if time.monotonic() - max(since, self._progress) > self._timeout:
            raise _failure(self._proc, f"took no picture for {self._timeout:g} s and was killed", self._stderr)

    def put(self, picture: Optional[bytes]) -> None:
        """Queue one picture (None: no more follow). Waits while the encoder is behind."""
        self._check()
        since = time.monotonic()
        while True:
            try:
                self._queue.put(picture, timeout=POLL_S)
                return
            except queue.Full:
                self._check()
                self._check_stall(since)

    def finish(self) -> None:
        """Flush, close the input and wait until the file is whole."""
        self.put(None)
        since = time.monotonic()
        while self._thread.is_alive():
            self._thread.join(POLL_S)
            self._check_stall(since)
        if self._broken:
            self._check()
        _wait_growing(self._proc, self._output, self._timeout, self._stderr)

    def abort(self) -> None:
        _kill(self._proc)
        if self._thread.is_alive():
            try:
                self._queue.put_nowait(None)        # wakes a feeder that waits for a picture
            except queue.Full:
                pass                                # it is writing: the dead pipe ends it
            self._thread.join(self._timeout)


class _Sound:
    """The WAV file of one recording. Silence is counted in frames and turned into samples once the rate is known."""

    def __init__(self, path: Path) -> None:
        self.path = path
        self._wave: Optional[wave.Wave_write] = None
        self._rate = 0
        self._silent_frames = 0             # asked for so far
        self._silent_samples = 0            # written so far: always the whole number for the frames, so no drift

    def add(self, pcm: bytes, rate: int, gaps: Sequence[Tuple[int, int]]) -> None:
        """One run's samples (16-bit stereo) with ``gaps``: (sample position in ``pcm``, frames of silence), in order."""
        if rate and not self._rate:
            self._rate = rate
        done = 0
        for position, frames in gaps:
            self._write(pcm[done:position * 4])
            done = position * 4
            self._silent_frames += frames
            self._write_silence()
        self._write(pcm[done:])

    def _write_silence(self) -> None:
        if not self._rate:
            return
        total = self._silent_frames * self._rate * FPS_DEN // FPS_NUM
        missing, self._silent_samples = total - self._silent_samples, total
        while missing > 0:
            block = min(missing, 65536)
            self._open().writeframesraw(bytes(4 * block))
            missing -= block

    def _write(self, pcm: bytes) -> None:
        if pcm:
            self._write_silence()           # silence that was noted before the rate was known comes first
            self._open().writeframesraw(pcm)

    def _open(self) -> "wave.Wave_write":
        if self._wave is None:
            self._wave = wave.open(str(self.path), "wb")
            self._wave.setnchannels(2)
            self._wave.setsampwidth(2)
            self._wave.setframerate(self._rate)
        return self._wave

    def close(self) -> None:
        self._rate = self._rate or RATE_FALLBACK
        self._write_silence()
        self._open().close()

    def abort(self) -> None:
        if self._wave is not None:
            with contextlib.suppress(OSError):
                self._wave.close()


class _VideoFile:
    """The picture (and then the sound) put into a video file by ffmpeg."""

    def __init__(self, command: Sequence[str], path: Path, workdir: Path, size: Tuple[int, int], every: int,
                 sound: bool, timeout: float) -> None:
        tag = uuid.uuid4().hex[:8]
        stem = f"{path.stem}.lazpy-{tag}"
        self._command, self._path, self._timeout = list(command), path, timeout
        self._video = path.with_name(f"{stem}.video{path.suffix}")
        self._joined = path.with_name(f"{stem}.joined{path.suffix}")
        self._stderr = workdir / f"record-{tag}.stderr"
        self.sound = _Sound(path.with_name(f"{stem}.sound.wav")) if sound else None
        argv = [*self._command, "-hide_banner", "-loglevel", "error", "-y", "-f", "rawvideo", "-pixel_format", "rgba",
                "-video_size", f"{size[0]}x{size[1]}", "-framerate", f"{FPS_NUM}/{FPS_DEN * every}", "-i", "pipe:0",
                "-an", "-pix_fmt", "yuv420p", str(self._video)]
        self._encoder = _Encoder(argv, self._video, self._stderr, timeout)
        self._joiner: Optional[subprocess.Popen] = None     # the ffmpeg that joins the sound
        self._kept: Optional[Path] = None           # a finished film that could not take its name

    def add(self, picture: bytes, count: int) -> None:
        for _ in range(count):
            self._encoder.put(picture)

    def finish(self) -> None:
        self._encoder.finish()
        whole = self._video
        if self.sound is not None:
            self.sound.close()
            argv = [*self._command, "-hide_banner", "-loglevel", "error", "-y", "-i", str(self._video), "-i",
                    str(self.sound.path), "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy", str(self._joined)]
            self._joiner = _spawn(argv, self._stderr, subprocess.DEVNULL)
            _wait_growing(self._joiner, self._joined, self._timeout, self._stderr)
            whole = self._joined
        try:
            os.replace(whole, self._path)
        except OSError as exc:
            self._kept = whole
            raise _Failed(f"{exc}; the finished film is kept as {whole}") from exc
        self._remove()

    def abort(self) -> None:
        self._encoder.abort()
        if self._joiner is not None:
            _kill(self._joiner)                     # a Ctrl-C does not reach it, and it writes to a file we remove
        if self.sound is not None:
            self.sound.abort()
        self._remove()

    def _remove(self) -> None:
        temporaries = [self._video, self._joined, self._stderr]
        if self.sound is not None:
            temporaries.append(self.sound.path)
        _unlink([path for path in temporaries if path != self._kept])


class _PngFile:
    """An animated PNG, with the sound in a WAV file beside it."""

    def __init__(self, path: Path, size: Tuple[int, int], every: int, sound: bool) -> None:
        stem = f"{path.stem}.lazpy-{uuid.uuid4().hex[:8]}"
        self._path, self._every = path, every
        self._part = path.with_name(f"{stem}.part.png")
        self.sound = _Sound(path.with_name(f"{stem}.sound.wav")) if sound else None
        self._writer = ApngWriter(self._part, *size)
        self._kept: Tuple[Path, ...] = ()           # finished files that could not take their names

    def add(self, picture: bytes, count: int) -> None:
        self._writer.add(picture, count * self._every)

    def finish(self) -> None:
        self._writer.close()
        if self.sound is not None:
            self.sound.close()
        moves = [(self._part, self._path)]
        if self.sound is not None:                  # the sound first: if that fails, neither file is changed
            moves.insert(0, (self.sound.path, self._path.with_suffix(".wav")))
        for done, (source, target) in enumerate(moves):
            try:
                os.replace(source, target)
            except OSError as exc:
                self._kept = tuple(temporary for temporary, _ in moves[done:])
                text = f"{exc}; the finished film is kept as {' and '.join(map(str, self._kept))}"
                if done:
                    text += f", its sound is {moves[0][1]}"
                raise _Failed(text) from exc

    def abort(self) -> None:
        self._writer.abort()
        temporaries = [self._part]
        if self.sound is not None:
            self.sound.abort()
            temporaries.append(self.sound.path)
        _unlink([path for path in temporaries if path not in self._kept])


class Recorder(_split.Cutter):
    """The cutter behind a :class:`Recording`. It ends once: by stop(), by the emulator closing or by a failure."""

    order = 10

    def __init__(self, emu: "Emulator", screens: str, every: int, audio: bool) -> None:
        self.audio = audio
        self.frames = 0                     # pictures in the recording
        self.done = False
        self.error: Optional[Exception] = None      # a failure that nobody has been told of yet
        self.file: Any = None               # _VideoFile or _PngFile, set right after attach()
        self._emu, self._screens, self._every = emu, screens, every
        self._frame = emu.frame_total       # the frame of the last look
        self._slot = self._frame // every   # multiples of `every` that are accounted for
        self._count = 0                     # this run's samples at the last look
        self._base = self._frame            # frame_total at this run's start
        self._gaps: List[Tuple[int, int]] = []      # this run's silence: (sample position, frames)
        self._short = 0.0                   # samples that looks over several frames were short of, not yet silence
        self._silent = True                 # the last look brought no sample
        self._between = 0                   # entries of _gaps for frames that ran before this run

    # ---- what the splitter calls ----
    def next_cut(self, frame: int) -> int:
        return _split.NEVER if self.done else (frame // self._every + 1) * self._every

    def run_started(self, first: int, frames: int) -> None:
        base = first - 1
        self._gaps = [(0, base - self._frame)] if base > self._frame else []
        self._between = len(self._gaps)
        self._frame = self._base = base
        self._count = 0

    def before_part(self, frame: int, is_open: bool) -> None:
        self._look(frame)

    def at_cut(self, frame: int, stopped: bool) -> None:
        if self.done or frame % self._every:
            return
        self._look(frame)
        count = frame // self._every - self._slot   # over 1 after frames that ran unseen: the picture stands for them
        if count < 1:
            return
        try:
            self.file.add(self._picture(), count)
        except (_Failed, OSError, LibAzaharError) as exc:
            if isinstance(exc, LibAzaharError) and self._emu._client.closed:
                raise                       # the worker died: run_ended keeps the frames so far
            raise self._fail(exc) from None
        self._slot += count
        self.frames += count

    def changed(self, kind: str, args: tuple) -> None:
        if kind in ("load", "raw_load", "reset"):       # the frame count jumps: nothing ran in between
            self._frame = self._emu.frame_total
            self._slot = self._frame // self._every

    def run_ended(self, result: Optional[RunResult], samples: Any, rate: int) -> None:
        if self.done:
            return
        if self.file.sound is not None:
            end = result.frame_total if result is not None else self._emu.frame_total
            pcm = b""
            if samples is None:                         # the run's sound is lost: silence for all of it
                del self._gaps[self._between:]
                self._short = 0.0
                if end > self._base:
                    self._gaps.append((0, end - self._base))
            else:
                pcm = _wav._pcm(samples)
                if end > self._frame:
                    self._note(end, len(pcm) // 4, rate)
            self._frame = end
            try:
                self.file.sound.add(pcm, rate, self._gaps)
            except OSError as exc:
                raise self._fail(exc) from None
            self._gaps = []
        if self._emu._client.closed:                    # the worker died: nothing more will come
            self._finish_quietly()

    def emulator_closing(self) -> None:
        self._finish_quietly()

    # ---- our own ----
    def _look(self, frame: int) -> None:
        """Note silence for the frames since the last look that no sample came with."""
        if not self.audio or frame <= self._frame:
            return
        self._note(frame, *_split.audio_count(self._emu))

    def _note(self, frame: int, count: int, rate: int) -> None:
        """A look at ``frame``: this run has ``count`` samples. None new: the frames since the last look are silent. Over
        several frames (``every`` above 1) a sound may start or stop between two looks, so the samples are counted: what
        is short adds up and becomes silence, before the new samples if the last look was silent, else after them."""
        frames, new = frame - self._frame, count - self._count
        silent = new == 0
        if silent:
            self._gaps.append((count, frames))
        elif frames > 1:
            per_frame = (rate or RATE_FALLBACK) * FPS_DEN / FPS_NUM
            self._short = max(self._short + frames * per_frame - new, -MISSING_FRAMES * per_frame)
            if self._short > MISSING_FRAMES * per_frame:
                missing = round(self._short / per_frame)
                self._gaps.append((self._count if self._silent else count, missing))
                self._short -= missing * per_frame
        self._frame, self._count, self._silent = frame, count, silent

    def _picture(self) -> bytes:
        emu = self._emu
        emu._client.request("shot", (_abi.AZH_SCREEN_BOTH, _abi.AZH_FMT_RAW, None), Wait(total=emu.timeout))
        hostmap = emu._client.host_map()
        if hostmap is None or hostmap.px_frame() != hostmap.frame_total():
            raise emu._client.annotate(HostError("the map's pixel frame does not match frame_total after a raw shot"))
        if self._screens == "top":
            return bytes(hostmap.pixels(_abi.AZH_SCREEN_TOP))
        bottom = bytes(hostmap.pixels(_abi.AZH_SCREEN_BOTTOM))
        if self._screens == "bottom":
            return bottom
        row = BOTTOM_W * 4
        rows = (part for y in range(SCREEN_H) for part in (_SIDE, bottom[y * row:(y + 1) * row], _SIDE))
        return b"".join((bytes(hostmap.pixels(_abi.AZH_SCREEN_TOP)), *rows))

    def finish(self) -> None:
        """End the recording and give the file its name. HostError when that fails; nothing is left behind then, except a
        finished film that could not be renamed (the error names it)."""
        if self.done:
            return
        self.done = True
        _split.detach(self._emu, self)
        if not self.frames:
            self.file.abort()
            warnings.warn("record(): no frame was recorded, so no file was written", RuntimeWarning, stacklevel=3)
            return
        try:
            self.file.finish()
        except (_Failed, OSError) as exc:
            raise self._fail(exc) from None
        except BaseException:
            self.file.abort()
            raise

    def _finish_quietly(self) -> None:
        """Finish where an error must not replace what is going on: keep it for stop() and warn."""
        try:
            self.finish()
        except HostError as exc:
            self.error = exc
            warnings.warn(f"record(): {exc}", RuntimeWarning, stacklevel=2)

    def _fail(self, exc: BaseException) -> Exception:
        """End the recording after a failure, remove the unfinished files and return the HostError to raise. It is also
        kept for stop(): a run that failed for another reason drops it."""
        self.done = True
        _split.detach(self._emu, self)
        self.file.abort()
        text = exc.args[0] if isinstance(exc, LibAzaharError) else exc     # str() would add its evidence twice
        self.error = self._emu._client.annotate(HostError(f"the recording failed: {text}"))
        return self.error


class Recording:
    """A running recording. ``path``, ``audio_path`` (the WAV beside an animated PNG, else None), ``frames`` (pictures so
    far). ``stop()`` finishes the file; also a context manager."""

    def __init__(self, recorder: Recorder, path: Path, audio_path: Optional[Path]) -> None:
        self.path, self.audio_path = path, audio_path
        self._recorder = recorder

    @property
    def frames(self) -> int:
        return self._recorder.frames

    @property
    def _error(self) -> Optional[Exception]:
        """The failure that ended the recording, the very object the run raised; None before one and after stop()."""
        return self._recorder.error

    def stop(self) -> None:
        """Finish the file. HostError if it cannot be finished, or if the recording had failed before (also when a run
        raised that error already). It says so once: a further call does nothing."""
        recorder = self._recorder
        _split.refuse_in_callback(recorder._emu, "Recording.stop")
        try:
            recorder.finish()
        finally:
            error, recorder.error = recorder.error, None
        if error is not None:
            raise error

    def __enter__(self) -> "Recording":
        return self

    def __exit__(self, exc_type: object, exc: object, traceback: object) -> None:
        if exc_type is None:
            self.stop()
            return
        try:
            self.stop()
        except Exception as error:          # the block's own error must reach the caller
            if error is not exc:
                warnings.warn(f"record(): {error}", RuntimeWarning, stacklevel=2)


def record(emu: "Emulator", path: Union[str, Path], *, screens: str = "both", every: int = DEFAULT_EVERY,
           audio: bool = True, ffmpeg: Union[str, Path, None] = None, timeout: float = 30.0,
           _command: Optional[Sequence[str]] = None) -> Recording:
    """``Emulator.record``. ``_command`` (tests) replaces the ffmpeg that would be looked for.

    ``every``: one picture per that many frames (absolute multiples). ``timeout``: seconds that ffmpeg may take no
    picture, or write nothing while it finishes, before it is killed."""
    emu._live()
    _split.refuse_in_callback(emu, "record")
    check_resolution(getattr(emu, "_option_pairs", ()))
    if screens not in SIZES:
        raise ArgumentError(f'screens must be "both", "top" or "bottom", got {screens!r}')
    message = f"every must be an integer 1..{MAX_EVERY}"
    every = _index(every, message)
    if not 1 <= every <= MAX_EVERY:
        raise ArgumentError(message)
    audio = _flag(audio, "audio")
    seconds = _seconds(timeout, "timeout")
    if seconds <= 0:
        raise ArgumentError("timeout must be more than 0 seconds")
    target = Path(path).resolve()
    suffix = target.suffix.lower()
    if suffix != ".png" and suffix not in VIDEO_SUFFIXES:
        raise ArgumentError(f"record(): {target.name} must end in .png or {' '.join(VIDEO_SUFFIXES)}")
    if not target.parent.is_dir() or target.is_dir():
        raise ArgumentError(f"record(): {target} is a folder, or its folder does not exist")
    if any(isinstance(cutter, Recorder) and not cutter.done for cutter in emu._cutters):
        raise emu._client.annotate(StateError("a recording is already running: call its stop() first"))
    command = None
    if suffix in VIDEO_SUFFIXES:
        command = list(_command) if _command is not None else find_ffmpeg(ffmpeg)
    recorder = Recorder(emu, screens, every, audio)
    _split.attach(emu, recorder)                    # refuses a copy in a Wireless link, before anything starts
    try:
        if command is None:
            recorder.file = _PngFile(target, SIZES[screens], every, audio)
        else:
            recorder.file = _VideoFile(command, target, emu.workdir, SIZES[screens], every, audio, seconds)
    except OSError as exc:
        _split.detach(emu, recorder)
        raise emu._client.annotate(HostError(f"record(): cannot start: {exc}")) from None
    audio_path = target.with_suffix(".wav") if command is None and audio else None
    return Recording(recorder, target, audio_path)
