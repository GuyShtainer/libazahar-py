"""Phase 61, T3 through the ``Emulator`` on the stand-in client: the wanted and the sent input are two values, in a
whole run, a cut run, a refused frame, a debug stop, after ``back``, after a load and around ``set_input``."""
from __future__ import annotations

from pathlib import Path

import pytest

from libazahar import ArgumentError, Buttons, Circle, StateError, Thumb, _abi, _past, _rewind, _split, wireless
from libazahar._live_holder import Recipe
from libazahar._thumb import bend, circle_units
from libazahar.inputs import Held, fold, held_after
from test_p20_split import Spy
from test_p21_rewind import make
from test_p57_past import make_debug

PAD = Thumb(rest=(5, -3), jitter=1, reach=140, seed=7)
ITEMS = [(1, Circle(32767, 0)), (9, Buttons.A), (30, Circle(-20000, -20000)), (31, Buttons(0)), (50, Circle(0, 0))]


def sent_per_frame(log, first=1, last=60):
    """The state the core holds in each frame, from the log of what was sent."""
    now, out, changes = Held(), {}, dict(log)
    for frame in range(1, last + 1):
        now = changes.get(frame, now)
        if frame >= first:
            out[frame] = now
    return out


def thumbed(tmp_path, options=None, thumb=PAD):
    tmp_path.mkdir(exist_ok=True)
    emu, client = make(tmp_path, options)
    emu.thumb, emu._sent_log = thumb, []
    return emu, client


def whole(exact=True, thumb=PAD, frames=60):
    """What one run of ``frames`` must send and leave: (per frame, wanted at the end)."""
    records, wanted = fold(ITEMS, frames, Held())
    sent, last = bend(thumb, records, Held(), None, 0, frames, exact)
    log = [(sent[at], Held(*sent[at + 1:at + _abi.AZH_INPUT_INTS])) for at in range(0, len(sent), _abi.AZH_INPUT_INTS)]
    return sent_per_frame(log, last=frames), wanted


def run_items(emu, first, frames):
    """Run frames ``first``..``first+frames-1`` of ITEMS."""
    emu.run(frames, inputs=[(f - first + 1, item) for f, item in ITEMS if first <= f < first + frames],
            exact_inputs=True)


def test_one_run_of_60_equals_60_of_1_and_a_cut_run(tmp_path):
    expected, wanted = whole()
    assert len(set(expected.values())) > 20                          # the pad wobbles: the check is not empty
    for name, chunks, cut in (("whole", [60], 0), ("ones", [1] * 60, 0), ("cut", [60], 7)):
        emu, client = thumbed(tmp_path / name)
        if cut:
            _split.attach(emu, Spy(cut))
        at = 1
        for frames in chunks:
            run_items(emu, at, frames)
            at += frames
        assert sent_per_frame(emu._sent_log) == expected, name
        assert emu._held == wanted and emu._sent == expected[60] != wanted, name      # two values, not one
        assert len([1 for op, _ in client.requests if op == "run"]) == {"whole": 1, "ones": 60, "cut": 9}[name]


def recipe_of(log, path):
    """The state per frame of the live recipe made of ``log``, as the holder records it."""
    recipe = Recipe(path, [], 0)
    for frame, held in log:
        recipe.record(frame, held)
    return [(frame, held) for _, frame, held in recipe.entries]


@pytest.mark.parametrize("how", ["refused", "stop"])
def test_only_the_frames_that_ran_are_folded(tmp_path, how):
    expected, _ = whole()
    emu, client = thumbed(tmp_path)
    if how == "refused":
        client.fail["run"] = [ArgumentError("frame 30: the core refused it")]
        with pytest.raises(ArgumentError):
            run_items(emu, 1, 60)
        ran = 30                                                     # the inputs of the refused frame are held too
        client.final_frame_total = 29                                # as the map counts; the stand-in does not
    else:
        client.script = [{"frames": 29, "stop": _abi.AZH_STOP_BREAKPOINT, "open": 1}]
        run_items(emu, 1, 60)
        ran = 30                                                     # the open frame has its input already
    records, _ = fold(ITEMS, 60, Held())
    assert emu._held == held_after(records, ran, Held()) and emu._sent == expected[ran]
    assert sent_per_frame(emu._sent_log, last=ran) == {f: expected[f] for f in range(1, ran + 1)}
    assert max(f for f, _ in emu._sent_log) <= ran                   # and nothing of a frame that did not run
    # going on: frame 30, where the stick moves, already has its input, so the whole is what one run would have sent
    run_items(emu, ran, 61 - ran)
    assert sent_per_frame(emu._sent_log) == expected
    assert sent_per_frame(recipe_of(emu._sent_log, tmp_path / "recipe.txt")) == expected


def test_back_gives_the_same_jitter_and_both_values(tmp_path):
    emu, _ = thumbed(tmp_path, _rewind.Rewind(every=20))
    run_items(emu, 1, 35)
    then = (emu._held, emu._sent)
    run_items(emu, 36, 25)
    first = sent_per_frame(emu._sent_log)
    assert _rewind.back(emu, 25) == 35 and (emu._held, emu._sent) == then and emu.thumb is PAD
    assert emu._held != emu._sent
    del emu._sent_log[:]
    run_items(emu, 36, 25)
    assert sent_per_frame([(35, then[1])] + emu._sent_log, first=36) == {f: first[f] for f in range(36, 61)}
    # back by one frame: the frame run again is bent again, not taken for one the guest is already in
    assert _rewind.back(emu, 1) == 59
    del emu._sent_log[:]
    run_items(emu, 60, 1)
    assert emu._sent == first[60] != first[59]


@pytest.mark.parametrize("debug, off", [(False, False), (True, False), (True, True)], ids=["plain", "debug", "off"])
def test_a_back_whose_load_is_refused_changes_nothing(tmp_path, debug, off):
    emu, client = (make_debug if debug else make)(tmp_path, _rewind.Rewind(every=20, debug=debug))
    emu.thumb, client._crash = PAD, None
    emu.run(45, inputs=[(1, Circle(10000, 0))], exact_inputs=True)
    emu.run(5, inputs=[(1, Circle(-32767, 0)), (1, Buttons.A)], exact_inputs=True)
    if off:
        emu.thumb = None
        emu.run(1)
    before = (emu.frame_total, emu._held, emu._sent)
    client.fail["load_state"] = [StateError("damaged")]
    with pytest.raises(StateError, match="the point was not loaded"):
        emu.back(25)
    assert (emu.frame_total, emu._held, emu._sent) == before and emu._held != emu._sent
    assert emu.thumb is (None if off else PAD)
    given = [args[0] for op, args in client.requests if op == "set_input"][-1:]
    assert not debug or given[0][1:] == emu._core_held().as_record(0)[1:]              # and the core holds just that


@pytest.mark.parametrize("thumb", [Thumb(rest=(5, -3)), None], ids=["thumb", "none"])
def test_going_back_into_an_open_frame_keeps_what_was_asked_there(tmp_path, monkeypatch, thumb):
    emu, client = make_debug(tmp_path, _rewind.Rewind(every=100_000, debug=True))
    emu.thumb, emu._motion = thumb, False
    client._crash = None
    emu.run(1)
    emu.run(1)
    stop = {"frames": 0, "stop": _abi.AZH_STOP_BREAKPOINT, "open": 1}
    client.script = [dict(stop)]
    emu.run(5, inputs=[(1, Buttons.A), (1, Circle(32767, 0))], exact_inputs=True)     # stops inside frame 3
    then = (emu._held, emu._sent)
    emu.run(4)
    client.script = [dict(stop)]
    emu.run(5)
    plain = _past.Walk._run

    def stops_again(walk, entry, target):
        if entry.stopped == "breakpoint":
            client.script = [dict(stop)]
        return plain(walk, entry, target)

    monkeypatch.setattr(_past.Walk, "_run", stops_again)
    # a look goes back and returns: both values are as they were, and the guest is given the sent one
    monkeypatch.setattr(_past.Walk, "fingerprint", lambda walk: {})            # the stand-in has no guest memory
    monkeypatch.setattr(_past, "_below", lambda emu: {})
    monkeypatch.setattr(_past.Walk, "compare", lambda walk, end, settles=False: None)
    now, emu._sent_log = (emu._held, emu._sent, emu._core_held()), []
    del client.requests[:]
    assert emu.past.fault() is None
    assert (emu._held, emu._sent, emu._core_held()) == now
    assert [args[0][1:] for op, args in client.requests if op == "set_input"][-1] == now[2].as_record(0)[1:]
    _past.Past(emu._rewind).stop(1)
    assert (emu.frame_total, emu._open_frame) == (2, 1) and (emu._held, emu._sent) == then
    assert emu.keys == Buttons.A and emu._held.circle_x == 32767
    # going on with another button from there: the stick of the open frame stays as it was sent, and going back once
    # more gives what was asked at the stop, not what was asked after it
    emu.run(4, inputs=[(1, Buttons.B)], exact_inputs=True)
    if thumb is not None:
        assert [(f, circle_units(h.circle_x), h.buttons) for f, h in emu._sent_log] == [
            (3, circle_units(then[1].circle_x), Buttons.B), (4, 154, Buttons.B)]
    client.script = [dict(stop)]
    emu.run(5)
    emu.past.stop(1)
    assert (emu._held, emu._sent) == then


def test_a_frame_that_a_step_opened_keeps_its_input(tmp_path, monkeypatch):
    emu, client = make_debug(tmp_path, _rewind.Rewind(every=100_000, debug=True))
    emu.thumb, client._crash = Thumb(jitter=3, seed=7), None
    emu.run(2)
    plain = client.request

    def request(op, args, *rest, **more):
        if op != "step":
            return plain(op, args, *rest, **more)
        return "ok", (bytes(_abi.Result(stop_pc=0x200, stop_tid=1, frame_open=1)), args[0])      # inside frame 3

    monkeypatch.setattr(client, "request", request)
    emu.step(1)
    sent, emu._sent_log = emu._sent, []
    emu.run(3, exact_inputs=True)
    assert sent != Held() and emu._sent_log[0][0] == 4                # frame 3 began with ``sent``: no new draw in it


def test_a_load_gives_the_core_the_asked_state_and_starts_the_mean_anew(tmp_path):
    emu, client = thumbed(tmp_path, thumb=Thumb(rest=(20, -10)))
    emu.run(2, inputs=[(1, Circle(32767, 0))], exact_inputs=True)
    state = tmp_path / "s.state"
    state.write_bytes(b"state")
    client.saved[str(state.resolve())] = emu.frame_total
    emu.run(3, inputs=[(1, Circle(-32767, 0))], exact_inputs=True)
    wanted = emu._held
    del client.requests[:], emu._sent_log[:]
    emu.load_state(state)
    assert emu._sent is None and [args[0][1:] for op, args in client.requests if op == "set_input"] == [
        wanted.as_record(0)[1:]]
    emu.run(1, exact_inputs=True)
    # not averaged with the position from before the load: the limit and the rest offset only
    assert (circle_units(emu._sent.circle_x), circle_units(emu._sent.circle_y)) == (-134, -10) and emu._held == wanted
    del client.requests[:]
    emu.reset()                                                 # as after a load
    assert emu._sent is None and [args[0][1:] for op, args in client.requests if op == "set_input"] == [
        wanted.as_record(0)[1:]]


def test_set_input_sends_the_bent_position_and_taking_the_thumb_off_the_asked_one(tmp_path):
    emu, client = thumbed(tmp_path, thumb=Thumb(rest=(20, -10)))
    emu.run(2, exact_inputs=True)
    emu.set_input(circle=Circle(32767, 0))
    sent = emu._sent
    assert (circle_units(sent.circle_x), circle_units(sent.circle_y)) == (154, -10) and emu.keys == Buttons(0)
    assert emu._held.circle_x == 32767 and client.requests[-1][1][0][1:] == sent.as_record(0)[1:]
    del emu._sent_log[:]
    emu.run(3, exact_inputs=True)
    assert emu._sent == sent and emu._sent_log == []                 # the frame after does not jump back
    emu.thumb = None
    assert emu._sent is None and client.requests[-1][0] == "set_input"
    assert client.requests[-1][1][0][1:] == emu._held.as_record(0)[1:]


def test_no_thumb_sends_what_it_always_did_and_a_link_refuses_one(tmp_path):
    emu, client = make(tmp_path)
    emu.run(60, inputs=ITEMS, exact_inputs=True)
    records, wanted = fold(ITEMS, 60, Held())
    assert [op for op, _ in client.requests] == ["run"] and client.requests[0][1][0] == records.tobytes()
    assert emu._held == wanted and emu._sent is None and emu.thumb is None
    with pytest.raises(ArgumentError, match="thumb must be a Thumb or None"):
        emu.thumb = (5, -3)
    emu._in_group = True
    with pytest.raises(StateError, match="a thumb does not go with Wireless"):
        emu.thumb = PAD
    assert emu.thumb is None
    emu._in_group = False
    emu.thumb = PAD
    with pytest.raises(StateError, match="copy 0 has a thumb: take it off"):
        wireless.Wireless._join(None, [emu])
