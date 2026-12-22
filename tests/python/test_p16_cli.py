"""Phase 16 lane QL: the camera and tag options of ``run`` and the ``make-test-tag`` command, against a fake Emulator
(fast, no core). The live verbs are in test_p16_live.py, the emulator runs in test_p16_live_live.py."""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import pytest

from libazahar import ArgumentError, StateError, _cli
from libazahar.nfc import TAG_SIZE, check_tag, make_test_tag
from test_cli import FakeEmu, fake, run_cli  # noqa: F401  (fake is the autouse fixture)
from test_picture_in import png as png_bytes


@pytest.fixture
def png(tmp_path: Path) -> Path:
    path = tmp_path / "a=b.png"
    path.write_bytes(png_bytes(2, 1, [bytes((1, 2, 3, 4, 5, 6))]))
    return path


@pytest.fixture
def tag(tmp_path: Path) -> Path:
    path = tmp_path / "t.bin"
    make_test_tag(path, serial=7)
    return path


# ---- the two parsers ----
@pytest.mark.parametrize("text, want", [
    ("a.png", ("all", "a.png")),
    ("inner=a.png", ("inner", "a.png")),
    ("outer_left=C:\\pics\\a.png", ("outer_left", "C:\\pics\\a.png")),
    ("C:\\pics\\a=b.png", ("all", "C:\\pics\\a=b.png")),
    ("a=b.png", ("all", "a=b.png")),                    # "a" is no camera name, so this is a file
    ("inner=a=b.png", ("inner", "a=b.png")),
    ("./inner=x.png", ("all", "./inner=x.png")),
])
def test_split_which(text, want):
    assert _cli.split_which(text) == want


@pytest.mark.parametrize("text, want", [
    ("120:C:\\pics\\a.png", (120, "C:\\pics\\a.png")),
    ("1:none", (1, "none")),
    ("30:inner=a=b.png", (30, "inner=a=b.png")),
    ("0:a", (0, "a")),
])
def test_split_at(text, want):
    assert _cli.split_at(text, "--camera-at") == want


@pytest.mark.parametrize("text", ["a.png", "C:\\pics\\a.png", ":a.png", "5:", "-5:a.png", "5x:a.png", ""])
def test_split_at_refuses_a_missing_frame_or_file(text):
    with pytest.raises(ArgumentError, match="--nfc-at .*FRAME:FILE"):
        _cli.split_at(text, "--nfc-at")


@pytest.mark.parametrize("text", ["", "inner="])
def test_split_which_refuses_no_file(text):
    with pytest.raises(ArgumentError, match="names no file"):
        _cli.split_which(text)


# ---- run ----
def test_run_passes_the_boot_pictures_the_tag_and_the_events(capsys, tmp_path, png, tag):
    code, _, err = run_cli(capsys, "run", "app", "--frames", "9", "--workdir", str(tmp_path / "w"),
                           "--camera", f"inner={png}", "--camera", f"outer={png}", "--nfc", str(tag),
                           "--camera-at", f"3:inner={png}", "--camera-at", "3:none", "--nfc-at", "4:none", "--nfc-at", f"9:{tag}")
    assert code == 0, err
    emu = FakeEmu.last
    assert emu.kwargs["camera"] == {"inner": png, "outer": png} and emu.kwargs["nfc"] == tag
    picture = (2, 1, bytes((1, 2, 3, 4, 5, 6)))
    assert emu.ran[1]["camera"] == [(3, picture, "inner"), (3, None, "all")]
    assert emu.ran[1]["nfc"] == [(4, None), (9, tag.read_bytes())]


def test_run_without_the_options_passes_none_of_the_keywords(capsys, tmp_path):
    assert run_cli(capsys, "run", "app", "--frames", "2", "--workdir", str(tmp_path / "w"))[0] == 0
    emu = FakeEmu.last
    assert not {"camera", "nfc"} & (set(emu.kwargs) | set(emu.ran[1]))


@pytest.mark.parametrize("options, words", [
    (["--camera-at", "0:none"], "--camera-at frame 0 is outside the batch frames 1..5"),
    (["--camera-at", "6:none"], "--camera-at frame 6 is outside the batch frames 1..5"),
    (["--nfc-at", "6:none"], "--nfc-at frame 6 is outside the batch frames 1..5"),
    (["--nfc-at", "4:none", "--nfc-at", "3:none"], "--nfc-at frame 3 comes after frame 4"),
    (["--camera-at", "C:\\a.png"], "write FRAME:FILE"),
    (["--camera", "inner=a.png", "--camera", "inner=b.png"], "names inner twice"),
    (["--camera-at", "2:missing.png"], "missing.png"),
    (["--nfc-at", "2:missing.bin"], "missing.bin"),
    (["--nfc-out", "no/such/folder/t.bin"], "its folder does not exist"),
])
def test_bad_options_are_refused_before_the_boot(capsys, options, words):
    code, _, err = run_cli(capsys, "run", "app", "--frames", "5", *options)
    assert code == 2 and words in err and FakeEmu.last is None, err


def test_an_encrypted_looking_tag_is_refused_before_the_boot(capsys, tmp_path):
    bad = tmp_path / "bad.bin"
    bad.write_bytes(bytes(TAG_SIZE))
    code, _, err = run_cli(capsys, "run", "app", "--frames", "5", "--nfc-at", f"2:{bad}")
    assert code == 2 and "not a plain (unencrypted) tag file" in err and FakeEmu.last is None


# ---- --nfc-out ----
def _nfc_out(monkeypatch, capsys, tmp_path, outcome):
    """Run with ``--nfc-out`` on an emulator whose ``nfc_read`` returns ``outcome`` (bytes) or raises it."""
    def nfc_read(self):
        if isinstance(outcome, BaseException):
            raise outcome
        return outcome
    monkeypatch.setattr(FakeEmu, "nfc_read", nfc_read, raising=False)
    out = tmp_path / "out.bin"
    code, text, err = run_cli(capsys, "run", "app", "--frames", "5", "--workdir", str(tmp_path / "w"), "--json", "--nfc-out", str(out))
    return code, json.loads(text), err, out


def test_nfc_out_writes_the_tag(monkeypatch, capsys, tmp_path):
    data = make_test_tag(serial=9)
    code, body, err, out = _nfc_out(monkeypatch, capsys, tmp_path, data)
    assert (code, err, body["nfc_out"]) == (0, "", str(out.resolve())) and out.read_bytes() == data


@pytest.mark.parametrize("why", ["no tag on the reader", "a frame is open: run on first"])
def test_nfc_out_with_nothing_to_read_says_so_and_keeps_the_exit_code(monkeypatch, capsys, tmp_path, why):
    code, body, err, out = _nfc_out(monkeypatch, capsys, tmp_path, StateError(why))
    assert code == 0 and body["ok"] is True and body["nfc_out"] is None and not out.exists()
    assert why in err and "--nfc-out" in err and err.count("\n") == 1


def test_nfc_out_after_a_guest_exit(monkeypatch, capsys, tmp_path):
    from libazahar import RunResult
    FakeEmu.outcome = RunResult(frames=2, stopped_by="guest_exited", first_frame=1, last_frame=2, frame_total=2, vblanks=2,
                                wall_s=0.1, shots={})
    code, body, err, out = _nfc_out(monkeypatch, capsys, tmp_path, AssertionError("read on a closed emulator"))
    assert code == 10 and body["nfc_out"] is None and "closed" in err and not out.exists()


def test_nfc_out_that_is_a_folder_is_refused_before_the_boot(capsys, tmp_path):
    code, _, err = run_cli(capsys, "run", "app", "--frames", "5", "--nfc-out", str(tmp_path))
    assert code == 2 and "is a folder" in err and FakeEmu.last is None, err


def test_nfc_out_that_is_read_only_is_refused_before_the_boot(capsys, tmp_path):
    out = tmp_path / "ro.bin"
    out.write_bytes(b"keep")
    out.chmod(0o444)
    if sys.platform == "win32" or os.access(out, os.W_OK):
        pytest.skip("the file mode is not honoured here (root or Windows)")
    code, _, err = run_cli(capsys, "run", "app", "--frames", "5", "--nfc-out", str(out))
    assert code == 2 and "cannot be written" in err and FakeEmu.last is None, err
    assert out.read_bytes() == b"keep"


@pytest.mark.parametrize("as_json", [True, False])
def test_nfc_out_whose_write_fails_still_saves_and_prints(monkeypatch, capsys, tmp_path, as_json):
    out, real = tmp_path / "out.bin", Path.write_bytes

    def write_bytes(path, data):
        if path == out:
            raise OSError("disk full")
        return real(path, data)
    monkeypatch.setattr(Path, "write_bytes", write_bytes)
    monkeypatch.setattr(FakeEmu, "nfc_read", lambda self: make_test_tag(), raising=False)
    code, text, err = run_cli(capsys, "run", "app", "--frames", "5", "--workdir", str(tmp_path / "w"), "--nfc-out", str(out),
                              "--save", str(tmp_path / "s.state"), *(["--json"] if as_json else []))
    assert code == 13 and "--nfc-out" in err and "disk full" in err, err
    if as_json:
        body = json.loads(text)
        assert (body["ok"], body["exit_code"], body["nfc_out"]) == (False, 13, None)
        assert body["result"]["frames"] == 5 and body["saved"]["frame_total"] == 12
        assert (body["error"]["class"], body["error"]["message"]) == ("OSError", "disk full")
    else:
        assert "frames=5" in text and "saved k=2" in text and "nfc-out:" not in text


# ---- make-test-tag ----
def test_make_test_tag_writes_what_the_function_makes(capsys, tmp_path):
    out = tmp_path / "t.bin"
    code, text, _ = run_cli(capsys, "make-test-tag", str(out))
    assert code == 0 and text == f"{out.resolve()} 540 bytes\n" and out.read_bytes() == make_test_tag()
    code, _, _ = run_cli(capsys, "make-test-tag", str(out), "--serial", "0xFFFFFFFF", "--name", "ab", "--character", "3",
                         "--app-id", "0x80000001")
    assert code == 0 and check_tag(out.read_bytes()) == make_test_tag(serial=0xFFFFFFFF, name="ab", character_id=3, app_id=0x80000001)


def test_make_test_tag_refuses_a_bad_value_and_writes_nothing(capsys, tmp_path):
    out = tmp_path / "t.bin"
    code, _, err = run_cli(capsys, "make-test-tag", str(out), "--name", "much too long")
    assert code == 2 and "UTF-16 units" in err and not out.exists()
