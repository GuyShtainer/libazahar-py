"""Phase 12 L4 (laz-1113, laz-1114): ``live start --stereo --mic FILE``, the ``right`` key of shot replies, ``mic`` and
``stereo`` in the status reply, the recipe's header keys and replay flags, and live protocol 5. The fake-emulator holder
(tests/python/fakeholder.py); no core. The emulator test is in test_p12_live_live.py."""
from __future__ import annotations

import hashlib
import json
import struct
import time
from pathlib import Path

import pytest

from libazahar import ArgumentError, live
from libazahar._live_proto import LIVE_PROTOCOL
from libazahar._live_recipe import recipe_reply
from test_live_cli import cli  # noqa: F401  (the fixture)
import liveproc
from test_live_session import _gone, env  # noqa: F401  (the private live root and the fake holder)


def make_wav(path: Path, samples: int = 800) -> Path:
    """A tiny 8 kHz mono 16-bit WAV."""
    data = struct.pack(f"<{samples}h", *range(samples))
    header = (b"RIFF" + struct.pack("<I", 36 + len(data)) + b"WAVEfmt " + struct.pack("<IHHIIHH", 16, 1, 1, 8000, 16000, 2, 16)
              + b"data" + struct.pack("<I", len(data)))
    path.write_bytes(header + data)
    return path


def test_protocol_is_five():
    assert LIVE_PROTOCOL >= 5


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
    assert code == 0 and ready["protocol"] == LIVE_PROTOCOL, ready
    code, reply = cli("live", "do", "c1", "press A 2; shot")
    assert code == 0 and "right" in reply["shots"][-1]
    code, reply = cli("live", "start", "c2", cli.app, "--mic", tmp_path / "missing.wav")
    assert code == 2 and "mic file" in json.dumps(reply)


def test_recipe_records_both_flags_and_the_replay_command_has_them(env, tmp_path):
    s = live.start("r1", env, stereo=True, mic=make_wav(tmp_path / "a.wav"))
    try:
        s.do("press A 2; wait 3")
        header = (s.folder / "recipe-1.txt").read_text().splitlines()
        assert "# stereo: on" in header
        mic = s.folder / "mic.wav"
        assert f"# mic: {mic} sha256={hashlib.sha256(mic.read_bytes()).hexdigest()}" in header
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
        ready = json.loads((s.folder / "ready.json").read_text())      # the holder's own word: it runs older code
        assert json.loads((s.folder / "session.json").read_text())["protocol"] == LIVE_PROTOCOL     # the new client wrote its own number either way
        ready["protocol"] = 4
        (s.folder / "ready.json").write_text(json.dumps(ready))
        for call in (lambda: s.do("wait 2"), s.shot):
            with pytest.raises(ArgumentError, match="--stereo and --mic needs live protocol 5: restart the session: it runs older code"):
                call()
    finally:
        s.stop()


@pytest.mark.parametrize("argv", [("live", "do", "p5", "wait 2"), ("live", "shot", "p5")])
def test_the_command_line_gives_an_old_holder_the_restart_message(env, cli, argv):
    s = live.start("p5", env, stereo=True)
    try:
        ready = json.loads((s.folder / "ready.json").read_text())
        ready["protocol"] = 4
        (s.folder / "ready.json").write_text(json.dumps(ready))
        code, out = cli(*argv)
        assert code == 2 and "--stereo and --mic needs live protocol 5" in str(out)
    finally:
        s.stop()


def test_start_with_an_old_holder_says_restart(env, monkeypatch):
    """A holder of older code (its ready.json says protocol 4) ignores both keys: the client says so."""
    monkeypatch.setattr("libazahar.live._wait_ready", lambda *a, **k: {"protocol": 4})
    monkeypatch.setattr("libazahar.live.spawn_holder", lambda folder: 1)
    with pytest.raises(ArgumentError, match="needs live protocol 5"):
        live.start("old", env, stereo=True)



def test_n1_mic_recipe_has_a_sha_a_drift_caveat_and_a_clean_keeps_the_wav(env, tmp_path):
    s = live.start("n1", env, mic=make_wav(tmp_path / "a.wav"))
    mic = s.folder / "mic.wav"
    pid = next(info.pid for info in live.sessions() if info.name == "n1")
    try:
        s.do("press A 2; wait 3")
        reply = recipe_reply("n1")
        assert reply["command"][reply["command"].index("--mic") + 1] == str(mic)     # the sha is not part of the path
        assert not [c for c in reply["caveats"] if "mic file" in c]
        mic.write_bytes(mic.read_bytes() + b"\0\0")
        assert any("the mic file" in c and "has changed" in c for c in recipe_reply("n1")["caveats"])
    finally:
        s.stop()
    if not _gone(pid):                                          # Windows: a holder still running keeps holder.log open
        liveproc.reap([pid])
    live._clean_one(s.folder.parent, s.folder, False, [])      # live.clean() skips this folder: its fake holder's lock is held
    assert not (s.folder / "session.json").exists()
    assert mic.is_file() and (s.folder / "recipe-1.txt").is_file()
    mic.unlink()
    assert any("the mic file" in c and "cannot be read" in c for c in recipe_reply("n1")["caveats"])


OLD_HOLDER = ("import sys;sys.path.insert(0,sys.argv[2]);sys.path.insert(0,%r);import libazahar._live_holder as h;"
              "h.LIVE_PROTOCOL=4;from fakeholder import main;sys.exit(main(sys.argv[1]))")


def _old_holder(monkeypatch):
    from test_live_session import HERE
    monkeypatch.setenv("LAZ_LIVE_HOLDER_SNIPPET", OLD_HOLDER % str(HERE))


def test_n2_an_old_holder_with_stereo_is_refused_on_do_and_shot_without_waiting(env, monkeypatch):
    _old_holder(monkeypatch)
    s = live.start("n2a", env, stereo=True, wait=False)
    try:
        for _ in range(100):
            if (s.folder / "ready.json").exists():
                break
            time.sleep(0.1)
        assert json.loads((s.folder / "ready.json").read_text())["protocol"] == 4
        for call in (lambda: s.do("wait 2"), s.shot):
            with pytest.raises(ArgumentError, match="needs live protocol 5: restart the session"):
                call()
    finally:
        s.stop()


def test_n2_start_with_an_old_holder_stops_the_session_before_raising(env, monkeypatch):
    _old_holder(monkeypatch)
    with pytest.raises(ArgumentError, match="needs live protocol 5"):
        live.start("n2b", env, stereo=True)
    for _ in range(100):                                    # the holder lets go of its lock a moment after the stop reply
        running = [i for i in live.sessions() if i.name == "n2b" and i.state in ("alive", "booting")]
        if not running:
            break
        time.sleep(0.1)
    assert running == [], "the refused start left its holder running in the slot"
