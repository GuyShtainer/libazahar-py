"""The ``run`` command and a live session on the real core with the options of phase 34: ``--steps``,
``--leave-links-out``, and a state without its linked file started again (row B7).

``testapp-sdopen``: Y reads the next 16 bytes of ``sd530/held.bin``, which it keeps open, and logs them."""
from __future__ import annotations

from pathlib import Path

import pytest

from libazahar.emulator import sd_folder
from test_live_recipe_live import do
from test_live_session_live import cli  # noqa: F401  (a fixture)
from test_p16_state_paths_live import hash_tree
from test_p34_links_live import make_file

pytestmark = pytest.mark.slow



def read_next(text: str) -> str:
    """Steps that hold Y until the app logged ``text``. A press of a fixed length can be missed: the app's file calls
    take real time on Windows, and the emulator runs on meanwhile."""
    return f"down Y; until sd530/log.txt data={text} 6000"


def test_b7_a_state_without_its_file_goes_on_from_the_command_line_and_live(cli, sdopen_app, tmp_path: Path) -> None:
    app = sdopen_app[0]
    game = make_file(tmp_path / "owned" / "game.bin")
    data = game.read_bytes()
    first, second = data[:16].decode("ascii"), data[16:32].decode("ascii")
    link = ("--sd-link", f"{game}=sd530/held.bin")
    state = tmp_path / "library" / "held.state"
    state.parent.mkdir()

    code, out, _ = cli("run", app, "--steps", f"wait 30; shot; {read_next(first)}", "--exact-inputs", "--json",
                       "--workdir", tmp_path / "one", *link, "--save", state, "--leave-links-out")
    assert code == 0 and out["result"]["stopped_by"] == "sd_text" and len(out["result"]["shots"]) == 1, out
    log = (sd_folder(tmp_path / "one") / "sd530" / "log.txt").read_text()
    assert f"data={first}" in log and f"data={second}" not in log
    assert Path(f"{state}.links").is_file() and not Path(f"{state}.meta").exists()
    assert not (Path(f"{state}.sd") / "sd530" / "held.bin").exists()
    saved = hash_tree(state.parent)

    for name, extra in (("named", link), ("plain", ())):        # the pair given again, and taken from the state's own list
        code, out, _ = cli("run", app, "--steps", f"wait 600; {read_next(second)}", "--json", "--workdir", tmp_path / name, "--state", state, *extra)
        assert code == 0 and out["result"]["stopped_by"] == "sd_text", (name, out)
        assert f"data={second}" in (sd_folder(tmp_path / name) / "sd530" / "log.txt").read_text(), name

    code, ready, _ = cli("live", "start", "b7", app, "--state", state, *link)
    assert code == 0, ready
    do(cli, "b7", f"wait 600; {read_next(second)}")
    copied = tmp_path / "live-log.txt"
    code, out, _ = cli("live", "copy-sd", "b7", "sd530/log.txt", copied)
    assert code == 0, out
    assert f"data={second}" in copied.read_text()
    code, out, _ = cli("live", "stop", "b7")
    assert code == 0, out
    assert hash_tree(state.parent) == saved and game.read_bytes() == data
