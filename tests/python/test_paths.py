"""P17: our core is the default core; the stock core is opt-in through LAZ_STOCK_CORE. No emulator needed."""
from __future__ import annotations

from pathlib import Path

import pytest

import conftest
from libazahar import _paths


def test_default_core_is_ours(monkeypatch):
    monkeypatch.delenv("LAZ_CORE", raising=False)
    assert _paths.core_path().parts[-3:] == ("dl", "lazpy-core", f"azahar_lazpy_libretro{_paths.SUFFIX}")


def test_laz_core_wins(monkeypatch, tmp_path):
    mine = tmp_path / "some_core.dylib"
    monkeypatch.setenv("LAZ_CORE", str(mine))
    assert _paths.core_path() == mine.resolve()


@pytest.mark.parametrize("require", ["1", "0"])
def test_stock_core_skips_without_laz_stock_core(monkeypatch, require):
    monkeypatch.delenv("LAZ_STOCK_CORE", raising=False)
    monkeypatch.setenv("LAZ_REQUIRE_EMULATOR", require)
    with pytest.raises(pytest.skip.Exception):
        conftest._stock_core_path()


def test_stock_core_naming_no_file(monkeypatch, tmp_path):
    monkeypatch.setenv("LAZ_STOCK_CORE", str(tmp_path / "nope.dylib"))
    monkeypatch.setenv("LAZ_REQUIRE_EMULATOR", "1")
    with pytest.raises(pytest.fail.Exception):
        conftest._stock_core_path()
    monkeypatch.setenv("LAZ_REQUIRE_EMULATOR", "0")
    with pytest.raises(pytest.skip.Exception):
        conftest._stock_core_path()


def test_stock_core_path_when_set(monkeypatch, tmp_path):
    core = tmp_path / "stock.dylib"
    core.write_bytes(b"x")
    monkeypatch.setenv("LAZ_STOCK_CORE", str(core))
    assert conftest._stock_core_path() == core


@pytest.mark.parametrize("listed, outcome", [("probe_app old_core", pytest.skip.Exception),
                                             ("old_core", pytest.fail.Exception), ("", pytest.fail.Exception)])
def test_optional_inputs_skip_even_when_required(monkeypatch, tmp_path, listed, outcome):
    monkeypatch.setenv("LAZ_REQUIRE_EMULATOR", "1")
    monkeypatch.setenv("LAZ_OPTIONAL_INPUTS", listed)
    with pytest.raises(outcome):
        conftest._missing(tmp_path / "testapp-probe.3dsx", "build the probe app", "probe_app")


START = ("start addr_global=0x00100000 addr_heap=0x08000000 size=32 mode=2d break_at=0 exit_at=0 ready_at=0 "
         "boot_frames=0 hooks={}")


@pytest.mark.parametrize("required, listed, outcome", [
    ("0", "", pytest.skip.Exception),
    ("0", "source_app", pytest.skip.Exception),
    ("1", "source_app", pytest.skip.Exception),
    ("1", "probe_app old_core", pytest.fail.Exception),
    ("1", "", pytest.fail.Exception)])
def test_need_source_app_when_the_elf_is_missing(monkeypatch, tmp_path, required, listed, outcome):
    monkeypatch.setenv("LAZ_REQUIRE_EMULATOR", required)
    monkeypatch.setenv("LAZ_OPTIONAL_INPUTS", listed)
    with pytest.raises((pytest.skip.Exception, pytest.fail.Exception)) as raised:
        conftest.need_source_app(tmp_path / "testapp.elf")
    assert type(raised.value) is outcome, raised.value
    if outcome is pytest.skip.Exception and listed:
        assert "LAZ_OPTIONAL_INPUTS names source_app" in str(raised.value)


def test_need_source_app_returns_the_elf_when_it_is_there(monkeypatch, tmp_path):
    monkeypatch.setenv("LAZ_REQUIRE_EMULATOR", "1")
    elf = tmp_path / "testapp.elf"
    elf.write_bytes(b"x")
    assert conftest.need_source_app(elf) == elf
    assert conftest.need_source_app(elf, "mic", START.format("stereo,mic")) == elf


@pytest.mark.parametrize("required, listed, outcome", [
    ("0", "", pytest.skip.Exception), ("1", "source_app", pytest.skip.Exception), ("1", "", pytest.fail.Exception)])
def test_need_source_app_when_the_hook_is_missing(monkeypatch, tmp_path, required, listed, outcome):
    monkeypatch.setenv("LAZ_REQUIRE_EMULATOR", required)
    monkeypatch.setenv("LAZ_OPTIONAL_INPUTS", listed)
    elf = tmp_path / "testapp.elf"
    elf.write_bytes(b"x")
    with pytest.raises((pytest.skip.Exception, pytest.fail.Exception)) as raised:
        conftest.need_source_app(elf, "mic", START.format("stereo"))
    assert type(raised.value) is outcome, raised.value


def test_need_source_app_hook_without_a_start_line_is_a_call_error(tmp_path):
    elf = tmp_path / "testapp.elf"
    elf.write_bytes(b"x")
    with pytest.raises(ValueError):
        conftest.need_source_app(elf, "mic")


def test_mvk_path_on_linux_is_the_bare_system_loader(monkeypatch):
    monkeypatch.setattr(_paths.sys, "platform", "linux")
    monkeypatch.delenv("LAZ_MVK", raising=False)
    assert str(_paths.mvk_path()) == "libvulkan.so.1"
    monkeypatch.setenv("LAZ_MVK", "/opt/vk/libvulkan.so.1")
    assert _paths.mvk_path() == Path("/opt/vk/libvulkan.so.1").resolve()


def test_live_root_on_linux_uses_xdg_cache_home(tmp_path, monkeypatch):
    from libazahar import live
    monkeypatch.setattr(_paths.sys, "platform", "linux")
    monkeypatch.delenv("LAZ_LIVE_DIR", raising=False)
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    monkeypatch.setenv("USERPROFILE", str(tmp_path / "home"))       # Path.home() when the test itself runs on Windows
    monkeypatch.setenv("XDG_CACHE_HOME", str(tmp_path / "xdg"))
    assert live.live_root() == tmp_path / "xdg" / "libazahar-py" / "live"
    monkeypatch.setenv("XDG_CACHE_HOME", "relative/cache")
    assert live.live_root() == tmp_path / "home" / ".cache" / "libazahar-py" / "live"
    monkeypatch.setattr(_paths.sys, "platform", "darwin")
    assert live.live_root() == tmp_path / "home" / "Library" / "Caches" / "libazahar-py" / "live"
