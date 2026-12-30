"""Phase 60, row A1: ``screens(out=)`` fills the caller's two buffers, and refuses a wrong pair before any shot is
taken. A fake client and a map with a known pattern; no emulator."""
from __future__ import annotations

from typing import Any, List, Tuple

import pytest

from libazahar import ArgumentError, Emulator

TOP, BOTTOM = 400 * 240 * 4, 320 * 240 * 4


class FakeMap:
    """A host map whose pixels carry a pattern; ``new_picture`` changes them as the next shot would."""

    def __init__(self) -> None:
        self.data = bytearray(i % 251 for i in range(TOP + BOTTOM))

    def new_picture(self) -> None:
        self.data[:] = bytes(len(self.data))

    def px_frame(self) -> int:
        return 7

    def frame_total(self) -> int:
        return 7

    def pixels(self, screen: int) -> memoryview:
        view = memoryview(self.data).toreadonly()
        return view[:TOP] if screen == 1 else view[TOP:]


class FakeClient:
    closed = False

    def __init__(self) -> None:
        self.requests: List[str] = []
        self.map = FakeMap()

    def request(self, op: str, args: Any, wait: Any) -> Tuple[str, Any]:
        self.requests.append(op)
        return "ok", None

    def host_map(self) -> FakeMap:
        return self.map

    def annotate(self, exc: BaseException) -> BaseException:
        return exc


def fake_emulator() -> Tuple[Emulator, FakeClient]:
    emu = Emulator.__new__(Emulator)
    emu._client = client = FakeClient()
    emu.timeout = 1.0
    return emu, client


def pattern() -> Tuple[bytes, bytes]:
    whole = bytes(i % 251 for i in range(TOP + BOTTOM))
    return whole[:TOP], whole[TOP:]


def check_filled(top: Any, bottom: Any) -> None:
    emu, client = fake_emulator()
    got = emu.screens(out=(top, bottom))
    assert isinstance(got, tuple) and got[0] is top and got[1] is bottom
    client.map.new_picture()                            # a later shot changes the map, not the caller's buffers
    assert (bytes(top), bytes(bottom)) == pattern()


def test_a1_bytearrays_and_memoryviews_are_filled_and_stay() -> None:
    check_filled(bytearray(TOP), bytearray(BOTTOM))
    check_filled(memoryview(bytearray(TOP)), memoryview(bytearray(BOTTOM)))


def test_a1_numpy_arrays_are_filled_and_stay() -> None:
    np = pytest.importorskip("numpy")
    check_filled(np.zeros((240, 400, 4), np.uint8), np.zeros((240, 320, 4), np.uint8))


def refused(out: Any, *words: str) -> None:
    emu, client = fake_emulator()
    with pytest.raises(ArgumentError) as caught:
        emu.screens(out=out)
    assert all(word in str(caught.value) for word in words), str(caught.value)
    assert client.requests == []


def test_a1_a_wrong_pair_is_refused_before_the_shot() -> None:
    good_top, good_bottom = bytearray(TOP), bytearray(BOTTOM)
    refused((bytes(TOP), good_bottom), "top", str(TOP))                         # read-only
    refused((good_top, bytearray(BOTTOM - 1)), "bottom", str(BOTTOM))           # one byte short
    refused((memoryview(bytearray(2 * TOP))[::2], good_bottom), "top", str(TOP))       # right size, gaps
    refused((good_top, object()), "bottom", str(BOTTOM))
    refused(good_top, "pair")
    refused((good_top,), "pair")
    assert good_top == bytearray(TOP) and good_bottom == bytearray(BOTTOM)


def test_a1_every_second_row_of_a_larger_array_is_refused() -> None:
    np = pytest.importorskip("numpy")
    rows = np.zeros((480, 400, 4), np.uint8)[::2]
    assert rows.nbytes == TOP
    refused((rows, bytearray(BOTTOM)), "top", str(TOP))
