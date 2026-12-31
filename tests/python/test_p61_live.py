"""Phase 61 on the real core and the released test app (T9a): a live ``path @file`` moves the pad as the file says, and
the recipe replays it without the file.

Slow: run under the Mac lock."""
from __future__ import annotations

from pathlib import Path

import pytest

from test_live_recipe_live import do, first_difference, live_rows, replay, start
from test_live_session_live import cli  # noqa: F401  (the fixture)

pytestmark = pytest.mark.slow

WALK = [(800 * step, -600 * step) for step in range(40)]


def units(value: int) -> int:
    return round(value * 154 / 32767)


def test_a_live_path_file_is_followed_and_replays_without_the_file(cli, seed, tmp_path: Path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)
    walk = tmp_path / "walk.txt"
    walk.write_text("".join(f"{x} {y}\n" for x, y in WALK))
    start(cli, seed, "s1")
    do(cli, "s1", "wait 30; path @walk.txt; wait 10")
    rows = live_rows(cli, "s1", tmp_path)
    assert [(rows[f]["cx"], rows[f]["cy"]) for f in range(31, 71)] == [(units(x), units(y)) for x, y in WALK]
    assert (rows[71]["cx"], rows[71]["cy"]) == (0, 0)

    walk.unlink()
    reply, body, replayed = replay(cli, "s1", tmp_path)
    assert body["returncode"] == 0, body
    assert first_difference(rows, replayed, reply["frames"]) is None
    recipe = Path(reply["command"][reply["command"].index("--inputs") + 1]).read_text(encoding="utf-8")
    assert "wait 30; path walk.txt (40 frames, " in recipe and "800,-600" not in recipe
