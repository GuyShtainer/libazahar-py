"""Row U10 of phase 20: the key names, and when a frozen word is written. No emulator: an Emulator on a fake worker."""
import pytest

from libazahar.errors import ArgumentError, GuestMemoryError
from libazahar.inputs import Buttons

from test_audio import FakeClient, make_emulator

WORD = 0x00100000
LATE = 0x08000000           # a heap address the fake can unmap


class GuestClient(FakeClient):
    """Keeps every write; an address in ``unmapped`` is refused as the real worker refuses it."""

    def __init__(self):
        super().__init__()
        self.writes, self.unmapped = [], set()

    def request(self, op, args, wait, frame_before=0):
        if op in ("read", "write") and args[0] in self.unmapped:
            raise GuestMemoryError("unmapped")
        if op == "write":
            self.writes.append(args)
        return "ok", bytes(args[1]) if op == "read" else None

    def taken(self):
        writes, self.writes = self.writes, []
        return writes


def emulator(tmp_path, home=False):
    emu = make_emulator(tmp_path, GuestClient())
    emu._memory, emu._symbols, emu._home = None, {}, home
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
    emu.press("A + B")
    assert emu.keys == Buttons.A | Buttons.B
    with pytest.raises(ArgumentError, match="empty key name in 'A\\+'.*START"):
        emu.press("A+")
    with_home = emulator(tmp_path, home=True)
    with_home.press("home")
    assert with_home.keys == Buttons.HOME


def test_u10_when_a_frozen_word_is_written(tmp_path):
    emu = emulator(tmp_path)
    guest = emu._client
    guest.unmapped = {LATE}
    with pytest.raises(GuestMemoryError):
        emu.freeze(LATE, 1)
    assert emu._cutters == () and guest.taken() == []

    first = emu.freeze(WORD, 7)
    assert guest.taken() == [(WORD, b"\x07\0\0\0")]                  # at the call
    freezer, = emu._cutters
    assert freezer.next_cut(40) == 41
    freezer.before_part(40, False)                                  # a closed frame
    assert guest.taken() == [(WORD, b"\x07\0\0\0")]
    freezer.before_part(41, True)                                   # an open frame
    emu._stop, emu._open_frame = object(), 1
    emu.freeze(WORD, -1, size=2)                                    # replaces; the call writes nothing now
    assert guest.taken() == []
    emu._stop = None
    first.remove()                                                  # the replaced hook takes nothing away
    freezer.before_part(42, False)
    assert guest.taken() == [(WORD, b"\xff\xff")]

    guest.unmapped = set()
    emu.freeze(LATE, b"xyz")
    guest.unmapped = {LATE}                                         # as after a reset
    guest.taken()
    freezer.before_part(43, False)
    assert guest.taken() == [(WORD, b"\xff\xff")]
    guest.unmapped = set()
    freezer.before_part(44, False)
    assert guest.taken() == [(WORD, b"\xff\xff"), (LATE, b"xyz")]

    emu.unfreeze(WORD)
    with pytest.raises(ArgumentError, match="nothing is frozen"):
        emu.unfreeze(WORD)
    freezer.before_part(45, False)
    assert guest.taken() == [(LATE, b"xyz")]
    emu.unfreeze()
    assert emu._cutters == ()
