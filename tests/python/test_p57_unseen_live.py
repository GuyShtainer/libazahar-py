# SPDX-License-Identifier: GPL-3.0-or-later
"""Phase 57, backwards debugging on the test app (A4, A5 of the plan): the ways of writing that changed() does not see,
and the writes it is not sure of (key origin=F)."""
from __future__ import annotations

from pathlib import Path

import pytest

from libazahar import Rewind
from test_p57_changed_live import boot

pytestmark = pytest.mark.slow
F = 40                                          # origin=F: the stores are in the app's frames F-8..F-4


def test_a4_and_a5_unseen_ways_and_unsure_writes(host_paths, lazpy_core: Path, workdir: Path):
    with boot(host_paths, lazpy_core, workdir, {"origin": F}, rewind=Rewind(every=60, keep=6, debug=True)) as emu:
        emu.run(F - 2)
        mirrored = emu.memory.u32("origin_mirrored")
        for name, place in (("a second mapping", mirrored), ("a file read", "origin_file_word")):     # A4
            found = emu.past.changed(place)
            print(name, found)
            assert (found.by, found.sure, found.hits, found.pc) == ("unseen", False, 0, None), (name, found)
            assert "no write by the app's code was seen" in found.note

        found = emu.past.changed("origin_thrice")                                                   # A5: three stores
        print("three stores", found)
        assert (found.by, found.sure, found.hits) == ("store", False, 3), found
        assert found.note == f"one of 3 writes in frame {found.frame}"
        assert int.from_bytes(found.new, "little") == int.from_bytes(emu.memory.read("origin_thrice", 4), "little")
        for name, place in (("a system call", "origin_sys_word"), ("an exclusive store", "origin_strex_word")):
            found = emu.past.changed(place)
            print(name, found)
            assert found.by == "store" and not found.sure and found.hits == 1, (name, found)
            assert found.note == "an exclusive store or a system call of this thread", (name, found)
        assert emu.frame_total == F - 2
