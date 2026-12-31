"""The only place that knows the test app's control and log formats (docs/plans/phase-b.md section 3)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_testapp  # noqa: E402  (B's PNG decoder, imported, never copied)

FRAME_KEYS = ("f", "v", "s", "t", "k", "tx", "ty", "td", "cx", "cy")
MIC_BUF = 0x30000          # the test app's mic shared buffer (testapp/source/main.c LAZ_MIC_BUF)
MIC_KEYS = ("f", "off", "first", "last", "n")
HOOK_NAMES = ("cheatword", "kbd", "motion", "stereo", "mic", "home", "bp", "watch", "irrst", "scroll")


def write_control(seed_dir: Path, **keys: object) -> Path:
    """Write <seed_dir>/testapp/control.txt with one key=value line per key; returns its path."""
    folder = Path(seed_dir) / "testapp"
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / "control.txt"
    lines = ["# written by tests/gate_c.py"] + [f"{key}={value}" for key, value in keys.items()]
    path.write_text("\n".join(lines) + "\n")
    return path


def parse_line(line: str) -> dict | None:
    """One complete log line to a dict: per-frame lines get kind 'frame' (int fields, k parsed as hex), event lines
    get kind '<name>' with their int fields; the start line and anything unknown give None."""
    parts = line.split()
    if not parts or parts[0] == "start":
        return None
    if parts[0] == "mic":
        return parse_mic(line)
    fields = {}
    for token in parts:
        if "=" in token:
            key, _, value = token.partition("=")
            fields[key] = value
    try:
        if parts[0].startswith("f="):
            row = {key: int(fields[key], 16 if key == "k" else 10) for key in FRAME_KEYS}
            row["kind"] = "frame"
            return row
        row = {key: int(value) for key, value in fields.items() if key in ("f", "v")}
        row["kind"] = parts[0]
        return row if "v" in row else None
    except (KeyError, ValueError):
        return None


def parse_mic(line: str) -> dict | None:
    """One ``mic f= off= first= last= n=`` row to a dict (kind 'mic'), or None when a field is missing or out of
    range: f >= 1, off an even byte offset below the buffer, first and last PCM16 samples, and n (a count of
    samples) at most half the buffer. A row that prints the offset as n breaks the last bound."""
    parts = line.split()
    if not parts or parts[0] != "mic":
        return None
    fields = dict(token.partition("=")[::2] for token in parts[1:] if "=" in token)
    try:
        row = {key: int(fields[key]) for key in MIC_KEYS}
    except (KeyError, ValueError):
        return None
    if row["f"] < 1 or not (0 <= row["off"] < MIC_BUF and row["off"] % 2 == 0):
        return None
    if not all(-32768 <= row[key] <= 32767 for key in ("first", "last")):
        return None
    if not (0 <= row["n"] <= MIC_BUF // 2):
        return None
    row["kind"] = "mic"
    return row


def parse_start(line: str) -> dict | None:
    """The start line to a dict: its key=value fields as text, plus ``hooks`` as a list of names (empty when the
    field is empty). None when the line is not a start line or has no ``hooks=`` field (a test app built before
    laz-1200, or the released CI app)."""
    parts = line.split()
    if not parts or parts[0] != "start":
        return None
    fields = {key: value for key, _, value in (token.partition("=") for token in parts[1:]) if _}
    if "hooks" not in fields:
        return None
    names = [name for name in fields["hooks"].split(",") if name]
    if any(name not in HOOK_NAMES for name in names):
        return None
    fields["hooks"] = names
    return fields


def hook_skip_reason(start_line: str, name: str, require: bool = False) -> str | None:
    """The skip rule (plan D1): None when the app's start line lists hook ``name`` in ``hooks=``, else the reason
    to skip. With ``require`` (LAZ_REQUIRE_EMULATOR=1) a missing hook raises AssertionError instead."""
    start = parse_start(start_line)
    if start is not None and name in start["hooks"]:
        return None
    reason = f"the test app's start line does not list hook {name!r} in hooks="
    if require:
        raise AssertionError(reason)
    return reason


def start_line(path: Path) -> str:
    """The first complete line of a log file starting with ``start`` ('' when there is none)."""
    text = Path(path).read_text(errors="replace")
    for line in text[: text.rfind("\n") + 1].splitlines():
        if line.startswith("start"):
            return line
    return ""


def parse_log(path: Path) -> tuple[list[dict], list[dict]]:
    """Read a log file: (frames, events), complete lines only (a half-written last line is ignored)."""
    text = Path(path).read_text(errors="replace")
    complete = text[: text.rfind("\n") + 1]
    frames, events = [], []
    for line in complete.splitlines():
        row = parse_line(line)
        if row is not None:
            (frames if row["kind"] == "frame" else events).append(row)
    return frames, events


def read_png(path: Path) -> tuple[int, int, bytes]:
    """(width, height, rgba bytes) of a PNG written by the host."""
    return check_testapp.read_png_rgba(str(path))
