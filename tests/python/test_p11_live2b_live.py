"""Phase 11 L7b on the real core: one live session started with ``--cheats``, ``--keyboard-text`` and ``--motion`` holds a
motion step, and ``live recipe`` replays it to the same PNG hashes, the same ``kbd`` and ``cheat`` log lines and the same
accel log lines; the gyro lines match by sign (the core scales the gyro by wall-clock frame time). Slow: run under the
Mac lock. ``LAZ_TESTAPP`` names the test app (and its ``.elf`` beside it) when the worktree has no build/."""
from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List

import pytest

from libazahar import elf as _elf
from libazahar._live_proto import LIVE_PROTOCOL
from test_live_session_live import MAIN, REPO, b64, cli, note  # noqa: F401  (cli is a fixture)

pytestmark = pytest.mark.slow

NEW_WORD = 0x0BADF00D
ROW = re.compile(r"^motion f=(\d+) ax=(-?\d+) ay=(-?\d+) az=(-?\d+) gx=(-?\d+) gy=(-?\d+) gz=(-?\d+)$")
STEPS = "wait 70; motion 500 -250 -750 20000 -30000 40000 60; wait 40; press A 6; wait 10"


def _app() -> Path:
    app = Path(os.environ.get("LAZ_TESTAPP") or REPO / "build" / "testapp.3dsx")
    from conftest import _missing, need_source_app
    if not app.is_file():
        _missing(app, "the test app: make testapp, or set LAZ_TESTAPP")
    need_source_app(app.with_suffix(".elf"))
    return app


def _lines(path: Path, prefix: str) -> List[str]:
    return [row for row in path.read_text(errors="replace").splitlines() if row.startswith(prefix)]


def _motion(path: Path) -> Dict[int, List[int]]:
    rows = {}
    for line in _lines(path, "motion "):
        match = ROW.match(line)
        if match:                                           # a partly written last line has no match
            rows[int(match.group(1))] = [int(v) for v in match.groups()[1:]]
    return rows


def _sign(value: int) -> int:
    return (value > 0) - (value < 0)


def test_cheats_keyboard_text_and_motion_replay_from_the_recipe(cli, seed, tmp_path: Path) -> None:
    app = _app()
    addr = _elf.symbols(app.with_suffix(".elf"))["g_cheat_word"].addr
    cheats = tmp_path / "word.txt"
    cheats.write_text(f"[Word]\n*citra_enabled\n0{addr:07X} {NEW_WORD:08X}\n")
    code, ready, _ = cli("live", "start", "b1", app, "--sd-seed", seed(cheatword=1, kbd=1, motion=1), "--log", "testapp/log.txt",
                         "--cheats", cheats, "--keyboard-text", "LAZPY", "--motion")
    assert code == 0 and ready["protocol"] == LIVE_PROTOCOL, ready
    cheats.unlink()                                          # the session keeps its own copy
    code, done, _ = cli("live", "do", "b1", "--b64", b64(STEPS), "--embed", "none")
    assert code == 0, done
    live_log = tmp_path / "live-log.txt"
    assert cli("live", "copy-sd", "b1", "testapp/log.txt", live_log)[0] == 0

    code, reply, _ = cli("live", "recipe", "b1")
    assert code == 0, reply
    argv = reply["command"]
    assert "--motion" in argv and argv[argv.index("--keyboard-text") + 1] == "LAZPY"
    assert Path(argv[argv.index("--cheats") + 1]).is_file() and any("gyro" in c for c in reply["caveats"])
    work = tmp_path / "replay"
    run = [sys.executable, "-I", "-c", MAIN, *argv[3:], "--workdir", str(work), "--json"]
    out = subprocess.run(run, capture_output=True, text=True, timeout=900, env=dict(os.environ))
    assert out.returncode == 0, (out.stdout[-800:], out.stderr[-1500:])
    result = json.loads(out.stdout)["result"]
    replay_log = work / "sys" / "Azahar" / "sdmc" / "testapp" / "log.txt"

    live_kbd, replay_kbd = _lines(live_log, "kbd "), _lines(replay_log, "kbd ")
    note(f"p11 L7b kbd live {live_kbd} replay {replay_kbd}")
    assert len(live_kbd) == 1 and live_kbd[0].endswith("text=LAZPY") and live_kbd == replay_kbd
    live_cheat, replay_cheat = _lines(live_log, "cheat "), _lines(replay_log, "cheat ")
    assert live_cheat[-1].endswith("word=0badf00d") and replay_cheat[-1].endswith("word=0badf00d")

    live_rows, replay_rows = _motion(live_log), _motion(replay_log)
    common = sorted(set(live_rows) & set(replay_rows))
    held = [f for f in common if 80 <= f <= 120]            # inside the 60 motion frames (log f = session frame - 1), settled
    assert len(held) >= 4, (sorted(live_rows), sorted(replay_rows))
    for frame in common:
        live_row, replay_row = live_rows[frame], replay_rows[frame]
        assert live_row[:3] == replay_row[:3], f"accel differs at f={frame}: {live_row} {replay_row}"
        assert [_sign(v) for v in live_row[3:]] == [_sign(v) for v in replay_row[3:]], f"gyro sign at f={frame}"
    assert all(live_rows[f][:3] == [256, -128, -384] for f in held), {f: live_rows[f] for f in common}      # TILT's accel * 512 / 1000
    note(f"p11 L7b motion rows compared: {len(common)} (held {len(held)}); accel exact, gyro by sign")

    top = reply["frames"]
    shot = result["shots"][str(top)]
    for side in ("top", "bottom"):
        live_hash = hashlib.sha256(Path(done["shots"][-1][side]).read_bytes()).hexdigest()
        run_hash = hashlib.sha256(Path(shot[side]).read_bytes()).hexdigest()
        note(f"p11 L7b {side}: live {live_hash} replay {run_hash}")
        assert live_hash == run_hash, f"{side} PNG differs"
    assert cli("live", "stop", "b1")[0] == 0
