# SPDX-License-Identifier: GPL-3.0-or-later
"""Phase 57, backwards debugging on the test app (A2, A3 of the plan): emu.past.changed() names the storing instruction,
and a replay that does not go the way the run went is refused."""
from __future__ import annotations

import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest

import testapp_log as tl
from conftest import need_source_app
from libazahar import Emulator, Rewind, StateError
from libazahar import elf as elfmod

pytestmark = pytest.mark.slow
REPO = Path(__file__).resolve().parents[2]
ELF = REPO / "build" / "testapp.elf"
STORED = 0xC0FFEE00 + 150                       # watch=1: what hooks_frame stores into watch_word in frame 150
MIB = 0x100000


def sym(name: str) -> int:
    return elfmod.symbols(need_source_app(ELF))[name].addr


def boot(host_paths, lazpy_core: Path, workdir: Path, control: dict, **kwargs) -> Emulator:
    seed = workdir / "seed"
    tl.write_control(seed, **control)
    need_source_app(ELF)
    return Emulator(host_paths.app, workdir / "run", sd_seed=seed, core=lazpy_core, elf=ELF, **kwargs)


def store_of_watch_word() -> int:
    """The address of the instruction of hooks_frame that stores STORED into watch_word, read from the ELF: the load of
    the constant into a register, then the first store of that register through a base loaded from the literal pool."""
    bin_dir = Path(os.environ.get("DEVKITARM", "/opt/devkitpro/devkitARM")) / "bin"
    name = "arm-none-eabi-objdump"
    tool = shutil.which(name, path=str(bin_dir)) or shutil.which(name)   # a runner has it on PATH
    if tool is None:
        pytest.skip(f"needs {name}")
    text = subprocess.run([str(tool), "-d", "--disassemble=hooks_frame", str(ELF)], capture_output=True, text=True,
                          check=True).stdout
    words = {int(a, 16): int(v, 16) for a, v in re.findall(r"^\s*([0-9a-f]+):\s+[0-9a-f]{8}\s+\.word\s+0x([0-9a-f]+)",
                                                           text, re.M)}
    bases, value = {}, None
    for line in text.splitlines():
        load = re.match(r"\s*([0-9a-f]+):.*\tldr\t(\w+), \[pc, #\d+\]\s+@ ([0-9a-f]+)", line)
        if load:
            word = words.get(int(load[3], 16))
            if word == STORED:
                value = load[2]
            else:
                bases[load[2]] = word
            continue
        store = re.match(r"\s*([0-9a-f]+):.*\tstr\t(\w+), \[(\w+), #(\d+)\]", line)
        if store and store[2] == value and bases.get(store[3], 0) + int(store[4]) == sym("watch_word"):
            return int(store[1], 16)
    raise AssertionError("no store of the constant into watch_word found in hooks_frame")


def test_a3_changed_names_the_storing_instruction(host_paths, lazpy_core, workdir):
    with boot(host_paths, lazpy_core, workdir, {"watch": 1}, rewind=Rewind(every=60, keep=6, debug=True)) as emu:
        word = sym("watch_word")
        emu.run(140)
        stored_in = None
        while stored_in is None:                        # the frame of the store, seen forwards
            emu.run(1)
            assert emu.frame_total < 160
            if emu.memory.u32(word) == STORED:
                stored_in = emu.frame_total
        emu.run(170 - emu.frame_total)
        found = emu.past.changed("watch_word")
        print(found)
        assert (found.by, found.sure, found.hits) == ("store", True, 1), found
        assert (found.frame, found.old, found.new) == (stored_in, b"\0\0\0\0", STORED.to_bytes(4, "little")), found
        assert found.pc == store_of_watch_word(), f"{found.pc:#x} want {store_of_watch_word():#x}"
        assert found.function is not None and found.function.startswith("hooks_frame")
        assert emu.frame_total == 170 and emu.memory.u32(word) == STORED            # the guest stands where it stood

        gone = emu.past.changed("watch_word", go=True)                              # stay at the write
        assert (gone.frame, gone.pc) == (found.frame, found.pc), gone
        assert emu.frame_total == found.frame - 1 and emu.regs().pc == found.pc
        assert emu.memory.u32(word) == 0                # core lazpy.13: memory too is as before the store
        emu.run(175 - emu.frame_total)                                              # on, over the write
        assert emu.frame_total == 175 and emu.memory.u32(word) == STORED
        again = emu.past.changed("watch_word")                                      # the history holds the stay
        assert (again.frame, again.pc, again.sure) == (found.frame, found.pc, True), again


def test_a2_a_replay_that_goes_another_way_is_refused(host_paths, lazpy_core, workdir):
    with boot(host_paths, lazpy_core, workdir, {"watch": 1}, rewind=Rewind(every=60, keep=6, debug=True)) as emu:
        spot = sym("origin_file_word")                  # never written without origin=
        emu.run(165)
        emu._rewind.recorder.quiet = True
        emu.memory.write(spot, b"\x5a")               # a byte changed behind the history
        emu._rewind.recorder.quiet = False
        emu.run(5)
        with pytest.raises(StateError, match="the replay went another way between frame") as said:
            emu.past.changed("watch_word")
        print(said.value)
        assert re.search(rf"memory differs in the MiB at {spot // MIB * MIB:#x}", str(said.value)), said.value
        assert emu.frame_total == 170 and emu.memory.u8(spot) == 0x5A
        emu.run(5)
        assert emu.frame_total == 175
