"""Row U10 of phase 20: the key names. No emulator: an Emulator on a fake worker."""
import pytest

from libazahar.errors import ArgumentError
from libazahar.inputs import Buttons

from test_audio import FakeClient, make_emulator

class KeyClient(FakeClient):
    """Takes set_input."""

    def request(self, op, args, wait, frame_before=0):
        return "ok", None


def emulator(tmp_path, home=False):
    emu = make_emulator(tmp_path, KeyClient())
    emu._home = home
    return emu


def test_u10_key_names_and_the_held_mask(tmp_path):
    emu = emulator(tmp_path)
    emu.press("a+Up", Buttons.L)
    assert emu.keys == Buttons.A | Buttons.UP | Buttons.L
    emu.release("A")
    assert emu.keys == Buttons.UP | Buttons.L
    emu.release()
    assert emu.keys == 0
    for bad, text in (((), "press.*START"), (("A+Q",), "unknown key 'Q'.*START"), (("HOME",), "home=True")):
        with pytest.raises(ArgumentError, match=text):
            emu.press(*bad)
    assert emu.keys == 0
    with_home = emulator(tmp_path, home=True)
    with_home.press("home")
    assert with_home.keys == Buttons.HOME
