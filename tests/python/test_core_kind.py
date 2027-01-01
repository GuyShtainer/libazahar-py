"""A core is ours by what it holds: a file name once sent the tests to an older core without a word."""
from pathlib import Path

from core_kind import is_lazpy_core


def test_the_content_decides_and_not_the_name(tmp_path: Path) -> None:
    ours, stock, empty = tmp_path / "release.dylib", tmp_path / "azahar_lazpy_libretro.dylib", tmp_path / "lazpy.dll"
    ours.write_bytes(b"\0retro_run\0lazpy_exact_inputs\0")
    stock.write_bytes(b"\0retro_run\0")
    empty.write_bytes(b"")
    assert [is_lazpy_core(p) for p in (ours, stock, empty, tmp_path / "none", "")] == [True, False, False, False, False]
