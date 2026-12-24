"""Row W1 of docs/plans/phase-23.md: the worker gets the prepared copy, and the refusal of an encrypted app stands alone."""
from __future__ import annotations

from pathlib import Path
from typing import Any, List

import pytest

import p23_files
import p23_patches
from libazahar import ArgumentError, BootError, Emulator, _paths
from libazahar import emulator as emulator_module
from libazahar._ncch import ENCRYPTED_TEXT, Ncch
from libazahar.errors import attach_evidence
from test_p13_debug import FakeClient

CODE = bytes(range(256)) * 16
CORE_TEXTS = ("The game that you are trying to load must be decrypted before being used with Azahar.",
              "This ROM is encrypted and must be decrypted before use with Azahar.")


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
