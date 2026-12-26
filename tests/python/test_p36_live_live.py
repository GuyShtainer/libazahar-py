"""Row V3 of phase 36 (docs/plans/roadmap-5.md 4.5) on the real core: two sessions started with ``--fixed-ids`` have the
same console ids, and ``--leave-links-out`` keeps the linked file out of a state. The file is made here."""
from __future__ import annotations

import os
from pathlib import Path

import pytest

from libazahar import live
from libazahar.emulator import sd_folder
from test_live_cli import cli  # noqa: F401  (the fixture)
from test_p34_links_live import identity, make_file

pytestmark = pytest.mark.slow

PLACE = "app/game.bin"


def test_v3_the_same_ids_and_a_state_without_the_file(cli, host_paths, lazpy_core: Path, tmp_path: Path,
                                                      monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("LAZ_LIVE_HOLDER_SNIPPET")           # the real holder
    monkeypatch.setenv("LAZ_CORE", str(lazpy_core))
    game = make_file(tmp_path / "owned" / "game.bin")
    data = game.read_bytes()
    ids = []
    for name in ("one", "two"):
        code, ready = cli("live", "start", name, host_paths.app, "--fixed-ids", "--leave-links-out",
                          "--sd-link", f"{game}={PLACE}")
        assert code == 0, ready
        folder = live.live_root() / name
        inside = sd_folder(folder) / PLACE
        assert os.stat(game).st_nlink == 1 and not os.path.samefile(inside, game)
        assert inside.read_bytes() == data
        assert cli("live", "do", name, "wait 30", "--embed", "none")[0] == 0
        ids.append(identity(folder))
        state = tmp_path / f"{name}.state"
        code, reply = cli("live", "save-state", name, state, "--embed", "none")
        assert code == 0 and reply["left_out"] == [PLACE], reply
        assert Path(f"{state}.links").is_file() and not Path(f"{state}.meta").exists()
        assert not (Path(f"{state}.sd") / PLACE).exists()
        code, reply = cli("live", "load-state", name, state, "--embed", "none")
        assert code == 0, reply
        assert inside.read_bytes() == data and cli("live", "do", name, "wait 5", "--embed", "none")[0] == 0
        assert cli("live", "stop", name)[0] == 0
    assert ids[0] == ids[1] and ids[0][1] is not None
    assert game.read_bytes() == data
