"""Phase 12 end-to-end script (tests/p11_e2e.py): the command line, the check list and the pure verdicts of checks 9 and 10.
No emulator: the checks themselves run in the script (the gate in docs/briefs/p12-E.md)."""
from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "p11_e2e.py"
_spec = importlib.util.spec_from_file_location("p11_e2e_under_test", SCRIPT)
e2e = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(e2e)


def run(*args: object) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(SCRIPT), *map(str, args)], capture_output=True, text=True, timeout=60)


def test_help_names_the_phase_and_only_and_no_longer_says_eight():
    done = run("--help")
    assert done.returncode == 0
    for option in ("--phase", "--only", "--out"):
        assert option in done.stdout
    assert "eight" not in done.stdout.lower() and "eight" not in e2e.__doc__.lower()


def test_the_check_lists_of_both_phases():
    eleven, twelve = e2e.checks_for(11), e2e.checks_for(12)
    assert len(eleven) == 8 and len(twelve) == 10
    assert [name for name, _ in twelve[8:]] == ["right eye", "mic"] and twelve[:8] == eleven
    thirteen = e2e.checks_for(13)
    assert len(thirteen) == 32 and thirteen[:10] == twelve and thirteen[17][0] == "bp_it"
    sixteen = e2e.checks_for(16)
    assert sixteen[:32] == thirteen and [name for name, _ in sixteen[32:]] == [
        "camera_picture", "camera_change", "tag", "tag_state", "state_no_path", "live_devices",
        "wireless_pair", "after_wireless"]
    for phase in (14, 15):
        with pytest.raises(ValueError):
            e2e.checks_for(phase)


def test_default_out_follows_the_phase():
    assert e2e.default_out(12).parts[-2] == "p12-e2e" and e2e.default_out().parts[-2] == "p11-e2e"


@pytest.mark.parametrize("text,count,want", [("9,10", 10, [9, 10]), ("10, 9 ,9", 10, [9, 10]), ("2,3,4,5", 10, [2, 3, 4, 5]), ("1", 8, [1])])
def test_only_accepts_numbers(text, count, want):
    assert e2e.parse_only(text, count) == want


@pytest.mark.parametrize("text,count", [("0", 10), ("11", 10), ("9", 8), ("x", 10), (",", 10), ("3", 10), ("1,5", 10)])
def test_only_refuses_bad_numbers_and_missing_check_2(text, count):
    with pytest.raises(ValueError):
        e2e.parse_only(text, count)


def test_the_command_line_refuses_a_bad_only_and_a_bad_phase(tmp_path):
    done = run("--phase", 12, "--only", "11", "--out", tmp_path / "o")
    assert done.returncode == 2 and "checks 1 to 10" in done.stderr
    done = run("--phase", 14)
    assert done.returncode == 2 and "invalid choice" in done.stderr
    done = run("--only", "9", "--out", tmp_path / "o")          # phase 11 has no check 9
    assert done.returncode == 2 and "checks 1 to 8" in done.stderr


@pytest.mark.parametrize("phase", [12, 16])
def test_a_missing_app_still_exits_2(tmp_path, phase):
    done = run("--phase", phase, "--app", tmp_path / "nope.3dsx", "--out", tmp_path / "out")
    assert done.returncode == 2 and "p11_e2e: app not found:" in done.stderr and "E2E" not in done.stdout


def test_write_golden_matches_the_phase_11_format(tmp_path):
    golden = {"frames": 600, "shots": [300, 600], "ticks": "0", "log": ["a b"], "png_sha256": {"300-top": "ff"}}
    path = tmp_path / "data" / "g.json"
    e2e.write_golden(path, golden)
    text = path.read_text()
    assert text == json.dumps(golden, indent=1, sort_keys=True) + "\n" and json.loads(text) == golden
    p11 = json.loads((Path(__file__).resolve().parents[1] / "data" / "p11-golden.json").read_text())
    assert set(p11) == set(golden) | {"app_sha256"}       # which build of the test app the record is from


def mic_rows(shift: int = 0, step: int = 10, frames: int = 300):
    """Rows as the guest writes them: 87 samples per frame, the newest sample on the ramp (1.4666 per sample)."""
    rows = []
    for f in range(step, frames + 1, step):
        samples = max(0, f - 25) * 87
        rows.append({"kind": "mic", "f": f, "off": samples * 2, "first": 0, "last": (int(samples * 1.4666) + shift) % 32768, "n": max(0, samples - 1)})
    return rows


def test_mic_verdict_passes_two_equal_runs_and_reports_the_slope():
    text = e2e.mic_verdict(mic_rows(), mic_rows())
    assert "87.00 samples/frame" in text and "30 rows equal" in text


def test_mic_verdict_fails_a_planted_second_run_difference():            # the RED of the brief (a run compared with itself passes)
    second = mic_rows()
    second[12] = dict(second[12], last=second[12]["last"] + 1)
    with pytest.raises(e2e.CheckFailed, match="the runs differ at frame 130"):
        e2e.mic_verdict(mic_rows(), second)
    with pytest.raises(e2e.CheckFailed, match="run 2 logged 29 mic rows, run 1 30"):
        e2e.mic_verdict(mic_rows(), mic_rows()[:-1])


def test_mic_verdict_reads_the_lazpy4_slope_before_the_ring_wraps(monkeypatch):    # p13: 158.01 came from a wrapped offset
    rows = []
    for f in range(10, 301, 10):
        samples = max(0, f - 25) * 546
        rows.append({"kind": "mic", "f": f, "off": (samples * 2) % 196604, "first": 0, "last": samples % 32768, "n": min(98298, max(0, samples - 1))})
    monkeypatch.setattr(e2e, "MIC_CORE", ["2126.2-lazpy.4"])
    assert "546.00 samples/frame" in e2e.mic_verdict(rows, rows)
    with pytest.raises(e2e.CheckFailed, match="write offset grows"):     # the old 128-sample read (87/frame) is RED on lazpy.4
        e2e.mic_verdict(mic_rows(), mic_rows())


def test_mic_verdict_fails_a_flat_or_wrong_slope():
    flat = [dict(row, off=0, n=0) for row in mic_rows()]
    with pytest.raises(e2e.CheckFailed, match="write offset grows"):
        e2e.mic_verdict(flat, flat)
    fast = [dict(row, off=row["off"] * 2, n=row["n"] * 2) for row in mic_rows()]
    with pytest.raises(e2e.CheckFailed, match="write offset grows"):
        e2e.mic_verdict(fast, fast)
    with pytest.raises(e2e.CheckFailed, match="only 0 steady"):
        e2e.mic_verdict([], [])


def image(color, size=(400, 240)):
    return (size[0], size[1], bytes(color) * (size[0] * size[1]))


def test_stereo_verdict_sizes_and_bottom_equality_fail():
    good_bottom = image((1, 2, 3, 255), (320, 240))
    images = {"left": image((0x20, 0x20, 0x20, 255)), "right": image((0x20, 0x30, 0x60, 255)), "bottom": good_bottom}
    # no marker corners are drawn in these flat images, so the verdict stops at the marker check: that is a failure too
    with pytest.raises(e2e.CheckFailed, match="marker"):
        e2e.stereo_verdict(images, good_bottom)
    with pytest.raises(e2e.CheckFailed, match="right image is 800x960"):
        e2e.stereo_verdict(dict(images, right=image((0, 0, 0, 255), (800, 960))), good_bottom)


def test_only_accepts_a_range():
    assert e2e.parse_only("2,11-13", 28) == [2, 11, 12, 13]


@pytest.mark.parametrize("phase,module,attribute", [(13, "GOLDEN_P13", "p13"), (16, "GOLDEN_P16", "p16")])
def test_a_golden_is_written_once_then_compared(tmp_path, monkeypatch, capsys, phase, module, attribute):
    """The whole command with one stand-in check that gives the golden's value: no emulator, and no file in the repo."""
    golden = tmp_path / "tests" / "data" / f"p{phase}-golden.json"
    value = ["70F69D45"]

    def stand_in(ctx) -> str:
        getattr(ctx, attribute)["crc"] = value[0]
        return "ran"

    for name in ("app.3dsx", "core", "host"):
        (tmp_path / name).write_bytes(b"")
    for name in ("LAZ_CORE", "LAZ_HOST"):
        monkeypatch.setenv(name, "")                     # main() sets them; put back after the test
    monkeypatch.setitem(sys.modules, e2e.__name__, e2e)      # Context looks its own module up
    monkeypatch.setattr(e2e, "REPO", tmp_path)
    monkeypatch.setattr(e2e, module, golden)
    monkeypatch.setattr(e2e, "checks_for", lambda _: [("stand_in", stand_in)])

    def command() -> tuple:
        code = e2e.main(["--phase", str(phase), "--app", str(tmp_path / "app.3dsx"), "--core", str(tmp_path / "core"),
                         "--host", str(tmp_path / "host"), "--out", str(tmp_path / "out")])
        return code, capsys.readouterr().out

    shown = f"tests/data/p{phase}-golden.json"
    assert command() == (0, f"E2E 1 stand_in: PASS ran\nE2E golden: wrote {shown} (1 entries)\nE2E: 1/1 PASS\n")
    assert json.loads(golden.read_text()) == {"crc": "70F69D45"}
    code, out = command()
    assert code == 0 and f"E2E golden: equal to {shown} (1 entries)" in out
    value[0] = "70F69D46"
    code, out = command()
    assert code == 1 and f"E2E golden: DIFFERS from {shown} in ['crc']" in out
    assert json.loads(golden.read_text()) == {"crc": "70F69D45"}, "a difference must not rewrite the golden"
