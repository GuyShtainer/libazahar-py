"""Phase 54, rows D1 to D5: with ``times="draw"`` a frame takes about as long as on a console, the commands sent at once
run one after another, a state saved during a draw loads, and a run repeats. Five boots of a lazpy.11 core."""
from __future__ import annotations

import re

import pytest

from conftest import need_source_app
from libazahar import Emulator
from test_p54_words import TICKS_PER_MS, boot, peek, places, words

pytestmark = pytest.mark.slow      # boots a lazpy.11 core

# A real New 3DS running the same app: milliseconds for the frame rows, ticks (268 MHz) for fills and copies.
FRAMES = ("TRI1000", "TRI5000", "TRI20000", "CLEAR", "CALLS1000", "QUAD1", "QUAD4", "QUAD16")
SINGLE = ("FILL_VRAM", "FILL_LINEAR", "COPY400", "COPY512", "TILE400", "TILE512")
FRAME_MS = {268: (0.934, 1.524, 3.725, 0.738, 1.271, 1.389, 3.142, 9.943),
            804: (0.716, 1.304, 3.490, 0.535, 1.060, 1.130, 2.793, 9.541)}
SINGLE_TICKS = {268: (133108, 124224, 142556, 182084, 396799, 561625),
                804: (90874, 82844, 98090, 132060, 344059, 490026)}
ORDER = 0x134                      # the signals of a clear, a draw and a screen copy, in the order they were sent


def _gpu(host_paths, work, control, **settings):
    need_source_app()
    with boot(host_paths, work, control, model="new", times="draw", **settings) as emu:
        got = words(emu, "gputime")["gputime"]
    return dict(zip(("DONE", *FRAMES, *SINGLE, "FILL_TWO", "QUEUED", "ORDER", "FAILED"), got))


def _check(got, clock):
    assert got["FAILED"] == 0
    console = dict(zip(FRAMES, (ms * TICKS_PER_MS for ms in FRAME_MS[clock])), **dict(zip(SINGLE, SINGLE_TICKS[clock])))
    # the full-screen layers are free here (the guide says so), so they are not compared
    off = {name: f"{100 * (got[name] - want) / want:+.0f}%" for name, want in console.items()
           if not name.startswith("QUAD") and abs(got[name] - want) > 0.15 * want}
    assert not off, f"more than 15 % from the console at {clock} MHz"
    # one command with two buffers of 1 MB and 256 KB takes as long as the larger alone
    assert abs(got["FILL_TWO"] - got["FILL_LINEAR"]) <= 0.15 * got["FILL_LINEAR"], got
    # D3, one after another: the signals in order, and the last one after the whole console frame of the same work
    assert got["ORDER"] == ORDER, hex(got["ORDER"])
    assert abs(got["QUEUED"] - console["TRI20000"]) <= 0.15 * console["TRI20000"], got["QUEUED"]


def test_d1_d3_drawing_takes_a_consoles_time_at_268(host_paths, workdir):
    _check(_gpu(host_paths, workdir, "gputime=1\n"), 268)


def test_d2_d3_drawing_takes_a_consoles_time_at_804(host_paths, workdir):
    _check(_gpu(host_paths, workdir, "gputime=1\nfast=1\n", speedup=True), 804)


def _frames(emu):
    text = (emu.sd / "testapp" / "log.txt").read_text(errors="replace")
    return int(re.findall(r"^f=(\d+)", text, re.M)[-1])


def _picture(emu):
    return tuple(bytes(memoryview(screen)) for screen in emu.screens())


def test_d4_a_state_saved_during_a_draw_and_a_write_loads(host_paths, workdir):
    need_source_app()
    state = workdir / "during.state"
    both = dict(model="new", times="sd,draw")
    with boot(host_paths, workdir, "mix=30\n", **both) as emu:
        word = None
        for _ in range(300):
            emu.run(1)
            word = word or places(emu).get("mix")
            if word and peek(emu, word) == (3,):
                break
        assert peek(emu, word) == (3,), "the draw and the write never ran together"
        emu.save_state(state)
        emu.run(60)
        whole = (peek(emu, word), _frames(emu), _picture(emu))
    with Emulator(need_source_app().with_suffix(".3dsx"), workdir / "run", core=host_paths.core, state=state,
                  times="sd,draw") as emu:
        emu.run(60)
        loaded = (peek(emu, word), _frames(emu), _picture(emu))
    assert loaded[:2] == whole[:2]
    assert loaded[2] == whole[2], "the picture 60 frames after the load differs"


def test_d5_two_runs_are_equal(host_paths, workdir):
    need_source_app()
    runs = []
    for name in ("first", "second"):
        folder = workdir / name
        folder.mkdir()
        with boot(host_paths, folder, "draw=3d\ncube=1\nuploads=2\n", model="new", times="draw") as emu:
            emu.run(600)
            runs.append((_frames(emu), _picture(emu)))
    assert runs[0][0] == runs[1][0] and runs[0][0] > 30, (runs[0][0], runs[1][0])
    assert runs[0][1] == runs[1][1], "the pictures differ"
