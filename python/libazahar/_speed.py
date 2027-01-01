"""How much work a scene is, and when a build does more of it (phase 46 part 1). Used by ``speed`` and ``compare``.

The numbers are of the emulator's GPU and of loading; nothing here measures a real 3DS. A number is *more* only when
it is over the limit in percent **and** over the noise: the spread of three plays that start 0, 7 and 13 frames later.
"""
from __future__ import annotations

import dataclasses
import json
import time
from pathlib import Path
from typing import Any, Callable, Dict, Iterable, List, Mapping, Optional, Sequence, Tuple

from ._live_steps import compile_steps
from ._pace import NOT_CONSOLE_SPEED
from ._stick import expand_paths
from ._scene import Build, Scene
from .errors import ArgumentError

SENTENCE = NOT_CONSOLE_SPEED
WAITS = (0, 7, 13)          # frames without input before each of the three plays
GROUP = 5                   # frames of the "worst group" (the core's clock adds up in slices)
LIMIT = 5.0                 # percent

CORES = 4
FRAME_TICKS = 268111856 / 59.83     # one frame of one core
FULL = 0.95                         # of FRAME_TICKS: such a core spins or is full

# key, label, direction: 1 more is worse, -1 less is worse, 0 shown only
NUMBERS = (("draws", "draws per frame", 1), ("vertices", "vertices per frame", 1), ("fills", "fills per frame", 1),
           ("copies", "copies per frame", 1),
           ("texture_changes", "texture changes per frame", 1), ("words", "command words per frame", 1),
           ("pixels", "pixels filled per frame", 1), ("drawn", "frames with draw calls per 60", -1),
           ("new_top", "new top pictures per 60", -1), ("new_bottom", "new bottom pictures per 60", -1),
           ("still_top", "longest still top picture, frames", 0),
           ("still_bottom", "longest still bottom picture, frames", 0),
           ("card_opens", "card opens per frame", 1), ("card_reads", "card reads per frame", 1),
           ("card_kb", "card KB read per frame", 1), ("romfs_reads", "RomFS reads per frame", 1),
           ("worst_reads", "card reads in the worst frame", 0),
           ("heap_kb", "heap used KB", 1), ("linear_kb", "linear memory used KB", 1),
           ("to_place", "frames to the place", 1), ("to_text", "frames to the text", 1),
           ("worst5", "vertices in the worst 5 frames", 0), ("seconds", "host seconds", 0),
           *((f"busy{core}", f"busy ticks per frame on core {core}", 1) for core in range(CORES)))
_LABEL = {key: label for key, label, _ in NUMBERS}
# a figure that is not exact says so in numbers["marks"][key]; no entry = exact. A marked figure is never judged.
AT_LEAST = "at least"
_CARD = ("card_opens", "card_reads", "card_kb", "romfs_reads", "worst_reads")
NEEDS_CORE = {"words": "needs core lazpy.14", "pixels": "needs core lazpy.14",
              **{key: "needs core lazpy.17" for key in _CARD}}
_UNCOUNTED = {"words": "command words", "pixels": "pixels filled", "card_opens": "card work"}

Numbers = Dict[str, Any]          # key -> number or None; "marks" -> {key: mark}


def read_steps(path: Path, frames: int) -> Tuple[str, int, Optional[Tuple[str, str]]]:
    """A steps file as ``(steps, frames of the piece, until)``: lines are joined, ``#`` lines left out, and the piece
    is as long as the steps when they are longer than ``frames``. ``path @`` names count from the file's folder."""
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeError) as exc:
        raise ArgumentError(f"cannot read the steps file {path}: {exc}") from exc
    text = "; ".join(line.strip() for line in lines if line.strip() and not line.strip().startswith("#"))
    text = expand_paths(text, path.parent)
    movie = compile_steps(text, auto_shot=False)
    until = None if movie.until is None else (movie.until.file, movie.until.text)
    return text, max(frames, movie.frames), until


def numbers(scene: Scene, pixels: bool = False) -> Numbers:
    """The counters of one scene, per frame; None where the core has no draw list or the scene no text. With
    ``pixels`` (they were asked for) and in ``out["marks"]``, why a figure is not there or not exact."""
    out: Numbers = {key: None for key, _, _ in NUMBERS}
    out["to_text"] = scene.text_frame
    for core, ticks in enumerate(getattr(scene, "busy", None) or ()):
        out[f"busy{core}"] = ticks / scene.frames
    shown = getattr(scene, "pictures", None)
    if shown and shown[0]:                          # no comparison: no figure, which is not 0
        compared, new_top, new_bottom, out["still_top"], out["still_bottom"] = shown
        out["new_top"], out["new_bottom"] = new_top * 60 / compared, new_bottom * 60 / compared
    for key, used in zip(("heap_kb", "linear_kb"), getattr(scene, "memory", None) or ()):
        if used is not None:
            out[key] = used / 1024
    counts = scene.counts
    marks: Dict[str, str] = {}
    for key in ("words", "pixels"):
        found = [getattr(count, key, None) for count in counts or ()]
        if key == "pixels" and not pixels:
            continue
        if found and None not in found:
            out[key] = sum(found) / len(found)
        else:
            marks[key] = NEEDS_CORE[key]
    card = getattr(scene, "card", None)
    if card:
        opens, reads, read_bytes, romfs_reads, out["worst_reads"] = card
        out["card_opens"], out["card_reads"] = opens / scene.frames, reads / scene.frames
        out["card_kb"], out["romfs_reads"] = read_bytes / 1024 / scene.frames, romfs_reads / scene.frames
    elif card is not None:                          # an older core: not known, which is not 0
        marks.update({key: NEEDS_CORE[key] for key in _CARD})
    if pixels and any(getattr(count, "not_followed", None) for count in counts or ()):
        marks["pixels"] = AT_LEAST
    if marks:
        out["marks"] = marks
    if not counts:
        return out
    full = sum(1 for count in counts if count.dropped)
    if full:                        # frames whose draw list was full: the counts of those are too low
        out["cut"] = full
    for key in ("draws", "vertices", "fills", "copies"):
        out[key] = scene.total(key) / len(counts)
    changes = [count.texture_changes for count in counts]
    if None not in changes:         # a scene saved before the figure: not known, which is not 0
        out["texture_changes"] = sum(changes) / len(counts)
    out["drawn"] = scene.drawn_frames * 60 / len(counts)
    vertices = [count.vertices for count in counts]
    out["worst5"] = max(sum(vertices[i:i + GROUP]) for i in range(max(len(vertices) - GROUP + 1, 1)))
    return out


def spread(plays: Sequence[Numbers]) -> Numbers:
    """The noise of each number: largest minus smallest of the plays (0 when it is in none)."""
    found = {key: [play[key] for play in plays if play.get(key) is not None] for key, _, _ in NUMBERS}
    return {key: max(values) - min(values) if values else 0 for key, values in found.items()}


def more(old: Mapping[str, Any], new: Mapping[str, Any], old_noise: Mapping[str, Any], new_noise: Mapping[str, Any],
         limit: float = LIMIT) -> List[str]:
    """The keys of the numbers in which ``new`` needs more work than ``old``. A text that came before and does not
    come now counts."""
    out = []
    marked = {**(old.get("marks") or {}), **(new.get("marks") or {})}
    for key, _, direction in NUMBERS:
        before, after = old.get(key), new.get(key)
        if not direction or before is None or key in marked:    # only exact is judged against exact
            continue
        if after is None:
            if key == "to_text":
                out.append(key)
            continue
        rise = (after - before) * direction
        noise = max(old_noise.get(key) or 0, new_noise.get(key) or 0)
        if rise > noise + 1e-9 and rise > before * limit / 100 + 1e-9:
            out.append(key)
    return out


def not_judged(old: Mapping[str, Any], new: Mapping[str, Any]) -> List[str]:
    """The keys of the figures that :func:`more` leaves out although one side has them or says why not: one side only,
    or marked as not exact. A text that no longer comes is judged."""
    marked = {**(old.get("marks") or {}), **(new.get("marks") or {})}
    return [key for key, _, direction in NUMBERS
            if direction and key != "to_text" and (key in marked or (old.get(key) is None) != (new.get(key) is None))]


def _value(value: Optional[float]) -> str:
    if value is None:
        return "-"
    return f"{value:.0f}" if value == int(value) else f"{value:.2f}"


def line(now: Mapping[str, Any], before: Optional[Mapping[str, Any]] = None) -> str:
    """The numbers of a scene in one line, ``before -> now`` when both are given."""
    def shown(found: Mapping[str, Any], key: str) -> str:
        mark = AT_LEAST + " " if (found.get("marks") or {}).get(key) == AT_LEAST else ""
        return mark + _value(found.get(key))

    parts = []
    for key, label, _ in NUMBERS:
        if key in NEEDS_CORE and (now.get("marks") or {}).get(key) == NEEDS_CORE[key]:
            if key in _UNCOUNTED:                       # one text for the five card figures
                parts.append(f"{_UNCOUNTED[key]}: {NEEDS_CORE[key]}")
            continue
        if now.get(key) is None and (before is None or before.get(key) is None):
            continue
        if key.startswith("busy") and not now.get(key) and not (before or {}).get(key):
            continue                                    # a core the app does not use
        old = "" if before is None else f"{shown(before, key)} -> "
        parts.append(f"{label} {old}{shown(now, key)}")
    drawn = [n.get("draws") for n in (now, before) if n is not None]
    if all(value == 0 for value in drawn):
        parts.append("no draws to compare")
    elif all(value is None for value in drawn):
        parts.append("no draw list from this core")
    for when, found in (("before", before), ("now", now)):
        if found is not None and found.get("cut"):
            parts.append(f"draw list full{' ' + when if before is not None else ''} in {_value(found['cut'])} "
                         "frames: draws, vertices, fills, copies and texture changes are too low")
    for core in range(CORES):
        if (now.get(f"busy{core}") or 0) >= FRAME_TICKS * FULL:
            parts.append(f"core {core} is busy all the time: this scene spins or is full")
    return ", ".join(parts)


def limit_line(noise: Mapping[str, Any], limit: float) -> str:
    """The limit of one scene: the percent, and the noise it has to be over."""
    over = ", ".join(f"{_LABEL[key]} {_value(value)}" for key, value in noise.items()
                     if value and key != "seconds" and key != "worst5")
    return f"limit {limit:g} % and over the noise ({over or 'none'})"


NEW_PICTURES = ("new_top", "new_bottom")
FEWER_PICTURES = "fewer new pictures: slower, or stiller on purpose"


def names_of(keys: Iterable[str]) -> str:
    return ", ".join(_LABEL[key] for key in keys)


def measure(build: Build, name: str, steps: str = "", frames: int = 600, *, wait: int = 0,
            until: Optional[Tuple[str, str]] = None, pixels: bool = False, memory: bool = False,
            **first: Any) -> Tuple[Scene, Numbers, Numbers]:
    """Three plays of one piece from the state ``name``: ``(the first scene, its numbers, their noise)``. ``first``
    goes to the first play only (looks, pictures). When a later play stops the app, the first scene says so in
    ``ended``."""
    plays: List[Numbers] = []
    scenes: List[Scene] = []
    for number, later in enumerate(WAITS):
        began = time.monotonic()
        scene = build.play(name, steps, frames, wait=wait + later, until=until, **(dict(pixels=True) if pixels else {}),
                           **(dict(memory=True) if memory else {}), **(first if number == 0 else {}))
        scenes.append(scene)
        if scene.ended and number:          # a later play stopped: its part of a scene is no number and no noise
            break
        plays.append(numbers(scene, pixels))
        plays[-1]["seconds"] = round(time.monotonic() - began, 1)
        if scene.ended:
            break
    record = json.loads((build.state(name).parent / "record.json").read_text(encoding="ascii"))
    for play in plays:
        play["to_place"] = record.get("frame_total")
    cut = max(play.get("cut") or 0 for play in plays)
    if cut:
        plays[0]["cut"] = cut
    marks = {key: mark for play in plays for key, mark in play.get("marks", {}).items()}     # of any of the plays
    if marks:
        plays[0]["marks"] = marks
    first_scene, last = scenes[0], scenes[-1]
    if last.ended and not first_scene.ended:    # the pictures stay those of the first play
        first_scene = dataclasses.replace(first_scene, ended=last.ended)
    noise = spread(plays)
    # a text follows either the input (same frame of the piece in each play) or the time since the load (same frame
    # once the wait is added back): the wait itself is not noise
    loaded = [{"to_text": play["to_text"] + later} for play, later in zip(plays, WAITS) if play["to_text"] is not None]
    noise["to_text"] = min(noise["to_text"], spread(loaded)["to_text"])
    return first_scene, plays[0], noise


def make_states(lib: Any, names: Sequence[str], say: Callable[[str], None]) -> Dict[str, str]:
    """Make the states that are not fresh; ``{name: why}`` of those that could not be made."""
    def report(made: Any) -> None:
        say(f"state {made.name} for {lib.app.name}: {made.result}{': ' + made.why if made.why else ''}")

    return {made.name: made.why for made in lib.make(list(names), report=report)
            if made.result in ("failed", "skipped")}
