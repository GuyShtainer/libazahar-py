"""T6 of phase 61: the number for smooth motion, on pictures made here (no core, no emulator).

A made-up world of random green blocks; a picture is a window on it, so every shift is known.
"""
import argparse
import json
import random
import struct
import zlib

import pytest

from libazahar import _abi, _smooth, _smooth_cli, _split
from libazahar._apng import FPS_DEN, FPS_NUM, ApngReader, ApngWriter
from libazahar._record import record
from libazahar.emulator import Emulator
from libazahar.errors import ArgumentError

W, H = 400, 240
BOX = (0, 40, 400, 160)
ROWS = (slice(0, 93), slice(93, 146), slice(146, 240))     # the three tile rows of BOX (and what is above and below)
_random = random.Random(61)
_BLOCKS = [[_random.randrange(20, 230) for _ in range(300)] for _ in range(130)]
WORLD = [b"".join(bytes((value,)) * 6 for value in row) for row in _BLOCKS for _ in range(6)]   # 780 lines of 1800


def rgba(green):
    out = bytearray(b"\x00\x00\x00\xff" * (W * H))
    out[1::4] = green
    return bytes(out)


def picture(x=0, y=0, rows=None, patches=()):
    """The world moved right by ``x`` and down by ``y``; ``rows``: its own x for each of the three tile rows.
    ``patches``: (left, top, width, height, seed) rectangles drawn over it, still on the screen."""
    offsets = [x] * H
    if rows is not None:
        for band, own in zip(ROWS, rows):
            offsets[band] = [own] * len(range(H)[band])
    green = bytearray()
    for line in range(H):
        start = 700 - offsets[line]
        green += WORLD[200 - y + line][start:start + W]
    for left, top, width, height, seed in patches:
        noise = random.Random(seed)
        for line in range(top, top + height):
            green[line * W + left:line * W + left + width] = bytes(noise.randrange(20, 230) for _ in range(width))
    return rgba(green)


def analyse(pictures, box=BOX, small=None):
    analysis = _smooth.Analysis(box, small)
    for frame, shown in enumerate(pictures, 1):
        analysis.feed(frame, shown)
    return analysis.result


def walk(steps, **kw):
    """Pictures of positions along x."""
    return [picture(x, **kw) for x in steps]


def test_three_steady_speeds_are_no_jump():
    """Far, middle and near ground at 2, 4 and 6: every tile keeps its own speed."""
    result = analyse([picture(rows=(2 * k, 4 * k, 6 * k)) for k in range(12)])
    assert result.jump == 0 and result.untold == {} and result.holds == {1: 10}
    assert result.mean == pytest.approx(4.0)
    assert str(result.check(limit=0.5, holds=0)) == "pass"
    assert str(result.check(limit=0.5)) == "pass; held 1 to 1 frames"


def test_thirty_pictures_with_an_animated_tile_are_held_two():
    shown = [picture(4 * (frame // 2), patches=[(10, 50, 60, 30, frame)]) for frame in range(30)]
    result = analyse(shown)
    assert result.holds == {2: 13} and result.jump == 0 and result.mean == pytest.approx(2.0)
    assert result.check(limit=1.0, holds=0).answer == "pass"


CUT_16 = "another scene, or a step too large to tell (at most 15 pixels here)"
OWN = "not judged at a load, a reset or unseen frames ({}, first at frame {})"


def test_one_cut_that_is_not_our_own_is_cannot_tell_and_a_told_jump_still_fails():
    """B1: an 18 pixel step in an even walk may be the worst jerk of all."""
    stepped = analyse(walk([4 * k + (14 if k >= 30 else 0) - 500 for k in range(60)]))
    assert stepped.untold == {"cut": 1} and stepped.jump == 0
    assert stepped.check(limit=1.0, holds=0) == ("cannot tell", (f"frame 31: {CUT_16}: raise max_shift",))
    also = analyse(walk([4 * k + (14 if k >= 30 else 0) + (6 if k >= 45 else 0) - 500 for k in range(60)]))
    assert also.check(limit=1.0).answer == "fail"

    # one row of another reason is let through, and named
    where = [(4 * k, 4 * k, 4 * k) for k in range(30)]
    where[15] = (4 * 14, 4 * 15, 4 * 15)                       # the top third stands for one picture
    named = analyse([picture(rows=rows) for rows in where])
    assert named.untold == {"layers": 1} and "no number for: layers 1" in named.check(limit=20).reasons
    assert named.check(limit=20).answer == "pass"


@pytest.mark.parametrize("name", ["far ground", "half", "still tile"])
def test_a_jerk_of_most_of_the_box_is_not_hidden_by_the_tiles_that_are_told(name):
    """Tiles that lost the picture have no number: the few others must not speak for them, nor say it is held."""
    def film(jerk):
        shown = []
        for k in range(24):
            near = 4 * k + (jerk if k >= 12 else 0) - 200
            if name == "far ground":                            # 4 far tiles even at 3, 8 near ones jerk
                shown.append(picture(rows=(3 * k - 200, near, near)))
            elif name == "still tile":                          # 1.5 pixels a frame would pass as held 1 to 2
                near = 3 * k // 2 + (jerk if k >= 12 else 0) - 200
                shown.append(picture(near, patches=[(0, 40, 100, 53, 7)]))
            else:                                               # 6 of 12: the left half stays even
                far, moved = picture(3 * k - 200), bytearray(picture(near))
                for line in range(H):
                    moved[line * W * 4:line * W * 4 + W * 2] = far[line * W * 4:line * W * 4 + W * 2]
                shown.append(bytes(moved))
        return analyse(shown)

    jerked = film(30)
    assert jerked.untold == {"cut": 1}
    assert jerked.check(limit=1.0).answer == "cannot tell"
    assert jerked.check(limit=1.0).reasons[0].startswith("frame 13: another scene, or a step too large to tell")
    even = film(0)
    assert even.untold == {} and even.check(limit=1.0).answer == "pass"


def test_nothing_moved_is_cannot_tell():
    """S1: a still picture that shimmers or fades gives rows, all of them with no shift."""
    green = picture()[1::4]
    noise = random.Random(3)
    shimmer = [rgba(bytes(value + noise.randrange(-3, 4) if 30 < value < 220 else value for value in green))
               for _ in range(6)]
    fade = [rgba(bytes(value * (50 - k) // 50 for value in green)) for k in range(6)]
    for shown in (shimmer, fade):
        result = analyse(shown)
        assert result.jump == 0 and result.mean == 0
        assert result.check(limit=1.0).answer == "cannot tell" and result.check(limit=1.0).reasons[0] == "nothing moved"


def test_the_small_box_says_none_at_a_worse_fit_than_a_tile_does():
    """S5: most of the small box's lines moved 3, the top 8 of 48 are something else: a doubtful fit."""
    hero = (180, 100, 40, 48)
    shown = []
    for k in (0, 1):
        data = bytearray(picture(3 * k))
        other = picture(-300 - 90 * k, y=100)
        for line in range(100, 108):
            a, b = (line * W + 180) * 4, (line * W + 220) * 4
            data[a:b] = other[a:b]
        shown.append(bytes(data))
    row = analyse(shown, small=hero).rows[0]
    assert row.dx == 3.0 and row.small_dx is None
    old = [_smooth._Tile(180, 100, 220, 148, None).profiles(p[1::4])[0] for p in shown]
    assert _smooth._match_axis(*old, 16)[0] is not None and _smooth.SMALL_CUT_LIMIT == 0.2


def test_a_jump_a_stop_and_a_late_picture_and_both_limits():
    jumped = analyse(walk([2 * k + (6 if k >= 8 else 0) for k in range(14)]))
    assert (jumped.jump, jumped.jump_frame) == (6.0, 9)        # picture 9 is the first six pixels further
    assert jumped.check(limit=6.0).answer == "pass" and jumped.check(limit=5.9).answer == "fail"
    assert "at frame 9" in str(jumped.check(limit=5.9))

    stopped = analyse(walk([4 * min(k, 6) + 4 * max(k - 12, 0) for k in range(20)]))
    assert stopped.holds[7] == 1 and stopped.check(limit=1.0).answer == "fail"

    # frame 8 shows frame 7's picture again and frame 9 has caught up: no speed changed, only the holds tell
    late = analyse(walk([4 * (k - 1 if k == 8 else k) for k in range(16)]))
    assert late.jump == 0 and late.holds == {1: 12, 2: 1}
    assert str(late.check(limit=1.0)) == "pass; held 1 to 2 frames"
    assert late.check(limit=1.0, holds=1).answer == "pass"
    assert late.check(limit=1.0, holds=0) == ("fail", ("holds of 1 to 2 frames differ by more than 0",))


def test_a_rest_is_neither_a_jump_nor_a_hold():
    where = [4 * k for k in range(8)] + [28] * 25 + [28 + 8 * k for k in range(1, 8)]
    result = analyse(walk(where))
    assert [row.held for row in result.rows if row.rested] == [26]
    assert result.jump == 0 and result.holds == {1: 12}
    frame = next(row.frame for row in result.rows if row.rested)
    named = f"rested 1 time, before frame {frame}"              # S2: every answer names the rests
    assert result.check(limit=0.5, holds=0) == ("pass", (named,))
    assert result.check(limit=0.5).reasons == ("held 1 to 1 frames", named)
    jumped = result._replace(rows=tuple(row._replace(jump=9.0) for row in result.rows))
    assert jumped.check(limit=0.5).answer == "fail" and jumped.check(limit=0.5).reasons[-1] == named


def test_a_load_a_gap_another_scene_and_a_long_shift_are_cuts():
    analysis = _smooth.Analysis(BOX)
    for frame in range(1, 13):
        analysis.feed(frame, picture(3 * frame))
    analysis.changed()                                          # a load: frame numbers come again
    for frame in range(5, 17):
        analysis.feed(frame, picture(-200 + 3 * frame))
    analysis.feed(40, picture(-100))                            # frames ran that we did not see
    for frame in range(41, 52):
        analysis.feed(frame, picture(-100 + 3 * (frame - 40)))
    for frame in range(52, 63):
        analysis.feed(frame, picture(100 + 3 * (frame - 52), y=60))      # another scene
    for frame in range(63, 74):
        analysis.feed(frame, picture(160 + 3 * (frame - 63), y=60))      # 30 pixels at once: over max_shift
    result = analysis.result
    assert [row.frame for row in result.rows if row.why == "cut"] == [5, 40, 52, 63]
    assert all(row.jump is None and row.dx is None for row in result.rows if row.why == "cut")
    assert result.jump == 0 and result.untold == {"cut": 4}
    assert result.check(limit=0.5) == ("cannot tell", (f"frame 52: {CUT_16} (2 such rows): raise max_shift",
                                                       "held 1 to 1 frames", OWN.format(2, 5)))
    assert analyse(walk([3, 6])).check(limit=1.0).answer == "cannot tell"


def test_a_cut_of_our_own_load_does_not_count_and_one_in_the_pictures_does():
    """Nine rows, one of them a cut: over one in ten, unless a load made it."""
    def film(load):
        analysis = _smooth.Analysis(BOX)
        for frame in range(1, 6):
            analysis.feed(frame, picture(3 * frame))
        if load:
            analysis.changed()
        for frame in range(6, 11):
            analysis.feed(frame, picture(-200 + 3 * frame, y=60))       # another scene
        return analysis.result

    loaded, seen = film(True), film(False)
    assert loaded.untold == seen.untold == {"cut": 1} and len(loaded.rows) == len(seen.rows) == 9
    assert loaded.check(limit=0.5) == ("pass", ("held 1 to 1 frames", OWN.format(1, 6)))
    assert seen.check(limit=0.5).answer == "cannot tell" and "frame 6: another scene" in str(seen.check(limit=0.5))


def test_a_cut_of_frames_that_ran_unseen_does_not_count():
    """A rewind point or a save runs frames we do not see: our own doing too. With no told row left: cannot tell."""
    analysis = _smooth.Analysis(BOX)
    for frame in range(1, 6):
        analysis.feed(frame, picture(3 * frame))
    for frame in range(9, 14):                                  # three frames ran unseen
        analysis.feed(frame, picture(-200 + 3 * frame, y=60))
    result = analysis.result
    assert result.untold == {"cut": 1} and len(result.rows) == 9
    assert result.check(limit=0.5) == ("pass", ("held 1 to 1 frames", OWN.format(1, 9)))

    only_cuts = _smooth.Analysis(BOX)
    for frame in range(1, 40, 2):
        only_cuts.feed(frame, picture(3 * frame))
    assert only_cuts.result.untold == {"cut": 19} and only_cuts.result.check(limit=9).answer == "cannot tell"


def test_a_still_bar_in_the_box_is_no_jump():
    bar = bytes(x // 5 * 67 % 200 + 20 for x in range(W)) * 20
    shown = []
    for k in range(12):
        data = bytearray(picture(4 * k))
        data[40 * W * 4 + 1:60 * W * 4:4] = bar
        shown.append(bytes(data))
    result = analyse(shown)
    assert result.jump is not None and result.jump <= 0.5 and result.mean == pytest.approx(4.0, abs=0.25)


def test_flat_repeats_and_layers_have_no_number():
    flat = analyse([rgba(bytes((shade,)) * (W * H)) for shade in (40, 90, 140)])
    assert flat.untold == {"flat": 2} and all(row.dx is None and row.speed is None for row in flat.rows)
    why = "2 of 2 rows have no number, most are flat: put the box on something with a pattern"
    assert flat.check(limit=1.0).reasons[0] == why               # S9: the reason, and what to do

    stripes = [rgba(bytes(200 if (x - 2 * k) % 8 < 4 else 30 for x in range(W)) * H) for k in range(4)]
    assert set(analyse(stripes).untold) == {"repeats"}

    layers = analyse([picture(rows=(0, 4 * k, 4 * k)) for k in range(6)])
    assert layers.untold == {"layers": len(layers.rows)} and layers.jump is None
    assert layers.rows[1].groups == ((4, (0.0, 0.0)), (8, (4.0, 0.0)))
    assert layers.check(limit=1.0).answer == "cannot tell"
    assert "most are layers: choose a smaller box" in str(layers.check(limit=1.0))
    far = walk([20 * k - 200 for k in range(6)])                # every step is over the search
    assert "raise max_shift" in str(analyse(far).check(limit=1.0))
    wide = _smooth.Analysis(BOX, max_shift=32)
    small = _smooth.Analysis((0, 40, 64, 48))
    for frame, shown in enumerate(walk([40 * k - 200 for k in range(6)]), 1):
        wide.feed(frame, shown)
        small.feed(frame, shown)
    assert "31 pixels sideways or 25 up and down here) (5 such rows): use a larger box" in str(wide.result.check(1.0))
    assert "at most 7 pixels here" in str(small.result.check(limit=1.0))
    assert "use a larger box" in str(small.result.check(limit=1.0))
    big = _smooth.Analysis((0, 0, 400, 240), max_shift=32)
    for frame, shown in enumerate(walk([40 * k - 200 for k in range(6)]), 1):
        big.feed(frame, shown)
    assert "at most 31 pixels here) (5 such rows): judge one scene at a time" in str(big.result.check(limit=1.0))


def test_something_passing_is_outvoted_and_the_small_box_has_its_own_shift():
    passer = []
    for k in range(10):
        data = bytearray(picture(3 * k))
        other = picture(-300 - 5 * k, y=100)
        for line in range(60, 110):
            a = (line * W + 20 + 12 * k) * 4
            data[a:a + 200] = other[a:a + 200]
        passer.append(bytes(data))
    result = analyse(passer)
    assert result.jump == 0 and result.mean == pytest.approx(3.0) and result.untold == {}

    hero = (180, 100, 40, 40)
    standing = analyse([picture(4 * k, patches=[(*hero, 7)]) for k in range(6)], small=hero)
    assert [(row.dx, row.small_dx, row.small_dy) for row in standing.rows] == [(4.0, 0.0, 0.0)] * 5
    assert standing.jump == 0


def test_what_is_refused():
    for bad in ((0, 40, 400), (0, 100, 400, 160), (-1, 0, 100, 100), (0, 0, 31, 100), (0, 0.5, 100, 100), None):
        with pytest.raises(ArgumentError, match="box"):
            _smooth.Analysis(bad)
    for small in ((0, 0, 4, 40), (390, 0, 20, 20)):
        with pytest.raises(ArgumentError, match="small"):
            _smooth.Analysis(BOX, small)
    for shift in (0, 33, 1.5, True):
        with pytest.raises(ArgumentError, match="max_shift"):
            _smooth.Analysis(BOX, max_shift=shift)
    empty = _smooth.Result(())
    for limit, holds in ((float("nan"), None), (-1, None), (True, None), (1.0, -1), (1.0, 0.5)):
        with pytest.raises(ArgumentError):
            empty.check(limit, holds)
    with pytest.raises(ArgumentError, match="384000"):
        _smooth.Analysis(BOX).feed(1, bytes(100))


# ---- the recording ----
def film(path, pictures, every=1, size=(W, H)):
    writer = ApngWriter(path, *size, every=every)
    for shown in pictures:
        writer.add(shown + bytes(size[0] * size[1] * 4 - len(shown)), every or 1)
    writer.close()
    return path


def smooth_cli(*argv):
    parser = argparse.ArgumentParser()
    _smooth_cli.add_parser(parser.add_subparsers())
    return _smooth_cli.command_smooth(parser.parse_args(["smooth", *map(str, argv)]))


def test_a_recording_gives_the_live_rows_and_the_command_judges_it(tmp_path, capsys):
    shown = walk([2 * k + (6 if k >= 6 else 0) for k in range(10) for _ in range(2)])
    live = analyse(shown)
    path = film(tmp_path / "both.png", shown, size=(W, 2 * H))
    read = _smooth.analyse_file(path, BOX)
    assert read.rows == live.rows and read.jump == 3.0 and read.every == 1 and read.holds == {2: 8}

    box = "0,40,400,160"
    assert smooth_cli(path, "--box", box) == 0 and "note:" not in capsys.readouterr().out
    assert smooth_cli(path, "--box", box, "--limit", "3") == 0 and "check: pass" in capsys.readouterr().out
    assert smooth_cli(path, "--box", box, "--limit", "1", "--holds", "0", "--json") == 1
    body = json.loads(capsys.readouterr().out)
    assert body["ok"] is False and body["check"]["answer"] == "fail" and body["jump"] == 3.0
    assert len(body["rows"]) == len(live.rows)
    assert smooth_cli(path, "--box", box, "--holds", "0") == 2
    assert smooth_cli(path, "--box", "0,0,8,8") == 2 and "box" in capsys.readouterr().err

    second = film(tmp_path / "second.png", walk([4 * k for k in range(6)]), every=2)
    assert smooth_cli(second, "--box", box) == 0 and "every=2" in capsys.readouterr().out
    old = film(tmp_path / "old.png", walk([4 * k for k in range(6)]), every=None)
    assert _smooth.analyse_file(old, BOX).every is None
    assert smooth_cli(old, "--box", box) == 0 and "does not say" in capsys.readouterr().out


def test_a_recording_can_be_searched_further(tmp_path, capsys):
    """S8: max_shift for a film, as the live verb has it."""
    path = film(tmp_path / "far.png", walk([20 * k - 200 for k in range(12)]))
    assert _smooth.analyse_file(path, BOX).untold == {"cut": 11}
    assert [row.dx for row in _smooth.analyse_file(path, BOX, max_shift=32).rows] == [20.0] * 11
    box = "0,40,400,160"
    assert smooth_cli(path, "--box", box, "--limit", "1") == 1
    assert smooth_cli(path, "--box", box, "--limit", "1", "--max-shift", "32") == 0
    assert smooth_cli(path, "--box", box, "--max-shift", "33") == 2 and "max_shift" in capsys.readouterr().err


def chunk(kind, body):
    return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body))


def test_broken_and_foreign_files_are_refused(tmp_path):
    good = film(tmp_path / "good.png", walk([0, 4, 8])).read_bytes()
    head, ihdr = good[:8], struct.pack(">IIBBBBB", W, H, 8, 6, 0, 0, 0)
    bad = {
        "not a png": b"GIF89a" + bytes(100),
        "cut inside a picture": good[:len(good) // 2],
        "no end": good[:-12],
        "a changed byte": good[:200] + bytes((good[200] ^ 1,)) + good[201:],
        "a still PNG": head + chunk(b"IHDR", ihdr) + chunk(b"IDAT", zlib.compress(bytes(100))) + chunk(b"IEND", b""),
        "a huge size": head + chunk(b"IHDR", struct.pack(">IIBBBBB", 100000, 100000, 8, 6, 0, 0, 0)),
        "a huge chunk": good[:33] + struct.pack(">I", 2**31) + b"acTL",
        "more than a picture": head + chunk(b"IHDR", ihdr) + chunk(b"acTL", struct.pack(">II", 1, 0))
        + chunk(b"fcTL", struct.pack(">IIIIIHHBB", 0, W, H, 0, 0, FPS_DEN, FPS_NUM, 0, 0))
        + chunk(b"IDAT", zlib.compress(bytes(4_000_000))) + chunk(b"IEND", b""),
    }
    for name, data in bad.items():
        path = tmp_path / "bad.png"
        path.write_bytes(data)
        with pytest.raises(ArgumentError, match="record|cut short"):
            _smooth.analyse_file(path, BOX)
            pytest.fail(name)
    with pytest.raises(ArgumentError, match="cannot open"):
        ApngReader(tmp_path / "none.png")
    for size, why in (((320, H), "bottom screen only"), ((800, H), "stereo")):
        writer = ApngWriter(tmp_path / "other.png", *size, every=1)
        writer.add(bytes(size[0] * H * 4), 1)
        writer.close()
        with pytest.raises(ArgumentError, match=why):
            _smooth.analyse_file(tmp_path / "other.png", BOX)


# ---- one raw picture for the recorder and the smooth cutter ----
class FakeMap:
    """The host map: ``px`` is the frame of the pixels in it, which only a ``shot`` moves."""

    def __init__(self):
        self.total, self.px, self.shown, self.x = 0, None, b"", 0

    def frame_total(self):
        return self.total

    def px_frame(self):
        return self.px

    def pixels(self, screen):
        return self.shown if screen == _abi.AZH_SCREEN_TOP else self.shown[:320 * H * 4]


class FakeClient:
    closed = False

    def __init__(self):
        self.map, self.shots = FakeMap(), 0

    def host_map(self):
        return self.map

    def annotate(self, exc):
        return exc

    def request(self, op, args, wait, frame_before=0):
        assert op == "shot"
        self.shots += 1
        self.map.px, self.map.shown = self.map.total, picture(self.map.x)
        return "ok", None


@pytest.fixture
def emu(tmp_path, monkeypatch):
    emulator = object.__new__(Emulator)
    emulator.timeout = 30.0
    emulator._workdir = tmp_path
    emulator._client = FakeClient()
    monkeypatch.setattr(_split, "audio_count", lambda e: (0, 32728))
    return emulator


def frames(emu, count, speed=2):
    """What the splitter does in a run of ``count`` frames."""
    client, cutters = emu._client, list(emu._cutters)
    for cutter in cutters:
        cutter.run_started(client.map.total + 1, count)
    for _ in range(count):
        for cutter in cutters:
            cutter.before_part(client.map.total, False)
        client.map.total += 1
        client.map.x += speed
        for cutter in cutters:
            cutter.at_cut(client.map.total, False)


def test_one_shot_a_frame_with_the_recorder_and_a_new_one_after_a_load(emu, tmp_path):
    client = emu._client
    with record(emu, tmp_path / "alone.png", every=3, audio=False):
        frames(emu, 12)
    assert client.shots == 4                                    # as before: the recorder alone asks every third frame

    client.shots = 0
    with record(emu, tmp_path / "film.png", audio=False), _smooth.start(emu, BOX) as s:
        frames(emu, 8)
    assert client.shots == 8 and s.result.jump == 0 and len(s.result.rows) == 7
    assert _smooth.analyse_file(tmp_path / "film.png", BOX).jump == 0
    assert not emu._cutters

    client.shots = 0
    with _smooth.start(emu, BOX) as s:
        frames(emu, 6)
        cutter = emu._cutters[0]
        client.map.total -= 1                                   # a load: the last frame number comes again
        client.map.x += 150
        cutter.changed("load", ())
        client.map.total += 1
        cutter.at_cut(client.map.total, False)
        assert client.shots == 7                                # the old picture of that frame was not used
        frames(emu, 4)
    assert [row.why for row in s.result.rows].count("cut") == 1 and s.result.jump == 0
    s.stop()
    assert not emu._cutters
