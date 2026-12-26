"""Emulator.do(exact_inputs=True) gives the guest the same input, frame by frame, as a live session (phase 34, A1)."""
from __future__ import annotations

from pathlib import Path

import pytest

import p9_probe as pp
from libazahar import Buttons, Emulator
from libazahar.emulator import sd_folder
from test_live_recipe_live import CASE1, do, first_difference, live_rows, start
from test_live_session_live import REPO, cli, frame_rows, note  # noqa: F401  (cli is a fixture)

pytestmark = pytest.mark.slow

NEXT = "wait 5"         # the release after CASE1's last step (R let go) has to arrive in this call


def test_do_gives_the_same_frames_as_a_live_session(cli, seed, tmp_path: Path) -> None:
    start(cli, seed, "q1")
    first = do(cli, "q1", CASE1)
    do(cli, "q1", NEXT)
    live = live_rows(cli, "q1", tmp_path)
    code, done, _ = cli("live", "stop", "q1")
    assert code == 0, done

    work = tmp_path / "do"
    with Emulator(REPO / "build" / "testapp.3dsx", work, sd_seed=seed(marker=1)) as emu:
        one = emu.do(CASE1, exact_inputs=True)
        two = emu.do(NEXT, exact_inputs=True)
    mine = frame_rows(sd_folder(work) / "testapp" / "log.txt")

    total = one.frames + two.frames
    assert two.frame_total == total and first["shots"]
    assert max(live) > one.frames + 1, "the live log ends before the frame that shows the release"
    diff = first_difference(live, mine, total)
    note(f"p34 A1: T={one.frames}+{two.frames}, live log ends at f={max(live)}; "
         f"first differing (frame, field, live, do): {diff}")
    assert diff is None, diff


def test_a_kept_release_comes_after_the_whole_last_frame(lazpy3_core, probe_app, tmp_path: Path) -> None:
    """``hold A 3`` with exact inputs, then ``wait 3``: the reads 0, 8 and 15 ms into a frame see A in the same 3 frames.
    A release sent right after the first call is latched when the next batch starts, before the last frame's late reads."""
    with pp.boot_probe(probe_app, lazpy3_core, tmp_path) as emu:
        emu.run(60)
        emu.do("hold A 3", exact_inputs=True)
        emu.do("wait 3", exact_inputs=True)
        frames = pp.read_ring(emu).frames
    seen = {ms: [f.frame for f in frames for s in f.samples if s.target_ms == ms and s.hid_keys & int(Buttons.A)]
            for ms in pp.OFFSETS_MS}
    note(f"p34 A1b: frames with A held, by read time: {seen}")
    first = seen[0][0]
    assert all(got == [first, first + 1, first + 2] for got in seen.values()), seen
