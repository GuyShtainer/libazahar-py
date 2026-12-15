"""Phase 11 L1 gate: memory domains and search on the live test app (our core). Numbers go to runs/p11/p11-mem/."""
from __future__ import annotations

import time
from pathlib import Path

import pytest

import d_helpers as dh
from libazahar.elf import symbols
from test_memory_live import boot, start_addrs

pytestmark = pytest.mark.slow
OUT = Path(__file__).resolve().parents[2] / "runs" / "p11" / "p11-mem"
REPO = Path(__file__).resolve().parents[2]


def note(line: str) -> None:
    import sys
    print(line, file=sys.stderr)
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / "live-numbers.txt", "a", encoding="utf-8") as handle:
        handle.write(line + "\n")


def test_domains_and_search(host_paths, lazpy_core, workdir, seed):
    emu, glob, heap = boot(host_paths, lazpy_core, workdir, seed)
    with emu:
        doms = emu.memory.domains()
        note("domains: " + " ".join(f"{d.name}@{d.base:#x}+{d.size:#x}" for d in doms))
        names = {d.name.split(".")[0] for d in doms}
        assert "heap" in names and "vram" in names and "stack" in names
        spans = sorted((d.base, d.end) for d in doms)
        assert all(a[1] <= b[0] for a, b in zip(spans, spans[1:])), "domains overlap (alias duplicates)"
        assert emu.memory.domain("stack").end == 0x10000000
        assert emu.memory.domains() is emu.memory.domains()          # cached
        emu.run(1)
        log = emu.workdir / "host.log"
        before = len(log.read_text(errors="replace").splitlines())
        # frame counter: the record's frame field (offset 4) at the global and at the heap copy
        frame0 = emu.memory.u32(glob + 4)
        started = time.time()
        found = emu.memory.search(frame0)
        note(f"search 1 (default domains): {len(found)} hits, {found.bytes_scanned} bytes, {time.time() - started:.1f} s, load-dependent")
        emu.run(15)
        frame1 = emu.memory.u32(glob + 4)
        found.narrow("equal", frame1)
        emu.run(15)
        frame2 = emu.memory.u32(glob + 4)
        found.narrow("equal", frame2)
        note(f"frame counter {frame0} -> {frame1} -> {frame2}: {[hex(a) for a in found]}")
        # the exact two-address set needs an app whose only frame-tracking words are those two; the current app has
        # other counters (stack/heap temporaries) that track the frame too: the gate here is "both in, few extras"
        extras = sorted(set(found) - {glob + 4, heap + 4})
        note(f"extras beyond the two record addresses: {[hex(a) for a in extras]}")
        assert {glob + 4, heap + 4} <= set(found) and len(found) <= 8
        after = len(log.read_text(errors="replace").splitlines())
        note(f"host.log lines added by the default search and narrowing: {after - before}")
        assert after - before < 20
        # the cache is dropped by run, so the list is rebuilt (and still equal) afterwards
        assert emu.memory.domains() == doms


def test_cheatword(host_paths, lazpy_core, workdir, seed):
    elf = REPO / "build" / "testapp.elf"
    table = symbols(elf)
    if "g_cheat_word" not in table:
        pytest.skip("test app without phase 11 hooks (no g_cheat_word): pending D1")
    emu, glob, heap = boot(host_paths, lazpy_core, workdir, seed)
    with emu:
        found = emu.memory.search(0x1A2B3C4D)
        assert list(found) == [table["g_cheat_word"].addr]
