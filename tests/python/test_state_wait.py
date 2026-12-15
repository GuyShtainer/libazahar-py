"""laz-1009: the wait of save_state and load_state grows with the SD bytes that are copied (fake client, no emulator),
the holder's timeout argument and the CLI flag, and ``put`` taking a relative local path."""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from libazahar import ArgumentError
from libazahar import emulator as emu_mod
from libazahar._live_holder import _state_timeout, _tree_link_bytes
from libazahar.emulator import STATE_COPY_BPS, STATE_EXTRA_S, Emulator, copy_bytes
from libazahar.inputs import Held

MB = 1024 * 1024


class WaitClient:
    closed = False
    final_frame_total = 0

    def __init__(self):
        self.requests = []

    def host_map(self):
        return None

    def annotate(self, exc):
        return exc

    def request(self, op, args, wait, frame_before=0):
        self.requests.append((op, args, wait))
        return "ok", 0


def make(tmp_path, sd):
    emu = object.__new__(Emulator)
    emu.timeout, emu.boot_timeout = 30.0, 300.0
    emu._workdir, emu._shots_dir, emu._sd = tmp_path, tmp_path / "shots", sd
    emu._held, emu._client = Held(), WaitClient()
    return emu


def sparse(path: Path, size: int) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "wb") as handle:
        handle.truncate(size)


def test_copy_bytes_counts_one_link_regular_files_only(tmp_path):
    sparse(tmp_path / "a" / "one.bin", 3 * MB)
    sparse(tmp_path / "a" / "two.bin", 5 * MB)
    os.link(tmp_path / "a" / "two.bin", tmp_path / "twin.bin")
    assert copy_bytes(tmp_path / "a") == 3 * MB
    assert copy_bytes(tmp_path / "missing") == 0


def test_save_wait_scales_with_the_copied_sd_bytes(tmp_path):
    sd = tmp_path / "sd"
    sparse(sd / "big.bin", 400 * MB)
    emu = make(tmp_path, sd)
    emu.save_state(tmp_path / "st" / "s")
    wait = emu._client.requests[0][2]
    assert wait.total == pytest.approx(30.0 + STATE_EXTRA_S + 400 * MB / STATE_COPY_BPS)
    assert STATE_COPY_BPS == 20 * MB


def test_a_linked_file_adds_no_wait(tmp_path):
    sd = tmp_path / "sd"
    sparse(tmp_path / "game.bin", 900 * MB)
    sd.mkdir()
    os.link(tmp_path / "game.bin", sd / "game.bin")
    emu = make(tmp_path, sd)
    emu.save_state(tmp_path / "s")
    assert emu._client.requests[0][2].total == pytest.approx(30.0 + STATE_EXTRA_S)
    assert _tree_link_bytes(sd) == 900 * MB


def test_load_wait_counts_the_states_sd_folder(tmp_path):
    state = tmp_path / "s"
    sparse(Path(str(state) + ".sd") / "x.bin", 100 * MB)
    emu = make(tmp_path, tmp_path / "sd")
    emu.load_state(state)
    assert emu._client.requests[0][2].total == pytest.approx(30.0 + STATE_EXTRA_S + 100 * MB / STATE_COPY_BPS)


def test_a_given_timeout_replaces_the_total(tmp_path):
    sd = tmp_path / "sd"
    sparse(sd / "big.bin", 400 * MB)
    emu = make(tmp_path, sd)
    emu.save_state(tmp_path / "s", timeout=7)
    emu.load_state(tmp_path / "s", timeout=9)
    assert [r[2].total for r in emu._client.requests] == [7.0, 9.0]


def test_the_holder_timeout_argument():
    assert _state_timeout({}) is None and _state_timeout({"timeout": 12}) == 12.0
    for bad in (0, -1, "5", True, float("nan")):
        with pytest.raises(ArgumentError):
            _state_timeout({"timeout": bad})


def test_the_cli_flag_reaches_the_holder_arguments():
    from libazahar import _cli, live
    parser = _cli.build_parser()
    args = parser.parse_args(["live", "save-state", "n", "p", "--timeout", "90"])
    assert live._state_args(args)["timeout"] == 90.0
    assert "timeout" not in live._state_args(parser.parse_args(["live", "load-state", "n", "p"]))
    with pytest.raises(SystemExit):
        parser.parse_args(["live", "load-state", "n", "p", "--timeout", "0"])


def test_put_takes_a_relative_path_and_names_a_missing_file(tmp_path):
    tool = Path(__file__).resolve().parents[2] / "tools" / "live_remote.py"
    config = tmp_path / "remote.json"
    config.write_text(json.dumps({"ssh": ["false"], "scp": ["false"], "host": "pc", "python": "p", "launcher": "l",
                                  "live": "D:\\lazpy\\live"}))
    done = subprocess.run([sys.executable, "-I", str(tool), "--config", str(config), "put", "nothere.bin"],
                          capture_output=True, text=True, cwd=tmp_path)
    reply = json.loads(done.stdout)
    assert done.returncode == 2 and "nothere.bin" in json.dumps(reply)
