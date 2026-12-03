"""E3 (docs/plans/phase-9.md row 904): a watch row is read on the frame the guest exits, so a value the guest wrote
just before it left reads back. The probe leaves its loop at ``exit_at`` frames; its ring header's ``head`` (frames
logged) is then ``exit_at``. Also after ``load_state`` with each flag."""
from __future__ import annotations

import pytest

import p9_probe as pp

pytestmark = pytest.mark.slow

EXIT_AT = 40
WATCH = [("g_probe_ring", 16)]                # the 64-byte header; word 4 is head
HEAD_WORD = 4
MAGIC_WORD = 0


def check_exit(result) -> None:
    assert result.stopped_by == "guest_exited", result.stopped_by
    assert result.watch, "no watch row came back with the guest's exit"
    last = result.watch[-1]
    assert last.status == 0, f"the exit row's status is {last.status}"
    magic, head = last.u32(0, MAGIC_WORD), last.u32(0, HEAD_WORD)
    pp.note(f"e3 exit rows={len(result.watch)} last frame={last.frame} magic=0x{magic:08X} head={head} "
            f"last_frame={result.last_frame}")
    assert magic == pp.pr.MAGIC, "the row read zeros: the guest's memory was gone at the exit"
    assert head == EXIT_AT, f"the probe's last row (head) reads {head}, expected {EXIT_AT}"
    assert last.frame == result.last_frame


@pytest.mark.parametrize("every", [1, 7], ids=["every-1", "every-7"])
def test_e3_last_row_read_at_exit(lazpy3_core, probe_app, workdir, every):
    with pp.boot_probe(probe_app, lazpy3_core, workdir, exit_at=EXIT_AT) as emu:
        check_exit(emu.run(200, watch=WATCH, watch_every=every))


@pytest.mark.parametrize("flags", [dict(exact_inputs=True), dict(stop_on_fault=True),
                                   dict(exact_inputs=True, stop_on_fault=True)], ids=["exact", "fault", "both"])
def test_e3_after_load_state_with_each_flag(lazpy3_core, probe_app, workdir, flags):
    with pp.boot_probe(probe_app, lazpy3_core, workdir, exit_at=EXIT_AT) as emu:
        emu.run(10)
        state = workdir / "e3.state"
        emu.save_state(state)
        emu.run(5)
        emu.load_state(state)
        check_exit(emu.run(200, watch=WATCH, watch_every=3, **flags))
