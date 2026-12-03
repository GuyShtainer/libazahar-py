"""E1 (docs/plans/phase-9.md row 904): ``stop_on_fault=True`` stops the batch on the first CPU load or store of the guest
at an unmapped address. The probe app stores to address 4 inside ``probe_fault_here`` at a set frame. The ``pc`` is
approximate (the JIT block's PC), so the test asks only that it lies inside that function's range from the ELF."""
from __future__ import annotations

import pytest

import d_helpers as dh
import p9_probe as pp
from libazahar import GuestError, MemoryFault

pytestmark = pytest.mark.slow

FAULT_FRAME = 80
SAME = ("v", "s", "k", "t", "tx", "ty", "td", "cx", "cy")        # every record field of the test app's log


def test_e1_probe_store_stops_on_its_frame(lazpy3_core, probe_app, workdir):
    with pp.boot_probe(probe_app, lazpy3_core, workdir, fault_frame=FAULT_FRAME) as emu:
        result = emu.run(400, stop_on_fault=True)
        assert result.stopped_by == "fault", (result.stopped_by, result.message)
        fault = result.fault
        assert isinstance(fault, MemoryFault)
        ring = pp.read_ring(emu)
        sym = emu.symbols["probe_fault_here"]
        lo, hi = sym.addr, sym.addr + max(sym.size, 1)
        pp.note(f"e1 fault addr=0x{fault.addr:08X} pc=0x{fault.pc:08X} kind={fault.kind} size={fault.size} "
                f"count={fault.count} frame={fault.frame} last_frame={result.last_frame} "
                f"fn=[0x{lo:08X},0x{hi:08X}) head={ring.header.head} fault_state={ring.header.fault_state}")
        assert fault.addr == ring.header.fault_addr == 4
        assert fault.kind == "store" and fault.size == 4 and fault.count >= 1
        assert fault.frame == result.last_frame, "the batch must end on the frame of the fault"
        assert lo <= fault.pc < hi, f"pc 0x{fault.pc:08X} is outside probe_fault_here [0x{lo:08X}, 0x{hi:08X})"
        # the ring is complete up to the fault frame; the store itself acts as stock (an unmapped store is dropped), so
        # the guest has already come back from it when the host sees the stop at the end of that frame
        assert ring.header.head == FAULT_FRAME + 1
        assert ring.frames[-1].frame == FAULT_FRAME and ring.frames[-1].is_fault_frame
        assert ring.header.fault_state in (1, 2)
        # the fault is reported once: the next batch runs on, and the guest is then past it
        again = emu.run(10, stop_on_fault=True)
        assert again.fault is None or again.fault.frame > result.last_frame


def test_e1_without_the_flag_the_batch_runs_on(lazpy3_core, probe_app, workdir):
    """Same probe, no flag: no stop, no fault record, and the guest gets past the store (fault_state 2)."""
    with pp.boot_probe(probe_app, lazpy3_core, workdir, fault_frame=FAULT_FRAME) as emu:
        result = emu.run(150)
        assert result.stopped_by == "frames" and result.fault is None
        assert pp.read_ring(emu).header.fault_state == 2


def test_e1_stop_frame_is_the_frame_the_probe_reaches_its_fault(lazpy3_core, probe_app, workdir):
    """The frame of the stop equals the first host frame at which a run without the flag has logged the fault frame."""
    (workdir / "flag").mkdir()
    with pp.boot_probe(probe_app, lazpy3_core, workdir / "flag", fault_frame=FAULT_FRAME) as emu:
        stopped = emu.run(400, stop_on_fault=True).fault.frame
    (workdir / "plain").mkdir()
    with pp.boot_probe(probe_app, lazpy3_core, workdir / "plain", fault_frame=FAULT_FRAME) as emu:
        emu.run(40)
        while True:
            result = emu.run(1)
            if emu.memory.u32("g_probe_ring+16") >= FAULT_FRAME + 1:
                break
            assert result.last_frame < 400
    pp.note(f"e1 stop frame {stopped}, first frame with the fault slot logged (no flag) {result.last_frame}")
    assert stopped == result.last_frame


def rows(emu):
    frames, _ = dh.log_of(emu)
    return [tuple(r[key] for key in SAME) for r in frames]


def test_e1_negative_control_test_app(lazpy3_core, host_paths, workdir):
    """The main test app, 600 frames: no fault with the flag, and the same log as a run without it."""
    logs, results = [], []
    for name, flag in (("plain", False), ("flag", True)):
        folder = workdir / name
        folder.mkdir()
        with dh.boot(host_paths, folder) as emu:
            result = emu.run(600, stop_on_fault=flag)
            results.append(result)
            logs.append(rows(emu))
    assert [r.stopped_by for r in results] == ["frames", "frames"]
    assert results[1].fault is None
    assert logs[0] and logs[0] == logs[1], "stop_on_fault=True changed the guest's log"
    pp.note(f"e1 negative control: 600 frames, no fault, {len(logs[0])} log rows equal with and without the flag")
