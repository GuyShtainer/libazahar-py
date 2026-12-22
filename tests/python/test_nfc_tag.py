"""Tests for the made-up NFC tag and its layout checker (no emulator)."""
import random
import struct

import pytest

from libazahar.errors import ArgumentError
from libazahar.nfc import NfcState, STATE_NAMES, check_tag, make_test_tag

SIZE_TEXT = "a tag file is 540 bytes, this has {}"
LAYOUT_TEXT = "not a plain (unencrypted) tag file; this project has no keys and cannot decrypt one"


def rules(d):
    """The eight check rules, from raw offsets: name -> bool."""
    u = d[0x1D4:0x1DB]
    return {
        "uid3": (0x88 ^ u[0] ^ u[1] ^ u[2]) == u[3],
        "lock0": d[0] == (u[4] ^ u[5] ^ u[6] ^ d[0x1DB]),
        "static_lock": d[2:4] == b"\x0f\xe0",
        "container": d[4:8] == b"\xf1\x10\xff\xee",
        "tag_type": d[0x1E3] == 2,
        "dynamic": (struct.unpack_from("<I", d, 0x208)[0] & 0xFFFFFF) == 0x0F0001,
        "cfg0": struct.unpack_from("<I", d, 0x20C)[0] == 0x04000000,
        "cfg1": struct.unpack_from("<I", d, 0x210)[0] == 0x5F,
    }


BREAKS = {  # rule -> (offset, new byte) that breaks only that rule
    "uid3": (0x1D7, None), "lock0": (0, None), "static_lock": (2, None), "container": (4, None),
    "tag_type": (0x1E3, None), "dynamic": (0x208, None), "cfg0": (0x20F, None), "cfg1": (0x210, None),
}


def broken(rule):
    d = bytearray(make_test_tag())
    off = BREAKS[rule][0]
    d[off] ^= 0xFF
    return bytes(d)


def test_length_540():
    assert len(make_test_tag()) == 540


def test_all_eight_rules_hold():
    assert all(rules(make_test_tag()).values()) and len(rules(make_test_tag())) == 8


def test_check_accepts_made_tag():
    d = make_test_tag(serial=0x12345678)
    assert check_tag(d) == d


def test_signatures_salt_password_owner_zero():
    d = make_test_tag(name="abc", app_id=5, app_data=b"x")
    for a, b in ((0x08, 0x28), (0x1B4, 0x1D4), (0x1E8, 0x208), (0x214, 0x21C), (0x4C, 0xAC)):
        assert d[a:b] == bytes(b - a)


def test_same_input_same_bytes():
    assert make_test_tag(serial=7, name="q") == make_test_tag(serial=7, name="q")


def test_other_serial_other_uid_still_passes():
    a, b = make_test_tag(serial=1), make_test_tag(serial=0xA1B2C3D4)
    assert a[0x1D4:0x1DB] != b[0x1D4:0x1DB]
    assert all(rules(b).values())
    assert b[0x1D8:0x1DB] == bytes([0xD4, 0xC3, 0xB2]) and b[0x1D6] == 0xA1
    check_tag(b)


def test_name_utf16_be_at_0x38():
    d = make_test_tag(name="hi\u00e9")
    assert d[0x38:0x3E] == "hi\u00e9".encode("utf-16-be")
    assert d[0x3E:0x4C] == bytes(14)


def test_app_id_and_data():
    d = make_test_tag(app_id=0x4C5A0001, app_data=b"abc")
    assert d[0x2C] & 0x20 and d[0x2C] & 0x10
    assert d[0xB6:0xBA] == bytes([0x4C, 0x5A, 0x00, 0x01])
    assert d[0xDC:0xE0] == b"abc\x00"
    assert make_test_tag()[0x2C] & 0x20 == 0
    assert make_test_tag()[0xB6:0xBA] == bytes(4)


def test_dates_2000_01_01():
    d = make_test_tag()
    assert d[0x30:0x34] == b"\x00\x21\x00\x21"


def test_path_writes_same_bytes(tmp_path):
    p = tmp_path / "t.dat"
    d = make_test_tag(p, serial=3)
    assert p.read_bytes() == d


def test_state_names_and_state():
    assert STATE_NAMES[0] == "off" and STATE_NAMES[6] == "partly_mounted" and len(STATE_NAMES) == 7
    assert NfcState("found", True).tag_on is True


@pytest.mark.parametrize("n", [539, 541, 572])
def test_wrong_size_refused(n):
    with pytest.raises(ArgumentError) as e:
        check_tag(bytes(n))
    assert str(e.value) == SIZE_TEXT.format(n)


@pytest.mark.parametrize("rule", list(BREAKS))
def test_each_broken_rule_refused(rule):
    d = broken(rule)
    assert not rules(d)[rule]
    with pytest.raises(ArgumentError) as e:
        check_tag(d)
    assert str(e.value) == LAYOUT_TEXT


def test_random_bytes_refused():
    d = random.Random(1234).randbytes(540)
    with pytest.raises(ArgumentError) as e:
        check_tag(d)
    assert str(e.value) == LAYOUT_TEXT


@pytest.mark.parametrize("kw", [dict(name="x" * 11), dict(name=""), dict(app_data=bytes(0xD9), app_id=1),
                                dict(app_data=b"a"), dict(serial=-1), dict(serial=1 << 32), dict(app_id=0),
                                dict(character_id=0x10000)])
def test_bad_arguments_write_nothing(tmp_path, kw):
    p = tmp_path / "no.dat"
    with pytest.raises(ArgumentError):
        make_test_tag(p, **kw)
    assert not p.exists()


def test_max_app_data_ok():
    d = make_test_tag(app_id=1, app_data=bytes([9]) * 0xD8)
    assert d[0x1B3] == 9 and d[0x1B4] == 0
