"""The call log's reader on a ring file written here (phase 30, row C5) and on rows built here: no emulator."""
from __future__ import annotations

import struct
from pathlib import Path

import pytest

from libazahar import HostError, _calls

ROWS, THREADS = 4096, 64
HEAD = struct.Struct("<IIQQI9I")
ROW = struct.Struct("<QQIIIIIIII8I8I16s48s80s")
ENTRY = struct.Struct("<QIIII2I")
WRITTEN, NOW = 5000, 700
ODD = 4000                              # the number of the row that was being written


def row(number: int, thread: int, status: int = 1, seq: "int | None" = None) -> bytes:
    """A done (or other) SendSyncRequest row of fs:USER."""
    return ROW.pack(2 * number + 2 if seq is None else seq, 598, 1, 1, thread, status, 0x32, 0xC8804478, 9, 2,
                    0x08020042, *[0] * 7, 0x08020040, 0xC8804478, *[0] * 6, b"fs:USER", b"OpenFile", b"")


def make_ring(folder: Path) -> None:
    """A wrapped ring with one odd row, and a full thread table (a 65th thread found no room): thread 1 has ended,
    thread 2 runs, threads 3..64 wait."""
    blob = bytearray(HEAD.pack(0x4C43414C, 2, NOW, WRITTEN, 1, *[0] * 9))
    slots = [b""] * ROWS
    for number in range(WRITTEN - ROWS, WRITTEN):
        slots[number % ROWS] = row(number, 3, seq=2 * number + 1 if number == ODD else None)
    blob += b"".join(slots)
    for index in range(THREADS):
        thread = index + 1
        state, status = {1: (2, 9), 2: (1, 0)}.get(thread, (1, 5))
        blob += ENTRY.pack(2, state, 1, thread, status, 0, 0) + row(10, thread, status=2)
    assert len(blob) == _calls.RING_BYTES
    (folder / "calls.ring").write_bytes(blob)


def test_c5_reader_counts_lost_skipped_and_threads(tmp_path: Path) -> None:
    make_ring(tmp_path)
    rows = _calls.last(tmp_path, ROWS)
    assert (len(rows), rows.lost, rows.skipped) == (ROWS - 1, WRITTEN - ROWS, 1)
    assert ODD not in [call.number for call in rows] and rows[-1].number == WRITTEN - 1
    waits = _calls.waiting(tmp_path)
    assert [wait.thread for wait in waits] == list(range(3, THREADS + 1))       # neither the ended nor the running one
    assert (waits.threads_over, waits.skipped) == (1, 0)
    assert str(rows[-1]) == "frame 598  thread 3  fs:USER    OpenFile             -> 0xC8804478  (not found)"
    assert str(waits[0]) == "frame 598  thread 3  fs:USER    OpenFile             waiting, 102 frames  [wait_synch_any]"


def test_c5_calls_txt_starts_with_the_warning(tmp_path: Path) -> None:
    make_ring(tmp_path)
    path = _calls.write_text(tmp_path)
    assert path == tmp_path / "calls.txt"
    lines = path.read_text(encoding="utf-8").splitlines()
    assert lines[0] == ("Unhidden log: it can hold a user name, friend key, console number and file paths. "
                        "Read it before you post it.")
    assert str(_calls.last(tmp_path, 1)[0]) in lines
    _calls.forget(tmp_path)
    assert not path.exists() and not (tmp_path / "calls.ring").exists()


def test_a_system_call_without_a_result_prints_none() -> None:
    for status, end in (("done", "returned, no result"), ("unseen", "returned, no result"),
                        ("waiting", "waiting, 0 frames")):
        tick = _calls.Call(0, 598, 598, "svc", 1, 3, status, 0x28, 0xC8804478, (), 0, (), 0, "", "", "")
        assert str(tick) == f"frame 598  thread 3  svc 0x28   GetSystemTick        {end}"


def test_an_unimplemented_row_prints_no_result() -> None:
    call = _calls._call(row(0, 3, status=5), 0, NOW)
    assert call.status == "not_implemented"
    assert str(call) == "frame 598  thread 3  fs:USER    OpenFile             not implemented"


def test_forget_names_the_file_it_cannot_delete(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    def held(path: Path) -> None:
        raise PermissionError(13, "held")

    monkeypatch.setattr(Path, "unlink", held)
    with pytest.raises(HostError, match="calls.ring: another program holds it open"):
        _calls.forget(tmp_path)
