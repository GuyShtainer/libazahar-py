"""Phase 11 L7a on the real core: a live session finds the test app's ``g_cheat_word`` by search, narrows, resets, and
``live recipe`` replays each segment (before and after the reset) to the same shots. Slow: run under the Mac lock.
``LAZ_TESTAPP`` names the test app (and its ``.elf`` beside it) when the worktree has no build/."""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict

import pytest

from libazahar import elf as _elf
from libazahar import images
from libazahar._live_proto import LIVE_PROTOCOL
from test_live_session_live import MAIN, REPO, b64, cli, note  # noqa: F401  (cli is a fixture)

pytestmark = pytest.mark.slow

WORD = 0x1A2B3C4D                      # g_cheat_word's initial value


def _app() -> Path:
    app = Path(os.environ.get("LAZ_TESTAPP") or REPO / "build" / "testapp.3dsx")
    from conftest import _missing, need_source_app
    if not app.is_file():
        _missing(app, "the test app: make testapp, or set LAZ_TESTAPP")
    need_source_app(app.with_suffix(".elf"))
    return app


def _do(cli, name: str, steps: str) -> Dict[str, Any]:
    code, done, _ = cli("live", "do", name, "--b64", b64(steps), "--embed", "none")
    assert code == 0, done
    return done


def _replay(cli, name: str, segment: int, tmp_path: Path) -> Dict[str, Any]:
    """The recipe of ``segment``, its command run here; returns (the recipe reply, run's JSON)."""
    code, reply, _ = cli("live", "recipe", name, "--segment", str(segment))
    assert code == 0, reply
    work = tmp_path / f"replay-{name}-{segment}"
    argv = [sys.executable, "-I", "-c", MAIN, *reply["command"][3:], "--workdir", str(work), "--json"]
    done = subprocess.run(argv, capture_output=True, text=True, timeout=900, env=dict(os.environ))
    assert done.returncode == 0, (done.stdout[-800:], done.stderr[-1500:])
    return {"reply": reply, "run": json.loads(done.stdout)}


def _same(live_shot: Dict[str, Any], replay: Dict[str, Any], label: str) -> None:
    top = replay["reply"]["frames"]
    shot = replay["run"]["result"]["shots"][str(top)]
    for side in ("top", "bottom"):
        live_hash = hashlib.sha256(Path(live_shot[side]).read_bytes()).hexdigest()
        run_hash = hashlib.sha256(Path(shot[side]).read_bytes()).hexdigest()
        cmp = images.compare(live_shot[side], shot[side], max_delta=0)
        note(f"p11 L7a {label} {side}: live {live_hash[:16]} replay {run_hash[:16]} pixels differing {cmp.pixels}")
        assert live_hash == run_hash and cmp.within and cmp.pixels == 0, f"{label} {side} differs: {cmp}"


def test_search_narrow_reset_and_recipe_across_the_reset(cli, seed, tmp_path: Path) -> None:
    app = _app()
    # the symbol moves with the test app (0x122000 with the phase 11 app, 0x123000 with the phase 12 one)
    word_addr = _elf.symbols(app.with_suffix(".elf"))["g_cheat_word"].addr
    code, ready, _ = cli("live", "start", "l7", app, "--sd-seed", seed(marker=1), "--log", "testapp/log.txt")
    assert code == 0 and ready["protocol"] == LIVE_PROTOCOL, ready
    session = json.loads((Path(os.environ["LAZ_LIVE_DIR"]) / "l7" / "session.json").read_text())
    assert session["title"]["kind"] == "3dsx"
    _do(cli, "l7", "wait 40")

    code, listed, _ = cli("live", "domains", "l7")
    assert code == 0 and any(d["base"] <= word_addr < d["base"] + d["size"] for d in listed["domains"]), listed
    code, found, _ = cli("live", "search", "l7", hex(WORD), "--width", "4")
    assert code == 0 and word_addr in found["addresses"], found
    note(f"p11 L7a search {WORD:#x}: {found['count']} hits, {found['bytes_scanned']} bytes, g_cheat_word found")
    code, kept, _ = cli("live", "search", "l7", "--narrow", "equal", hex(WORD))
    assert code == 0 and word_addr in kept["addresses"], kept
    _do(cli, "l7", "wait 10")
    code, kept, _ = cli("live", "search", "l7", "--narrow", "unchanged")
    assert code == 0 and word_addr in kept["addresses"] and kept["count"] <= found["count"], kept
    code, none, _ = cli("live", "search", "l7", "--narrow", "changed")
    assert code == 0 and word_addr not in none["addresses"], none     # nothing wrote it
    code, found, _ = cli("live", "search", "l7", hex(WORD), "--width", "4")   # "changed" emptied the kept set: search again
    assert code == 0 and word_addr in found["addresses"], found

    before = _do(cli, "l7", "press A 6; wait 20")
    code, reset, _ = cli("live", "reset", "l7", "--embed", "none")
    assert code == 0 and reset["segment"] == 2 and reset["frame_total"] == before["frame_total"], reset
    assert Path(reset["sd_snapshot"]).is_dir()
    code, shot, _ = cli("live", "shot", "l7")                         # before a frame: refused, the session lives
    assert code == 2, shot
    after = _do(cli, "l7", "wait 3; press B 6; wait 20")

    code, again, _ = cli("live", "search", "l7", "--narrow", "equal", hex(WORD))   # results survive the reset
    assert code == 0 and word_addr in again["addresses"], again

    one = _replay(cli, "l7", 1, tmp_path)
    two = _replay(cli, "l7", 2, tmp_path)
    assert "--sd-seed" in two["reply"]["command"] and "--sd-seed" in one["reply"]["command"]
    _same(before["shots"][-1], one, "segment 1 (before the reset)")
    _same(after["shots"][-1], two, "segment 2 (after the reset)")
    assert cli("live", "stop", "l7")[0] == 0
