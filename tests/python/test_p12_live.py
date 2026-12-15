"""Phase 12 L4 (laz-1113, laz-1114): ``live start --stereo --mic FILE``, the ``right`` key of shot replies, ``mic`` and
``stereo`` in the status reply, the recipe's header keys and replay flags, and live protocol 5. The fake-emulator holder
(tests/python/fakeholder.py); no core. The one emulator test is marked slow and skipped without a core (bottom of file)."""
from __future__ import annotations

import json
import struct
from pathlib import Path

import pytest

from libazahar import ArgumentError, live
from libazahar._live_proto import LIVE_PROTOCOL
from libazahar._live_recipe import recipe_reply
from test_live_cli import cli  # noqa: F401  (the fixture)
from test_live_session import env  # noqa: F401  (the private live root and the fake holder)


def make_wav(path: Path, samples: int = 800) -> Path:
    """A tiny 8 kHz mono 16-bit WAV."""
    data = struct.pack(f"<{samples}h", *range(samples))
    header = (b"RIFF" + struct.pack("<I", 36 + len(data)) + b"WAVEfmt " + struct.pack("<IHHIIHH", 16, 1, 1, 8000, 16000, 2, 16)
              + b"data" + struct.pack("<I", len(data)))
    path.write_bytes(header + data)
    return path


def test_protocol_is_five():
    assert LIVE_PROTOCOL == 5


def test_stereo_shot_replies_carry_a_right_path(env):
    s = live.start("s1", env, stereo=True)
    try:
        result = s.do("press A 2; shot")
        assert all(Path(shot["right"]).is_file() and shot["right"].endswith("-right.png") for shot in result.shots)
        assert result.shots and Path(result.shots[0]["right"]).read_bytes() != Path(result.shots[0]["top"]).read_bytes()
        assert Path(s.shot()["shots"][0]["right"]).is_file()
        assert json.loads((s.folder / "fake-boot.json").read_text())["stereo"] is True
        assert s.call("status")["stereo"] is True
    finally:
        s.stop()


def test_a_plain_session_has_no_right_key(env):
    s = live.start("s2", env)
    try:
        assert all("right" not in shot for shot in s.do("press A 2; shot").shots)
        assert s.call("status")["stereo"] is False and s.call("status")["mic"] is None
    finally:
        s.stop()


def test_mic_file_is_copied_into_the_session_and_shown_in_status(env, tmp_path):
    src = make_wav(tmp_path / "in.wav")
    s = live.start("m1", env, mic=src)
    try:
        copy = s.folder / "mic.wav"
        src.unlink()                                            # the session's copy no longer depends on the original
        boot = json.loads((s.folder / "fake-boot.json").read_text())
        assert boot["mic"] == str(copy) and boot["mic_bytes"] == 44 + 1600
        assert s.call("status")["mic"] == str(copy)
    finally:
        s.stop()


def test_bad_mic_is_refused_and_leaves_nothing(env, tmp_path):
    with pytest.raises(ArgumentError, match="mic file"):
        live.start("m2", env, mic=tmp_path / "nope.wav")
    assert not list(live.live_root().glob("m2*"))


def test_cli_start_takes_stereo_and_mic(cli, tmp_path):
    wav = make_wav(tmp_path / "a.wav")
    code, ready = cli("live", "start", "c1", cli.app, "--stereo", "--mic", wav)
    assert code == 0 and ready["protocol"] == 5, ready
    code, reply = cli("live", "do", "c1", "press A 2; shot")
    assert code == 0 and "right" in reply["shots"][-1]
    code, reply = cli("live", "start", "c2", cli.app, "--mic", tmp_path / "missing.wav")
    assert code == 2 and "mic file" in json.dumps(reply)


def test_recipe_records_both_flags_and_the_replay_command_has_them(env, tmp_path):
    s = live.start("r1", env, stereo=True, mic=make_wav(tmp_path / "a.wav"))
    try:
        s.do("press A 2; wait 3")
        header = (s.folder / "recipe-1.txt").read_text().splitlines()
        assert "# stereo: on" in header and f"# mic: {s.folder / 'mic.wav'}" in header
        argv = recipe_reply("r1")["command"]
        assert "--stereo" in argv and argv[argv.index("--mic") + 1] == str(s.folder / "mic.wav")
    finally:
        s.stop()


def test_a_session_without_the_flags_replays_without_them(env):
    s = live.start("r2", env)
    try:
        s.do("press A 2; wait 3")
        argv = recipe_reply("r2")["command"]
        assert "--stereo" not in argv and "--mic" not in argv
    finally:
        s.stop()


@pytest.mark.parametrize("kwargs", [{"stereo": True}, {"mic": "wav"}])
def test_a_protocol_four_session_gets_the_restart_message(env, tmp_path, kwargs):
    kwargs = {k: make_wav(tmp_path / "a.wav") if v == "wav" else v for k, v in kwargs.items()}
    s = live.start("p4", env, **kwargs)
    try:
        config = json.loads((s.folder / "session.json").read_text())
        config["protocol"] = 4
        (s.folder / "session.json").write_text(json.dumps(config))
        for call in (lambda: s.do("wait 2"), s.shot):
            with pytest.raises(ArgumentError, match="--stereo and --mic needs live protocol 5: restart the session: it runs older code"):
                call()
    finally:
        s.stop()


def test_start_with_an_old_holder_says_restart(env, monkeypatch):
    """A holder of older code (its ready.json says protocol 4) ignores both keys: the client says so."""
    monkeypatch.setattr("libazahar.live._wait_ready", lambda *a, **k: {"protocol": 4})
    monkeypatch.setattr("libazahar.live.spawn_holder", lambda folder: 1)
    with pytest.raises(ArgumentError, match="needs live protocol 5"):
        live.start("old", env, stereo=True)
