"""A11 (plan 5.3): a core in a default place that is older than the pinned release is refused before the boot; a core
that was named boots. The host is a stand-in that reports a chosen core version; the pins file is made up."""
import json

import pytest

from libazahar import _abi, _paths, _worker
from libazahar.errors import BootError, HostCallError, from_code


def start(monkeypatch, tmp_path, has, needs, env=None, core=None):
    """Run the worker's ``start`` op; returns the azh_* calls made."""
    data = tmp_path / "data"
    data.mkdir(exist_ok=True)
    url = f"https://example.invalid/azahar_lazpy_libretro-1-lazpy.{needs}-anywhere.zip"
    (data / "pins.json").write_text(json.dumps({"systems": {"anywhere": {"core": {"url": url}}}}))
    monkeypatch.setattr(_paths, "DATA", data)
    monkeypatch.setenv("LAZ_ROOT", str(tmp_path / "root"))
    monkeypatch.delenv("LAZ_CORE", raising=False)
    if env:
        monkeypatch.setenv("LAZ_CORE", env)
    calls = []
    monkeypatch.setattr(_worker._host, "call", lambda lib, name, *args: calls.append(name))
    monkeypatch.setattr(_worker, "_stats", lambda lib: {"core_version": f"2126.2 {has}", "is_lazpy_core": True})
    path = core or str(tmp_path / "root" / "dl" / "lazpy-core" / f"azahar_lazpy_libretro{_paths.SUFFIX}")
    _worker._op_start(None, (path, "sys", "log", "map", [], "app", None, []))
    return calls


@pytest.mark.parametrize("has, needs", [("lazpy.8", 9), ("lazpy.9", 10)])
def test_an_older_default_core_is_refused_before_the_boot(monkeypatch, tmp_path, has, needs):
    with pytest.raises(HostCallError) as caught:
        start(monkeypatch, tmp_path, has, needs)
    error = from_code(caught.value.code, caught.value.text, during_start=True, op="start")
    core = tmp_path / "root" / "dl" / "lazpy-core" / f"azahar_lazpy_libretro{_paths.SUFFIX}"
    assert isinstance(error, BootError) and str(error) == (
        f"the core at {core} is {has}, this libazahar needs lazpy.{needs}: run tools/fetch.sh --lazpy-core --force "
        "(or python -m libazahar fetch), or name a core with LAZ_CORE")


@pytest.mark.parametrize("has, needs", [("lazpy.10", 9), ("lazpy.9", 9), ("", 9)])     # newer, equal, stock
def test_a_default_core_that_is_new_enough_boots(monkeypatch, tmp_path, has, needs):
    assert "azh_boot" in start(monkeypatch, tmp_path, has, needs)


def test_a_named_core_boots(monkeypatch, tmp_path):
    assert "azh_boot" in start(monkeypatch, tmp_path, "lazpy.8", 9, core=str(tmp_path / "other.dylib"))
    old = str(tmp_path / "root" / "dl" / "lazpy-core" / f"azahar_lazpy_libretro{_paths.SUFFIX}")
    assert "azh_boot" in start(monkeypatch, tmp_path, "lazpy.8", 9, env=old)


def test_the_shipped_pins_name_a_core(monkeypatch):
    monkeypatch.delenv("LAZ_CORE", raising=False)
    assert _paths.core_pin(_paths.repo_root() / "dl" / "lazpy-core" / f"azahar_lazpy_libretro{_paths.SUFFIX}") >= 10
    assert _abi.AZH_E_BOOT < 0
