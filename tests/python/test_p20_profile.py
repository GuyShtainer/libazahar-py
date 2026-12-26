"""Row U11 of phase 20: the console name and birthday in the config file, and the thumbnail before a save."""
import struct

import pytest

from libazahar import _abi, _cfg, _paths, images
from libazahar.emulator import Emulator
from libazahar.errors import ArgumentError

from test_audio import FakeClient, make_emulator

NAME_BEFORE = "AZAHAR".encode("utf-16-le").ljust(28, b"\0")
BORN_BEFORE = b"\x0b\x07"
NAME_AT = 4 + 2 * 12
BIRTHDAY_AT = 4 + 12 + 4        # the second row's offset field: a block of 2 bytes has its data there


def config_bytes():
    table = (struct.pack("<HH", 2, 0) + struct.pack("<IIHH", 0xA0000, NAME_AT, 28, 14)
             + struct.pack("<I2s2xHH", 0xA0001, BORN_BEFORE, 2, 14))
    return table + NAME_BEFORE


class BootedClient:
    closed = False

    def close(self, graceful):
        pass

    def annotate(self, exc):
        return exc


@pytest.fixture
def boots(tmp_path, monkeypatch):
    """Open an Emulator with no worker: the first boot makes the config file; returns what each boot found in it."""
    seen = []

    def boot(self, core, options, sd_seed, state, *_links):
        config = _cfg.config_file(self.workdir)
        seen.append(config.read_bytes() if config.exists() else None)
        if seen[-1] is None:
            config.parent.mkdir(parents=True)
            config.write_bytes(config_bytes())

    monkeypatch.setattr(Emulator, "_boot", boot)
    monkeypatch.setattr(Emulator, "_new_client", lambda self: BootedClient())
    monkeypatch.setattr(_paths, "host_path", lambda: tmp_path / "host")
    monkeypatch.setattr(_paths, "mvk_path", lambda: tmp_path / "mvk")
    app = tmp_path / "a.3dsx"
    app.write_bytes(b"x")

    def open_emulator(**arguments):
        seen.clear()
        Emulator(app, tmp_path / "w", **arguments).close()
        return list(seen)
    return open_emulator


def test_a_birthday_is_patched_between_two_first_boots_and_given_back(boots, tmp_path):
    first, second = boots(birthday=(2, 29))
    assert first is None and second[BIRTHDAY_AT:BIRTHDAY_AT + 2] == b"\x02\x1d"
    assert second[:BIRTHDAY_AT] + BORN_BEFORE + second[BIRTHDAY_AT + 2:] == config_bytes()
    (later,) = boots()
    assert later == config_bytes()
    assert _cfg.config_file(tmp_path / "w").read_bytes() == config_bytes()


def test_username_is_the_keyboard_text_field(boots):
    _, by_username = boots(username="ASH")
    boots()
    (by_keyboard_text,) = boots(keyboard_text="ASH")
    assert by_username == by_keyboard_text
    assert by_username[NAME_AT:NAME_AT + 20] == _cfg.encode("ASH")


@pytest.mark.parametrize("arguments, message", [
    ({"username": "ASH", "keyboard_text": "ASH"}, "pass one of them"),
    ({"birthday": (2, 30)}, "real date"),
    ({"birthday": (2, 29), "state": "s.state"}, "state="),
])
def test_refused_before_any_boot(boots, arguments, message):
    with pytest.raises(ArgumentError, match=message):
        boots(**arguments)


class ShotClient(FakeClient):
    """test_audio's fake client with a host map that holds one known picture, and a save that answers."""

    TOP = bytes(range(256)) * 1500
    BOTTOM = bytes(range(255, -1, -1)) * 1200

    def host_map(self):
        return self

    def frame_total(self):
        return 7

    def px_frame(self):
        return 7

    def pixels(self, screen):
        return self.TOP if screen == _abi.AZH_SCREEN_TOP else self.BOTTOM

    def request(self, op, args, wait, frame_before=0):
        self.requests.append((op, args))
        return "ok", 0


def test_the_thumbnail_is_taken_before_the_save_and_holds_both_screens(tmp_path):
    client = ShotClient()
    emu = make_emulator(tmp_path, client)
    emu._sd = tmp_path / "sd"
    info = emu.save_state(tmp_path / "s.state", thumbnail=True)
    assert [op for op, _ in client.requests] == ["shot", "save_state"]
    assert info.thumbnail == tmp_path.resolve() / "s.state.png"
    width, height, rgba = images._decode_png(info.thumbnail)
    assert (width, height) == (400, 480)
    assert rgba[:400 * 240 * 4] == client.TOP
    lower = [rgba[y * 1600:(y + 1) * 1600] for y in range(240, 480)]
    assert b"".join(row[160:1440] for row in lower) == client.BOTTOM
    assert all(row[:160] == row[1440:] == b"\0\0\0\xff" * 40 for row in lower)
    assert not list(tmp_path.glob("*.tmp"))
