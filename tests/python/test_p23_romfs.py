"""Row C1 of docs/plans/phase-23.md: our RomFS is one a RomFS reader finds files in, and a bad one ends.

The lookup goes through the hash tables, as a guest does, and does not use ``_romfs.py``. Its two formulas are typed
from Azahar's ``core/file_sys/layered_fs.cpp`` (``CalcHash`` :307-315, ``GetHashTableSize`` :428-441; GPLv2 or later,
Copyright 2020-2026 Citra Emulator Project / Azahar Emulator Project).
"""
from __future__ import annotations

import struct
import threading
import unicodedata
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import pytest

from libazahar import ArgumentError, _ncch
from libazahar._romfs import build, read_tree

NONE = 0xFFFFFFFF


def calc_hash(name: str, parent: int) -> int:
    value = parent ^ 123456789
    raw = name.encode("utf-16-le")
    for unit in struct.unpack(f"<{len(raw) // 2}H", raw):
        value = ((value >> 5) | (value << 27)) & NONE
        value ^= unit
    return value


def table_size(count: int) -> int:
    if count < 3:
        return 3
    if count < 19:
        return count | 1
    while any(count % p == 0 for p in (2, 3, 5, 7, 11, 13, 17)):
        count += 1
    return count


def find(block: bytes, path: str) -> Optional[bytes]:
    """The bytes of the file ``path`` of a level-3 block, found through the hash tables; None when not there."""
    head = struct.unpack_from("<10I", block)
    assert head[0] == 0x28 and head[9] % 16 == 0

    def step(hash_at: int, hash_len: int, table_at: int, entry: str, next_at: int, parent: int,
             name: str) -> Optional[int]:
        bucket = calc_hash(name, parent) % (hash_len // 4)
        at = struct.unpack_from("<I", block, hash_at + 4 * bucket)[0]
        for _ in range(1000):
            if at == NONE:
                return None
            start = table_at + at
            fields = struct.unpack_from(entry, block, start)
            name_at = start + struct.calcsize(entry)
            if fields[0] == parent and block[name_at:name_at + fields[-1]] == name.encode("utf-16-le"):
                return at
            at = fields[next_at]
        raise AssertionError("a hash chain does not end")

    *folders, leaf = path.split("/")
    parent = 0
    for folder in folders:
        found = step(head[1], head[2], head[3], "<6I", 4, parent, folder)
        if found is None:
            return None
        parent = found
    found = step(head[5], head[6], head[7], "<2I2Q2I", 4, parent, leaf)
    if found is None:
        return None
    _, _, offset, size, _, _ = struct.unpack_from("<2I2Q2I", block, head[7] + found)
    assert offset % 16 == 0
    return block[head[9] + offset:head[9] + offset + size]


def sources(folder: Path, contents: Dict[str, bytes]) -> Dict[str, Path]:
    folder.mkdir()
    paths = {}
    for index, (name, data) in enumerate(contents.items()):
        paths[name] = folder / str(index)
        paths[name].write_bytes(data)
    return paths


def made(out: Path, base: Optional[Path], files: Dict[str, Path]) -> Tuple[bytes, bytes]:
    """(the whole file, its level-3 block) of one ``build``."""
    build(out, None if base is None else (base, 0x1000, base.stat().st_size - 0x1000), files)
    whole = out.read_bytes()
    assert whole[:0x1000] == bytes(0x1000) and len(whole) % 0x200 == 0
    return whole, whole[0x1000:]


def read_back(path: Path) -> Dict[str, bytes]:
    with open(path, "rb") as f:
        whole = f.read()
        tree = read_tree(f, 0x1000, len(whole) - 0x1000)
    return {name: whole[at:at + size] for name, (at, size) in tree.items()}


def test_c1_build_and_look_up(tmp_path: Path) -> None:
    accent = "data/caf\u00e9.bin"
    contents = {f"{folder}file{i:02}.bin": bytes([i]) * (i * 3)          # file00 is empty
                for i, folder in enumerate(["", "data/", "data/deep/"] * 13)}
    contents[accent] = b"accent"
    assert len(contents) == 40
    first = sources(tmp_path / "one", contents)
    base_bytes, block = made(tmp_path / "base.romfs", None, first)
    assert {name: find(block, name) for name in contents} == contents
    head = struct.unpack_from("<10I", block)
    assert (head[2], head[6]) == (4 * table_size(3), 4 * table_size(40))   # root, data, data/deep
    assert read_back(tmp_path / "base.romfs") == contents

    # One file replaced and one added on top of that; the added accent comes as macOS gives it (NFD).
    second = sources(tmp_path / "two", {"data/file01.bin": b"replaced, and longer than before",
                                        unicodedata.normalize("NFD", "data/n\u00e9w.bin"): b"added"})
    wanted = dict(contents, **{"data/file01.bin": b"replaced, and longer than before", "data/n\u00e9w.bin": b"added"})
    whole, block = made(tmp_path / "new.romfs", tmp_path / "base.romfs", second)
    assert {name: find(block, name) for name in wanted} == wanted
    assert read_back(tmp_path / "new.romfs") == wanted
    assert made(tmp_path / "again.romfs", tmp_path / "base.romfs", dict(reversed(second.items())))[0] == whole
    assert (tmp_path / "base.romfs").read_bytes() == base_bytes

    # An app without a RomFS.
    _, block = made(tmp_path / "only.romfs", None, sources(tmp_path / "three", {"a.txt": b"alone"}))
    assert find(block, "a.txt") == b"alone" and find(block, "b.txt") is None


def test_c1_the_size_limit_before_a_byte_is_written(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(_ncch, "_COPY_LIMIT", 0x2000)
    out = tmp_path / "out.romfs"
    with pytest.raises(ArgumentError, match="would reach 4 GiB"):
        build(out, None, sources(tmp_path / "in", {"big.bin": bytes(0x2000)}))
    assert not out.exists()


def ends(call) -> List[BaseException]:  # type: ignore[no-untyped-def]
    """What ``call`` raised; fails, and does not hang, when it is still running after 10 s."""
    raised: List[BaseException] = []

    def run() -> None:
        try:
            call()
        except BaseException as exc:  # noqa: B036 - handed to the test's thread
            raised.append(exc)

    thread = threading.Thread(target=run, daemon=True)
    thread.start()
    thread.join(10)
    assert not thread.is_alive(), "the reader did not end"
    return raised


def test_c1_a_bad_tree_ends(tmp_path: Path) -> None:
    files = sources(tmp_path / "in", {"one/x": b"1", "two/y": b"2"})
    good, block = made(tmp_path / "good.romfs", None, files)
    head = struct.unpack_from("<10I", block)
    first_folder = struct.unpack_from("<6I", block, head[3])[2]
    second_folder = struct.unpack_from("<6I", block, head[3] + first_folder)[1]

    for name, at, value, text in (
            ("loop", 0x1000 + head[3] + second_folder + 4, struct.pack("<I", first_folder), "linked twice"),
            ("past", 0x1000 + head[7] + 16, struct.pack("<Q", len(block)), "past the end")):
        bad = tmp_path / f"{name}.romfs"
        bad.write_bytes(good[:at] + value + good[at + len(value):])
        raised = ends(lambda: read_back(bad))
        assert len(raised) == 1 and isinstance(raised[0], ArgumentError)
        assert f"{bad} is damaged" in str(raised[0]) and text in str(raised[0])
