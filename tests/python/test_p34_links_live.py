"""Linked game files and fixed ids on the real core (phase 34, rows B1, B2, B3, B5). The files are made here.

``testapp-sdopen``: A reads ``sd530/rd_<n>.txt``, B writes ``sd530/wf_<n>.txt``, Y reads the next 16 bytes of
``sd530/held.bin``, which it keeps open; ``n`` goes up at every button."""
from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest

from libazahar import ArgumentError, Buttons, Emulator, StateError, _cfg, _links
from libazahar.emulator import sd_folder
from test_p16_state_paths_live import hash_tree, press, records

pytestmark = pytest.mark.slow

SIZE = 1 << 20


@pytest.fixture
def workdir(tmp_path: Path) -> Path:
    """Under ``--basetemp``, not the repo's runs folder."""
    return tmp_path


def make_file(path: Path) -> Path:
    """About 1 MB of printable text in which every 16 bytes differ."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"".join(b"%015d." % i for i in range(SIZE // 16)))
    return path


def last(emu: Emulator, kind: int) -> tuple:
    """(rc, bytes read, text) of the newest record of ``kind``."""
    rc, size, text = [r[3:] for r in records(emu) if r[2] == kind][-1]
    return rc, size, text


def test_b1_a_linked_file_reaches_the_guest_and_the_original_is_not_shared(sdopen_app, lazpy_core, workdir):
    game = make_file(workdir / "owned" / "game.bin")
    head = game.read_bytes()[:31].decode("ascii")
    with Emulator(sdopen_app[0], workdir / "work", elf=sdopen_app[1], core=lazpy_core,
                  sd_links=[(game, "sd530/rd_1.txt")]) as emu:
        emu.run(90)
        inside = sd_folder(workdir / "work") / "sd530" / "rd_1.txt"
        assert os.stat(game).st_nlink == 1 and not os.path.samefile(inside, game)
        if sys.platform == "darwin" and os.environ.get("LAZ_LIVE_SD_MODE") is None:
            assert _links.way() == "clone" and os.stat(inside).st_nlink == 1
        if sys.platform == "win32":
            assert _links.way() == "link" and os.stat(inside).st_nlink == 2
        press(emu, Buttons.A)
        assert last(emu, 1) == (0, 31, head) and last(emu, 2) == (0, 31, head)
    assert not (workdir / "work" / "libazahar-links").exists()


def test_b2_a_file_held_open_over_a_save_and_a_load_left_out_of_the_state(sdopen_app, lazpy_core, workdir):
    game = make_file(workdir / "owned" / "game.bin")
    data = game.read_bytes()
    pieces = [data[at:at + 16].decode("ascii") for at in (0, 16, 32)]
    state = workdir / "library" / "held.state"
    links = [(game, "sd530/held.bin")]
    with Emulator(sdopen_app[0], workdir / "work", elf=sdopen_app[1], core=lazpy_core, sd_links=links) as emu:
        emu.run(90)
        press(emu, Buttons.Y)
        assert last(emu, 19) == (0, 16, pieces[0])
        emu.save_state(state, leave_links_out=True)
        assert Path(f"{state}.links").is_file() and not Path(f"{state}.meta").exists()
        assert not (Path(f"{state}.sd") / "sd530" / "held.bin").exists()
        saved = hash_tree(state.parent)
        press(emu, Buttons.Y)
        second = last(emu, 19)
        assert second == (0, 16, pieces[1])
        emu.load_state(state)
        assert last(emu, 19) == (0, 16, pieces[0])
        press(emu, Buttons.Y)
        assert last(emu, 19) == second
        log = (sd_folder(workdir / "work") / "sd530" / "log.txt").read_text()
        assert f"data={pieces[1]}" in log
    assert hash_tree(state.parent) == saved and game.read_bytes() == data
    # the same state in a new working folder, at its boot
    with Emulator(sdopen_app[0], workdir / "other", elf=sdopen_app[1], core=lazpy_core, state=state) as emu:
        press(emu, Buttons.Y)
        assert last(emu, 19) == second
    assert hash_tree(state.parent) == saved and game.read_bytes() == data


@pytest.mark.parametrize("forced", [False, True])
def test_b3_the_app_writes_to_a_linked_file(sdopen_app, lazpy_core, workdir, monkeypatch, forced):
    if forced:
        if sys.platform != "darwin":
            pytest.skip("the second run of the Mac: elsewhere the first one is already the link way, or a copy")
        monkeypatch.setenv("LAZ_LIVE_SD_MODE", "link")
        monkeypatch.setenv("LAZ_LIVE_TESTING", "1")
    game = make_file(workdir / "owned" / "game.bin")
    data = game.read_bytes()
    first, second = workdir / "library" / "first.state", workdir / "second" / "second.state"
    with Emulator(sdopen_app[0], workdir / "work", elf=sdopen_app[1], core=lazpy_core,
                  sd_links=[(game, "sd530/wf_1.txt")]) as emu:
        emu.run(90)
        emu.save_state(first)
        saved = hash_tree(first.parent)
        press(emu, Buttons.B)
        assert last(emu, 3)[0] == 0
        assert (sd_folder(workdir / "work") / "sd530" / "wf_1.txt").read_bytes() == b"WF1"
        with pytest.raises(StateError, match="sd530/wf_1.txt.*the app wrote to it"):
            emu.save_state(second, leave_links_out=True)
        assert Path(f"{second}.meta").is_file() and not Path(f"{second}.links").exists()
    assert game.read_bytes() == data and hash_tree(first.parent) == saved
    assert (Path(f"{first}.sd") / "sd530" / "wf_1.txt").read_bytes() == data


def identity(workdir: Path) -> tuple:
    """(the console id blocks of the config file, the text of mac.txt or None)."""
    blob = _cfg.config_file(workdir).read_bytes()
    blocks = []
    for block_id, value in _cfg.console_ids(0).items():
        start = _cfg._data_at(blob, block_id)
        blocks.append(blob[start:start + len(value)])
    mac = workdir / "sys" / "Azahar" / "sysdata" / "mac.txt"
    return tuple(blocks), mac.read_bytes() if mac.is_file() else None


def test_b5_fixed_ids(host_paths, lazpy_core, workdir):
    for name, fixed in (("one", True), ("two", True), ("other", False)):
        with Emulator(host_paths.app, workdir / name, core=lazpy_core, fixed_ids=fixed) as emu:
            emu.run(30)
    one, two, other = (identity(workdir / name) for name in ("one", "two", "other"))
    assert one == two and one[1] is not None
    assert other[0] != one[0] and other[1] != one[1]
    with pytest.raises(ArgumentError, match="fixed_ids cannot be combined with state="):
        Emulator(host_paths.app, workdir / "one", core=lazpy_core, state=workdir / "a.state", fixed_ids=True)
