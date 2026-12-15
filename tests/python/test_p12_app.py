"""Lane p12-app (laz-1200), no emulator: the test app's `stereo` and `mic` hooks as the Python side reads them: the
start line's hooks= field and the skip rule, the mic row parser, tests/stereo_check.py on canned PNGs, and the golden
field-by-field compare. The live checks are the gate's boots (docs/briefs/p12-L0.md)."""
from __future__ import annotations

import copy
import json
import struct
import zlib
from pathlib import Path

import pytest

import check_testapp as cta
import golden_diff
import stereo_check
import testapp_log as tl

START = ("start addr_global=0x00100000 addr_heap=0x08000000 size=32 mode=2d break_at=0 exit_at=0 ready_at=0 "
         "boot_frames=0 hooks={}")
GOLDEN = Path(__file__).resolve().parents[1] / "data" / "p11-golden.json"


# ---- the start line and the skip rule ----
def test_the_start_line_lists_its_hooks():
    assert tl.parse_start(START.format("stereo,mic"))["hooks"] == ["stereo", "mic"]
    assert tl.parse_start(START.format(""))["hooks"] == []
    assert tl.parse_start(START.format("cheatword,kbd,motion,stereo,mic"))["mode"] == "2d"


def test_a_start_line_without_hooks_or_with_an_unknown_one_is_refused():
    assert tl.parse_start(START.format("mic").rsplit(" hooks=", 1)[0]) is None
    assert tl.parse_start(START.format("mic,bogus")) is None
    assert tl.parse_start("f=1 v=0 s=1 t=1 k=0 tx=0 ty=0 td=0 cx=0 cy=0") is None


def test_the_skip_rule_skips_only_on_a_missing_hook():
    assert tl.hook_skip_reason(START.format("stereo,mic"), "mic") is None
    assert tl.hook_skip_reason(START.format("stereo,mic"), "stereo") is None
    assert "mic" in tl.hook_skip_reason(START.format("stereo"), "mic")
    assert "mic" in tl.hook_skip_reason(START.format(""), "mic")
    assert tl.hook_skip_reason("start mode=2d", "mic") is not None      # CI's released app has no hooks= at all


def test_the_skip_is_a_failure_when_the_emulator_is_required():
    with pytest.raises(AssertionError):
        tl.hook_skip_reason(START.format("stereo"), "mic", require=True)
    assert tl.hook_skip_reason(START.format("mic"), "mic", require=True) is None


def test_start_line_of_a_log_file(tmp_path):
    log = tmp_path / "log.txt"
    log.write_text(START.format("mic") + "\nf=1 v=0 s=1 t=1 k=0 tx=0 ty=0 td=0 cx=0 cy=0\nstart half")
    assert tl.parse_start(tl.start_line(log))["hooks"] == ["mic"]
    log.write_text("")
    assert tl.start_line(log) == ""


# ---- the mic row ----
def test_a_mic_row_parses():
    row = tl.parse_line("mic f=10 off=4096 first=-3 last=7 n=120")
    assert row == {"f": 10, "off": 4096, "first": -3, "last": 7, "n": 120, "kind": "mic"}
    assert tl.parse_mic("mic f=20 off=0 first=0 last=0 n=0")["n"] == 0        # citra_input_type=none


@pytest.mark.parametrize("line", [
    "mic f=10 off=0x1000 first=0 last=0 n=1",                     # off not decimal
    "mic f=10 off=4097 first=0 last=0 n=1",                       # odd offset
    "mic f=10 off=196608 first=0 last=0 n=1",                     # offset at the end of the buffer
    "mic f=0 off=0 first=0 last=0 n=0",
    "mic f=10 off=0 first=40000 last=0 n=0",
    "mic f=10 off=0 first=0 last=0",
    "mic f=10 off=0 first=0 last=0 n=-1",
])
def test_a_bad_mic_row_is_refused(line):
    assert tl.parse_mic(line) is None


def test_the_offset_printed_as_n_fails_the_range_check():
    # a real row of a running mic: off is in bytes and up to 0x2FFFE, n counts samples and tops out at 0x18000
    assert tl.parse_mic("mic f=30 off=120000 first=5 last=-5 n=60000") is not None
    assert tl.parse_mic("mic f=30 off=120000 first=5 last=-5 n=120000") is None


# ---- stereo_check on canned PNGs ----
def _png(path: Path, bg, markers=True, w=400, h=240) -> Path:
    rows = []
    for y in range(h):
        row = bytearray(bytes(bg) * w)
        if markers:
            for mx, my, col in cta.TOP:
                if my <= y < my + 8:
                    for x in range(mx, mx + 8):
                        row[x * 3:x * 3 + 3] = bytes(col)
        rows.append(b"\x00" + bytes(row))

    def chunk(kind: bytes, body: bytes) -> bytes:
        return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body))

    path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) +
                     chunk(b"IDAT", zlib.compress(b"".join(rows))) + chunk(b"IEND", b""))
    return path


def test_stereo_check_accepts_each_eye_in_its_colour(tmp_path):
    left = cta.read_png_rgba(str(_png(tmp_path / "l.png", stereo_check.BG["left"])))
    right = cta.read_png_rgba(str(_png(tmp_path / "r.png", stereo_check.BG["right"])))
    assert stereo_check.check_eye(left, "left") == []
    assert stereo_check.check_eye(right, "right") == []


def test_the_right_eye_in_the_left_colour_fails(tmp_path):
    wrong = cta.read_png_rgba(str(_png(tmp_path / "w.png", stereo_check.BG["left"])))
    problems = stereo_check.check_eye(wrong, "right")
    assert problems and "background" in problems[0]
    assert stereo_check.check_eye(wrong, "left") == []
    right = cta.read_png_rgba(str(_png(tmp_path / "r.png", stereo_check.BG["right"])))
    assert stereo_check.check_eye(right, "left") != []


def test_a_missing_or_moved_marker_fails_and_the_3d_right_eye_has_none(tmp_path):
    bare = cta.read_png_rgba(str(_png(tmp_path / "b.png", stereo_check.BG["right"], markers=False)))
    assert any("marker" in p for p in stereo_check.check_eye(bare, "right"))
    assert stereo_check.check_eye(bare, "right", markers=False) == []


def test_stereo_check_rejects_a_wrong_size_and_an_unknown_eye(tmp_path):
    small = cta.read_png_rgba(str(_png(tmp_path / "s.png", (0x20, 0x20, 0x20), markers=False, w=320)))
    assert "320x240" in stereo_check.check_eye(small, "left")[0]
    with pytest.raises(ValueError):
        stereo_check.check_eye(small, "middle")


# ---- the golden compare ----
def _golden():
    return json.loads(GOLDEN.read_text())


def test_the_compare_allows_s_and_the_hooks_token_only():
    old = _golden()
    new = copy.deepcopy(old)
    new["log"] = [line + " hooks=" if line.startswith("start") else line.replace("s=", "s=9") for line in old["log"]]
    problems, stats = golden_diff.compare(old, new)
    assert problems == [] and stats["s_changed"] == len(old["log"]) - 1 and stats["hooks_added"] == 1


def test_a_planted_change_outside_s_fails_the_compare():
    old = _golden()
    for mutate in (lambda g: g["log"].__setitem__(5, g["log"][5].replace("v=4", "v=5")),
                   lambda g: g["log"].__setitem__(5, g["log"][5].replace("k=00000000", "k=00000001")),
                   lambda g: g["log"].__setitem__(0, g["log"][0].replace("mode=2d", "mode=3d")),
                   lambda g: g["log"].pop(),
                   lambda g: g["png_sha256"].__setitem__("300-top", "0" * 64),
                   lambda g: g.__setitem__("frames", 601)):
        new = copy.deepcopy(old)
        mutate(new)
        problems, _ = golden_diff.compare(old, new)
        assert problems, mutate
    same, stats = golden_diff.compare(old, copy.deepcopy(old))
    assert same == [] and stats["s_changed"] == 0
