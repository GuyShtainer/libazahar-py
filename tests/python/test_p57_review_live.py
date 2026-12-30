# SPDX-License-Identifier: GPL-3.0-or-later
"""Phase 57, what the review of part 2 found: each test is one finding going wrong."""
from __future__ import annotations

import random
from pathlib import Path

import pytest

from libazahar import StateError, _gdb, _gdb_wire as wire, _reverse
from test_live_session_live import cli  # noqa: F401  (the real-core fixture)
from test_p57_back_live import boot, sym, value
from test_p57_gdb_live import debug_with_gdb

pytestmark = pytest.mark.slow


def run_to(emu, frame: int) -> None:
    """Run on to ``frame``, over the stops of the script's own lists."""
    while emu.frame_total < frame:
        emu.run(frame - emu.frame_total)


def word(number: int) -> bytes:
    return number.to_bytes(4, "little")


def test_an_exact_stop_puts_back_only_what_its_instruction_wrote(host_paths, lazpy_core, tmp_path: Path) -> None:
    """origin=130: frame 122 stores through a second mapping (not seen), frame 126 stores a pair, then three words."""
    pair, thrice, after = sym("origin_pair"), sym("origin_thrice"), sym("origin_after_mirror")
    with boot(host_paths, lazpy_core, tmp_path, 100, origin=130) as emu:
        emu.run(30)
        mirrored = value(emu, sym("origin_mirrored"))
        emu.watchpoints.add(pair, 8, "r")           # listed, and written by an instruction that is not stopped at
        emu.watchpoints.add(thrice, 4, "w")
        for _ in range(3):
            first = emu.past.cont()
        assert (first.reason, first.addr, first.frame) == ("watchpoint", thrice, 127), first
        assert (value(emu, pair), value(emu, pair + 4)) == (0x44440000 + 126, 0x55550000 + 126)
        emu.run(1)
        assert value(emu, pair) == 0x44440000 + 126
        emu.watchpoints.clear()
        emu.watchpoints.add(mirrored, 4, "w")       # the store to it went through the other mapping
        emu.watchpoints.add(after, 4, "w")
        place = emu.past.cont()
        assert (place.reason, place.addr, place.frame) == ("watchpoint", after, 123), place
        assert value(emu, mirrored) == 0x11110000 + 122


def test_step_after_cont_counts_the_hits_cont_counted(host_paths, lazpy_core, tmp_path: Path) -> None:
    """hooks_frame and then origin_frame are reached once a frame."""
    with boot(host_paths, lazpy_core, tmp_path, 100, bp=1, origin=1000) as emu:
        emu.run(5)
        emu.breakpoints.add(sym("hooks_frame"))
        emu.breakpoints.add(sym("origin_frame"))
        place = emu.past.cont()
        assert (place.reason, place.pc) == ("breakpoint", sym("origin_frame")), place
        frame, called_from = emu.frame_total, emu.regs().r[14] - 4
        stepped = emu.past.step()
        assert (stepped.pc, emu.frame_total) == (called_from, frame), (stepped, place)


def test_the_rest_of_a_stopped_instruction_is_still_seen(host_paths, lazpy_core, tmp_path: Path) -> None:
    """The script's watch on the first word of an STM stops a run inside it; the second word is written after."""
    pair = sym("origin_pair")
    with boot(host_paths, lazpy_core, tmp_path, 100, origin=130) as emu:
        emu.run(10)
        emu.watchpoints.add(pair, 4, "w")
        assert emu.run(40).stopped_by == "watchpoint"
        emu.run(3)
        place = emu.past.last(pair + 4, go=False)
        assert (place.reason, place.frame, place.value) == ("watchpoint", 127, word(0)), place


def test_a_way_back_that_does_not_arrive_is_refused(host_paths, lazpy_core, tmp_path: Path, monkeypatch) -> None:
    """A history that lacks what cont() listed replays to another place: step() must not call it the past."""
    history = _reverse.Reverse._history

    def forgetful(work, walk, *args):
        walk.item = lambda matcher: None
        return history(work, walk, *args)

    monkeypatch.setattr(_reverse.Reverse, "_history", forgetful)
    with boot(host_paths, lazpy_core, tmp_path, 100, bp=1, origin=1000) as emu:
        emu.run(5)
        emu.breakpoints.add(sym("hooks_frame"))
        emu.breakpoints.add(sym("origin_frame"))
        emu.past.cont()
        with pytest.raises(StateError, match="did not arrive|stops was not met|another way"):
            emu.past.step()


def test_a_write_beside_the_asked_bytes_is_not_theirs(host_paths, lazpy_core, tmp_path: Path) -> None:
    """A word the script watches ends where the asked one starts; one STM writes two words; STREX is never exact and
    lies frames before the stop of the script's that ended the same run."""
    pair, thrice = sym("origin_pair"), sym("origin_thrice")
    with boot(host_paths, lazpy_core, tmp_path, 100, origin=130) as emu:
        emu.watchpoints.add(thrice, 4, "w")     # listed while the frames run: a replay lists it too
        run_to(emu, 130)
        nobody = emu.past.last(thrice + 4, go=False)
        assert nobody.reason == "history_start", nobody
        emu.watchpoints.clear()
        emu.watchpoints.add(pair, 4, "w")           # the STM's first word: its second is the one asked about
        second = emu.past.last(pair + 4, go=False)
        assert (second.reason, second.frame, second.value) == ("watchpoint", 127, word(0)), second
        emu.watchpoints.clear()
        late = emu.past.last("origin_strex_word")
        assert late.reason == "watchpoint" and "has already run" in (late.note or ""), late
        code = value(emu, late.pc)
        assert late.pc != emu.regs().pc and code & 0x0FF00FF0 == 0x01800F90, (late, hex(code))     # the STREX itself


def test_a_question_adds_its_watch_beside_one_of_another_kind(host_paths, lazpy_core, tmp_path: Path) -> None:
    """The point the replay starts at holds a read watch of the script's on the asked word, since removed."""
    thrice = sym("origin_thrice")
    with boot(host_paths, lazpy_core, tmp_path, 100, origin=150) as emu:
        emu.watchpoints.add(thrice, 4, "r")
        emu.run(48)
        emu.watchpoints.remove(thrice)
        emu.run(2)
        place = emu.past.last(thrice, go=False)
        assert (place.reason, place.frame, place.value) == ("watchpoint", 147, word(146 + 1)), place


def test_fault_is_the_first_bad_load_of_its_frame(host_paths, lazpy_core, tmp_path: Path) -> None:
    """misses=126: one load runs five times, over a bad address the 2nd, 4th and 5th time."""
    with boot(host_paths, lazpy_core, tmp_path, 100, misses=126) as emu:
        emu.run(30)
        found = emu.past.fault()
        assert found.pc_exact and found.function.startswith("origin_load"), found
        there = emu.past.fault(go=True)
        assert there == found and emu.frame_total == found.frame - 1 == 126, (there, found, emu.frame_total)
        assert (emu.regs().pc, value(emu, sym("origin_miss_at"))) == (found.pc, 1)


def test_fault_says_that_go_did_not_move_it(host_paths, lazpy_core, tmp_path: Path, monkeypatch) -> None:
    """An access the walk met but did not count (forced here) is named, and the guest cannot be taken before it."""
    with boot(host_paths, lazpy_core, tmp_path, 100, misses=126) as emu:
        keep = _reverse.Counted._keep
        monkeypatch.setattr(_reverse.Counted, "_keep",
                            lambda self, found: None if found.matcher.cls == "f" else keep(self, found))
        emu.run(30)
        stood = (emu.frame_total, emu.cycles)
        found = emu.past.fault(go=True)
        assert found is not None and "did not move" in getattr(found, "note", ""), found
        assert (emu.frame_total, emu.cycles) == stood


def test_last_that_finds_nothing_keeps_the_guest_and_the_past(host_paths, lazpy_core, tmp_path: Path) -> None:
    with boot(host_paths, lazpy_core, tmp_path, 100) as emu:
        emu.run(30)
        frame, kept, pc = emu.frame_total, emu.rewind_range, emu.regs().pc
        place = emu.past.last("origin_thrice", go=True)        # never written without origin=F
        assert place.reason == "history_start", place
        assert (emu.frame_total, emu.rewind_range, emu.regs().pc) == (frame, kept, pc)


def test_gdb_reverse_step_ends_at_a_refusal(host_paths, lazpy_core, tmp_path: Path, monkeypatch) -> None:
    """GDB asks for one more instruction back until the line changes: a refusal must end that."""
    with boot(host_paths, lazpy_core, tmp_path, 100) as emu:
        emu.run(30)
        assert emu.past.cont().reason == "history_start"
        said = debug_with_gdb(emu, ["reverse-step", "print 7"], monkeypatch, limit=60)
        assert "replaylog:begin;" in said["packets"], said
        assert said["print 7"].endswith("= 7"), said


def test_gdb_a_ctrl_c_during_a_walk_ends_it_with_sigint(host_paths, lazpy_core, tmp_path: Path, monkeypatch) -> None:
    walk = _gdb.Session._continue_back

    def pressed(session):
        session.events.append((wire.INTERRUPT, b""))            # what the socket reader queues for 0x03
        return walk(session)

    monkeypatch.setattr(_gdb.Session, "_continue_back", pressed)
    with boot(host_paths, lazpy_core, tmp_path, 100) as emu:
        emu.run(10)
        said = debug_with_gdb(emu, ["reverse-continue"], monkeypatch, limit=60)
        assert "SIGINT" in said["reverse-continue"], said


def test_last_after_going_back_counts_the_known_runs_from_one(host_paths, lazpy_core, tmp_path: Path) -> None:
    """The second question replays a run whose stop number the first one counted from a fresh start."""
    published = sym("g_frame_pub")
    with boot(host_paths, lazpy_core, tmp_path, 100, bp=1, origin=1000) as emu:
        emu.run(15)
        first = emu.past.last(sym("origin_frame"), kind="x", go=True)
        seen = emu.past.last(published, go=False)
        assert (seen.frame, int.from_bytes(seen.value, "little")) == (first.frame, value(emu, published) - 1)
        there = emu.past.last(published, go=True)
        assert (there.frame, there.value) == (seen.frame, seen.value)
        assert value(emu, published) == int.from_bytes(seen.value, "little")


def test_a_place_before_where_step_left_the_guest_is_met(host_paths, lazpy_core, tmp_path: Path) -> None:
    """step() ends a run of its own making; a later question stops short of its end."""
    hooks = sym("hooks_frame")
    with boot(host_paths, lazpy_core, tmp_path, 100, bp=1, origin=1000) as emu:
        emu.run(5)
        emu.past.step()
        place = emu.past.last(hooks, kind="x", go=True)
        assert (place.frame, place.pc) == (105, hooks)


def test_a_store_a_step_stopped_inside_is_still_found(host_paths, lazpy_core, tmp_path: Path) -> None:
    """step() ends at the script's watch inside an STM; its other word is a step's place, which has no hit number."""
    pair = sym("origin_pair")
    with boot(host_paths, lazpy_core, tmp_path, 100, origin=130) as emu:
        emu.run(20)
        emu.breakpoints.add(sym("origin_frame"))
        while emu.frame_total < 126:
            emu.run(10)
        emu.watchpoints.add(pair, 4, "w")
        for _ in range(200):
            emu.step()
            if emu._stop is not None and emu._stop.reason == "watchpoint":
                break
        assert emu._stop is not None and emu._stop.reason == "watchpoint", emu._stop
        emu.breakpoints.clear()
        run_to(emu, 129)
        found = emu.past.last(pair + 4, go=False)
        assert (found.reason, found.frame) == ("watchpoint", 127)


def test_a_random_walk_lands_where_a_count_of_its_places_says(host_paths, lazpy_core, tmp_path: Path) -> None:
    """45 operations, fixed seed. Four places, each met once a frame, in this order; ``at`` is (frame, how many of
    the four are behind the guest in it)."""
    items = [("hooks_frame", "x"), ("g_frame_pub", "w"), ("origin_frame", "x"), ("origin_rewrites", "w")]
    places = [sym(name) for name, _ in items]
    rnd = random.Random(5)
    with boot(host_paths, lazpy_core, tmp_path, 100, bp=1, rewrite=1) as emu:
        emu.run(30)
        at = (emu.frame_total, len(items))
        for turn in range(45):
            op = rnd.choice(["last", "last", "last", "cont", "step", "run"])
            if at[0] < 60 or op == "run":
                run_to(emu, min(emu.frame_total + rnd.randint(2, 15), 130))
                at = (emu.frame_total, len(items))
                continue
            if op == "step":                        # a step ends between places: go back to a known one
                stood = (emu.regs().pc, emu.cycles)
                emu.past.step(rnd.randint(1, 3))
                assert (emu.regs().pc, emu.cycles) != stood, turn
                place = emu.past.last(places[0], kind="x", go=True)
                assert place.frame in (at[0], at[0] - 1), (turn, place, at)
                at = (place.frame, 0)
                continue
            asked = [rnd.randrange(len(items))] if op == "last" else rnd.sample(range(len(items)), 2)
            if op == "last":
                place = emu.past.last(places[asked[0]], kind=items[asked[0]][1], go=True)
            else:
                for k in asked:
                    if items[k][1] == "x":
                        emu.breakpoints.add(places[k])
                    else:
                        emu.watchpoints.add(places[k], 4, "w")
                place = emu.past.cont()
                emu.breakpoints.clear()
                emu.watchpoints.clear()
            want = max((at[0] - (0 if k < at[1] else 1), k) for k in asked)
            assert (place.frame, places.index(place.addr)) == want, (turn, op, asked, at, place)
            at = want


def test_a_stop_leaves_a_word_its_instruction_did_not_write(host_paths, lazpy_core, tmp_path: Path) -> None:
    """One watch of two words. In one turn the first is written through a second mapping (not seen), then the second
    directly: the stop at that store puts its own bytes back, not the whole range."""
    at = sym("origin_frame") + 0x2BC                # the stmia of the pair, run once
    code = [0xE5912018, 0xE3A0340E, 0xE5835000, 0xE5825004]  # ldr r2,[r1,#24]; mov r3,#0x0e000000; 2 stores of r5
    with boot(host_paths, lazpy_core, tmp_path, 100, origin=146) as emu:
        assert value(emu, at) == 0xE880000C, hex(value(emu, at))
        emu.memory.write(at, b"".join(word(c) for c in code))
        emu.run(48)
        mirrored = value(emu, sym("origin_mirrored"))
        words = lambda: (value(emu, mirrored), value(emu, mirrored + 4))
        now = words()
        assert now[0] == now[1] != 0x11110000 + 138
        emu.watchpoints.add(mirrored, 8, "w")
        assert emu.past.cont().reason == "watchpoint"
        assert words() == (now[0], 0)               # the mirrored store has run, the stopped one has not
        emu.watchpoints.clear()
        emu.run(2)
        assert words() == now


def test_the_other_word_is_known_after_going_back_and_on(host_paths, lazpy_core, tmp_path: Path) -> None:
    """No watch of the script's: the stop inside the STM is a question's own, and the counting starts anew before the
    rest of that instruction runs."""
    pair, thrice = sym("origin_pair"), sym("origin_thrice")
    with boot(host_paths, lazpy_core, tmp_path, 100, origin=130) as emu:
        emu.run(29)
        emu.past.last(pair, go=True)
        run_to(emu, 129)
        emu.past.last(thrice, go=True)
        found = emu.past.last(pair + 4, go=False)
        assert (found.reason, found.frame) == ("watchpoint", 127)


def test_the_other_word_is_known_with_a_watch_on_the_first(host_paths, lazpy_core, tmp_path: Path) -> None:
    pair, thrice = sym("origin_pair"), sym("origin_thrice")
    with boot(host_paths, lazpy_core, tmp_path, 100, origin=130) as emu:
        emu.run(10)
        emu.watchpoints.add(pair, 4, "w")
        assert emu.run(40).stopped_by == "watchpoint"
        emu.run(3)
        emu.past.last(thrice, go=True)
        found = emu.past.last(pair + 4, go=False)
        assert (found.reason, found.frame) == ("watchpoint", 127)


def test_an_older_writer_is_not_named_for_the_other_word(host_paths, lazpy_core, tmp_path: Path) -> None:
    """Frame 124 writes the second word too: that older write must not be the answer for frame 127's."""
    pair, thrice = sym("origin_pair"), sym("origin_thrice")
    at = sym("origin_frame") + 0x12C
    with boot(host_paths, lazpy_core, tmp_path, 100, origin=130) as emu:
        assert value(emu, at) == 0xE2832024, hex(value(emu, at))
        emu.memory.write(at, word(0xE5835030) + word(0xEAFFFFBA))       # frame 124: str r5,[pair+4]
        emu.run(10)
        emu.watchpoints.add(pair, 4, "w")
        assert emu.run(40).stopped_by == "watchpoint"
        emu.run(3)
        emu.past.last(thrice, go=True)
        found = emu.past.last(pair + 4, go=False)
        assert (found.reason, found.frame) == ("watchpoint", 127)
