"""Phase 61 on the real core: a live ``path @file`` moves the pad as the file says and the recipe replays it without the
file (T9a, the released test app), ``smooth`` gives the source-built app's own movement (T7 to T10, key ``scroll``), a
thumb bends the pad once in both modes (T4, the probe app) and a live thumb replays without one (T9).

Slow: run under the Mac lock."""
from __future__ import annotations

import time
from pathlib import Path
from typing import NamedTuple, Optional

import pytest

import p9_probe
import testapp_log
from conftest import REPO, need_source_app
from libazahar import Buttons, Circle, Emulator, Thumb, live
from libazahar._smooth import analyse_file
from libazahar._thumb import circle_value
from test_live_recipe_live import do, first_difference, live_rows, replay, start
from test_live_session_live import cli  # noqa: F401  (the fixture)

pytestmark = pytest.mark.slow

WALK = [(800 * step, -600 * step) for step in range(40)]


def units(value: int) -> int:
    return round(value * 154 / 32767)


def test_a_live_path_file_is_followed_and_replays_without_the_file(cli, seed, tmp_path: Path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)
    walk = tmp_path / "walk.txt"
    walk.write_text("".join(f"{x} {y}\n" for x, y in WALK))
    start(cli, seed, "s1")
    do(cli, "s1", "wait 30; path @walk.txt; wait 10")
    rows = live_rows(cli, "s1", tmp_path)
    assert [(rows[f]["cx"], rows[f]["cy"]) for f in range(31, 71)] == [(units(x), units(y)) for x, y in WALK]
    assert (rows[71]["cx"], rows[71]["cy"]) == (0, 0)

    walk.unlink()
    reply, body, replayed = replay(cli, "s1", tmp_path)
    assert body["returncode"] == 0, body
    assert first_difference(rows, replayed, reply["frames"]) is None
    recipe = Path(reply["command"][reply["command"].index("--inputs") + 1]).read_text(encoding="utf-8")
    assert "wait 30; path walk.txt (40 frames, " in recipe and "800,-600" not in recipe


# ---- smooth: the source-built app's scrolling picture, which logs where every picture it draws is ----
LOG = "testapp/log.txt"
BOX, SMALL = (0, 40, 400, 160), (176, 96, 64, 48)       # SMALL holds the app's own pink box all the way
# Both sticks for 60 frames: the Circle Pad turns from right to the lower right, the C-stick swings the box out and back
THUMBS = [(32767, int(-32767 * i / 59), int(8000 - 16000 * i / 59), int(-4000 + 8000 * i / 59)) for i in range(60)]


class Walk(NamedTuple):
    result: object          # smooth's Result, None without smooth
    filmed: object          # the Result read out of the recording, None without one
    log: str
    memory: bytes


@pytest.fixture(scope="module")
def scrolling(host_paths, tmp_path_factory):
    """One boot of the scrolling app and one saved state for T7, T8 and T10: (emulator, folder, start line)."""
    elf = need_source_app()
    folder = tmp_path_factory.mktemp("p61-scroll")
    testapp_log.write_control(folder / "seed", scroll=2, irrst=1)
    with Emulator(host_paths.app, folder / "work", sd_seed=folder / "seed", elf=elf) as emu:
        emu.run(90)
        start = testapp_log.start_line(emu.sd / LOG)
        emu.save_state(folder / "state")
        yield emu, folder, start


def walk(scrolling, *, smooth: bool = True, film: Optional[str] = None, sleep: float = 0.0) -> Walk:
    """From the saved state: THUMBS as a path, then a few still frames."""
    emu, folder, _ = scrolling
    thumbs = folder / "thumbs.txt"
    thumbs.write_text("".join(f"{a} {b} {c} {d}\n" for a, b, c, d in THUMBS))
    emu.load_state(folder / "state")
    hook = emu.on_frame(lambda frame: time.sleep(sleep)) if sleep else None
    recording = emu.record(folder / film, screens="top", audio=False) if film else None
    looking = emu.smooth(BOX, SMALL) if smooth else None
    emu.do(f"path @{thumbs}", exact_inputs=True)
    emu.run(8)
    for running in (looking, recording, hook):
        if running is not None:
            running.stop() if running is not hook else running.remove()
    return Walk(looking.result if looking else None, analyse_file(folder / film, BOX, SMALL) if film else None,
                (emu.sd / LOG).read_text(), emu.memory.read("g_scroll", 24))


def scroll_lines(log: str):
    complete = log[: log.rfind("\n") + 1]
    return [{k: int(v) for k, _, v in (token.partition("=") for token in line.split()[1:])}
            for line in complete.splitlines() if line.startswith("scroll ")]


def app_steps(log: str):
    """(dx, dy, box dx, box dy) from each picture the app logged to the next, where the picture moved."""
    lines = scroll_lines(log)
    steps = [tuple(b[k] - a[k] for k in ("x", "y", "bx", "by")) for a, b in zip(lines, lines[1:])]
    return [step for step in steps if any(step)]


def test_the_shift_is_the_apps_own_live_and_out_of_the_recording(scrolling, tmp_path: Path) -> None:
    need_source_app(hook="scroll", start=scrolling[2])
    seen = walk(scrolling, film="walk.png")
    rows, steps = seen.result.rows, app_steps(seen.log)
    assert len(steps) > 25 and [(r.dx, r.dy) for r in rows] == [step[:2] for step in steps]
    assert all(r.why is None for r in rows)
    assert [r.held for r in rows[1:]] == [2] * (len(rows) - 1)          # the app draws 30 pictures a second
    assert [r.speed for r in rows[1:]] == [(r.dx / 2, r.dy / 2) for r in rows[1:]]

    assert [r._replace(frame=0) for r in seen.filmed.rows] == [r._replace(frame=0) for r in rows]

    complete = seen.log[: seen.log.rfind("\n") + 1].splitlines()
    pad = {row["f"]: (row["cx"], row["cy"]) for row in map(testapp_log.parse_line, complete) if row and row["kind"] == "frame"}
    stick = {int(parts["f"]): (int(parts["cx"]), int(parts["cy"])) for parts in
             (dict(token.split("=") for token in line.split()[1:]) for line in complete if line.startswith("irrst f="))}
    first = min(f for f, value in stick.items() if value != (0, 0))
    walked = range(first, first + 60)
    assert [stick[f] for f in walked] == [(int(c * 156 / 32767), int(d * 156 / 32767)) for _, _, c, d in THUMBS]
    assert [pad[f] for f in walked] == [(units(a), units(b)) for a, b, _, _ in THUMBS]

    # the small box: the app's own box, which the C-stick moves over the scrolling background
    # (one tile that nothing outvotes: it says None at a doubtful fit, so fewer numbers and none wrong on this walk)
    wrong = []
    for name, at in (("small_dx", 2), ("small_dy", 3)):
        told = [(getattr(row, name), step[at]) for row, step in zip(rows, steps) if getattr(row, name) is not None]
        assert len(told) >= len(rows) // 3, (name, told)
        wrong += [(name, shift, moved) for shift, moved in told if abs(shift - moved) > 0.5]
    assert wrong == []
    assert {step[2] > 0 for step in steps if step[2]} == {True, False}   # it went out and came back


def test_a_slow_computer_changes_no_row_and_smooth_leaves_no_trace(scrolling) -> None:
    need_source_app(hook="scroll", start=scrolling[2])
    plain, slow, off = walk(scrolling), walk(scrolling, sleep=0.02), walk(scrolling, smooth=False)
    assert slow.result.rows == plain.result.rows and len(plain.result.rows) > 25
    assert off.log == plain.log and off.memory == plain.memory


def test_an_even_app_gives_an_even_list(scrolling) -> None:
    need_source_app(hook="scroll", start=scrolling[2])
    emu, folder, _ = scrolling
    emu.load_state(folder / "state")
    emu.set_input(Buttons.R, circle=Circle(32767, 0))       # R: a new picture every frame
    emu.run(8)
    with emu.smooth(BOX) as looking:
        emu.run(120)
    emu.set_input(Buttons(0), circle=Circle(0, 0))
    emu.run(2)
    blanks = [line["v"] for line in scroll_lines((emu.sd / LOG).read_text())][-100:]
    assert [b - a for a, b in zip(blanks, blanks[1:])] == [1] * 99          # the app: one blank per picture
    rows = looking.result.rows
    assert len(rows) == 119
    assert {(r.held, r.dx, r.dy) for r in rows} == {(1, 9, 0)}
    assert looking.result.jump <= 0.25          # a shift is told to a quarter pixel; the medians above are exact


def test_a_live_smooth_judges_the_walk_and_a_session_may_end_with_it_on(cli, seed, tmp_path: Path) -> None:
    need_source_app()
    code, ready, _ = cli("live", "start", "s2", REPO / "build" / "testapp.3dsx", "--sd-seed", seed(scroll=2, irrst=1),
                         "--log", LOG)
    assert code == 0 and ready["exact"] is True, ready
    do(cli, "s2", "wait 60")
    copied = tmp_path / "start.txt"
    assert cli("live", "copy-sd", "s2", LOG, copied)[0] == 0
    need_source_app(hook="scroll", start=testapp_log.start_line(copied))
    box = ",".join(map(str, BOX))

    code, reply, _ = cli("live", "smooth", "s2", "stop")
    assert code == 2 and reply["ok"] is False, reply
    assert cli("live", "smooth", "s2", "--box", box, "--small", ",".join(map(str, SMALL)))[0] == 0
    do(cli, "s2", "circle 32767 0 40; wait 6")
    code, reply, _ = cli("live", "smooth", "s2", "stop", "--limit", "1", "--holds", "0", "--json")
    assert code == 0 and reply["check"]["answer"] == "pass" and reply["jump"] == 0, reply
    assert reply["row_count"] == len(reply["rows"]) > 15 and list(reply["holds"]) == ["2"], reply

    assert cli("live", "smooth", "s2", "--box", box)[0] == 0
    do(cli, "s2", "path circle 0 0 32767 0 40; wait 6")
    code, reply, _ = cli("live", "smooth", "s2", "stop", "--limit", "0.25")
    assert code == 1 and reply["ok"] is False and reply["check"]["answer"] == "fail" and "rows" not in reply, reply

    session = live.attach("s2")
    session.smooth(BOX)
    session.do("wait 10", no_shot=True)
    still = session.smooth_stop(limit=1.0, rows=True)
    assert still["check"]["answer"] == "cannot tell" and still["exit_code"] == 1 and still["rows"] == [], still

    # a thumb with a wait in it: the resting pad is not where the steps ask, and the recipe holds where it was
    code, reply, _ = cli("live", "thumb", "s2", "--rest", "5", "-3", "--jitter", "1", "--seed", "7")
    assert code == 0 and reply["thumb"]["rest"] == [5, -3], reply
    do(cli, "s2", "wait 8; path circle 0 0 32767 0 20; wait 12")   # exact inputs: the mean takes frames to arrive
    rested = live_rows(cli, "s2", tmp_path)
    last = max(rested)
    at_rest = [(rested[f]["cx"], rested[f]["cy"]) for f in range(last - 3, last + 1)]
    # the jitter is 1; (0, 0) is still out
    assert all(abs(x - 5) <= 1 and abs(y + 3) <= 1 for x, y in at_rest), at_rest
    code, reply, _ = cli("live", "status", "s2")
    assert code == 0 and reply["thumb"]["seed"] == 7, reply
    code, reply, _ = cli("live", "thumb", "s2", "off")
    assert code == 0 and reply["thumb"] is None, reply
    do(cli, "s2", "wait 4")

    do(cli, "s2", "; ".join(["touch 160 120 1"] * 40))     # a comment over a recipe line's 511 bytes

    reply, body, replayed = replay(cli, "s2", tmp_path)
    assert body["returncode"] == 0, body
    recipe = Path(reply["command"][reply["command"].index("--inputs") + 1]).read_bytes().splitlines()
    assert max(map(len, recipe)) <= 511 and any(line.endswith(b"...") for line in recipe)
    assert first_difference(live_rows(cli, "s2", tmp_path), replayed, reply["frames"]) is None

    assert cli("live", "smooth", "s2", "--box", box)[0] == 0
    code, reply, _ = cli("live", "stop", "s2")
    assert code == 0 and reply["ok"] is True, reply
    logs = [path.read_text(errors="replace") for path in (tmp_path / "live").rglob("holder.log")]
    assert logs and not any("Traceback" in text or "failed" in text for text in logs), logs


# ---- thumb: a position is averaged once, in both modes (T4) ----
XS = [40, 80, 40, -40, -100, -100, -50, 0, 60, 120, 154, 100, 30, -30, -90, -154, -100, -20, 50, 90]
ASKED = [(x, -x // 2) for x in XS]                      # console units, one a frame
REST = (3, -2)
POLL, FRAME = 268111856 // 234, 4481136                 # ticks: between two pad reads, one screen frame
HELD_FRAMES = 3                                         # run after the path, its last position held


def _mean(now: int, last: int) -> int:
    """Our mean, written out on its own: three reads one poll apart on the line from ``last`` to ``now``."""
    reads = [now - (now - last) * ago * POLL / FRAME for ago in range(3)]
    total = sum(int(abs(v) + 0.5) * (1 if v >= 0 else -1) for v in reads)
    return int(total / 3)


def _sent(exact: bool) -> list:
    """The unit the thumb should send on each frame of the path: the mean starts from where the frame before wanted to
    be."""
    out, last = [], None
    for asked in ASKED + [ASKED[-1]] * HELD_FRAMES:
        place = [max(-154, min(154, a + r)) for a, r in zip(asked, REST)]
        side = place
        if exact and last is not None:
            side = [_mean(now, before) for now, before in zip(place, last)]
        last = place
        out.append(tuple(side))
    return out


def _reads(emu: Emulator, result, exact: bool) -> list:
    """The three Circle Pad reads (0, 8 and 15 ms) of every frame of the run ``result`` but the last, which the app has
    not logged yet with exact inputs. The app's ring counts from its own start (measured on this app): a run's first
    frame is logged as ``first_frame - 2`` with exact inputs and one earlier without them."""
    by = {frame.frame: frame for frame in p9_probe.read_ring(emu).frames}
    first = result.first_frame - (2 if exact else 3)
    return [[(s.circle_x, s.circle_y) for s in by[slot].samples] for slot in range(first, first + result.frames - 1)]


def test_a_thumb_bends_a_position_once_in_both_modes(probe_app, lazpy3_core, workdir: Path) -> None:
    path = [(i + 1, Circle(circle_value(x), circle_value(y))) for i, (x, y) in enumerate(ASKED)]
    frames = len(ASKED) + HELD_FRAMES
    with p9_probe.boot_probe(probe_app, lazpy3_core, workdir) as emu:
        emu.run(60)
        state = workdir / "state"
        emu.save_state(state)
        for exact in (False, True):
            seen = []
            for hook in (False, True):                  # a hook cuts the run into parts
                emu.load_state(state)
                emu.thumb = Thumb(rest=REST)
                cutter = emu.on_frame(lambda _frame: None) if hook else None
                result = emu.run(frames, inputs=path, exact_inputs=exact)
                if cutter is not None:
                    cutter.remove()
                seen.append(_reads(emu, result, exact))
            assert seen[0] == seen[1], f"exact={exact}: the cut run reads differently"
            want = _sent(exact)[:-1]
            if exact:                                   # every read is our mean: the core averages nothing
                assert seen[0] == [[unit] * 3 for unit in want]
            else:                                       # the core averages; by 15 ms the asked unit has arrived
                assert [reads[2] for reads in seen[0]] == want

        # set_input with a thumb on: the bent position, no mean
        emu.thumb = Thumb(rest=REST)
        emu.set_input(Buttons(0), circle=Circle(circle_value(50), circle_value(20)))
        result = emu.run(3, exact_inputs=True)
        assert _reads(emu, result, True)[-1] == [(53, 18)] * 3
