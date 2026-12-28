"""``python -m libazahar live ...`` as subprocesses against a fake-emulator holder (fast, no core)."""
from __future__ import annotations

import base64
import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any, Optional, Tuple

import pytest

import liveproc

from test_live_session import PKG, SNIPPET

MAIN = f"import sys;sys.path.insert(0,{str(PKG)!r});from libazahar._cli import main;sys.exit(main(sys.argv[1:]))"


@pytest.fixture
def cli(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    """A runner ``cli(*args, stdin=None) -> (exit code, parsed JSON or text)`` on a private live root."""
    root = tmp_path / "live"
    for key, value in (("LAZ_LIVE_DIR", str(root)), ("LAZ_LIVE_TESTING", "1"), ("LAZ_LIVE_HOLDER_SNIPPET", SNIPPET)):
        monkeypatch.setenv(key, value)
    monkeypatch.delenv("LAZ_LIVE_MAX", raising=False)
    app = tmp_path / "app.3dsx"
    app.write_bytes(b"x")

    def run(*args: Any, stdin: Optional[str] = None) -> Tuple[int, Any]:
        done = subprocess.run([sys.executable, "-I", "-c", MAIN, *map(str, args)], input=stdin, capture_output=True,
                              text=True, timeout=60, env=dict(os.environ))
        text = done.stdout.strip()
        try:
            return done.returncode, json.loads(text)
        except ValueError:
            return done.returncode, text + done.stderr

    run.app = app
    yield run
    code, listing = run("live", "list", "--all")
    if code != 0 or not isinstance(listing, dict):
        raise RuntimeError(f"live list failed at teardown (rc {code}): holders may be left running: {listing!r}")
    liveproc.reap(row["pid"] for row in listing.get("sessions", []) if row.get("pid"))


def test_start_do_shot_last_stop_json_shapes(cli) -> None:
    code, ready = cli("live", "start", "c1", cli.app)
    assert code == 0 and ready["ok"] and ready["exact"] is True and ready["name"] == "c1", ready
    code, done = cli("live", "do", "c1", "wait 3; shot")
    assert code == 0 and done["frames"] == 3 and done["exit_code"] == 0
    assert done["shots"][-1]["top_b64"] and done["shots"][-1]["bottom_b64"]
    code, small = cli("live", "do", "c1", "wait 2", "--embed", "none")
    assert code == 0 and "top_b64" not in small["shots"][-1]
    code, last = cli("live", "last", "c1", "--embed", "none")
    assert code == 0 and last["frame_total"] == 5
    code, shot = cli("live", "shot", "c1")
    assert code == 0 and shot["shots"]
    code, stopped = cli("live", "stop", "c1")
    assert code == 0 and stopped["end"]["reason"] == "stopped"
    code, listing = cli("live", "list", "--all")
    assert code == 0 and all(r["state"] != "alive" for r in listing["sessions"])


def test_do_takes_base64_and_stdin(cli) -> None:
    cli("live", "start", "c2", cli.app)
    code, via_b64 = cli("live", "do", "c2", "--b64", base64.b64encode(b"wait 4").decode(), "--embed", "none")
    assert code == 0 and via_b64["frames"] == 4
    code, via_stdin = cli("live", "do", "c2", "-", "--embed", "none", stdin="wait 5; shot")
    assert code == 0 and via_stdin["frames"] == 5
    code, bad = cli("live", "do", "c2", "--b64", "not base64!!")
    assert code == 2 and bad["error"]["class"] == "ArgumentError"
    cli("live", "stop", "c2")


def test_exit_codes_2_13_14(cli) -> None:
    code, gone = cli("live", "do", "nobody", "wait 1")
    assert code == 14 and gone["exit_code"] == 14
    code, bad = cli("live", "start", "bad name!", cli.app)
    assert code == 2
    cli("live", "start", "c3", cli.app)
    code, empty = cli("live", "do", "c3", "")
    assert code == 2 and "no steps" in empty["error"]["message"]
    code, noframe = cli("live", "shot", "c3")
    assert code == 2 and "no frame yet" in noframe["error"]["message"]
    cli("live", "start", "c4", cli.app)
    code, capped = cli("live", "start", "c5", cli.app)
    assert code == 13 and "cap 2 of 2" in capped["error"]["message"]
    cli("live", "stop", "c3")
    cli("live", "stop", "c4")
    code, ended = cli("live", "do", "c3", "wait 1")
    assert code == 14 and ended["end"]["reason"] == "stopped"


def test_plain_output_and_plain_refuses_embed(cli) -> None:
    cli("live", "start", "c6", cli.app)
    code, text = cli("live", "do", "c6", "wait 2", "--plain")
    assert code == 0 and isinstance(text, str) and "frames=2" in text and text.rstrip().endswith("exit_code=0")
    code, refused = cli("live", "do", "c6", "wait 2", "--plain", "--embed", "all")
    assert code == 2 and "--plain refuses --embed" in refused["error"]["message"]
    cli("live", "stop", "c6")


def test_copy_sd_works_on_an_ended_session(cli, tmp_path: Path) -> None:
    seed = tmp_path / "seed"
    (seed / "testapp").mkdir(parents=True)
    (seed / "testapp" / "log.txt").write_text("hello\n")
    cli("live", "start", "c7", cli.app, "--sd-seed", seed)
    dest = tmp_path / "out.txt"
    code, got = cli("live", "copy-sd", "c7", "testapp/log.txt", dest)
    assert code == 0 and dest.read_text() == "hello\n"
    cli("live", "stop", "c7", "--keep")
    dest2 = tmp_path / "out2.txt"
    code, got = cli("live", "copy-sd", "c7", "testapp/log.txt", dest2)
    assert code == 0 and dest2.read_text() == "hello\n"
    code, bad = cli("live", "copy-sd", "c7", "../x", dest2)
    assert code == 2
    cli("live", "start", "c9", cli.app, "--sd-seed", seed)
    cli("live", "stop", "c9")
    code, dropped = cli("live", "copy-sd", "c9", "testapp/log.txt", dest2)
    assert code == 2 and "removed by a plain stop" in dropped["error"]["message"]   # a plain stop drops the SD card


def test_save_and_load_state_verbs(cli, tmp_path: Path) -> None:
    cli("live", "start", "c8", cli.app)
    cli("live", "do", "c8", "wait 6", "--embed", "none")
    path = tmp_path / "st"
    code, saved = cli("live", "save-state", "c8", path, "--embed", "none")
    assert code == 0 and saved["frame_total"] == 6
    cli("live", "do", "c8", "wait 3", "--embed", "none")
    code, loaded = cli("live", "load-state", "c8", path, "--no-show")
    assert code == 0 and loaded["frame_total"] == 6
    code, refused = cli("live", "shot", "c8")                   # no frame since the load: refused, the session lives
    assert code == 2 and "no frame yet" in refused["error"]["message"], refused
    code, again = cli("live", "save-state", "c8", tmp_path / "st2", "--embed", "none")
    assert code == 0 and again["shots"] == [], again          # the fake drains no frame
    assert cli("live", "do", "c8", "wait 1", "--embed", "none")[0] == 0
    assert cli("live", "shot", "c8")[0] == 0
    cli("live", "stop", "c8")


def test_plain_start_reply_with_fault_flag_does_not_crash() -> None:
    """start replies "fault": True (watch on); --plain must print it without treating it as a fault record."""
    from libazahar import live
    text = live._plain({"ok": True, "exit_code": 0, "op": "start", "name": "n", "fault": True})
    assert "exit_code=0" in text and "fault " not in text
