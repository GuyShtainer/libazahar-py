"""Phase 58, rows T3 and T6: what a list may cost the computer is taken from the real steps of each shader, and a state
load changes no count. Both read the count's line, which only a core built with the fault switches writes: on any other
core they skip.

The numbers of row T3 were written down from the rule before the first run. A vertex costs its shader's steps and 10
(8 steps: 18; 100 steps: 110). With ``used`` the steps the list has used, half of what is left of 25,000 is for the
draw: a draw of 1,000 triangles runs every k-th, k = the larger of ceil(3,000 x cost / half) and ceil(1,000 / 171) = 6,
and none if that leaves fewer than 8. A run triangle of these draws has three vertices of its own."""
from __future__ import annotations

import re

import pytest

from conftest import need_source_app
from test_p54_words import boot

pytestmark = pytest.mark.slow

LINE = re.compile(r"lazpy pixels: tris=(\d+) k=(\d+) counted=(\d) pixels=(\d+) cost=(\d+) steps=(\d+)")
DRAWS = 100
NOT = (0, 0)
# (k, counted, steps) of every draw of one frame.
LONG = [(27, 1, 12540),   # half 12,500: 330,000 / 12,500 = 26.4; 38 run, 114 vertices of 110
        (53, 1, 18810),   # half 6,230; 19 run
        (107, 1, 22110)]  # half 3,095; 10 run
LONG += [(*NOT, 22110)] * (DRAWS - len(LONG))   # half 1,445: k = 229 leaves 5, the fourth draw is the first not counted
# The short and the long shader in turn, the short one first.
TURNS = [(6, 1, 9018),     # short: 167 run, 501 vertices of 18
         (42, 1, 16938),   # long: half 7,991; 24 run
         (14, 1, 20826),   # short: half 4,031; 72 run
         (*NOT, 20826),    # long: half 2,087, k = 159 leaves 7
         (26, 1, 22932),   # short: 39 run
         (*NOT, 22932),
         (53, 1, 23958),   # short: half 1,034; 19 run
         (*NOT, 23958),
         (104, 1, 24498),  # short: half 521; 10 run
         (*NOT, 24498)]
TURNS += [(*NOT, 24498)] * (DRAWS - len(TURNS))  # half 251: k = 216 leaves 5


def lines(work):
    """``[(k, counted, steps)]`` of every count line so far."""
    text = (work / "run" / "host.log").read_text(errors="replace")
    return [(int(f[1]), int(f[2]), int(f[5])) for f in LINE.findall(text)]


def start(host_paths, work, scene):
    need_source_app()
    emu = boot(host_paths, work, f"bigdraw={scene}\n", model="new", times="draw")
    emu.run(60)
    if not lines(work):
        emu.close()
        pytest.skip("not run: the core has no fault switches, and only such a core writes the count line; "
                    "set LAZ_CORE to a faults build")
    return emu


@pytest.mark.parametrize("scene, want", ((2, LONG), (7, TURNS)), ids=("long", "in-turn"))
def test_t3_the_budget_sees_the_steps_of_each_shader(host_paths, workdir, scene, want):
    with start(host_paths, workdir, scene):
        got = lines(workdir)
    assert len(got) >= 3 * DRAWS, len(got)
    for frame in range(3):
        have = got[frame * DRAWS:(frame + 1) * DRAWS]
        wrong = [(i + 1, have[i], want[i]) for i in range(DRAWS) if have[i] != want[i]]
        assert not wrong, f"frame {frame + 1}, (draw, counted, by hand): {wrong[:5]}"


def test_t6_a_state_load_changes_no_count(host_paths, workdir):
    with start(host_paths, workdir, 2) as emu:
        emu.save_state(workdir / "state")

        def thirty():
            seen, found = [], len(lines(workdir))
            for _ in range(30):
                emu.run(1)
                now = lines(workdir)
                seen.append((emu.cycles, now[found:]))
                found = len(now)
            return seen

        first = thirty()
        assert sum(len(counts) for _, counts in first) >= DRAWS, first
        for again in range(1, 4):
            emu.load_state(workdir / "state")  # also empties the kept shaders
            got = thirty()
            wrong = [(i, got[i][0] - first[i][0], got[i][1][:4], first[i][1][:4])
                     for i in range(30) if got[i] != first[i]]
            assert not wrong, f"load {again}, (frame, ticks off, counted, without a load): {wrong[:3]}"
