"""The live session's SD build (docs/plans/phase-10.md D12, D13): clone or link, overrides, REL checks, the guard."""
import errno
import os
import sys

import pytest

from libazahar import ArgumentError
from libazahar import _live_sd
from libazahar._live_sd import check_rel, guard, populate

MB = 1024 * 1024


@pytest.fixture
def seed(tmp_path):
    folder = tmp_path / "seed"
    (folder / "game").mkdir(parents=True)
    (folder / "game" / "big.bin").write_bytes(os.urandom(2 * MB))
    (folder / "game" / "game.sav").write_bytes(b"seed-save")
    return folder


def test_link_mode_shares_the_big_file_and_copies_the_sav(tmp_path, seed):
    sd = tmp_path / "sd"
    report = populate(sd, seed, link_min=MB, mode="link")
    big, sav = sd / "game" / "big.bin", sd / "game" / "game.sav"
    assert big.stat().st_ino == (seed / "game" / "big.bin").stat().st_ino and big.stat().st_nlink == 2
    assert sav.stat().st_ino != (seed / "game" / "game.sav").stat().st_ino and sav.read_bytes() == b"seed-save"
    assert report.placed == {"game/big.bin": "link", "game/game.sav": "copy"} and report.bytes_shared == 2 * MB


@pytest.mark.skipif(sys.platform != "darwin", reason="cp -c is an APFS clone")
def test_clone_mode_is_equal_and_a_write_leaves_the_source_alone(tmp_path, seed):
    sd = tmp_path / "sd"
    report = populate(sd, seed, link_min=MB, mode="clone")
    big, src = sd / "game" / "big.bin", seed / "game" / "big.bin"
    before = src.read_bytes()
    assert big.read_bytes() == before and report.placed["game/big.bin"] == "clone" and not report.copied
    with open(big, "r+b") as handle:
        handle.write(b"\xff" * 16)
    assert src.read_bytes() == before and big.read_bytes() != before


def test_sd_files_override_the_seed_sav_and_never_touch_a_linked_file(tmp_path, seed):
    other = tmp_path / "other.sav"
    other.write_bytes(b"swapped")
    sd = tmp_path / "sd"
    populate(sd, seed, sd_files=[(other, "game/game.sav")], link_min=MB, mode="link")
    assert (sd / "game" / "game.sav").read_bytes() == b"swapped"
    # an sd_files entry over a hard-linked path replaces the name; the source keeps its bytes
    keep = (seed / "game" / "big.bin").read_bytes()
    populate(tmp_path / "sd2", seed, sd_files=[(other, "game/big.bin")], link_min=MB, mode="link")
    assert (seed / "game" / "big.bin").read_bytes() == keep


def test_sd_links_place_one_file_like_a_big_seed_file(tmp_path):
    src = tmp_path / "store" / "game.cci"
    src.parent.mkdir()
    src.write_bytes(b"x" * 100)
    report = populate(tmp_path / "sd", None, sd_links=[(src, "roms/game.cci")], mode="link")
    assert (tmp_path / "sd" / "roms" / "game.cci").stat().st_nlink == 2 and report.placed == {"roms/game.cci": "link"}


def test_a_failed_link_is_a_listed_copy(tmp_path, seed, monkeypatch):
    def refuse(*args, **kwargs):
        raise OSError(errno.EXDEV, "Invalid cross-device link")
    monkeypatch.setattr(os, "link", refuse)
    sd = tmp_path / "sd"
    report = populate(sd, seed, link_min=MB, mode="link")
    assert (sd / "game" / "big.bin").read_bytes() == (seed / "game" / "big.bin").read_bytes()
    assert report.placed["game/big.bin"] == "copy" and report.copied[0]["path"] == "game/big.bin"
    assert "cross-device" in report.copied[0]["reason"] and report.linked == {}


@pytest.mark.parametrize("rel", ["/etc/passwd", "a/../../b", "..", "", "C:\\x", "a\\..\\b", "\\\\host\\share"])
def test_check_rel_refuses(rel):
    with pytest.raises(ArgumentError):
        check_rel(rel)


def test_check_rel_refuses_a_symlink_that_leaves_the_sd(tmp_path):
    sd = tmp_path / "sd"
    sd.mkdir()
    (sd / "out").symlink_to(tmp_path)
    with pytest.raises(ArgumentError, match="outside"):
        check_rel("out/file", sd)
    assert check_rel("./a//b/c.sav", sd) == "a/b/c.sav"


def test_guard_reports_a_source_changed_after_populate(tmp_path, seed):
    report = populate(tmp_path / "sd", seed, link_min=MB, mode="link")
    assert guard(report) == []
    with open(seed / "game" / "big.bin", "r+b") as handle:
        handle.write(b"changed")
    assert guard(report) == ["game/big.bin"]


def test_a_source_changed_right_after_its_link_is_seen(tmp_path, seed, monkeypatch):
    """D9a: the stat is read before the link, so a write between the two shows in ``guard``."""
    real_link = os.link

    def link_then_write(src, dest, *args, **kwargs):
        real_link(src, dest, *args, **kwargs)
        with open(src, "ab") as handle:
            handle.write(b"late")
    monkeypatch.setattr(os, "link", link_then_write)
    report = populate(tmp_path / "sd", seed, link_min=MB, mode="link")
    assert guard(report) == ["game/big.bin"]


def test_bad_mode_and_missing_source(tmp_path):
    with pytest.raises(ArgumentError):
        populate(tmp_path / "sd", None, mode="symlink")
    with pytest.raises(ArgumentError, match="not a file"):
        populate(tmp_path / "sd", None, sd_files=[(tmp_path / "nope", "a")])
