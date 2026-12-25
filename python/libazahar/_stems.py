"""One sound file per voice (docs/plans/phase-26.md section 1 "Stems"): the body of ``Emulator.voices.stems``.

One in-memory state and the held input are kept, and every pass starts by loading that state and setting that input
again: first the full mix, after whose every frame the voice table says which voices sound, then one pass per voice
with ``solo``. A state holds no voice filter, interpolation history or ADPCM decoder, so a voice can click at the start
of a file, and the mix can differ from a recording of the same frames.
"""
from __future__ import annotations

from array import array
from dataclasses import dataclass
from operator import add, or_
from pathlib import Path
from typing import TYPE_CHECKING, Any, Dict, Iterable, List, Optional, Sequence, Set, Tuple, Union

from . import _freeze, _split
from ._client import Wait
from ._wav import write_wav
from .errors import ArgumentError, GuestError, HostError, LibAzaharError, StateError
from .inputs import Held

if TYPE_CHECKING:
    from .emulator import Emulator

MAX_STEM_FRAMES = 36000
VOICES = 24
_AT_LIMIT = frozenset((-32768, 32767)).__contains__


@dataclass(frozen=True)
class Stems:
    """What :func:`stems` wrote.

    ``folder`` holds the files; ``rate`` is their sample rate in Hz; ``frames`` the frames of the mix pass; ``mix`` the
    path of ``mix.wav``; ``files`` maps a voice id to its ``voice-NN.wav``. ``rest`` is the largest difference between
    a sample of the mix and the sum of the stems' samples, where neither the mix nor a stem is at the 16-bit limit, and
    ``clipped`` counts the samples (each channel alone) left out for that.
    """

    folder: Path
    rate: int
    frames: int
    mix: Path
    files: Dict[int, Path]
    rest: int
    clipped: int


def _table(emu: "Emulator") -> Sequence[Any]:
    """The 24 voice rows of this moment. StateError when the sound is not the HLE one."""
    return emu.voices.table()


def _seen(row: Any) -> Tuple[bool, Tuple[int, int, int]]:
    """(is it on, what a new sound changes) of a voice row. A sound shorter than a frame ends as off with buffer 0,
    and only its last buffer id tells. Setting a voice up moves ``sync_count`` alone: without a buffer id (0 is none)
    that is no sound."""
    return bool(row.enabled), (row.sync_count, row.buffer_id, row.last_buffer_id)


class _Listener(_split.Cutter):
    """Reads the voice table after every frame; ``sounding`` collects the voices that sounded."""

    def __init__(self, emu: "Emulator") -> None:
        self._emu = emu
        self._before = [_seen(row) for row in _table(emu)]
        self.sounding: Set[int] = set()

    def next_cut(self, frame: int) -> int:
        return frame + 1

    def at_cut(self, frame: int, stopped: bool) -> None:
        now = [_seen(row) for row in _table(self._emu)]
        self.sounding.update(voice for voice, ((on, marks), (_, old)) in enumerate(zip(now, self._before))
                             if on or (marks != old and any(marks[1:])))
        self._before = now


class _Sum:
    """The stems added up, next to the mix: for ``rest`` and ``clipped``. Where a stem is shorter than the mix, or the
    other way round, only the shorter length is compared."""

    def __init__(self, mix: "array[int]") -> None:
        self._mix = mix
        self._total = array("i", [0]) * len(mix)
        self._cut = bytearray(map(_AT_LIMIT, mix))

    def add(self, stem: "array[int]") -> None:
        self._total = array("i", map(add, self._total, stem))
        self._cut = bytearray(map(or_, self._cut, map(_AT_LIMIT, stem)))

    def result(self) -> Tuple[int, int]:
        """(rest, clipped)."""
        rest = max((abs(mixed - total) for mixed, total, cut in zip(self._mix, self._total, self._cut) if not cut),
                   default=0)
        return rest, sum(self._cut)


def _check(emu: "Emulator", folder: Path, frames: int, voices: Optional[Iterable[int]]) -> Tuple[int, Optional[Set[int]]]:
    """Every refusal, before anything is written or run; returns (frames, the wanted voices or None for all)."""
    from .emulator import _index
    emu._live()
    _table(emu)                                     # refuses a core without voices and a sound that is not HLE
    if emu._frame_is_open():
        raise emu._client.annotate(StateError("stems while the guest is stopped inside a frame: run on first"))
    _split.refuse_in_callback(emu, "stems")
    emu._refuse_in_group()
    if emu._mic:
        raise emu._client.annotate(StateError("stems with mic=: the place in the microphone's file is not in a state"))
    if any(not isinstance(cutter, _freeze.Freezer) for cutter in emu._cutters):
        raise emu._client.annotate(StateError("stems while a recording, rewind, hook or GDB server is attached: "
                                              "stop or remove it first"))
    if emu.breakpoints or emu.watchpoints:              # a pass would end at one, in the middle of a file
        raise emu._client.annotate(StateError("stems while breakpoints or watchpoints are set: remove them first"))
    frames_text = f"frames must be an integer 1..{MAX_STEM_FRAMES}"
    frames = _index(frames, frames_text)
    if not 1 <= frames <= MAX_STEM_FRAMES:
        raise ArgumentError(frames_text)
    wanted = None
    if voices is not None:
        voice_text = f"a voice id must be an integer 0..{VOICES - 1}"
        wanted = {_index(voice, voice_text) for voice in voices}
        if any(not 0 <= voice < VOICES for voice in wanted):
            raise ArgumentError(voice_text)
    if (folder / "mix.wav").exists():
        raise ArgumentError(f"{folder} already holds a mix.wav: give another folder")
    return frames, wanted


def _set_held(emu: "Emulator", held: Held) -> None:
    """Hold exactly ``held``. ``set_input`` cannot do this: there None means "keep"."""
    from .emulator import RECORD_FRAME_IGNORED
    emu._client.request("set_input", (held.as_record(RECORD_FRAME_IGNORED),), Wait(total=emu.timeout))
    emu._held = held


def _start_again(emu: "Emulator", state: bytes, held: Held) -> None:
    emu.load_raw_state(state)
    _set_held(emu, held)


def _pass(emu: "Emulator", path: Path, frames: int, inputs: Sequence[tuple]) -> Tuple["array[int]", int, int]:
    """Run one pass and write its sound to ``path``; returns (samples, rate, frames run). GuestError when the app
    exits, HostError when the file cannot be written."""
    result = emu.run(frames, inputs=inputs, audio=True)
    if result.stopped_by == "guest_exited":
        raise emu._client.annotate(GuestError(f"the app exited in a pass of stems: {result.message}", result))
    samples = array("h", result.audio.tobytes())            # from an array('h') or a numpy (n, 2) array
    try:
        write_wav(path, samples, result.audio_rate)
    except OSError as exc:
        raise emu._client.annotate(HostError(f"cannot write {path}: {exc.strerror or exc}")) from exc
    return samples, result.audio_rate, result.frames


def _passes(emu: "Emulator", folder: Path, frames: int, inputs: List[tuple], wanted: Optional[Set[int]],
            state: bytes, held: Held) -> Stems:
    _start_again(emu, state, held)
    emu.voices.unmute()                                     # the mix is the whole sound, whatever the caller muted
    listener = _Listener(emu)
    _split.attach(emu, listener)
    try:
        mix_path = folder / "mix.wav"
        mix, rate, ran = _pass(emu, mix_path, frames, inputs)
    finally:
        _split.detach(emu, listener)
    total = _Sum(mix)
    files: Dict[int, Path] = {}
    for voice in sorted(listener.sounding if wanted is None else listener.sounding & wanted):
        _start_again(emu, state, held)
        emu.voices.solo(voice)
        path = folder / f"voice-{voice:02d}.wav"
        total.add(_pass(emu, path, frames, inputs)[0])
        files[voice] = path
    rest, clipped = total.result()
    return Stems(folder, rate, ran, mix_path, files, rest, clipped)


def _restore(emu: "Emulator", muted: int, state: bytes, held: Held) -> None:
    """The caller's mute mask, the state and the held input again."""
    emu.voices.unmute()
    ids = [voice for voice in range(VOICES) if muted >> voice & 1]
    if ids:                                                 # without an id the call would not mean "none"
        emu.voices.mute(*ids)
    _start_again(emu, state, held)


def stems(emu: "Emulator", folder: Union[str, Path], frames: int = 600, *, inputs: Iterable[tuple] = (),
          voices: Optional[Iterable[int]] = None) -> Stems:
    """Write ``mix.wav`` and one ``voice-NN.wav`` per voice that sounded in the next ``frames`` frames into ``folder``.

    ``inputs`` are those of ``Emulator.run``, the same in every pass. ``voices`` limits the stems, not the mix, so
    ``rest`` then also holds the sounding voices left out. A freeze may stay. At the end, also after an error, the
    caller's mute mask, the state and the held input return: the emulator then stands at the start frame plus the frames
    a state save drains. Files the app wrote on the SD card stay. Passes of different lengths are compared over the
    shorter one.

    StateError: not the HLE sound, stopped inside a frame, in a callback or a wireless group, booted with ``mic=``, or
    with a recording, rewind, hook or GDB server attached. ArgumentError: ``frames`` not 1..36000, a bad voice id, or
    ``folder`` cannot be made or already holds a ``mix.wav``. GuestError when the app fails or exits in a pass; finished files stay, and
    after an exit the emulator is closed. HostError when a file cannot be written.
    """
    folder = Path(folder).resolve()
    frames, wanted = _check(emu, folder, frames, voices)
    inputs = list(inputs)                                   # every pass reads them
    try:
        folder.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        raise ArgumentError(f"cannot make the folder {folder}: {exc.strerror or exc}") from exc
    muted, held = emu.voices.muted, emu._held
    state = emu.save_raw_state()
    try:
        made = _passes(emu, folder, frames, inputs, wanted, state, held)
    except BaseException as error:
        try:
            _restore(emu, muted, state, held)
        except LibAzaharError as later:                     # the first error wins
            _split._chain(error, later)
        raise
    _restore(emu, muted, state, held)
    return made
