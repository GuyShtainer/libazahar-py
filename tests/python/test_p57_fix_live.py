"""Phase 57 part 1, what its as-built review found that needs the real core: a jump to another title and a read-only
card. No window; nothing leaves the computer."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

from libazahar import Emulator, Rewind, StateError
from test_p57_changed_live import STORED, boot, store_of_watch_word, sym
from test_p53_lib_live import REPO, TITLE, apps, core_version, seed

pytestmark = pytest.mark.slow


def test_a_question_does_not_load_a_point_of_another_title(tmp_path: Path) -> None:
    app, elf = apps()
    cia = REPO / "build" / "testapp-files.cia"
    assert cia.is_file(), "run make testapp-files"
    with Emulator(app, tmp_path / "work", elf=elf, home=True, installed=[cia], rewind=Rewind(every=20, debug=True),
                  sd_seed=seed(tmp_path, f"jump=60:{TITLE:016x}\n")) as emu:
        core_version(emu)
        emu.run(30)
        emu.run(100)
        assert emu.running.title_id == TITLE, emu.running
        first = emu.run(1)
        assert first.frames == 1
        titles = {point.title for point in emu._rewind.ring.points}
        print("points:", [(p.frame, p.title and hex(p.title)) for p in emu._rewind.ring.points])
        assert len(titles) == 2, titles                         # both sides of the jump are kept
        frame = emu.frame_total
        unwritten = emu.memory.read(0x100000, 4)                # code: not written since
        change = emu.past.changed(0x100000)
        print(change)
        assert not emu.closed and emu.frame_total == frame and emu.memory.read(0x100000, 4) == unwritten
        assert change.by == "none" and "another title" in change.note, change
        assert emu.past.fault() is None
        assert emu.frame_total == frame and emu.running.title_id == TITLE
        emu.run(5)
        assert emu.frame_total == frame + 5


@pytest.mark.skipif(sys.platform == "win32", reason="Windows has no sd_read_only")
def test_a_read_only_card_saves_no_point_and_refuses_a_question(tmp_path: Path) -> None:
    app, elf = apps()
    with Emulator(app, tmp_path / "work", elf=elf, rewind=Rewind(every=10, debug=True),
                  sd_seed=seed(tmp_path, "seed=1\n")) as emu:
        core_version(emu)
        emu.run(5)
        emu.sd_read_only(True)
        kept = [point.frame for point in emu._rewind.ring.points]
        emu.run(30)
        assert not emu.closed and emu.frame_total == 35
        assert [point.frame for point in emu._rewind.ring.points] == kept, "no point while the card is read-only"
        for ask in (lambda: emu.past.changed(0x100000), emu.past.fault, emu.past.stop):
            with pytest.raises(StateError, match="read-only"):
                ask()
        assert not emu.closed and emu.frame_total == 35
        emu.sd_read_only(False)
        emu.run(30)
        assert len(emu._rewind.ring.points) > len(kept), "points again once the card is writable"
        assert emu.past.changed(0x100000).by == "none"


def test_a_users_watchpoint_and_a_step_over_the_store(host_paths, lazpy_core, workdir) -> None:
    with boot(host_paths, lazpy_core, workdir, {"watch": 1}, rewind=Rewind(every=60, keep=6, debug=True)) as emu:
        word, pc = sym("watch_word"), store_of_watch_word()
        emu.run(65)                                         # past the app's own start, which writes it too
        emu.watchpoints.add(word, 4, "w")                   # the very value that is asked about
        emu.watchpoints.add(sym("origin_file_word"), 4, "w")
        assert emu.run(105).stopped_by == "watchpoint"
        emu.run(170 - emu.frame_total)
        found = emu.past.changed("watch_word")
        assert (found.by, found.sure, found.pc) == ("store", True, pc), found
        assert len(emu.watchpoints) == 2 and emu.frame_total == 170
        emu.back(170 - found.frame + 5)
        assert emu.memory.u32(word) == 0
        emu.watchpoints.clear()
        emu.breakpoints.add(pc)
        assert emu.run(30).stopped_by == "breakpoint"
        emu.breakpoints.remove(pc)
        emu.step()                                          # the store is made by a step of the script's
        assert emu.memory.u32(word) == STORED
        emu.run(170 - emu.frame_total)
        stepped = emu.past.changed("watch_word")
        print(stepped)
        assert (stepped.by, stepped.sure, stepped.pc, stepped.frame) == ("store", False, pc, found.frame), stepped
        emu.past.changed("watch_word", go=True)
        assert emu.regs().pc == pc + 4 and emu.memory.u32(word) == STORED
