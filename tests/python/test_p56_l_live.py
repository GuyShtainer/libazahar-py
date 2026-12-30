"""Phase 56, row T11, the live part: a session with every word of ``times=`` replays from its recipe to the same words."""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from conftest import need_source_app
from libazahar import live
from test_p54_words import _WORDS, DONE

pytestmark = pytest.mark.slow

SETS = ("cycles", "handover")


def test_t11_a_live_session_with_every_word_replays_to_the_same_words(host_paths, tmp_path: Path,
                                                                      monkeypatch: pytest.MonkeyPatch) -> None:
    elf = need_source_app()
    seed = tmp_path / "seed" / "testapp"
    seed.mkdir(parents=True)
    (seed / "control.txt").write_text("cycles=1\nhandover=1\n")
    monkeypatch.setenv("LAZ_LIVE_DIR", str(tmp_path / "live"))
    env = {**os.environ, "PYTHONPATH": str(Path(live.__file__).parents[1])}      # for the command line children
    session = live.start("p56", elf.with_suffix(".3dsx"), elf=elf, sd_seed=seed.parent, times="cpu,calls,draw,sd")
    try:
        session.do("wait 600")
        folder = tmp_path / "live" / "p56"
        log = next(folder.rglob("sdmc/testapp/log.txt")).read_text(errors="replace")
        print(next(line for line in (folder / "host.log").read_text(errors="replace").splitlines()
                   if "Azahar" in line and "version" in line))
        places = {name: (f"0x{addr}", int(count)) for name, addr, count in _WORDS.findall(log)}
        read = [session.call("peek", {"target": places[name][0], "len": 4 * places[name][1]})["hex"] for name in SETS]
        reply = json.loads(subprocess.run([sys.executable, "-m", "libazahar", "live", "recipe", "p56"], check=True,
                                          capture_output=True, text=True, env=env).stdout)
    finally:
        session.stop()
    command = reply["command"]
    assert command[command.index("--times") + 1] == "sd,draw,calls,cpu", command
    assert all(int.from_bytes(bytes.fromhex(found[:8]), "little") == DONE for found in read), "a key did not finish"
    work = tmp_path / "replay"
    work.mkdir()
    watch = [word for name in SETS for word in ("--watch", "{}:{}".format(places[name][0], places[name][1]))]
    done = json.loads(subprocess.run([sys.executable, *command[1:], "--workdir", str(work), "--json", *watch],
                                     check=True, capture_output=True, text=True, env=env).stdout)
    print(command)
    assert done["watch"][-1]["data"] == read, "every word of both, live and replayed"
