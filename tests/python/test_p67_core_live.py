"""Phase 67 on the real core: the starved-thread watch and the counts of card work (core lazpy.17).

Needs our core (LAZ_CORE) and the source-built test apps in build/; skips on an older core."""
from __future__ import annotations

import struct
from pathlib import Path
from typing import Any, Dict

import pytest

import testapp_log
from conftest import REPO, need_source_app
from libazahar import CardGroup, CardWork, Emulator
from libazahar.errors import NeedsLazpyCore

pytestmark = pytest.mark.slow

NOTHING = CardGroup(0, 0, 0, 0, 0)


def _boot(host_paths: Any, tmp_path: Path, keys: Dict[str, object], **how: Any) -> Emulator:
    elf = need_source_app(host_paths.app.with_suffix(".elf"))      # starve=, poll= and reads= are in no release
    testapp_log.write_control(tmp_path / "seed", **keys)
    return Emulator(host_paths.app, tmp_path / "w", sd_seed=tmp_path / "seed", elf=elf, **how)


def _need_core(emu: Emulator) -> CardWork:
    try:
        return emu.card_work
    except NeedsLazpyCore as exc:
        pytest.skip(str(exc))


def test_a_starved_main_thread_is_named_and_the_pictures_stop(host_paths: Any, tmp_path: Path) -> None:
    with _boot(host_paths, tmp_path, {"draw": "3d", "starve": 60}) as emu:
        _need_core(emu)
        with emu.watch_threads() as watch, emu.count_pictures() as counted:
            emu.run(300)
        assert len(watch.found) == 1, watch.found
        found = watch.found[0]
        main = min(emu.threads(), key=lambda thread: thread.tid)
        assert (found.tid, found.running_function) == (main.tid, "starve_forever"), found
        assert found.seconds >= 2.0, found
        assert counted.longest_top[0] >= 200


def test_a_ready_thread_that_runs_between_the_looks_is_no_alarm(host_paths: Any, tmp_path: Path) -> None:
    """The main thread is busy across every frame end, so the thread below it is seen ready at one place each time."""
    with _boot(host_paths, tmp_path, {"poll": 1, "load": 3000}) as emu:
        _need_core(emu)
        with emu.watch_threads() as watch:
            emu.run(300)
        assert watch.found == ()


def test_an_app_that_ended_is_no_alarm(host_paths: Any, tmp_path: Path) -> None:
    """Its main thread stays ready for ever and may not be scheduled."""
    with _boot(host_paths, tmp_path, {"exit_at": 100}, after_end="stay") as emu:
        _need_core(emu)
        emu.run(200)
        before = emu.frame_total
        with emu.watch_threads() as watch:
            emu.run(30)
            assert emu.frame_total == before + 30              # frames still run after the end
            emu.run(270)
        assert watch.found == ()


def test_the_reads_of_one_file_are_counted_and_a_load_changes_nothing(host_paths: Any, tmp_path: Path) -> None:
    with _boot(host_paths, tmp_path, {"reads": "1000:2048"}) as emu:
        _need_core(emu)
        emu.save_state(tmp_path / "boot.state")
        emu.breakpoints.add("reads_begin")
        emu.breakpoints.add("reads_end")
        assert emu.run(600).stopped_by == "breakpoint"
        before = emu.card_work
        assert emu.run(6000).stopped_by == "breakpoint"
        after = emu.card_work
        opens, reads, read_bytes = struct.unpack("<3I", emu.memory.read("g_reads", 12))
        work = after - before
        assert work.sd == CardGroup(1, 1001, 4096000, 0, 0)
        assert (work.sd.opens, work.sd.reads, work.sd.read_bytes) == (opens, reads, read_bytes)
        assert (work.romfs, work.rest) == (NOTHING, NOTHING)
        emu.load_state(tmp_path / "boot.state")
        assert emu.card_work == after


def test_romfs_and_save_data_are_their_own_groups(host_paths: Any, tmp_path: Path) -> None:
    """testapp-files: one RomFS open; five reads of its tables, then a.txt, b.txt and 64 KiB of big.bin. Save data:
    save.txt is written once (5 bytes) and read once with room for 64."""
    app = REPO / "build" / "testapp-files.cia"
    need_source_app(app)
    with Emulator(app, tmp_path / "w") as emu:
        before = _need_core(emu)
        emu.run(200)
        work = emu.card_work - before
        assert work.sd == NOTHING
        assert work.romfs == CardGroup(1, 8, 65790, 0, 0)
        assert work.rest == CardGroup(2, 1, 5, 1, 5)
