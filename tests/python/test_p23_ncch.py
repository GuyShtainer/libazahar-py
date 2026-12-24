"""libazahar._ncch: rows B1 (encrypted forms) and B2 (bytes out and in) of phase 23. Fast, no emulator."""
from __future__ import annotations

import pytest
from p23_files import make_cia, make_ncch, make_ncsd

from libazahar import BootError
from libazahar import _ncch

CODE = bytes(range(256)) * 16


def test_encrypted_forms_are_refused_and_plain_ones_pass(tmp_path):
    plain, locked = make_ncch(CODE), make_ncch(CODE, flags=0x01)
    cases = {
        "07.cxi": (plain, False),
        "04.cxi": (make_ncch(CODE, flags=0x04), False),
        "01.cxi": (locked, True),
        "01.3ds": (make_ncsd(locked), True),
        "plain.cia": (make_cia([plain]), False),
        "record.cia": (make_cia([plain], encrypted=[0]), True),
        "program.cia": (make_cia([locked]), True),
        "second.cia": (make_cia([plain, plain], encrypted=[1]), True),
        "other.bin": (b"3DSX" + bytes(600), False),
    }
    for name, (blob, refused) in cases.items():
        path = tmp_path / name
        path.write_bytes(blob)
        if not refused:
            _ncch.check_plain(path)
            continue
        with pytest.raises(BootError) as caught:
            _ncch.check_plain(path)
        assert type(caught.value) is BootError and _ncch.is_refusal(caught.value), name
        assert str(caught.value) == f"{path} is encrypted. libazahar runs unencrypted homebrew only."
    with pytest.raises(BootError, match="^the-users-file is encrypted"):
        _ncch.check_plain(tmp_path / "01.cxi", shown="the-users-file")
    assert not _ncch.is_refusal(BootError("other"))
