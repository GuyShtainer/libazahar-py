"""Phase 53, library half: the refusals of reboot, inject, the read-only card, installed= and the net= and app=
settings. No core: the live rows are in test_p53_lib_live.py."""
from __future__ import annotations

import os
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from libazahar import ArgumentError, Emulator, GuestError, StateError, _abi, _inject, _install, _settings, _split, _worker, emulator


def bare(**state: Any) -> Emulator:
    """An Emulator that never booted, for the refusals that need no worker."""
    emu = Emulator.__new__(Emulator)
    emu._client = SimpleNamespace(closed=False, annotate=lambda exc: exc)
    for name, value in state.items():
        setattr(emu, name, value)
    return emu


@pytest.mark.parametrize("state, message", [
    ({"_user_closed": True}, "close"),
    ({"_in_group": True}, "Wireless"),
    ({"_in_callback": True}, "callback"),
])
def test_reboot_is_refused(state: dict, message: str) -> None:
    with pytest.raises(StateError, match=message):
        bare(**state).reboot()


def test_save_is_refused_while_a_fault_is_injected(tmp_path: Path) -> None:
    emu = bare(_injections=(SimpleNamespace(kind="hang"),))
    with pytest.raises(StateError, match="an injected hang is active: undo it before saving a state"):
        emu.save_state(tmp_path / "state")
    with pytest.raises(StateError, match="injected"):
        emu.save_raw_state()


def test_undo_after_a_crash_restores_and_then_raises() -> None:
    done: list = []
    emu = SimpleNamespace(closed=False, _crashed=True, _injections=(),
                          memory=SimpleNamespace(write=lambda addr, data: done.append(("write", addr, data))),
                          set_reg=lambda index, value, tid: done.append(("reg", index, value, tid)))
    injection = _inject.Injection(emu, "abort", 3, 0x100000, 7, b"old!")
    with pytest.raises(StateError, match="already crashed"):
        injection.undo()
    assert done == [("write", 0x100000, b"old!"), ("reg", 15, 0x100000, 3), ("reg", 0, 7, 3)]
    injection.undo()                                        # a second call does nothing
    assert len(done) == 3


def test_a_crash_is_named_by_the_function_at_its_pc() -> None:
    emu = bare(_elf_file=("app.elf", 0, 0), _code=SimpleNamespace(label=lambda pc: f"main+0x{pc - 0x100000:x}"))
    error = GuestError("boom")
    error.set_crash("undefined instruction", 0x100010, 0, 1)
    emu._name_crash(error)
    assert error.where == "main+0x10"


def test_undo_puts_back_the_bytes_the_pc_and_r0(monkeypatch: pytest.MonkeyPatch) -> None:
    """On a real core the injected thread often never moves (a shared wait wrapper), so only this shows the pc."""
    calls: "list[tuple[Any, ...]]" = []
    emu: Any = SimpleNamespace(closed=False, _crashed=False, _injections=(),
                               threads=lambda: [SimpleNamespace(tid=t, pc=p) for t, p in
                                                ((7, 0x100), (8, 0x108), (9, 0x108), (10, 0x100), (11, 0x10C))],
                               memory=SimpleNamespace(write=lambda at, data: calls.append(("write", at, data))),
                               set_reg=lambda index, value, tid=None: calls.append(("reg", index, value, tid)))
    monkeypatch.setattr(_split, "changed", lambda *args: None)
    # 9 waited at 0x108 before the fault (the wrappers of two calls are 8 bytes apart), 8 and 11 ran into it
    _inject.Injection(emu, "break", 7, 0x100, 5, b"old code....", frozenset({(9, 0x108)})).undo()
    assert calls[:3] == [("write", 0x100, b"old code...."), ("reg", 15, 0x100, 7), ("reg", 0, 5, 7)]
    assert sorted(calls[3:]) == [("reg", 0, 0, 8), ("reg", 0, 0, 11), ("reg", 15, 0x100, 8), ("reg", 15, 0x100, 11)]


@pytest.mark.skipif(sys.platform == "win32", reason="Windows refuses sd_read_only")
def test_the_read_only_card_is_writable_again(tmp_path: Path) -> None:
    card = tmp_path / "card"
    folder = card / "a"
    folder.mkdir(parents=True)
    (folder / "file").write_text("one")
    _inject.set_card(tmp_path, card, True)
    assert not os.access(folder / "file", os.W_OK) and not os.access(folder, os.W_OK)
    _inject.restore_card(tmp_path, card)                    # also what the next open of the folder does
    (folder / "file").write_text("two")
    (folder / "new").write_text("")


def test_read_only_card_is_refused_on_windows(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(_inject.sys, "platform", "win32")
    with pytest.raises(ArgumentError, match="not available on Windows"):
        _inject.set_card(tmp_path, tmp_path / "card", True)


@pytest.mark.parametrize("paths, home, state, message", [
    (["x.cia"], False, None, "home=True"),
    (["x.cia"], True, "s", "state="),
    ("x.cia", True, None, "a list"),
    (["no-such.cia"], True, None, "not a file"),
])
def test_installed_is_refused(paths: Any, home: bool, state: Any, message: str) -> None:
    with pytest.raises(ArgumentError, match=message):
        _install.check(paths, home, state)


@pytest.mark.parametrize("pair, request_sent", [
    ("net=off", ("net_mode", 1)), ("net=loopback", ("net_mode", 2)),
    ("app=resume", ("home_resume",)), ("app=close", ("home_close",)),
])
def test_the_net_and_app_settings_send_their_request(pair: str, request_sent: tuple) -> None:
    sent: "list[tuple]" = []
    emu = bare(_control=lambda op, *args: sent.append((op, *args)), _cutters=[], _net="on")
    setting = _settings.parse(pair)
    _settings.CALLS[setting.key](emu, setting)
    assert sent == [request_sent]
    assert emu._net == (pair[4:] if pair.startswith("net=") else "on")


@pytest.mark.parametrize("kwargs, message", [
    ({"home": "held"}, "home must be"), ({"after_end": "go"}, "after_end"), ({"net": "lan"}, "net must be"),
    ({"app_memory": 48}, "app_memory"), ({"app_memory": 64}, "for a .3dsx"),
])
def test_a_wrong_new_argument_is_refused_before_a_boot(tmp_path: Path, kwargs: dict, message: str) -> None:
    app = tmp_path / "app.cxi"
    app.write_bytes(b"x")
    with pytest.raises(ArgumentError, match=message):
        Emulator(app, tmp_path / "work", **kwargs)
    assert not (tmp_path / "work").exists()


def test_a_damaged_title_file_is_a_state_error(tmp_path: Path) -> None:
    assert emulator._saved_title(tmp_path / "s") is None
    (tmp_path / "s.title").write_text("0004000000abcd00\n")
    assert emulator._saved_title(tmp_path / "s") == 0x0004000000ABCD00
    (tmp_path / "s.title").write_text("junk")
    with pytest.raises(StateError, match="damaged"):
        emulator._saved_title(tmp_path / "s")


def test_a_wrong_value_of_a_new_setting_is_a_value_error() -> None:
    with pytest.raises(ArgumentError, match="on, off or loopback"):
        _settings.parse("net=slow")


def test_free_state_buffers_reaches_the_worker(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    seen: "dict[str, Any]" = {}
    monkeypatch.setattr(emulator, "WorkerClient", lambda *args, **kwargs: seen.update(kwargs))
    bare(_workdir=tmp_path, _env={}, _group=None, _free_state_buffers=True)._new_client()
    assert seen["free_state_buffers"] is True


@pytest.mark.parametrize("value, since", [("hold", "lazpy.10"), ("on", "lazpy.4")])
def test_an_old_core_names_the_version_that_has_the_home_value(monkeypatch: pytest.MonkeyPatch, value: str,
                                                              since: str) -> None:
    def refuse(*_: object) -> None:
        raise _worker.HostCallError(_abi.AZH_E_ARG, "unknown value")

    monkeypatch.setattr(_worker._host, "call", refuse)
    with pytest.raises(_worker.HostCallError, match=f"citra_lazpy_home needs core {since} or later"):
        _worker._set_lazpy4_option(None, "citra_lazpy_home", value)


def test_a_second_fault_at_the_same_place_is_refused() -> None:
    """Undone first to last, the second would write the first one's code back."""
    regs = SimpleNamespace(cpsr=0, r=[0] * 15 + [0x108])
    emu: Any = SimpleNamespace(regs=lambda tid: regs, _injections=(SimpleNamespace(pc=0x100),))
    with pytest.raises(StateError, match="undo it first"):
        _inject.inject(emu, "hang", 7)
