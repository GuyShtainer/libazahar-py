"""Phase 56, rows T2 to T4: with ``times="draw"`` the covered pixels of the test app's scenes are counted, they become
drawing time, and a draw that is thinned is right when even and never too long when uneven. One boot."""
from __future__ import annotations

import re

import pytest

from conftest import need_source_app
from test_p54_words import boot, words

pytestmark = pytest.mark.slow

# The scenes of testapp/source/pixels.c, in order, and the draws each makes.
SCENES = (("empty", 0), ("list", 1), ("strip", 1), ("fan", 1), ("indexed", 1), ("half_off", 1), ("near", 1),
          ("culled", 1), ("scissor", 1), ("w0", 1), ("math", 1), ("layers4", 4), ("layers16", 16), ("small", 1),
          ("even", 1), ("uneven", 1), ("nine", 9), ("ten", 10))
_LINE = re.compile(r"lazpy pixels: tris=(\d+) k=(\d+) counted=(\d) pixels=(\d+) cost=(\d+)(?: steps=(\d+))?")
FULL = 240 * 400
TRI = 39300          # thousandths of a tick: the least a triangle costs
CALL = 91.0          # ticks a draw call costs on top
LAYER = 1.580 * FULL  # ticks of one full screen
# The 1,000 small triangles over a frame that only clears, on lazpy.11 with its drawing times (without patch 0073).
SMALL_OVER_EMPTY = 100261 - 48870
# Hand values of the covered pixels, how each comes about.
PIXELS = {
    "list": FULL, "strip": FULL, "fan": FULL, "indexed": FULL,   # the whole 240 x 400 target
    "half_off": FULL // 2,   # the screen shifted right by half its width
    "near": 36000,           # a 48,000 pixel triangle, its corner behind the near plane: a quarter is cut
    "culled": 0,             # the side the cull mode drops
    "scissor": FULL // 2,    # a scissor box of half the width
    "w0": 0,                 # no vertex has w > 0
    "math": FULL,            # the full screen through vshader_long, which leaves the position as it is
    "small": 1000 * 3 * 3 // 2,          # 1,000 triangles with legs of 3 pixels
    "even": 5000 * 60 * 50 // 2,         # 5,000 with legs of 60 and 50
    "uneven": 5000 * 2 * 4 // 2 + 48000,  # the small ones and exactly one large: the other is not in the sample
}


def read_scenes(emu, work):
    """(``{scene: tick word}``, ``{scene: pixels shown}``, ``{scene: [(tris, k, counted, pixels, cost, steps)] of its draws}``)."""
    got = words(emu, "pixels")["pixels"]
    assert got[1] == 0, "the app could not set up its scenes"
    names = [name for name, _ in SCENES]
    ticks = dict(zip(names, got[3:3 + len(names)]))
    shown = dict(zip(names, got[3 + len(names):]))        # PW_SHOWN, after the tick words
    lines = [tuple(int(f or -1) for f in line) for line in _LINE.findall((work / "run" / "host.log").read_text(errors="replace"))]
    draws, at = {}, 0
    for name, n in SCENES:
        draws[name], at = lines[at:at + n], at + n
    print({"ticks": ticks, "draws": {name: found[-1:] for name, found in draws.items()}})
    return ticks, shown, draws


@pytest.fixture(scope="module")
def scenes(host_paths, tmp_path_factory):
    need_source_app()
    work = tmp_path_factory.mktemp("pixels")
    with boot(host_paths, work, "pixels=1\n", model="new", times="draw") as emu:
        return read_scenes(emu, work)


def _near(got, want, part=0.01):
    return abs(got - want) <= part * want


def need_lines(draws):
    """The count's line is in a core built with the fault switches only."""
    if not any(draws.values()):
        pytest.skip("not run: the core has no fault switches, and only such a core writes the count line; "
                    "set LAZ_CORE to a faults build")


def test_t2_the_count_of_every_scene(scenes):
    draws = scenes[2]
    need_lines(draws)
    lines, wanted = sum(map(len, draws.values())), sum(n for _, n in SCENES)
    assert lines == wanted, f"{lines} count lines, {wanted} draws"
    got = {name: draws[name][0][3] for name in PIXELS}
    off = {name: (got[name], want) for name, want in PIXELS.items() if not _near(got[name], want)}
    assert not off, f"(counted, by hand): {off}"


def test_t3_pixels_become_time(scenes):
    ticks = scenes[0]
    a_layer = LAYER + CALL
    assert _near((ticks["layers4"] - ticks["list"]) / 3, a_layer), ticks
    assert _near((ticks["layers16"] - ticks["layers4"]) / 12, a_layer), ticks
    assert _near(ticks["small"] - ticks["empty"], SMALL_OVER_EMPTY), ticks   # 4.5 pixels each: still the least cost


def test_t4_a_thinned_draw_and_the_budget_of_a_list(scenes):
    ticks, _, draws = scenes
    need_lines(draws)
    even, uneven = draws["even"][0], draws["uneven"][0]
    assert even[1] > 1 and uneven[1] > 1, "neither draw was thinned"
    assert _near(even[3], PIXELS["even"]) and _near(uneven[3], PIXELS["uneven"]), (even, uneven)
    last = draws["ten"][-1]
    assert last[2] == 0 and last[4] == 5000 * TRI, last
    assert _near(ticks["ten"] - ticks["nine"], 5000 * TRI / 1000 + CALL), ticks


def test_p58_t3_the_steps_of_the_short_shader(scenes):
    need_lines(scenes[2])
    small = scenes[2]["small"][0]
    # 8 instructions and 10 a vertex; k = max(3,000 x 18 / 12,500, 1,000 / 171) = 6: 167 run, 501 vertices.
    assert (small[1], small[2], small[5]) == (6, 1, 501 * 18), small
