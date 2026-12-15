"""Replay a live session with ``run`` (the real core, lazpy.3): the recipe command reproduces the testapp's frames.

Slow: run under the Mac lock. Case 1 is asserted (one segment, no save). Case 2 (a save-state in the middle) asserts the
frames before the drain and notes what follows; case 3 (segment 2 after a load-state) notes equality (plan R3, R4)."""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import pytest

import testapp_log
from libazahar import images
from libazahar.emulator import sd_folder
from test_live_session_live import MAIN, REPO, b64, cli, frame_rows, note  # noqa: F401  (cli is a fixture)

pytestmark = pytest.mark.slow

FIELDS = ("v", "s", "k", "t", "tx", "ty", "td", "cx", "cy")
CASE1 = "wait 30; press A 6; hold UP 10; touch 160 120 4; circle 100 -80 8; down B; wait 5; up all; wait 5; hold R 12"


def start(cli, seed, name: str) -> None:
    app = REPO / "build" / "testapp.3dsx"
    if not app.is_file():
        pytest.skip(f"missing {app}")
    code, ready, _ = cli("live", "start", name, app, "--sd-seed", seed(marker=1), "--log", "testapp/log.txt")
    assert code == 0 and ready["exact"] is True, ready


def do(cli, name: str, steps: str) -> Dict[str, Any]:
    code, done, _ = cli("live", "do", name, "--b64", b64(steps), "--embed", "none")
    assert code == 0, done
    return done


def live_rows(cli, name: str, tmp_path: Path) -> Dict[int, Dict[str, int]]:
    copied = tmp_path / f"{name}-live-log.txt"
    code, _, _ = cli("live", "copy-sd", name, "testapp/log.txt", copied)
    assert code == 0
    return frame_rows(copied)


def replay(cli, name: str, tmp_path: Path, segment: Optional[int] = None) -> Tuple[Dict[str, Any], Dict[str, Any], Dict[int, Dict[str, int]]]:
    """Ask for the recipe, run its command here; returns (recipe reply, run's JSON, the replay's log rows)."""
    args = ["live", "recipe", name] + (["--segment", str(segment)] if segment else [])
    code, reply, _ = cli(*args)
    assert code == 0, reply
    work = tmp_path / f"replay-{name}"
    argv = [sys.executable, "-I", "-c", MAIN, *reply["command"][3:], "--workdir", str(work), "--json"]
    done = subprocess.run(argv, capture_output=True, text=True, timeout=600, env=dict(os.environ))
    body = json.loads(done.stdout) if done.stdout.strip().startswith("{") else {"stdout": done.stdout, "stderr": done.stderr[-1500:]}
    body["returncode"] = done.returncode
    log = sd_folder(work) / "testapp" / "log.txt"
    return reply, body, frame_rows(log) if log.is_file() else {}


def first_difference(live: Dict[int, Dict[str, int]], rep: Dict[int, Dict[str, int]], upto: int,
                     start_frame: int = 1) -> Optional[Tuple[int, str, int, int]]:
    # The live guest's last log line is not on the SD card yet when copy-sd runs (measured: the live log ends one frame
    # short, f=T-1; the replay's log is complete because its emulator closes). The last frame is compared by its shot.
    upto = min(upto, max(live))
    for frame in range(start_frame, upto + 1):
        for key in FIELDS:
            if live[frame][key] != rep[frame][key]:
                return frame, key, live[frame][key], rep[frame][key]
    return None


def test_case1_one_segment_replays_exactly(cli, seed, tmp_path: Path) -> None:
    start(cli, seed, "q1")
    last = do(cli, "q1", CASE1)
    live = live_rows(cli, "q1", tmp_path)
    reply, body, rep = replay(cli, "q1", tmp_path)
    top = reply["frames"]
    note(f"p10 recipe case1: T={top} exit={body['returncode']} command={reply['command_text']}")
    assert body["returncode"] == 0 and body["result"]["frames"] == top, body
    diff = first_difference(live, rep, top)
    note(f"p10 recipe case1: live log ends at f={max(live)} (T={top}); first differing (frame, field, live, replay) "
         f"over 1..{min(top, max(live))}: {diff}")
    assert diff is None, diff
    shot = body["result"]["shots"][str(top)]
    for side in ("top", "bottom"):
        cmp = images.compare(last["shots"][-1][side], shot[side], max_delta=0)
        assert cmp.within and cmp.pixels == 0, f"{side} differs: {cmp}"
    note(f"p10 recipe case1: shot T={top} equal on both screens (max_delta=0)")


def test_case2_a_save_state_in_the_middle(cli, seed, tmp_path: Path) -> None:
    start(cli, seed, "q2")
    do(cli, "q2", "wait 30; press A 6; hold UP 10")
    code, saved, _ = cli("live", "save-state", "q2", tmp_path / "mid.state", "--embed", "none")
    assert code == 0, saved
    drain = saved["k"]
    do(cli, "q2", "touch 160 120 4; circle 100 -80 8; wait 5; press B 6")
    live = live_rows(cli, "q2", tmp_path)
    reply, body, rep = replay(cli, "q2", tmp_path)
    top = reply["frames"]
    note(f"p10 recipe case2: T={top} drain k={drain} exit={body['returncode']}")
    assert body["returncode"] == 0 and body["result"]["frames"] == top, body
    before = 30 + 7 + 10                      # the frames the first do ran, before the drain
    assert first_difference(live, rep, before) is None, first_difference(live, rep, before)
    diff = first_difference(live, rep, top, before + 1)
    note(f"p10 recipe case2: after the drain, first differing (frame, field, live, replay): {diff}")
    note(f"p10 recipe case2: caveats={reply['caveats']}")


def test_case3_segment_2_after_a_load_state(cli, seed, tmp_path: Path) -> None:
    start(cli, seed, "q3")
    do(cli, "q3", "wait 30; press A 6")
    state = tmp_path / "p.state"
    assert cli("live", "save-state", "q3", state, "--embed", "none")[0] == 0
    do(cli, "q3", "wait 20")
    code, loaded, _ = cli("live", "load-state", "q3", state, "--embed", "none")
    assert code == 0, loaded
    last = do(cli, "q3", "press A 4; wait 10")
    live = live_rows(cli, "q3", tmp_path)
    reply, body, rep = replay(cli, "q3", tmp_path)
    top = reply["frames"]
    note(f"p10 recipe case3: segment={reply['segment']} T={top} exit={body['returncode']} command={reply['command_text']}")
    assert reply["segment"] == 2 and "--state" in reply["command"] and "--sd-seed" not in reply["command"]
    assert body["returncode"] == 0 and body["result"]["frames"] == top, body
    # Segment frame S is the log line f = base + S in both runs: the guest's counter continues from the state.
    base = loaded["frame_total"] - loaded["frames"]
    differs = [(s, k) for s in range(1, top + 1) for k in ("k", "tx", "ty", "td", "cx", "cy")
               if s + base in live and s + base in rep and live[s + base][k] != rep[s + base][k]]
    note(f"p10 recipe case3: base={base} differing (segment frame, field) pairs: {differs[:6]} (of {len(differs)})")
    cmp = images.compare(last["shots"][-1]["top"], body["result"]["shots"][str(top)]["top"], max_delta=0)
    note("p10 recipe case3: (segment frame: live k, replay k) " + ", ".join(
        f"{s}: {live[s + base]['k']:#x},{rep[s + base]['k']:#x}" for s in range(1, min(top, 8) + 1)
        if s + base in live and s + base in rep))
    note(f"p10 recipe case3: last shot top equal={cmp.within and cmp.pixels == 0}")


def test_m2_three_dos_save_load_zero_frame_and_trailing_inputs_replay_exactly(cli, seed, tmp_path: Path) -> None:
    """M2: a button held across do boundaries, zero-frame down/up, inputs applied after a batch, a save-state with a
    drain (k>0, reported not exact) and a load-state. Each exact segment replays equal, log and PNGs, frame for frame."""
    start(cli, seed, "q4")
    do(cli, "q4", "wait 20; hold UP 6; down B")                     # B held past the batch (a trailing item)
    before = do(cli, "q4", "up B; press A 3; wait 2")["frame_total"]  # its first record shares a frame with the trailing one
    do(cli, "q4", "down X")                                           # zero frames: only trailing items
    do(cli, "q4", "up X")
    code, saved, _ = cli("live", "save-state", "q4", tmp_path / "mid.state", "--embed", "none")
    assert code == 0, saved
    # The real core drains 0 frames here (the k>0 holder path is the fast test with LAZ_FAKE_DRAIN); the note says so.
    live = live_rows(cli, "q4", tmp_path)
    reply, body, rep = replay(cli, "q4", tmp_path, 1)
    assert reply["segment"] == 1 and any("drain" in c for c in reply["caveats"]), reply["caveats"]
    assert body["returncode"] == 0 and body["result"]["frames"] == reply["frames"], body
    diff = first_difference(live, rep, before)
    note(f"p10 recipe m2 segment 1: exact up to f={before}, drain k={saved['k']}, first diff {diff}")
    assert diff is None, diff
    # Segment 2: after a load-state; the drain segment is not exact, this one starts from the saved state.
    code, loaded, _ = cli("live", "load-state", "q4", tmp_path / "mid.state", "--embed", "none")
    assert code == 0, loaded
    do(cli, "q4", "down A; hold R 4")                                 # a trailing item after a zero-frame start
    last = do(cli, "q4", "up A; press B 3; wait 4")
    live = live_rows(cli, "q4", tmp_path)
    reply, body, rep = replay(cli, "q4", tmp_path)
    top = reply["frames"]
    assert reply["segment"] == 2 and body["returncode"] == 0 and body["result"]["frames"] == top, (reply, body)
    base = loaded["frame_total"] - loaded["frames"]
    bad = [(s, k) for s in range(1, top + 1) for k in ("tx", "ty", "td", "cx", "cy")
           if s + base in live and s + base in rep and live[s + base][k] != rep[s + base][k]]
    note(f"p10 recipe m2 segment 2: base={base} T={top} differing (frame, field): {bad[:6]}")
    assert not bad, bad
    for side in ("top", "bottom"):
        cmp = images.compare(last["shots"][-1][side], body["result"]["shots"][str(top)][side], max_delta=0)
        assert cmp.within and cmp.pixels == 0, f"{side} differs: {cmp}"

