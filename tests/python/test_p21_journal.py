"""Rewind's journal and ring (docs/plans/phase-21.md rows U1 and U2). Pure: no emulator, no file."""
from __future__ import annotations

from array import array
from pathlib import Path

from libazahar._journal import ENTRY_BYTES, POKE_BYTES, Journal, Point, Poke, Ring, Run, pieces
from libazahar._split import Part
from libazahar.inputs import Buttons, Circle, CStick, Held, Motion, Touch, fold, held_after


def _part(first, frames, held=Held(), records=(), events=(), frame_open=0, exact=False):
    """A part as sent: ``records`` are (frame in the part, Held)."""
    data = array("i", [value for frame, state in records for value in state.as_record(frame)]).tobytes()
    return Part(first, frames, frame_open, held, data, tuple(events), exact)


def test_the_journal_gives_back_what_was_sent():
    a = Held(buttons=int(Buttons.A))
    touched = Held(buttons=a.buttons, touch_x=10, touch_y=20, touch_down=1)
    lifted = Held(buttons=a.buttons, touch_x=10, touch_y=20, gyro_x=7)
    circled = Held(buttons=a.buttons, touch_x=10, touch_y=20, gyro_x=7, circle_x=5, circle_y=-5)
    final = Held(buttons=a.buttons, touch_x=10, touch_y=20, gyro_x=7, circle_x=5, circle_y=-5, cstick_x=100)
    never = Held(buttons=int(Buttons.B))
    picture = bytes(24)

    journal = Journal(100)
    journal.add_poke(100, "nfc_remove", ())                        # made on the point's own frame
    journal.add_part(_part(101, 5, records=[(2, a), (3, touched), (4, lifted)],
                           events=[(3, 1, 0, 4, 2, picture), (3, 1, 1, 4, 2, picture)]))
    # stopped after 4 frames: the record of its frame 7 never ran
    journal.add_part(_part(106, 4, lifted, records=[(2, circled), (7, never)], exact=True))
    journal.add_poke(109, "write", (0x1000, b"\x01\x02"))
    # frame 113 is left open: its record is not taken, its event is, and an event after it is not
    journal.add_part(_part(110, 3, circled, records=[(2, final), (4, never)], frame_open=1, exact=True,
                           events=[(4, 2, 0, 0, 0, b"tag"), (5, 3, 0, 0, 0, None)]))

    assert journal.end == 112
    assert [frame for frame, _ in journal.inputs] == [101, 102, 103, 104, 107, 111]
    assert journal.pokes[-1] == (112, "nfc_place", (b"tag",))
    # 6 entries; 5 pokes; the one picture, the write's 2 bytes and the tag's 3
    assert journal.bytes == 6 * ENTRY_BYTES + 5 * POKE_BYTES + 24 + 2 + 3

    held = never                                                   # what the emulator holds after the load
    frame, seen, timeline = journal.frame, {}, []
    for piece in pieces(journal, 112, held):
        if isinstance(piece, Poke):
            timeline.append((frame, piece.op, piece.args))
            continue
        records, after = fold(piece.inputs, piece.frames, held, True)
        for number in range(1, piece.frames + 1):
            seen[frame + number] = held_after(records, number, held)
        timeline.append((frame + 1, frame + piece.frames, piece.exact))
        frame, held = frame + piece.frames, after

    expected = [Held(), a, touched, lifted, lifted, lifted, circled, circled, circled, circled, final, final]
    assert seen == dict(zip(range(101, 113), expected))
    assert timeline == [
        (100, "nfc_remove", ()),
        (101, 102, False),
        (102, "camera", (0, picture, 4, 2)),
        (102, "camera", (1, picture, 4, 2)),
        (103, 105, False),                                         # cut where exact_inputs changes
        (106, 109, True),
        (109, "write", (0x1000, b"\x01\x02")),
        (110, 112, True),
    ]

    long = Journal(0)
    long.add_part(_part(1, 100_001))
    assert pieces(long, 100_001, Held()) == [Run(100_000, [], False), Run(1, [], False)]


def _buttons(mask):
    return Held(buttons=mask)


def _point(frame, picture):
    return Point(Path(f"point-{frame}"), frame, 1000, 9000, {0: (picture, 4, 2), 1: (picture, 4, 2)}, Journal(frame))


def _paths(*frames):
    return [Path(f"point-{frame}") for frame in frames]


def _all_of(held_buttons):
    """What recorded() gives for frame 1: all five kinds."""
    return [(1, item) for item in (Buttons(held_buttons), Touch(0, 0), Touch.up, Circle(0, 0), CStick(0, 0), Motion())]


def test_the_ring_knows_what_it_reaches():
    picture = bytes(500)
    ring = Ring()
    assert ring.range(7) == (7, 7) and ring.recorded() == [] and ring.find(1) is None

    # regular points, 10 frames each; buttons 1, from frame 12 on 2
    ring.add_point(_point(0, picture))
    assert ring.recorded() == []
    ring.points[0].journal.add_part(_part(1, 1, _buttons(1)))
    assert ring.recorded() == []                                   # the stretch ends at the oldest reachable frame
    ring.points[0].journal.add_part(_part(2, 9, _buttons(1)))
    ring.add_point(_point(10, picture))
    ring.points[1].journal.add_part(_part(11, 10, _buttons(1), records=[(2, _buttons(2))]))
    for frame in (20, 30):
        ring.add_point(_point(frame, picture))
        ring.points[-1].journal.add_part(_part(frame + 1, 10, _buttons(2)))
    assert ring.range(40) == (1, 40)
    assert [ring.find(target) and ring.find(target).frame for target in (0, 1, 10, 11, 40, 41)] == [
        None, 0, 0, 10, 30, None]
    assert ring.recorded() == _all_of(1) + [(11, Buttons(2))]      # frame 1 of the list is frame 2; 12 is its 11

    # a break inside the newest journal, then a hole up to the next point
    ring.break_at(35)
    ring.points[-1].journal.add_part(_part(41, 10, _buttons(2)))
    ring.break_at(48)                                              # broken already: the first break stays
    assert ring.recorded() == [] and ring.find(35).frame == 30 and ring.find(36) is None
    ring.add_point(_point(50, picture))
    ring.points[-1].journal.add_part(_part(51, 10, _buttons(1), records=[(2, _buttons(2)), (5, _buttons(4))]))
    assert ring.find(50) is None and ring.find(51).frame == 50
    assert ring.nearest(38) == ring.nearest(50) == (35, 51)
    assert ring.nearest(0) == (None, 1) and ring.nearest(99) == (60, None)
    assert ring.range(60) == (1, 60)
    assert ring.recorded() == _all_of(2) + [(4, Buttons(4))]       # only what is behind the hole, from frame 52
    assert ring.recorded_from() == 52                              # not range()'s first frame

    # both limits: 5 points of 1000, their journals, and the one picture counted once
    total = 5 * 1000 + sum(point.journal.bytes for point in ring.points) + 500
    assert ring.evict(5, total) == []
    assert ring.evict(4, total) == _paths(0)
    total -= 1000 + ENTRY_BYTES
    assert ring.evict(4, total) == []
    assert ring.evict(4, total - 1) == _paths(10)
    assert ring.range(60) == (21, 60)

    # back to 33 and on again: the later point goes, the journal is cut and whole again
    journal = ring.points[1].journal                               # the point at 30
    journal.add_poke(32, "write", (0, b"ab"))
    journal.add_poke(33, "write", (0, b"cd"))                      # made once 33 had ended
    assert ring.cut_after(33) == _paths(50)
    assert (journal.end, journal.broken_at) == (33, None)
    assert journal.pokes == [(32, "write", (0, b"ab"))] and journal.bytes == ENTRY_BYTES + POKE_BYTES + 2
    journal.add_part(_part(34, 6, _buttons(8)))
    assert ring.find(39).frame == 30 and ring.range(39) == (21, 39)
    assert ring.recorded() == _all_of(2) + [(13, Buttons(8))]      # one stretch again, from frame 22
    assert ring.cut_after(30) == _paths(30) and ring.points[-1].journal.end == 30

    # over both limits the newest stays; a load by the script drops all
    ring.add_point(_point(30, picture))
    assert ring.evict(1, 0) == _paths(20) and ring.evict(1, 0) == []
    assert ring.clear() == _paths(30)
    assert ring.points == [] and ring.range(30) == (30, 30) and ring.recorded() == []
