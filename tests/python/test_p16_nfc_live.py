"""Phase 16, live: made-up NFC tags on the emulated reader, through the Python calls. The guest is ``testapp-camnfc`` in its
NFC mode: it searches, mounts the tag, logs the first four id bytes, writes its app area and reads it back. Every tag comes
from ``make_test_tag``."""
from __future__ import annotations

import hashlib
import random
import shutil
import struct
import zlib
from pathlib import Path
from typing import Any, Dict, List, NamedTuple

import pytest

import gate_p16_a
import gate_p16_c
from libazahar import ArgumentError, Emulator, StateError, make_test_tag
from libazahar._client import Wait
from p16live import boot, need_p16_core, restore, run_until_log

pytestmark = pytest.mark.slow
REPO = Path(__file__).resolve().parents[2]
CONTROL = gate_p16_c.NFC_CONTROL
WORK_DONE = "appcrc"                    # the last log line of the app's work on a tag
COUNTER, WRITE_DATE, FIRST_ID_BYTES, APP_AREA = 0x29, 0x32, 0x1D4, slice(0xDC, 0xDC + 0xD8)
ZSTD_MAGIC = b"\x28\xB5\x2F\xFD"


def serial_of(tag: bytes) -> int:
    """The tag's first four id bytes, as the test app logs them."""
    return struct.unpack_from(">I", tag, FIRST_ID_BYTES)[0]


def assert_mounted(emu: Emulator, tag: bytes, log: str) -> None:
    """The guest found this tag, loaded it, and still has it."""
    assert gate_p16_c.log_words(log, "serial") == [serial_of(tag)]
    assert gate_p16_c.log_words(log, "load") == [0]
    state = emu.nfc_state()
    assert (state.state, state.tag_on) == ("mounted", True)


# ---------------------------------------------------------------- a tag is found, and taken off

def test_t7_a_tag_given_at_boot_is_found_and_can_be_taken_off(host_paths, camnfc_app, workdir) -> None:
    tag = make_test_tag(serial=7)
    with boot(host_paths, camnfc_app, workdir, CONTROL, nfc=tag) as emu:
        assert emu.nfc_state().tag_on, "on the reader before the first frame"
        assert_mounted(emu, tag, run_until_log(emu, WORK_DONE))
        with pytest.raises(StateError, match="a tag is on the reader"):
            emu.nfc_place(tag)
        on_reader = emu.nfc_read()
        assert emu.nfc_remove() == on_reader
        state = emu.nfc_state()
        assert (state.state, state.tag_on) == ("removed", False)
        for refused in (emu.nfc_read, emu.nfc_remove):
            with pytest.raises(StateError, match="no tag on the reader"):
                refused()
        emu.run(10)
        assert gate_p16_a.read_state(emu)["nfc_state"] == gate_p16_c.REMOVED, "the guest saw it leave"


def test_t7_a_tag_placed_while_the_guest_searches_is_found(host_paths, camnfc_app, workdir) -> None:
    tag = make_test_tag(serial=0x2B000007)          # other first id bytes than at boot, so the log follows the tag
    with boot(host_paths, camnfc_app, workdir, CONTROL) as emu:
        assert emu.nfc_state().state == "off"
        assert emu.nfc_wait_searching() > 0
        assert emu.nfc_wait_searching() == 0
        emu.nfc_place(tag)
        assert_mounted(emu, tag, run_until_log(emu, WORK_DONE))


def test_t7_a_tag_placed_and_taken_off_by_items_of_a_batch(host_paths, camnfc_app, workdir) -> None:
    tag = make_test_tag(serial=0x51000007)
    with boot(host_paths, camnfc_app, workdir, CONTROL) as emu:
        emu.nfc_wait_searching()
        assert emu.run(60, nfc=[(5, tag)]).frames == 60
        assert_mounted(emu, tag, run_until_log(emu, WORK_DONE))
        before = emu.frame_total
        with pytest.raises(StateError, match="^frame 3: a tag is on the reader"):
            emu.run(10, nfc=[(3, tag)])
        assert not emu.closed
        assert emu.run(4).last_frame == before + 2 + 4, "the two frames before the refused item stay run"
        emu.run(10, nfc=[(2, None)])
        assert (emu.nfc_state().state, emu.nfc_state().tag_on) == ("removed", False)


# ---------------------------------------------------------------- what the guest writes

@pytest.mark.parametrize("own_app_area, writes", [(False, 2), (True, 1)], ids=["fresh_tag", "app_area_of_the_app"])
def test_t8_the_guests_writes_come_back_and_the_file_is_not_touched(host_paths, camnfc_app, workdir, own_app_area,
                                                                     writes) -> None:
    pattern = bytes(range(0x10, 0x10 + 0xD8))       # the app writes back what it read from a tag that is already its own
    extra: Dict[str, Any] = {"app_id": gate_p16_c.APP_ID, "app_data": pattern} if own_app_area else {}
    path = workdir / "tag.bin"
    tag = make_test_tag(path, **extra)
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    with boot(host_paths, camnfc_app, workdir, CONTROL) as emu:
        emu.nfc_wait_searching()
        emu.nfc_place(path)
        log = run_until_log(emu, WORK_DONE)
        after = emu.nfc_read()
    want = pattern if own_app_area else b"\xD8" * 0xD8
    assert after[APP_AREA] == want
    assert [int(line.split()[1]) for line in log.splitlines() if line.startswith("appcrc ")] == [zlib.crc32(want)]
    assert gate_p16_c.be16(after, COUNTER) - gate_p16_c.be16(tag, COUNTER) == writes
    assert after != tag
    assert hashlib.sha256(path.read_bytes()).hexdigest() == digest, "the tag file was written"


def test_t9_two_equal_runs_give_equal_tags(host_paths, camnfc_app, workdir) -> None:
    tag = bytearray(make_test_tag())
    struct.pack_into(">H", tag, WRITE_DATE, (1 << 9) | (2 << 5) | 3)       # 2001-02-03, so a right date was written now
    results = []
    for name in ("one", "two"):
        with boot(host_paths, camnfc_app, workdir / name, CONTROL, nfc=bytes(tag)) as emu:
            log = run_until_log(emu, WORK_DONE)
            results.append((emu.nfc_read(), log, gate_p16_a.read_state(emu)))
    assert results[0] == results[1]
    assert gate_p16_c.be16(results[0][0], WRITE_DATE) == gate_p16_c.DATE_2000_01_01, "the guest's fixed clock"


# ---------------------------------------------------------------- a tag in a state

class MountedState(NamedTuple):
    """A state saved with a tag mounted, the tag's bytes then, and where the tag file was."""

    path: Path
    tag: bytes
    tag_file: Path


@pytest.fixture(scope="module")
def mounted_state(host_paths, camnfc_app, tmp_path_factory) -> MountedState:
    """Made once: boot, tag file on the reader, the app's work on it done, saved. The tag file has a name and a folder of
    its own, outside the work folder."""
    need_p16_core(host_paths.core)
    work = REPO / "runs" / "d-pytest" / "p16_mounted_state"
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir(parents=True)
    tag_file = tmp_path_factory.mktemp("tag-shelf-q7") / "shelf-tag-w4.bin"
    make_test_tag(tag_file)
    with boot(host_paths, camnfc_app, work, CONTROL, nfc=tag_file) as emu:
        run_until_log(emu, WORK_DONE)
        emu.save_state(work / "mounted.state")
        return MountedState(work / "mounted.state", emu.nfc_read(), tag_file)


def test_t10_a_mounted_tag_goes_through_a_state_and_a_reset_takes_it_off(host_paths, camnfc_app, workdir, mounted_state) -> None:
    with restore(host_paths, camnfc_app, workdir / "run", mounted_state.path) as emu:
        assert emu.nfc_state().state == "mounted"
        assert emu.run(400).frames == 400
        # guest memory, not the log file: the state may hold the saver's SD folder
        assert gate_p16_a.read_state(emu)["nfc_state"] == gate_p16_c.MOUNTED
        assert (emu.nfc_state().state, emu.nfc_state().tag_on) == ("mounted", True)
        assert emu.nfc_read() == mounted_state.tag
        emu.reset()
        assert not emu.nfc_state().tag_on
        with pytest.raises(StateError, match="no tag on the reader"):
            emu.nfc_read()


def test_t18_a_state_names_neither_the_tag_file_nor_its_folder(mounted_state) -> None:
    zstd = pytest.importorskip("compression.zstd", reason="unpacking a state needs Python 3.14's compression.zstd")
    packed = mounted_state.path.read_bytes()
    start = packed.find(ZSTD_MAGIC)
    assert start >= 0, "no zstd data in the state"
    unpacked = zstd.ZstdDecompressor().decompress(packed[start:])
    assert b"lazpy-tag:" in unpacked, "not unpacked, or no tag in it"
    for secret in (mounted_state.tag_file.name, mounted_state.tag_file.stem, mounted_state.tag_file.parent.name):
        for coded in (secret.encode(), secret.encode("utf-16-le")):
            assert coded not in unpacked and coded not in packed, f"the state holds {secret!r}"


# ---------------------------------------------------------------- bad tags, past Python's own check

def bad_tags() -> List[tuple]:
    """(name, bytes, the refusal's text)."""
    tag = make_test_tag()
    flipped = bytearray(tag)
    flipped[FIRST_ID_BYTES + 3] ^= 1
    generator = random.Random(16)
    noise = bytes(generator.getrandbits(8) for _ in range(len(tag)))
    size, layout = "a tag is 540 bytes", "not a plain"
    return [("539 bytes", tag[:539], size), ("541 bytes", tag + b"\0", size), ("572 bytes", tag + bytes(32), size),
            ("a wrong check byte", bytes(flipped), layout), ("noise", noise, layout)]


def test_t11_a_bad_tag_is_refused_below_python_too(host_paths, camnfc_app, workdir) -> None:
    with boot(host_paths, camnfc_app, workdir, CONTROL) as emu:
        emu.nfc_wait_searching()
        for name, data, text in bad_tags():
            with pytest.raises(ArgumentError, match=text):          # the worker's op: Emulator.nfc_place would refuse first
                emu._client.request("nfc_place", (data,), Wait(total=emu.timeout))
            assert not emu.nfc_state().tag_on, f"{name} left something on the reader"
        emu.run(10)
        assert (emu.nfc_state().state, emu.nfc_state().tag_on) == ("searching", False)
