"""``live peek`` and ``live start --watch`` on the real core and the test app (slow; one emulator).

The test app writes its per-frame record to the global ``g_record`` (record.h: magic 0, frame 4, vblank 8); the u32 at
``g_record+4`` is the guest's frame counter, so a peek or a watch row moves when frames run."""
from __future__ import annotations

import json
import os
import struct
import subprocess
import sys
from pathlib import Path
from typing import Any, Tuple

import pytest

import liveproc
from test_live_session import PKG

pytestmark = pytest.mark.slow

REPO = Path(__file__).resolve().parents[2]
MAIN = f"import sys;sys.path.insert(0,{str(PKG)!r});from libazahar._cli import main;sys.exit(main(sys.argv[1:]))"
MAGIC = 0x4C415A52


@pytest.fixture
def cli(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, lazpy3_core: Path):
    monkeypatch.setenv("LAZ_LIVE_DIR", str(tmp_path / "live"))
    monkeypatch.setenv("LAZ_CORE", str(lazpy3_core))
    monkeypatch.delenv("LAZ_LIVE_TESTING", raising=False)
    monkeypatch.delenv("LAZ_LIVE_HOLDER_SNIPPET", raising=False)

    def run(*args: Any) -> Tuple[int, Any]:
        done = subprocess.run([sys.executable, "-I", "-c", MAIN, *map(str, args)], capture_output=True, text=True,
                              timeout=600, env=dict(os.environ))
        try:
            return done.returncode, json.loads(done.stdout)
        except ValueError:
            pytest.fail(f"not JSON (exit {done.returncode}): {done.stdout[-500:]} {done.stderr[-1500:]}")

    yield run
    _, listing = run("live", "list")
    for row in listing["sessions"]:
        if row["state"] in ("alive", "booting") and row["pid"]:
            try:
                liveproc.kill(row["pid"])
            except OSError:
                pass


def test_peek_and_watch_on_the_test_app(cli) -> None:
    app, elf = REPO / "build" / "testapp.3dsx", REPO / "build" / "testapp.elf"
    if not app.is_file():
        pytest.skip(f"missing {app}")
    from conftest import need_source_app
    need_source_app(elf)
    code, ready = cli("live", "start", "pk1", app, "--elf", elf, "--watch", "g_record:16", "--watch", "g_record+4:4")
    assert code == 0, ready
    code, first = cli("live", "do", "pk1", "wait 40", "--no-shot")
    assert code == 0 and first["frames"] == 40, first
    rows = first["watch"]
    assert [r["target"] for r in rows] == ["g_record", "g_record+4"] and rows[0]["addr"] + 4 == rows[1]["addr"], rows
    head = bytes.fromhex(rows[0]["hex"])
    assert struct.unpack("<I", head[:4])[0] == MAGIC                    # the record is where the symbol says
    frame_a = struct.unpack("<I", bytes.fromhex(rows[1]["hex"]))[0]
    assert frame_a == struct.unpack("<I", head[4:8])[0] > 0
    code, peeked = cli("live", "peek", "pk1", "g_record+4", 4)
    assert code == 0 and peeked["addr"] == rows[1]["addr"] and peeked["hex"] == rows[1]["hex"], peeked
    code, second = cli("live", "do", "pk1", "wait 25", "--no-shot")
    frame_b = struct.unpack("<I", bytes.fromhex(second["watch"][1]["hex"]))[0]
    assert frame_b == frame_a + 25, (frame_a, frame_b)                   # the watch row moves with the guest frames
    code, again = cli("live", "peek", "pk1", f"{peeked['addr']:#x}", 4)
    assert code == 0 and struct.unpack("<I", bytes.fromhex(again["hex"]))[0] == frame_b
    code, bad = cli("live", "peek", "pk1", "0x0", 4)                     # page 0 is never mapped
    assert code == 2 and bad["error"]["class"] == "GuestMemoryError", bad
    code, bad = cli("live", "peek", "pk1", "no_such_symbol", 4)
    assert code == 2
    code, still = cli("live", "do", "pk1", "wait 1", "--no-shot")        # the session lived through both errors
    assert code == 0
    cli("live", "stop", "pk1")
