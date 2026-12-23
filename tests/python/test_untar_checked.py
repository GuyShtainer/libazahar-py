"""tools/untar_checked.py: the same tree with and without tarfile's filters (Python before 3.10.12 has none)."""
from __future__ import annotations

import io
import subprocess
import sys
import tarfile
from pathlib import Path

import pytest

TOOL = Path(__file__).resolve().parents[2] / "tools" / "untar_checked.py"
# runs the tool as on a Python with no tarfile filters: no data_filter, and extractall refuses the keyword
NO_FILTER = """
import runpy, sys, tarfile
if hasattr(tarfile, "data_filter"):
    new = tarfile.TarFile.extractall
    del tarfile.data_filter
    tarfile.TarFile.extraction_filter = staticmethod(lambda member, path: member)
    def old(self, path=".", members=None, *, numeric_owner=False):
        return new(self, path, members, numeric_owner=numeric_owner)
    tarfile.TarFile.extractall = old
sys.argv = sys.argv[1:]
runpy.run_path(sys.argv[0], run_name="__main__")
"""


def member(name: str, kind: bytes = tarfile.REGTYPE, mode: int = 0o644, link: str = "") -> tarfile.TarInfo:
    """One archive member."""
    info = tarfile.TarInfo(name)
    info.type, info.mode, info.linkname = kind, mode, link
    return info


def archive(path: Path, members: list[tarfile.TarInfo]) -> Path:
    """A .tar.xz of those members; each regular file holds its own name."""
    with tarfile.open(path, "w:xz") as tar:
        for info in members:
            data = info.name.encode() if info.isreg() else b""
            info.size = len(data)
            tar.addfile(info, io.BytesIO(data))
    return path


def unpack(tar: Path, dest: Path, filters: bool) -> subprocess.CompletedProcess:
    """Run the tool, with the filters of this Python or as if it had none."""
    how = [str(TOOL)] if filters else ["-c", NO_FILTER, str(TOOL)]
    return subprocess.run([sys.executable, "-I", *how, str(tar), str(dest)], capture_output=True, text=True, timeout=60)


def tree(root: Path) -> dict[str, tuple[int, str]]:
    """Every path below root: its mode bits (0 for a link) and its content or link target."""
    found = {}
    for path in sorted(root.rglob("*")):
        if path.is_symlink():
            found[path.relative_to(root).as_posix()] = (0, path.readlink().as_posix())
        else:
            found[path.relative_to(root).as_posix()] = (path.stat().st_mode & 0o7777,
                                                        path.read_text() if path.is_file() else "")
    return found


PLAIN = [("t", tarfile.DIRTYPE, 0o755, ""), ("t/plain.c", tarfile.REGTYPE, 0o644, ""),
         ("t/run.sh", tarfile.REGTYPE, 0o775, ""), ("t/open.h", tarfile.REGTYPE, 0o666, ""),
         ("t/setid", tarfile.REGTYPE, 0o6755, ""), ("t/other-x", tarfile.REGTYPE, 0o611, ""),
         ("t/sealed", tarfile.REGTYPE, 0o000, "")]


@pytest.mark.parametrize("filters", [True, False], ids=["this-python", "no-filters"])
def test_a_good_archive_unpacks(tmp_path: Path, filters: bool) -> None:
    done = unpack(archive(tmp_path / "a.tar.xz", [member(*m) for m in PLAIN]), tmp_path / "out", filters)
    assert (done.returncode, done.stdout.strip()) == (0, f"top=t members={len(PLAIN)}"), done.stderr
    assert (tmp_path / "out" / "t" / "plain.c").read_text() == "t/plain.c"


@pytest.mark.skipif(sys.platform == "win32", reason="Windows has no mode bits and needs a right to make links")
def test_without_filters_the_tree_is_the_same(tmp_path: Path) -> None:
    links = [("t/link.c", tarfile.SYMTYPE, 0o777, "plain.c"), ("t/hard.c", tarfile.LNKTYPE, 0o644, "t/plain.c")]
    tar = archive(tmp_path / "a.tar.xz", [member(*m) for m in PLAIN + links])
    for out, filters in (("new", True), ("old", False)):
        done = unpack(tar, tmp_path / out, filters)
        assert done.returncode == 0, done.stderr
    old = tree(tmp_path / "old")
    assert old == tree(tmp_path / "new")
    assert old["t/setid"][0] == 0o755 and old["t/open.h"][0] == 0o644 and old["t/other-x"][0] == 0o600


@pytest.mark.parametrize("filters", [True, False], ids=["this-python", "no-filters"])
@pytest.mark.parametrize("bad", [("t/../up", tarfile.REGTYPE, 0o644, ""), ("/abs", tarfile.REGTYPE, 0o644, ""),
                                 ("u/other-top", tarfile.REGTYPE, 0o644, ""), ("t/dev", tarfile.FIFOTYPE, 0o644, ""),
                                 ("t/out", tarfile.SYMTYPE, 0o777, "../../x")],
                         ids=["dotdot", "absolute", "second-top", "fifo", "link-out"])
def test_an_unsafe_member_is_refused_and_nothing_is_written(tmp_path: Path, bad: tuple, filters: bool) -> None:
    done = unpack(archive(tmp_path / "a.tar.xz", [member(*m) for m in [*PLAIN, bad]]), tmp_path / "out", filters)
    assert done.returncode == 1 and done.stdout.startswith("REFUSED: "), done.stderr
    assert not (tmp_path / "out").exists()
