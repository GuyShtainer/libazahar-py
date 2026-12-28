"""Live-session hardening (docs/plans/phase-10.md D9, D10, D12, D13, D15; lane L4), with the fake-emulator holder.

Fast, no core. The ALONE marker and the live root are always under ``tmp_path``: no test touches the user cache or the
PC's reservation file.
"""
from __future__ import annotations

import json
import os
import time
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

import pytest

import liveproc

from libazahar import live
from test_live_cli import cli  # noqa: F401  (fixture)
from test_live_session import _descendants, _driver, _gone, env  # noqa: F401  (fixtures and helpers)


def _seeded(tmp_path: Path) -> Path:
    seed = tmp_path / "seed"
    (seed / "testapp").mkdir(parents=True)
    (seed / "testapp" / "log.txt").write_text("hello\n")
    return seed


def _end_of(folder: Path, within: float = 10.0) -> Optional[Dict[str, Any]]:
    """``end.json`` of a session folder once it exists (polled), else None."""
    stop = time.monotonic() + within
    while time.monotonic() < stop:
        try:
            return json.loads((folder / "end.json").read_text())
        except (OSError, ValueError):
            time.sleep(0.1)
    return None


def _folder(name: str) -> Path:
    return live.live_root() / name


# ---- step 1: copy-sd after a plain stop ----
def test_plain_stop_says_the_sd_card_is_gone(cli, tmp_path: Path) -> None:
    seed = _seeded(tmp_path)
    cli("live", "start", "h1", cli.app, "--sd-seed", seed)
    code, stopped = cli("live", "stop", "h1")
    assert code == 0 and stopped["end"]["sd_kept"] is False
    code, got = cli("live", "copy-sd", "h1", "testapp/log.txt", tmp_path / "out.txt")
    assert code == 2 and "removed by a plain stop; use stop --keep" in got["error"]["message"], got


def test_keep_and_a_fault_end_keep_the_sd_card(cli, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    seed = _seeded(tmp_path)
    cli("live", "start", "h2", cli.app, "--sd-seed", seed)
    code, stopped = cli("live", "stop", "h2", "--keep")
    assert code == 0 and stopped["end"]["sd_kept"] is True
    code, _ = cli("live", "copy-sd", "h2", "testapp/log.txt", tmp_path / "keep.txt")
    assert code == 0 and (tmp_path / "keep.txt").read_text() == "hello\n"
    monkeypatch.setenv("LAZ_FAKE_STOP", "fault")
    cli("live", "start", "h3", cli.app, "--sd-seed", seed)
    code, did = cli("live", "do", "h3", "wait 3")
    assert code == 11 and did["end"]["sd_kept"] is True, did
    code, _ = cli("live", "copy-sd", "h3", "testapp/log.txt", tmp_path / "fault.txt")
    assert code == 0 and (tmp_path / "fault.txt").read_text() == "hello\n"


# ---- step 2: the cap ----
def test_max_4_allows_four_and_max_5_or_env_9_is_exit_2(cli) -> None:
    for k in range(4):
        code, ready = cli("live", "start", f"cap{k}", cli.app, "--max", 4)
        assert code == 0, ready
    code, full = cli("live", "start", "cap4", cli.app, "--max", 4)
    assert code == 13 and "cap 4 of 4" in full["error"]["message"]
    code, bad = cli("live", "start", "cap5", cli.app, "--max", 5)
    assert code == 2
    for k in range(4):
        cli("live", "stop", f"cap{k}")


def test_live_max_env_one_and_nine(cli, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LAZ_LIVE_MAX", "1")
    assert cli("live", "start", "m1", cli.app)[0] == 0
    code, full = cli("live", "start", "m2", cli.app)
    assert code == 13 and "cap 1 of 1" in full["error"]["message"]
    cli("live", "stop", "m1")
    monkeypatch.setenv("LAZ_LIVE_MAX", "9")
    code, bad = cli("live", "start", "m3", cli.app)
    assert code == 2 and "1..4" in bad["error"]["message"]


def test_two_starts_at_once_under_max_1_give_one_ready_and_one_cap(env: Path) -> None:
    procs = [_driver(name, env, LAZ_LIVE_MAX="1") for name in ("r1", "r2")]
    outs = [(p.wait(timeout=60), p.stdout.read()) for p in procs]
    codes = sorted(code for code, _ in outs)
    assert codes == [0, 13], outs
    loser = "r1" if outs[0][0] == 13 else "r2"
    assert "cap" in outs[0 if loser == "r1" else 1][1]
    folder = _folder(loser)
    if not folder.exists():
        # the winner was already counted when the loser's start looked (a slow machine): start refuses it, spawns
        # nothing and removes the empty folder, so there is no holder and no end.json
        assert "cap 1 of 1" in outs[0 if loser == "r1" else 1][1]
        live.attach("r1" if loser == "r2" else "r2").stop()
        return
    holder = json.loads((folder / "holder.json").read_text()).get("pid") if (folder / "holder.json").exists() else None
    assert _end_of(folder) and _end_of(folder)["reason"] == "cap"
    assert not live._alive(folder)
    if holder:
        assert _gone(holder) and not _descendants(holder)
    live.attach("r1" if loser == "r2" else "r2").stop()


# ---- step 3: idle ----
def test_idle_ends_the_session_and_the_holder(cli, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LAZ_LIVE_IDLE_S", "2")
    code, ready = cli("live", "start", "i1", cli.app)
    assert code == 0
    end = _end_of(_folder("i1"), 10)
    assert end and end["reason"] == "idle" and end["exit_code"] == 0
    assert _gone(ready["pid"], 5)


def test_a_do_longer_than_the_idle_limit_is_not_cut_off(cli, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LAZ_LIVE_IDLE_S", "4")      # not 1: on a loaded Mac the next command alone took 1.4 s to start
    monkeypatch.setenv("LAZ_FAKE_RUN_S", "6")
    assert cli("live", "start", "i2", cli.app)[0] == 0
    code, did = cli("live", "do", "i2", "wait 3", "--embed", "none")
    assert code == 0 and did["frames"] == 3, did
    end = _end_of(_folder("i2"), 10)
    assert end and end["reason"] == "idle"


def test_idle_0_never_ends(cli, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("LAZ_LIVE_IDLE_S", raising=False)
    code, ready = cli("live", "start", "i3", cli.app, "--idle", 0)
    assert code == 0
    time.sleep(3)
    assert live._alive(_folder("i3")) and not (_folder("i3") / "end.json").exists()
    cli("live", "stop", "i3")


# ---- step 4: ALONE ----
def _alone(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, present: bool) -> Path:
    marker = tmp_path / "alone" / "ALONE"
    marker.parent.mkdir(exist_ok=True)
    if present:
        marker.write_text("x")
    monkeypatch.setenv("LAZ_LIVE_ALONE_FILE", str(marker))
    monkeypatch.setenv("LAZ_LIVE_ALONE_S", "0.5")
    monkeypatch.delenv("LAZ_LIVE_ALONE_OK", raising=False)
    return marker


def test_alone_file_blocks_start_and_leaves_no_holder(cli, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _alone(tmp_path, monkeypatch, True)
    code, refused = cli("live", "start", "a1", cli.app)
    assert code == 13 and "PC reserved (ALONE)" in refused["error"]["message"]
    root = live.live_root()
    assert not any((p / "holder.lock").exists() or (p / "holder.json").exists()
                   for p in root.iterdir() if p.is_dir() and p.name != "slots")


def test_alone_ok_lets_the_owner_start_and_stay(cli, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _alone(tmp_path, monkeypatch, True)
    monkeypatch.setenv("LAZ_LIVE_ALONE_OK", "1")
    code, ready = cli("live", "start", "a2", cli.app)
    assert code == 0, ready
    time.sleep(3)
    assert live._alive(_folder("a2")) and not (_folder("a2") / "end.json").exists()
    cli("live", "stop", "a2")


def test_alone_appearing_during_a_do_ends_the_session_after_it(cli, tmp_path: Path,
                                                               monkeypatch: pytest.MonkeyPatch) -> None:
    marker = _alone(tmp_path, monkeypatch, False)
    monkeypatch.setenv("LAZ_FAKE_RUN_S", "2")
    monkeypatch.setenv("LAZ_FAKE_RUN_TOUCH", str(marker))      # appears once the step runs, however slow the client is
    code, ready = cli("live", "start", "a3", cli.app, "--sd-seed", _seeded(tmp_path))
    assert code == 0, ready
    assert not marker.exists()
    code, did = cli("live", "do", "a3", "wait 3", "--embed", "none")
    assert code == 0 and did["frames"] == 3, did
    assert marker.exists()
    end = _end_of(_folder("a3"), 15)
    assert end and end["reason"] == "alone" and end["exit_code"] == 0, end
    assert _gone(ready["pid"], 5)
    code, _ = cli("live", "copy-sd", "a3", "testapp/log.txt", tmp_path / "alone-out.txt")
    assert code == 0 and (tmp_path / "alone-out.txt").read_text() == "hello\n"


# ---- step 5: stale and killed holders ----
def test_a_killed_holder_is_dead_then_holder_died_then_moved_and_cleaned(cli, tmp_path: Path) -> None:
    code, ready = cli("live", "start", "k1", cli.app)
    assert code == 0 and cli("live", "do", "k1", "wait 3", "--embed", "none")[0] == 0
    liveproc.kill(ready["pid"])
    assert _gone(ready["pid"], 5)
    code, listing = cli("live", "list")
    assert {r["name"]: r["state"] for r in listing["sessions"]}["k1"] == "dead"
    code, did = cli("live", "do", "k1", "wait 1")
    print("holder-died do exit code:", code, "end exit_code:", did["end"]["exit_code"])
    assert code == 14 and did["end"]["reason"] == "holder-died" and did["end"]["exit_code"] == 13, did
    code, again = cli("live", "start", "k1", cli.app)
    assert code == 0, again
    code, listing = cli("live", "list", "--all")
    moved = [r["name"] for r in listing["sessions"] if r["name"].startswith("_ended/k1-")]
    assert len(moved) == 1, listing
    old = live.live_root() / moved[0]
    assert (old / "recipe-1.txt").is_file()
    cli("live", "stop", "k1")
    code, cleaned = cli("live", "clean")
    assert code == 0 and moved[0] in [r.replace("\\", "/") for r in cleaned["removed"]]
    assert (old / "recipe-1.txt").is_file() and not (old / "session.json").exists()
    code, cleaned = cli("live", "clean", "--all")
    assert code == 0 and not old.exists() and not _folder("k1").exists()


def test_clean_keeps_end_json_of_a_stopped_session(cli) -> None:
    cli("live", "start", "k2", cli.app)
    cli("live", "do", "k2", "wait 2", "--embed", "none")
    cli("live", "stop", "k2")
    code, cleaned = cli("live", "clean")
    assert code == 0 and "k2" in cleaned["removed"]
    assert (_folder("k2") / "end.json").is_file() and (_folder("k2") / "recipe-1.txt").is_file()


def test_m7_a_start_survives_a_probe_holding_start_lock(env, monkeypatch) -> None:  # noqa: F811
    """m7: ``list``/``clean`` take ``start.lock`` for a moment; a start that meets it retries instead of failing."""
    import threading
    from libazahar import _slots, live
    real = _slots.try_lock
    seen = {"misses": 0}

    def flaky(path):
        if path.name == "start.lock" and seen["misses"] < 3:
            seen["misses"] += 1
            return None                                        # a probe holds it
        return real(path)

    monkeypatch.setattr(live._slots, "try_lock", flaky)
    session = live.start("m7a", env)
    try:
        assert seen["misses"] == 3
    finally:
        session.stop()


def test_clean_takes_a_folder_whose_time_is_ahead_of_the_clock(env) -> None:  # noqa: F811
    folder = live.live_root() / "ahead"
    folder.mkdir(parents=True)
    (folder / "end.json").write_text("{}")
    later = time.time() + 30
    os.utime(folder, (later, later))
    assert live.clean(all=True, older_than_h=1) == []
    assert live.clean(all=True) == ["ahead"]


def test_m7_clean_skips_a_name_whose_claim_is_held(env) -> None:  # noqa: F811
    from libazahar import _slots, live
    root = live.live_root()
    (root / "m7b").mkdir(parents=True)
    (root / "m7b" / "end.json").write_text("{}")
    claim = _slots.try_lock(root / ".m7b.claim")
    try:
        assert live.clean(all=True) == []
        assert (root / "m7b").exists()
    finally:
        claim.release()
    assert live.clean(all=True) == ["m7b"]
