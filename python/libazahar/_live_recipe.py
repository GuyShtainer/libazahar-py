"""``live recipe NAME``: a live session's recorded input script, trimmed to the frames that ran, and the ``run`` command
that replays it (docs/plans/phase-10.md D11). Reads only the recipe file the holder wrote (it is written atomically), so
it works while the session lives, after ``stop`` and after ``clean``. Pure file work: no holder call, no emulator."""
from __future__ import annotations

import hashlib
import re
import shlex
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from .errors import ArgumentError, SessionNotFound

__all__ = ["recipe_reply", "session_folder"]

_DO = re.compile(r"^# do \d+ frames \d+\.\.(\d+):")
_DRAIN = re.compile(r"^# save-state .* drain frames \d+\.\.(\d+) not exact$")
_EXACT = re.compile(r"^# exact-inputs: (on|off); stop-on-fault: (on|off)")
_FILE = re.compile(r"^recipe-(\d+)\.txt$")
_DRAIN_NOTE = ("a save-state drains guest frames the recipe does not hold: the replay can differ from the live "
               "session from the drain on (the drain frames are not exact)")


def session_folder(name: str) -> Path:
    """The session folder of a plain name or of ``_ended/<name>-<stamp>``. ArgumentError for any other form,
    SessionNotFound when there is no such folder."""
    from . import live
    plain = live.NAME_RE.pattern.strip("^$")
    stamped = re.fullmatch(rf"_ended/{plain}-\d{{8}}T\d{{6}}Z(-\d+)?", name)
    if not stamped and not live.NAME_RE.match(name):
        raise ArgumentError(f"{name!r} is not a session name ([A-Za-z0-9_-], 1 to 32 characters) or _ended/<name>-<stamp>")
    folder = live.live_root() / name
    if not folder.is_dir():
        raise SessionNotFound(f"no live session named {name}")
    return folder


def _segments(folder: Path) -> List[int]:
    return sorted(int(m.group(1)) for p in folder.iterdir() if (m := _FILE.match(p.name)))


def _values(lines: List[str], key: str) -> List[str]:
    """The text after ``# key: `` of every header line with that key."""
    prefix = f"# {key}: "
    return [line[len(prefix):] for line in lines if line.startswith(prefix)]


def _frames_run(lines: List[str]) -> Tuple[int, bool]:
    """T, the largest last frame of a ``do`` or drain comment, and whether a drain comment exists."""
    top, drained = 0, False
    for line in lines:
        if (match := _DO.match(line)):
            top = max(top, int(match.group(1)))
        elif (match := _DRAIN.match(line)):
            top, drained = max(top, int(match.group(1))), True
    return top, drained


def _trim(lines: List[str], top: int) -> List[str]:
    """The comments and the records of frames 1..``top``; a later record (the trailing release) is dropped."""
    return [line for line in lines if line.startswith("#") or not line.strip() or 1 <= int(line.split()[0]) <= top]


def _pair_flags(lines: List[str], key: str, flag: str) -> List[str]:
    out: List[str] = []
    for text in _values(lines, key):
        out += [flag, text]
    return out


def _argv(lines: List[str], segment: int, top: int, trimmed: Path) -> List[str]:
    apps = _values(lines, "app")
    if not apps:
        raise ArgumentError("the recipe has no app line")
    exact = _EXACT.match(next(iter(line for line in lines if line.startswith("# exact-inputs:")), ""))
    if exact is None:
        raise ArgumentError("the recipe has no exact-inputs line")
    state = (_values(lines, "state") or ["none"])[0]
    argv = ["python", "-m", "libazahar", "run", apps[0].rpartition(" sha256=")[0], "--frames", str(top),
            "--inputs", str(trimmed)]
    argv += ["--exact-inputs"] * (exact.group(1) == "on") + ["--stop-on-fault"] * (exact.group(2) == "on")
    argv += ["--shot", str(top)]
    argv += _pair_flags(lines, "elf", "--elf")                      # m11: the symbol file the session was started with
    argv += _pair_flags(lines, "watch", "--watch")                  # live start --watch, whole words only
    argv += _pair_flags(lines, "cheats", "--cheats")
    if state.startswith("none"):                                    # a state carries its own console name: no --keyboard-text with it
        argv += _pair_flags(lines, "keyboard-text", "--keyboard-text")
    argv += ["--stereo"] * ("on" in _values(lines, "stereo"))       # live start --stereo: the right eye is saved too
    for text in _values(lines, "mic"):                              # live start --mic: the session's copy of the WAV
        argv += ["--mic", text.rpartition(" sha256=")[0] or text]
    argv += ["--motion"] * ("on" in _values(lines, "motion"))       # live start --motion: the 15-field records reach the guest
    if segment == 1:
        seed = (_values(lines, "seed") or ["none"])[0].split(" (a replay")[0]
        argv += ["--sd-seed", seed] if seed != "none" else []
        argv += _pair_flags(lines, "sd-link", "--sd-link") + _pair_flags(lines, "sd-file", "--sd-file")
    if not state.startswith("none"):
        argv += ["--state", state]
    elif segment > 1:                                               # after a reset: a boot from the SD the reset snapshotted
        argv += _pair_flags(lines, "reset-sd", "--sd-seed")
    return argv


def _hash_caveat(lines: List[str], key: str, what: str) -> List[str]:
    """m11: a caveat when the file a header line names (``# key: PATH sha256=HEX``) now differs from the recorded
    sha256, or is gone. ``what`` names it in the message."""
    values = _values(lines, key)
    path, sep, want = values[0].rpartition(" sha256=") if values else ("", "", "")
    if not sep:
        return []
    try:
        digest = hashlib.sha256()
        with open(path, "rb") as handle:
            for chunk in iter(lambda: handle.read(1 << 20), b""):
                digest.update(chunk)
    except OSError:
        return [f"the {what} {path} cannot be read now: the replay will not run until it is back"]
    if digest.hexdigest() != want:
        return [f"the {what} {path} has changed since the session (sha256 {digest.hexdigest()[:12]}.. now, "
                f"{want[:12]}.. recorded): the replay runs a different {'build' if key == 'app' else 'feed'}"]
    return []


def _app_caveat(lines: List[str]) -> List[str]:
    return _hash_caveat(lines, "app", "app")


def _text(argv: List[str]) -> str:
    return subprocess.list2cmdline(argv) if sys.platform == "win32" else shlex.join(argv)


def recipe_reply(name: str, segment: Optional[int] = None, out: Optional[Path] = None) -> Dict[str, Any]:
    """Write the trimmed recipe of session ``name`` (default: its highest segment) and return the reply dict.

    The file is ``recipe-<segment>-T<T>.txt`` beside the recipe, or ``out``. The reply carries the ``run`` command that
    replays it. Raises ArgumentError (a bad name, segment or a segment that ran no frames) and SessionNotFound.
    """
    folder = session_folder(name)
    found = _segments(folder)
    if not found:
        raise ArgumentError(f"session {name} has no recipe")
    chosen = found[-1] if segment is None else segment
    if chosen not in found:
        raise ArgumentError(f"session {name} has no segment {chosen} (it has {found[0]}..{found[-1]})")
    lines = (folder / f"recipe-{chosen}.txt").read_text(encoding="utf-8").splitlines()
    top, drained = _frames_run(lines)
    if top == 0:
        raise ArgumentError(f"segment {chosen} ran no frames")
    path = Path(out) if out is not None else folder / f"recipe-{chosen}-T{top}.txt"
    path = path.resolve() if out is not None else path
    path.write_text("\n".join(_trim(lines, top)) + "\n", encoding="utf-8")
    argv = _argv(lines, chosen, top, path)
    caveats = _values(lines, "caveat") + ([_DRAIN_NOTE] if drained else []) + _app_caveat(lines) + _hash_caveat(lines, "mic", "mic file")
    return {"ok": True, "exit_code": 0, "op": "recipe", "session": name, "segment": chosen, "frames": top,
            "path": str(path), "command": argv, "command_text": _text(argv), "caveats": caveats}
