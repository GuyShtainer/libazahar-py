# SPDX-License-Identifier: GPL-3.0-or-later
"""Phase 57, backwards debugging on the test app (A6, A7 of the plan): a crash is a place to go back from, and
past.fault() names the access to memory that is not there (key origin=F: a read at 0x000BAD00 in the app's frame F)."""
from __future__ import annotations

from pathlib import Path

import pytest

from libazahar import Rewind
from test_p57_changed_live import boot

pytestmark = pytest.mark.slow
F = 40
BAD = 0x000BAD00


def test_a6_a_crash_is_a_place_to_go_back_from(host_paths, lazpy_core: Path, workdir: Path):
    with boot(host_paths, lazpy_core, workdir, {"origin": F}, rewind=Rewind(every=20, keep=6, debug=True)) as emu:
        emu.breakpoints.add("origin_copy")
        stopped = emu.run(F + 10)
        assert stopped.stopped_by == "breakpoint", stopped
        at_copy, copy_frame = emu.regs().pc, emu.frame_total
        crashed = emu.run(20)
        assert crashed.stopped_by == "app_crashed", crashed
        where, frame = (crashed.crash.pc, crashed.crash.exception), emu.frame_total

        found = emu.past.changed("origin_ptr")                      # the bad pointer: who stored it
        print(found)
        assert (found.by, found.sure) == ("store", True) and found.function.startswith("origin_copy"), found
        assert int.from_bytes(found.new, "little") == BAD
        source = emu.past.changed("origin_src")                     # and where that one got it
        print(source)
        assert (source.by, source.sure) == ("store", True) and source.function.startswith("origin_store"), source
        assert source.frame == found.frame - 1 and source.new == found.new
        assert emu.frame_total == frame and emu.regs(1) is not None

        assert emu.past.stop() == copy_frame and emu.regs().pc == at_copy
        emu.back(5)
        emu.breakpoints.remove("origin_copy")
        again = emu.run(30)
        assert again.stopped_by == "app_crashed", again
        assert (again.crash.pc, again.crash.exception) == where and emu.frame_total == frame


def test_a7_fault_names_the_frame_the_address_and_the_load(host_paths, lazpy_core: Path, workdir: Path):
    with boot(host_paths, lazpy_core, workdir, {"origin": F}, rewind=Rewind(every=20, keep=6, debug=True)) as emu:
        assert emu.past.__class__.__name__ == "Past"
        emu.run(F - 5)
        assert emu.past.fault() is None
        crashed = emu.run(20)
        assert crashed.stopped_by == "app_crashed", crashed
        frame = emu.frame_total
        fault = emu.past.fault()
        print(fault)
        assert fault is not None
        assert (fault.frame, fault.addr, fault.kind, fault.size) == (frame, BAD, "load", 4), fault
        assert fault.function.startswith("origin_use"), fault
        assert fault.pc_exact is emu.past._r.recorder.counts(), fault     # exact with a core that counts (lazpy.13)
        assert not fault.pc_exact or fault.pc == emu._address("origin_use") + 8, fault     # the ldr that fails
        assert emu.frame_total == frame
