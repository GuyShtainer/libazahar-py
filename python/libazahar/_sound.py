"""A check of an app's sound: silence, clipping and gaps in the samples (docs/plans/phase-65.md section 5).

It judges the sound the emulator made. It does not say that a console plays it without gaps.
It does not find clicks: in the samples, a drum or a note that starts hard looks the same as a click.

Standard library only; numpy samples work too. The samples come from ``run(..., audio=True)`` or from a WAV file.

What the wiring calls
---------------------
``sound_of(results) -> SoundResult``
    One RunResult, or a list of runs that follow each other.
``sound_of_file(path) -> SoundResult``
    A WAV file, 8 or 16 bit, mono or stereo.
``SoundResult``
    ``seconds``, ``rate``, ``silent`` (share of the time, 0 to 1), ``longest_silence`` (a :class:`Place` or None),
    ``clipped`` and ``gaps`` (tuples of Place), ``clipped_share``, ``why_no_frames``,
    ``check(silence=None, clipped=None, gaps=None) -> Check``, ``to_dict()``.
``lines(result, check=None) -> list[str]``
    The text of the ``sound`` command.

Quiet means that both channels are within 8 of zero (in an 8-bit file within one of its steps, 256), for silence and
for gaps alike.
"""
from __future__ import annotations

import dataclasses
import operator
import re
import sys
from array import array
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple, Union

from . import _wav
from ._smooth import Check
from .errors import ArgumentError

__all__ = ["Place", "SoundResult", "Check", "sound_of", "sound_of_file", "lines", "SENTENCE", "CLICKS"]

SENTENCE = "It judges the sound the emulator made. It does not say that a console plays it without gaps."
CLICKS = "It does not find clicks: in the samples, a drum or a note that starts hard looks the same as a click."

QUIET = 8                  # both channels within this of zero: quiet
QUIET_8BIT = 256           # the same for an 8-bit file: one of its steps
TOP, BOTTOM = 32767, -32768
CLIP_RUN = 3               # this many in a row at one limit, in one channel: clipped
GAP_MIN = 32               # quiet pairs: the shortest gap
GAP_MAX_S = 0.5            # seconds: a longer quiet stretch is a silence, not a gap
GAP_BEFORE = 32            # pairs before a gap that are looked at ...
GAP_LEVEL = 300            # ... and the level one of them must be over
FRAME_RATE = 59.83         # the 3DS screen's frames a second
FRAME_SLACK = 2            # frames' worth of samples a run may be off and still have places in frames
SHOWN = 5                  # places of one kind the text shows

NOT_ON = "the sound library was not on for the whole run"
NOT_FOLLOWING = "the runs do not follow each other"
NO_FRAMES_IN_WAV = "a WAV file has no frames"


@dataclasses.dataclass(frozen=True)
class Place:
    """One stretch of the sound. ``sample`` and ``length`` count pairs of samples from the first one; ``frame`` is the
    frame it begins in, counted from boot like ``RunResult.first_frame``, or None. ``level`` is the loudest value: in
    the stretch for a silence and for clipping, in the 32 pairs before it for a gap."""

    sample: int
    seconds: float
    frame: Optional[int]
    length: int
    level: int


@dataclasses.dataclass(frozen=True)
class SoundResult:
    """What is in the samples; nothing here is judged. :meth:`check` judges."""

    seconds: float
    rate: int
    silent: float
    longest_silence: Optional[Place]
    clipped: Tuple[Place, ...]
    gaps: Tuple[Place, ...]
    clipped_share: float
    why_no_frames: Optional[str]
    from_file: bool = False

    def check(self, silence: Optional[float] = None, clipped: Optional[int] = None,
              gaps: Optional[int] = None) -> Check:
        """Without numbers only a run that was silent from end to end fails. ``silence``: fail on a quiet stretch
        longer than this many seconds. ``clipped`` and ``gaps``: fail on more than this many places. Without any
        sample the answer is "cannot tell"."""
        if silence is not None and (isinstance(silence, bool) or not isinstance(silence, (int, float))
                                    or not silence >= 0):
            raise ArgumentError(f"silence must be a number of seconds, 0 or more, got {silence!r}")
        clipped, gaps = _count(clipped, "clipped"), _count(gaps, "gaps")
        if not self.seconds:
            why = ("the file holds no sound" if self.from_file else
                   "no sound came in this run; has the sound library started? "
                   "(it needs the file 3ds/dspfirm.cdc on the SD card)")
            return Check("cannot tell", (why,))
        failed: List[str] = []
        notes: List[str] = []
        longest = self.longest_silence
        if self.silent >= 1.0:
            failed.append("the whole run was silent: right for a muted menu")
        elif silence is not None and longest is not None and longest.length / self.rate > silence:
            failed.append(f"a silence of {longest.length / self.rate:.3f} s at {_where(longest)} "
                          f"is over {silence:g} s")
        for name, found, limit in (("clipped", self.clipped, clipped), ("gaps", self.gaps, gaps)):
            if limit is None:
                notes.append(f"{name}: {len(found)}, not judged")
            elif len(found) > limit:
                failed.append(f"{name}: {len(found)}, over {limit}, the first at {_where(found[0])}")
            else:
                notes.append(f"{name}: {len(found)}")
        return Check("fail" if failed else "pass", (*failed, *notes))

    def to_dict(self) -> Dict[str, Any]:
        """Plain values for JSON."""
        out = dataclasses.asdict(self)
        out["clipped"], out["gaps"] = list(out["clipped"]), list(out["gaps"])
        del out["from_file"]
        return out


def _count(value: object, name: str) -> Optional[int]:
    if value is None:
        return None
    message = f"{name} must be a whole number, 0 or more, got {value!r}"
    if isinstance(value, bool):
        raise ArgumentError(message)
    try:
        number = operator.index(value)       # type: ignore[arg-type]
    except TypeError:
        raise ArgumentError(message) from None
    if number < 0:
        raise ArgumentError(message)
    return number


def _where(place: Place) -> str:
    frame = "" if place.frame is None else f" (frame {place.frame})"
    return f"{place.seconds:.3f} s, sample {place.sample}{frame}"


# ---- the rules on samples ----
def _clips(channel: "array[int]") -> List[Tuple[int, int, int]]:
    """(start, end, level) of every run of ``CLIP_RUN`` or more at one limit."""
    if not channel or (max(channel) < TOP and min(channel) > BOTTOM):
        return []                                        # the usual case costs no more than this
    flags = bytes(1 if v == TOP else 2 if v == BOTTOM else 0 for v in channel)
    pattern = re.compile(rb"\x01{%d,}|\x02{%d,}" % (CLIP_RUN, CLIP_RUN))
    return [(m.start(), m.end(), TOP if flags[m.start()] == 1 else -BOTTOM) for m in pattern.finditer(flags)]


def _merged(spans: Sequence[Tuple[int, int, int]]) -> List[Tuple[int, int, int]]:
    """The spans of both channels as one list: those that overlap or touch are one."""
    out: List[Tuple[int, int, int]] = []
    for start, end, level in sorted(spans):
        if out and start <= out[-1][1]:
            out[-1] = (out[-1][0], max(out[-1][1], end), max(out[-1][2], level))
        else:
            out.append((start, end, level))
    return out


def _peak(left: "array[int]", right: "array[int]", start: int, end: int) -> int:
    return max(max(map(abs, left[start:end])), max(map(abs, right[start:end])))


def _analyse(data: "array[int]", rate: int, frames: Optional[Tuple[int, int]], why: Optional[str],
             from_file: bool, quiet_within: int = QUIET) -> SoundResult:
    """``data``: left, right, left, right. ``frames``: (first frame, count) when the places have frames."""
    left, right = data[0::2], data[1::2]
    total = len(right)
    if not total:
        return SoundResult(0.0, rate, 0.0, None, (), (), 0.0, why, from_file)

    def place(start: int, end: int, level: int) -> Place:
        frame = None
        if frames is not None:
            frame = frames[0] + min(int(start * FRAME_RATE / rate), frames[1] - 1)
        return Place(start, start / rate, frame, end - start, level)

    low, high = -quiet_within, quiet_within
    quiet = bytes(low <= a <= high and low <= b <= high for a, b in zip(left, right))
    longest: Optional[Tuple[int, int]] = None
    gaps: List[Place] = []
    for match in re.finditer(rb"\x01+", quiet):
        start, end = match.span()
        if longest is None or end - start > longest[1] - longest[0]:
            longest = (start, end)
        if GAP_MIN <= end - start <= GAP_MAX_S * rate and start > 0 and end < total:
            level = _peak(left, right, max(0, start - GAP_BEFORE), start)
            if level > GAP_LEVEL:
                gaps.append(place(start, end, level))
    spans = _merged(_clips(left) + _clips(right))
    return SoundResult(
        seconds=total / rate, rate=rate, silent=quiet.count(1) / total,
        longest_silence=None if longest is None else place(*longest, _peak(left, right, *longest)),
        clipped=tuple(place(*span) for span in spans), gaps=tuple(gaps),
        clipped_share=sum(end - start for start, end, _ in spans) / total,
        why_no_frames=why, from_file=from_file)


# ---- from runs ----
def _as_array(audio: Any) -> "array[int]":
    if hasattr(audio, "astype"):
        return array("h", audio.astype("=i2").tobytes())
    return audio


def sound_of(results: Any) -> SoundResult:
    """The sound of one RunResult, or of a list of runs that follow each other. Places have frames only when the
    samples fit all frames of the runs within two frames' worth. Raises ArgumentError for a run without
    ``audio=True``, for an empty list and for runs of different sample rates."""
    runs = list(results) if isinstance(results, (list, tuple)) else [results]
    if not runs:
        raise ArgumentError("no run was given")
    if any(getattr(run, "audio", None) is None for run in runs):
        raise ArgumentError("this run has no sound: run it with audio=True")
    rates = sorted({run.audio_rate for run in runs if run.audio_rate})
    if len(rates) > 1:
        raise ArgumentError(f"the runs have different sample rates: {rates}")
    rate = rates[0] if rates else 0
    data = array("h")
    for run in runs:
        data.extend(_as_array(run.audio))
    count = sum(run.frames for run in runs)
    frames, why = None, NOT_ON
    if any(after.first_frame != before.last_frame + 1 for before, after in zip(runs, runs[1:])):
        why = NOT_FOLLOWING
    elif data and count > 0 and abs(len(data) // 2 - count * rate / FRAME_RATE) <= FRAME_SLACK * rate / FRAME_RATE:
        frames, why = (runs[0].first_frame, count), None
    return _analyse(data, rate, frames, why, False)


# ---- from a WAV file ----
_EIGHT_HIGH = bytes(value ^ 0x80 for value in range(256))                   # unsigned 8-bit -> the high byte
_EIGHT_LOW = bytes(0xFF if value == 0xFF else 0 for value in range(256))    # 255 is the limit, so 32767


def _stereo(pcm: bytes, channels: int, bits: int) -> "array[int]":
    """The file's samples as 16-bit left, right; a mono file gives the same on both sides."""
    pcm = pcm[:len(pcm) - len(pcm) % (channels * bits // 8)]
    if bits == 8:
        wide = bytearray(2 * len(pcm))
        wide[0::2] = pcm.translate(_EIGHT_LOW)
        wide[1::2] = pcm.translate(_EIGHT_HIGH)
        pcm = bytes(wide)
    data = array("h", pcm)
    if sys.byteorder == "big":
        data.byteswap()
    if channels == 2:
        return data
    both = array("h", bytes(4 * len(data)))
    both[0::2] = data
    both[1::2] = data
    return both


def sound_of_file(path: Union[str, Path]) -> SoundResult:
    """The sound of a WAV file, 8 or 16 bit, mono or stereo. Raises ArgumentError, with the file's name, for a file
    that cannot be read or is not such a WAV."""
    path = Path(path)
    try:
        if path.stat().st_size > _wav.MAX_WAV_FILE_BYTES:
            raise ArgumentError(f"WAV: the file is over {_wav.MAX_WAV_FILE_BYTES} bytes")
        fmt, pcm = _wav._chunks(path.read_bytes())
        channels, rate, bits = _wav._parse_fmt(fmt)
    except OSError as exc:
        raise ArgumentError(f"WAV {path}: cannot read it: {exc.strerror or exc}") from exc
    except ArgumentError as exc:
        raise ArgumentError(f"WAV {path}: {str(exc)[len('WAV: '):]}") from exc
    return _analyse(_stereo(pcm, channels, bits), rate, None, NO_FRAMES_IN_WAV, True,
                    QUIET_8BIT if bits == 8 else QUIET)


# ---- the text ----
def _places(name: str, found: Sequence[Place], share: Optional[float] = None) -> List[str]:
    head = f"{name}: {len(found)}" + ("" if share is None or not found else f" ({share:.1%} of the time)")
    out = [head] + [f"  {_where(p)}, {p.length} samples, level {p.level}" for p in found[:SHOWN]]
    if len(found) > SHOWN:
        out.append(f"  ... and {len(found) - SHOWN} more (--json lists up to 1,000)")
    return out


def lines(result: SoundResult, check: Optional[Check] = None) -> List[str]:
    """The result as lines of text; ``check`` adds its answer as the last one."""
    longest = result.longest_silence
    out = [f"sound: {result.seconds:.3f} s at {result.rate} Hz", f"silent: {result.silent:.1%} of the time",
           "longest silence: none" if longest is None else
           f"longest silence: {longest.length / result.rate:.3f} s at {_where(longest)}"]
    out += _places("clipped", result.clipped, result.clipped_share)
    out += _places("gaps", result.gaps)
    if result.why_no_frames and result.why_no_frames != NO_FRAMES_IN_WAV:
        out.append(f"no frames: {result.why_no_frames}")
    if check is not None:
        out.append(f"check: {check}")
    return out
