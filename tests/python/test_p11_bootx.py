"""Lane p11-bootx (laz-1106, laz-1107): the cheat file and the keyboard text (docs/plans/phase-11.md D7, D8).

The fast tests need no emulator; the ``slow`` ones boot the test app (needs our core, the host and the app with the
phase 11 hooks). Run folders go under ``$LAZ_P11_RUN_DIR`` (default ``runs/p11/p11-bootx``).
"""
from __future__ import annotations

import hashlib
import os
import re
import shutil
import struct
import warnings
from pathlib import Path
from typing import List

import pytest

import testapp_log
from libazahar import ArgumentError, Emulator, _cfg, _cheats

REPO = Path(__file__).resolve().parents[2]
RUN_BASE = Path(os.environ.get("LAZ_P11_RUN_DIR", REPO / "runs" / "p11" / "p11-bootx"))
NEW_WORD = 0x0BADF00D


def make_config(path: Path, name: str = "AZAHAR") -> bytes:
    """A small config file with a name block (id 0xA0000, size 28) after one other block; returns its bytes."""
    table = struct.pack("<HH", 2, 0) + struct.pack("<IIHH", 0x90001, 0x40, 8, 14) + struct.pack("<IIHH", 0xA0000, 0x48, 28, 14)
    body = bytearray(0x40 - len(table)) + bytes(range(8)) + name.encode("utf-16-le").ljust(20, b"\0") + b"\x01\0\0\0\x02\0\0\0"
    data = bytes(table) + bytes(body)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return data


# ---- fast: the cheat file ----
def test_cheat_file_name_is_upper_case_hex(tmp_path):
    assert _cheats.cheat_file(tmp_path, 0).name == "0000000000000000.txt"
    assert _cheats.cheat_file(tmp_path, 0x0004000000ABCDEF).name == "0004000000ABCDEF.txt"


def test_cheat_lines_are_enabled_and_marked(tmp_path):
    _cheats.place(tmp_path, 0, ["00123456 0BADF00D", "00123460 00000001"])
    text = _cheats.cheat_file(tmp_path, 0).read_text()
    assert text.splitlines()[0] == _cheats.MARKER
    assert "*citra_enabled" in text.splitlines()
    assert "00123456 0BADF00D" in text.splitlines()


def test_cheats_none_removes_our_file_and_keeps_a_foreign_one(tmp_path):
    _cheats.place(tmp_path, 0, ["00123456 0BADF00D"])
    path = _cheats.cheat_file(tmp_path, 0)
    _cheats.place(tmp_path, 0, None)
    assert not path.exists()
    path.write_text("[mine]\n*citra_enabled\n00123456 00000001\n")
    with pytest.warns(RuntimeWarning, match="not ours"):
        _cheats.place(tmp_path, 0, None)
    assert path.read_text().startswith("[mine]")
    with pytest.warns(RuntimeWarning, match="not ours"):
        _cheats.place(tmp_path, 0, ["00123456 0BADF00D"])
    assert path.read_text().startswith("[mine]")


def test_cheats_none_with_no_file_is_silent(tmp_path):
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        _cheats.place(tmp_path, 0, None)
    assert not (tmp_path / "sys").exists()


def test_cheat_file_from_a_path_gets_the_marker(tmp_path):
    source = tmp_path / "mine.txt"
    source.write_text("[x]\n*citra_enabled\n00123456 00000001\n")
    _cheats.place(tmp_path / "w", 0, source)
    lines = _cheats.cheat_file(tmp_path / "w", 0).read_text().splitlines()
    assert lines[0] == _cheats.MARKER and lines[1:] == ["[x]", "*citra_enabled", "00123456 00000001"]


@pytest.mark.parametrize("bad", [[], [""], "a string"])
def test_bad_cheats_are_refused(tmp_path, bad):
    with pytest.raises(ArgumentError):
        _cheats.place(tmp_path, 0, bad)


# ---- fast: the config name ----
def test_name_is_zero_padded_utf16():
    assert _cfg.encode("ASH") == "ASH".encode("utf-16-le") + bytes(14)
    assert len(_cfg.encode("A" * 10)) == 20


@pytest.mark.parametrize("bad", ["", "A" * 11, "a\0b", "\U0001F600" * 6])
def test_bad_text_is_refused(bad):
    with pytest.raises(ArgumentError):
        _cfg.encode(bad)


def test_patch_ash_over_azahar_reads_back_ash_and_restores(tmp_path):
    path = _cfg.config_file(tmp_path)
    original = make_config(path)
    _cfg.patch(path, "ASH")
    offset, size = _cfg.find_block(path.read_bytes())
    assert path.read_bytes()[offset:offset + 20].decode("utf-16-le").rstrip("\0") == "ASH"
    assert path.read_bytes()[offset + 20:offset + size] == original[offset + 20:offset + size]
    assert path.read_bytes()[:offset] == original[:offset]
    _cfg.patch(path, "ZED")                      # a second patch keeps the first original
    assert _cfg.restore(path) is True
    assert path.read_bytes() == original
    assert not path.with_name(path.name + _cfg.ORIG_SUFFIX).exists()
    assert _cfg.restore(path) is False


def test_patch_never_deletes_or_replaces_the_file(tmp_path):
    path = _cfg.config_file(tmp_path)
    make_config(path)
    before = path.stat().st_ino
    _cfg.patch(path, "ASH")
    assert path.stat().st_ino == before


# ---- fast: the Emulator arguments ----
def test_keyboard_text_with_state_is_refused(tmp_path):
    app = tmp_path / "a.3dsx"
    app.write_bytes(b"x")
    with pytest.raises(ArgumentError, match="state"):
        Emulator(app, tmp_path / "w", state=tmp_path / "s.state", keyboard_text="ASH")


def test_eleven_characters_are_refused_by_the_emulator(tmp_path):
    app = tmp_path / "a.3dsx"
    app.write_bytes(b"x")
    with pytest.raises(ArgumentError, match="at most 10"):
        Emulator(app, tmp_path / "w", keyboard_text="A" * 11)


# ---- slow: on the emulator ----
slow = pytest.mark.slow


@pytest.fixture
def folder(request: pytest.FixtureRequest) -> Path:
    path = RUN_BASE / re.sub(r"[^A-Za-z0-9_.-]", "_", request.node.name)
    shutil.rmtree(path, ignore_errors=True)
    path.mkdir(parents=True)
    yield path
    shutil.rmtree(path, ignore_errors=True)


def boot(paths, work: Path, seed: Path, **kwargs) -> Emulator:
    elf = paths.app.with_suffix(".elf")
    return Emulator(paths.app, work, sd_seed=seed, core=paths.core, elf=elf if elf.is_file() else None, **kwargs)


def word_line(emu: Emulator) -> List[str]:
    return [row for row in (emu.sd / "testapp" / "log.txt").read_text(errors="replace").splitlines() if row.startswith("cheat ")]


def cheat_for(emu_paths) -> List[str]:
    from conftest import need_source_app
    from libazahar import elf as _elf
    addr = _elf.symbols(need_source_app(emu_paths.app.with_suffix(".elf")))["g_cheat_word"].addr
    return [f"0{addr:07X} {NEW_WORD:08X}"]


@slow
def test_cheat_changes_the_word(host_paths, folder):
    seed = folder / "seed"
    testapp_log.write_control(seed, cheatword=1)
    with boot(host_paths, folder / "w", seed, cheats=cheat_for(host_paths)) as emu:
        emu.run(120)
        rows = word_line(emu)
    assert rows and rows[-1].endswith("word=0badf00d"), rows


@slow
def test_cheat_applies_after_a_state_load(host_paths, folder):
    seed = folder / "seed"
    testapp_log.write_control(seed, cheatword=1)
    state = folder / "before.state"
    with boot(host_paths, folder / "w1", seed) as emu:
        emu.run(40)
        emu.save_state(state)
        assert not any(row.endswith("word=0badf00d") for row in word_line(emu))
    with boot(host_paths, folder / "w2", seed, state=state, cheats=cheat_for(host_paths)) as emu:
        emu.run(60)
        rows = word_line(emu)
    assert rows[-1].endswith("word=0badf00d"), rows


@slow
def test_an_edited_cheat_file_is_not_reread_after_reset(host_paths, folder):
    seed = folder / "seed"
    testapp_log.write_control(seed, cheatword=1)
    with boot(host_paths, folder / "w", seed, cheats=cheat_for(host_paths)) as emu:
        emu.run(60)
        path = _cheats.cheat_file(emu.workdir, 0)
        path.write_text(path.read_text().replace(f"{NEW_WORD:08X}", "0000BEEF"))
        emu.reset()
        emu.run(120)
        rows = word_line(emu)
    assert rows[-1].endswith("word=0badf00d"), rows


def log_lines(emu: Emulator, prefix: str) -> List[str]:
    return [row for row in (emu.sd / "testapp" / "log.txt").read_text(errors="replace").splitlines() if row.startswith(prefix)]


@slow
def test_kbd_text_fresh_and_reused_workdir(host_paths, folder):
    from conftest import need_source_app
    need_source_app()                       # the release app has no such feature (phase-14.md D3)
    seed = folder / "seed"
    testapp_log.write_control(seed, kbd=1)
    with boot(host_paths, folder / "w", seed, keyboard_text="ASH") as emu:       # fresh: the double boot
        emu.run(90)
        fresh = log_lines(emu, "kbd ")
    assert len(fresh) == 1 and fresh[0].endswith("text=ASH"), fresh
    shutil.rmtree(folder / "w" / "sys" / "Azahar" / "sdmc")
    with boot(host_paths, folder / "w", seed, keyboard_text="ZEDZED") as emu:    # reused: patched before boot
        emu.run(90)
        reused = log_lines(emu, "kbd ")
    assert len(reused) == 1 and reused[0].endswith("text=ZEDZED"), reused


def hashes(emu: Emulator, result) -> dict:
    out = {frame: (hashlib.sha256(Path(s.top).read_bytes()).hexdigest(), hashlib.sha256(Path(s.bottom).read_bytes()).hexdigest())
           for frame, s in result.shots.items()}
    lines = [" ".join(re.sub(r"\b(?:t|addr_global|addr_heap|size)=\S+", "", row).split())
             for row in (emu.sd / "testapp" / "log.txt").read_text(errors="replace").splitlines() if row.strip()]
    return {"shots": out, "log": lines[:-1]}      # the last line may be partly written


def console_id(workdir: Path) -> bytes:
    data = _cfg.config_file(workdir).read_bytes()
    count = struct.unpack_from("<H", data, 0)[0]
    for index in range(count):
        ident, offset, size, _ = struct.unpack_from("<IIHH", data, 4 + 12 * index)
        if ident == 0x90001:
            return data[offset:offset + size] if size > 4 else struct.pack("<I", offset)
    raise AssertionError("no console id block")


def name_of(workdir: Path) -> str:
    data = _cfg.config_file(workdir).read_bytes()
    offset, _ = _cfg.find_block(data)
    return data[offset:offset + 20].decode("utf-16-le").rstrip("\0")


@slow
@pytest.mark.parametrize("feature", ["cheats", "keyboard_text"])
def test_same_workdir_default_run_matches_a_clean_one(host_paths, folder, feature):
    """Run with the feature, then without it in the same workdir: log, PNGs and console id equal a clean default run."""
    seed = folder / "seed"
    testapp_log.write_control(seed, cheatword=1, kbd=1)
    kwargs = {"cheats": cheat_for(host_paths)} if feature == "cheats" else {"keyboard_text": "ASH"}
    with boot(host_paths, folder / "used", seed, **kwargs) as emu:
        emu.run(90)
    with boot(host_paths, folder / "clean", seed) as emu:
        want = hashes(emu, emu.run(90, shots=[60, 90]))
    want_name = name_of(folder / "clean")
    id_before = console_id(folder / "used")
    shutil.rmtree(folder / "used" / "sys" / "Azahar" / "sdmc")
    with boot(host_paths, folder / "used", seed) as emu:
        got = hashes(emu, emu.run(90, shots=[60, 90]))
    assert got == want
    assert console_id(folder / "used") == id_before
    assert name_of(folder / "used") == want_name == "AZAHAR"


# ---- fast: the command line ----
def test_run_parser_takes_cheats_and_keyboard_text():
    from libazahar._cli import build_parser
    args = build_parser().parse_args(["run", "a.3dsx", "--frames", "5", "--cheats", "c.txt", "--keyboard-text", "ASH"])
    assert args.cheats == Path("c.txt") and args.keyboard_text == "ASH"
    default = build_parser().parse_args(["run", "a.3dsx", "--frames", "5"])
    assert default.cheats is None and default.keyboard_text is None
