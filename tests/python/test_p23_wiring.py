"""Row W1 of docs/plans/phase-23.md and the rows of its as-built review: the worker gets the prepared copy, what is
read from that copy, what is refused before anything is made, and the refusal of an encrypted app stands alone."""
from __future__ import annotations

from pathlib import Path
from typing import Any, List

import pytest

import p23_files
import p23_patches
from libazahar import ArgumentError, BootError, Emulator, _paths, live
from libazahar import emulator as emulator_module
from libazahar._ncch import ENCRYPTED_TEXT, Ncch
from libazahar.errors import attach_evidence
from test_elf import info, make_elf
from test_p13_debug import FakeClient

CODE = bytes(range(256)) * 16
CORE_TEXTS = ("The game that you are trying to load must be decrypted before being used with Azahar.",
              "This ROM is encrypted and must be decrypted before use with Azahar.",
              "app.zcxi is encrypted. libazahar runs unencrypted homebrew only.")      # the host's own


class Client(FakeClient):
    """The fake worker, with the real ``annotate``."""

    def __init__(self, workdir: Path) -> None:
        super().__init__()
        self.workdir = workdir

    def annotate(self, exc: BaseException) -> BaseException:
        return attach_evidence(exc, self.workdir, self.workdir / "host.log")


@pytest.fixture
def clients(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> List[Client]:
    (tmp_path / "core.dylib").write_bytes(b"x")
    (tmp_path / "profile.txt").write_text("")
    for name in ("host_path", "mvk_path"):
        monkeypatch.setattr(_paths, name, lambda name=name: tmp_path / name)
    monkeypatch.setattr(_paths, "profile_path", lambda: tmp_path / "profile.txt")
    monkeypatch.setattr(_paths, "lazpy_profile", lambda: None)
    monkeypatch.setattr(emulator_module, "reap_process", lambda proc: None)
    made: List[Client] = []

    def new_client(self: Emulator) -> Client:
        made.append(Client(self.workdir))
        return made[-1]
    monkeypatch.setattr(Emulator, "_new_client", new_client)
    return made


def started(client: Client) -> Path:
    return Path(client.ops("start")[0][5])


def test_w1_the_copy_boots(tmp_path: Path, clients: List[Client]) -> None:
    old = p23_files.make_ncch(CODE)
    app, fix, core = tmp_path / "app.cxi", tmp_path / "fix.bps", tmp_path / "core.dylib"
    app.write_bytes(old)
    at = old.index(CODE)
    fix.write_bytes(p23_patches.bps_edits(old, {at: b"\xEE"}))

    plain = Emulator(app, tmp_path / "plain", core=core)
    assert started(clients[-1]) == app.resolve() and not (tmp_path / "plain" / "libazahar-boot").exists()
    emu = Emulator(app, tmp_path / "w", core=core, patch=fix)
    assert started(clients[-1]) == emu.workdir / "libazahar-boot" / "app.cxi"
    assert Ncch(started(clients[-1])).code() == b"\xEE" + CODE[1:]
    assert emu.app == app.resolve() and emu.title.path == app.resolve()

    title_id = Ncch(app).title_id
    assert emu.save_dir == emu.sd.joinpath("Nintendo 3DS", "0" * 32, "0" * 32, "title", f"{title_id >> 32:08x}",
                                           f"{title_id & 0xFFFFFFFF:08x}", "data", "00000001")
    assert plain.save_dir.relative_to(plain.sd) == emu.save_dir.relative_to(emu.sd)
    (emu.workdir / "sys" / "Azahar" / "load" / "mods" / f"{title_id:016X}").mkdir(parents=True)
    with pytest.raises(ArgumentError, match="a state cannot see"):
        Emulator(app, tmp_path / "w", core=core, patch=fix)


def test_w1_what_is_read_from_the_copy(tmp_path: Path, clients: List[Client]) -> None:
    old = p23_files.make_ncch(CODE)
    app, fix, mods, core = tmp_path / "app.cxi", tmp_path / "fix.bps", tmp_path / "mods", tmp_path / "core.dylib"
    app.write_bytes(old)
    new_id = p23_files.TITLE_ID + 0x100
    fix.write_bytes(p23_patches.bps_edits(old, {0x118: new_id.to_bytes(8, "little")}))
    mods.mkdir()
    (mods / "code.bin").write_bytes(CODE[::-1])

    emu = Emulator(app, tmp_path / "w", core=core, patch=fix, mods=mods, cheats=["[on]", "00100000 00000000"])
    assert Ncch(started(clients[-1])).code() == CODE[::-1]
    assert emu.save_dir.parts[-4:-2] == (f"{new_id >> 32:08x}", f"{new_id & 0xFFFFFFFF:08x}")
    assert [p.name for p in (emu.workdir / "sys" / "Azahar" / "cheats").iterdir()] == [f"{new_id:016X}.txt"]

    (emu.workdir / "sys" / "Azahar" / "load" / "mods" / f"{new_id:016X}").mkdir(parents=True)
    boots = len(clients)
    with pytest.raises(ArgumentError, match=f"{new_id:016X} would add files"):
        Emulator(app, tmp_path / "w", core=core, patch=fix, mods=mods)
    assert len(clients) == boots                                    # refused before anything boots


def test_w1_an_elf_has_the_symbols_of_the_patched_copy(tmp_path: Path, clients: List[Client]) -> None:
    old, new = (make_elf([("main", at, 4, info(1, 2), 0, 1)]) for at in (0x100000, 0x100040))
    app, fix = tmp_path / "app.elf", tmp_path / "fix.bps"
    app.write_bytes(old)
    fix.write_bytes(p23_patches.bps_edits(old, {at: new[at:at + 1] for at in range(len(old)) if old[at] != new[at]}))
    emu = Emulator(app, tmp_path / "w", core=tmp_path / "core.dylib", patch=fix)
    assert emu.symbols["main"].addr == 0x100040


def test_w1_a_wrong_path_leaves_the_sd_card(tmp_path: Path, clients: List[Client]) -> None:
    app, kept = tmp_path / "app.cxi", emulator_module.sd_folder(tmp_path / "w") / "kept.txt"
    app.write_bytes(p23_files.make_ncch(CODE))
    kept.parent.mkdir(parents=True)
    kept.write_text("kept")
    for argument in ("patch", "mods"):
        with pytest.raises(ArgumentError, match=f"{argument}: .*missing"):
            Emulator(app, tmp_path / "w", core=tmp_path / "core.dylib", fresh_sd=True,
                     **{argument: tmp_path / "missing"})
    assert kept.read_text() == "kept" and not clients


def test_w1_a_live_session_refuses_in_one_sentence(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LAZ_LIVE_DIR", str(tmp_path / "live"))
    app = tmp_path / "app.cxi"
    app.write_bytes(p23_files.make_ncch(CODE, flags=0x01))
    with pytest.raises(BootError) as caught:
        live.start("p23refused", app)
    assert str(caught.value) == ENCRYPTED_TEXT.format(app.resolve())
    assert not (tmp_path / "live").exists()                         # no session folder, no holder


@pytest.mark.parametrize("sentence", CORE_TEXTS)
def test_w1_the_cores_own_refusal_becomes_ours(tmp_path: Path, clients: List[Client], monkeypatch: pytest.MonkeyPatch,
                                               sentence: str) -> None:
    app = tmp_path / "app.zcxi"
    app.write_bytes(b"a kind only the core can look into")
    error = BootError(f"retro_load_game failed: {sentence}")
    monkeypatch.setattr(Client, "request", lambda self, op, *a, **k: (_ for _ in ()).throw(error))
    with pytest.raises(BootError) as caught:
        Emulator(app, tmp_path / "w", core=tmp_path / "core.dylib")
    assert str(caught.value) == ENCRYPTED_TEXT.format(app.resolve())
