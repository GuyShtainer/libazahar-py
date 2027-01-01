"""Phase 61, the pad's bend and a console's input recording, without an emulator (T3 without the Emulator, T5).

The numbers are in console units. One poll apart is 1145777 of a frame's 4481136 ticks, so a read one and two polls
back lies 0.2557 and 0.5114 of the way back to the last position."""
from __future__ import annotations

import ctypes
import math
import struct
import zlib

import pytest

from libazahar import ArgumentError, Buttons, Circle, CStick, _abi, _stickrec
from libazahar._cli import parse_script
from libazahar._split import slice_inputs
from libazahar._stick import read_path
from libazahar._thumb import Thumb, bend, circle_units, circle_value, cstick_units, cstick_value
from libazahar.inputs import Held, fold, held_after


def at(x, y):
    """A Circle of ``x``, ``y`` console units."""
    return Circle(circle_value(x), circle_value(y))


def one_frame(thumb, wanted, last=None, exact=False, frame_total=0):
    """The sent state after one frame that wants ``wanted`` (an item); the frame before wanted ``last`` (units; None:
    nothing was sent yet)."""
    held = Held() if last is None else Held(circle_x=circle_value(last[0]), circle_y=circle_value(last[1]))
    records, _ = fold([(1, wanted)], 1, held)
    return bend(thumb, records, held, None if last is None else held, frame_total, 1, exact)[1]


def units(state):
    return circle_units(state.circle_x), circle_units(state.circle_y)


def test_every_unit_survives_the_core_s_rounding():
    def single(value):
        return ctypes.c_float(value).value

    for unit in range(-154, 155):                   # hid.cpp: roundf(float(v / 32767) * 154), half away from zero
        scaled = single(single(circle_value(unit) / 32767) * 154)
        assert math.copysign(math.floor(abs(scaled) + 0.5), scaled) == unit == circle_units(circle_value(unit))
    for unit in range(-156, 157):                   # ir_rst.cpp: float(v / 32767) * 156, cut
        assert int(single(single(cstick_value(unit) / 32767) * 156)) == unit == cstick_units(cstick_value(unit))
    assert (circle_value(154), circle_value(-154), cstick_value(156)) == (32767, -32767, 32767)
    assert [circle_units(v) for v in (106, 107, -107)] == [0, 1, -1]         # 0.498 is 0, 0.503 is 1
    assert [cstick_units(v) for v in (210, 211, -210)] == [0, 1, 0]          # 0.9998 is 0


@pytest.mark.parametrize("thumb, wanted, last, exact, sent", [
    # reach: (154, 154) on a circle of 100 is (70.7, 70.7), cut; a point inside stays
    (Thumb(reach=100), (154, 154), None, False, (70, 70)),
    (Thumb(reach=100), (-154, 154), None, False, (-70, 70)),
    (Thumb(reach=100), (60, -80), None, False, (60, -80)),
    # rest, and the limit of 154
    (Thumb(rest=(5, -3)), (0, 0), None, False, (5, -3)),
    (Thumb(rest=(5, -3)), (154, 0), None, False, (154, -3)),
    # the round limit comes before the rest offset
    (Thumb(rest=(10, 0), reach=100), (154, 0), None, False, (110, 0)),
    # exact: from 0 to 103 the reads are 103, 77 (76.66), 50 (50.33); 230 / 3 = 76.67, cut to 76
    (Thumb(), (103, -103), (0, 0), True, (76, -76)),
    # exact: from 154 to 0 the reads are 0, 39, 79; 118 / 3 is 39
    (Thumb(), (0, 0), (154, 0), True, (39, 0)),
    # exact off: the core averages, the thumb does not; no last position: the first frame arrives whole
    (Thumb(), (103, -103), (0, 0), False, (103, -103)),
    (Thumb(), (103, -103), None, True, (103, -103)),
    # all but jitter: 154 pulled to 140, rest to (145, -3); the frame before, wanted neutral, is (5, -3) with the rest:
    # reads 145, 109, 73 and -3, -3, -3
    (Thumb(rest=(5, -3), reach=140), (154, 0), (0, 0), True, (109, -3)),
])
def test_each_part_of_the_bend(thumb, wanted, last, exact, sent):
    assert units(one_frame(thumb, at(*wanted), last, exact)) == sent


def test_jitter_is_fixed_by_seed_frame_and_axis():
    idle = Thumb(jitter=3, seed=7)
    drawn = [units(one_frame(idle, at(0, 0), frame_total=frame)) for frame in range(6)]
    assert drawn == [(-3, -2), (2, -3), (-1, -1), (2, 1), (-2, -2), (-1, -2)]    # the same on every computer
    both = one_frame(Thumb(jitter=3, seed=7, cstick=Thumb(jitter=3, seed=7)), at(0, 0))
    assert (cstick_units(both.cstick_x), cstick_units(both.cstick_y)) != units(both)
    # all together: the hand-worked (109, -3) from above, then seed 7's draw of frame 1, which is (-1, 0)
    everything = Thumb(rest=(5, -3), jitter=1, reach=140, seed=7)
    assert units(one_frame(everything, at(154, 0), (0, 0), True)) == (108, -3)
    # the limit comes after the jitter (frame 2 draws +2 in x)
    assert units(one_frame(idle, at(154, 0), frame_total=1))[0] == 154


@pytest.mark.parametrize("thumb, asked, sent", [
    (Thumb(), 154, [114, 154, 154]), (Thumb(), 100, [74, 100, 100]), (Thumb(), 1, [0, 1, 1]),
    (Thumb(reach=140), 154, [104, 140, 140]),
])
def test_a_held_position_arrives_whole_in_the_second_frame(thumb, asked, sent):
    records, _ = fold([(1, at(asked, 0))], 3, Held())
    states, held, state = [], Held(), Held()
    for frame in range(3):                                          # one frame a batch, as a script may run them
        part = records if frame == 0 else fold([], 1, held)[0]
        _, state = bend(thumb, part, held, state, frame, 1, True)
        held = held_after(records, frame + 1, Held())
        states.append(units(state)[0])
    assert states == sent


def test_the_cstick_has_its_own_numbers_and_is_never_averaged():
    wanted = CStick(12345, -6789)
    left_alone = one_frame(Thumb(rest=(5, 5)), wanted, (0, 0), True)
    assert (left_alone.cstick_x, left_alone.cstick_y) == (12345, -6789)
    own = one_frame(Thumb(cstick=Thumb(rest=(156, 2), reach=100)), CStick(cstick_value(150), 0), (0, 0), True)
    assert (cstick_units(own.cstick_x), cstick_units(own.cstick_y)) == (156, 2)    # 100 + 156, kept within 156


THUMB = Thumb(rest=(5, -3), jitter=2, reach=140, seed=11, cstick=Thumb(jitter=1, seed=3))
INPUTS = ([(frame, at(5 * frame - 150, 150 - 4 * frame)) for frame in range(3, 40)]
          + [(8, Buttons.A), (41, CStick(20000, -20000)), (41, Buttons(0)), (50, at(0, 0))])


def run_in_parts(lengths, exact, frame_total=1000):
    """The sent state of each frame when the 60 frames are run in parts of ``lengths``, as the emulator would."""
    inputs = sorted(INPUTS, key=lambda pair: pair[0])
    held, sent, done, states = Held(), None, 0, []
    for length in lengths:
        records, _ = fold(slice_inputs(inputs, done, length), length, held)
        out, after = bend(THUMB, records, held, sent, frame_total + done, length, exact)
        base = held if sent is None else sent
        assert after == held_after(out, length, base)                  # the returned state is the last one sent
        states += [held_after(out, frame, base) for frame in range(1, length + 1)]
        held, sent, done = held_after(records, length, held), after, done + length
    return states


def test_a_cut_run_equals_a_whole_one():
    whole = run_in_parts([60], True)
    assert run_in_parts([1] * 60, True) == whole
    assert run_in_parts([7, 1, 23, 29], True) == whole
    assert run_in_parts([60], True, frame_total=1001) != whole          # another frame number, another draw
    assert whole[7].buttons == Buttons.A and whole[40].buttons == 0     # everything else passes through


def test_only_changes_come_out_and_no_thumb_changes_nothing(monkeypatch):
    records, _ = fold([(2, Buttons.B)], 5, Held())
    out, sent = bend(Thumb(rest=(5, 0)), records, Held(), None, 0, 5, True)
    assert [out[start] for start in range(0, len(out), 15)] == [1, 2] and units(sent) == (5, 0)
    wanted = held_after(records, 5, Held())                        # B is still wanted on the next run
    assert len(bend(Thumb(rest=(5, 0)), fold([], 5, wanted)[0], wanted, sent, 5, 5, True)[0]) == 0
    same, none = bend(None, records, Held(), None, 0, 5, True)
    assert same is records and none is None
    monkeypatch.setattr(_abi, "AZH_MAX_INPUTS", 3)
    with pytest.raises(ArgumentError, match="more than 3 frames of this run"):
        bend(Thumb(jitter=5), records, Held(), None, 0, 20, False)


def test_a_bad_field_is_named_and_the_user_s_file_is_read(tmp_path):
    for field, value in (("rest", (1,)), ("rest", (0, 157)), ("jitter", -1), ("reach", 0), ("seed", 1.5),
                         ("cstick", Thumb(cstick=Thumb()))):
        with pytest.raises(ArgumentError, match=f"Thumb: {field} must"):
            Thumb(**{field: value})
    pads = tmp_path / "pads.ini"
    pads.write_text("[made-up]\nrest = 5, -3   # x y\njitter = 1\nreach = 140\nseed = 7\ncstick = right\n"
                    "[right]\njitter = 2\n[typo]\nrset = 1 1\n[word]\njitter = a\n[far]\nreach = 900\n"
                    "[loop]\ncstick = loop\n", encoding="utf-8")
    assert Thumb.read(pads, "made-up") == Thumb(rest=(5, -3), jitter=1, reach=140, seed=7, cstick=Thumb(jitter=2))
    for name, message in (("none", r"no \[none\]"), ("typo", "unknown line 'rset'"), ("word", "jitter must be a whole"),
                          ("far", r"\[far\]: Thumb: reach"), ("loop", "cannot name a cstick")):
        with pytest.raises(ArgumentError, match=f"pads.ini.*{message}"):
            Thumb.read(pads, name)
    with pytest.raises(ArgumentError, match="cannot read the pad file .*absent.ini"):
        Thumb.read(tmp_path / "absent.ini", "made-up")
    with pytest.raises(ArgumentError, match="cannot read the pad file"):
        Thumb.read(str(pads) + "\0", "made-up")
    pads.write_bytes(b"#" * 70000)
    with pytest.raises(ArgumentError, match="^pad file .*pads.ini: more than 65536 bytes"):
        Thumb.read(pads, "made-up")


# ---- T5: the console's recording ----
def recording(entries, magic=b"MCPT", version=1, count=None):
    """A recording of Circle Pad entries (x, y), built from the format."""
    body = b"".join(struct.pack("<IHHhhI", 1, 7, 9, x, y, 0) for x, y in entries)
    return struct.pack("<4sIII", magic, version, len(entries) if count is None else count, zlib.crc32(body)) + body


def test_a_recording_becomes_a_path_file_or_an_input_script(tmp_path, capsys):
    rec, out = tmp_path / "rec.bin", tmp_path / "out.txt"
    rec.write_bytes(recording([(0, 0), (77, -154), (160, -300), (0, 0)]))
    note = ("# From a console's input recording (Circle Pad only). Play it with exact inputs and without a Thumb:\n"
            "# it already holds a real pad's faults.\n")
    half, full = circle_value(77), 32767

    assert _stickrec.main([str(rec), "--out", str(out), "--every", "2"]) == 0
    rows = [(0, 0), (half, -full), (full, -full), (0, 0)]
    assert out.read_text() == note + "".join(f"{x} {y}\n" * 2 for x, y in rows)
    assert read_path(out) == [row for row in rows for _ in range(2)]
    assert capsys.readouterr().out == f"{out}: 8 frames from 4 entries\nvalues beyond 154 set to 154: 2\n"

    rec.write_bytes(recording([(77, 0), (77, 0), (0, 5)]))
    assert _stickrec.main([str(rec), "--out", str(out), "--every", "2", "--to", "inputs"]) == 0
    assert out.read_text() == (note + "# 6 frames; run at least one more.\n"
                               f"1 0 0 0 0 {half} 0\n5 0 0 0 0 0 {circle_value(5)}\n7 0 0 0 0 0 0\n")
    assert [pair for pair in parse_script(out) if isinstance(pair[1], Circle)] \
        == [(1, Circle(half, 0)), (5, Circle(0, circle_value(5))), (7, Circle(0, 0))]


def test_each_fault_of_a_recording_is_refused(tmp_path, capsys):
    rec, out = tmp_path / "rec.bin", tmp_path / "out.txt"
    good = recording([(1, 2), (3, 4)])
    for data, message in ((good[:10], "too short"), (recording([(1, 2)], magic=b"MCPS"), "wrong magic b'MCPS'"),
                          (recording([(1, 2)], version=2), "version 2 is not known"),
                          (recording([], count=0), "0 frames"), (recording([(1, 2)], count=36001), "36001 frames"),
                          (good[:-1], "wrong length"), (good + b"\0", "wrong length"),
                          (good[:-12] + b"\x09" + good[-11:], "CRC-32")):
        rec.write_bytes(data)
        assert _stickrec.main([str(rec), "--out", str(out)]) == 2
        err = capsys.readouterr().err
        assert message in err and str(rec) in err and not out.exists(), err
    rec.write_bytes(good)
    assert _stickrec.main([str(rec), "--out", str(rec)]) == 2 and rec.read_bytes() == good
    assert _stickrec.main([str(rec), "--out", str(out), "--every", "18001"]) == 2
    assert "36002 frames" in capsys.readouterr().err and not out.exists()
    assert _stickrec.main([str(tmp_path / "absent"), "--out", str(out)]) == 2
    assert "cannot read the recording" in capsys.readouterr().err
