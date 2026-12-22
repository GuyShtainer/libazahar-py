"""Several slots at once for a group of linked copies (row N11): all or nothing, and nothing held while waiting."""
import pickle
import time
from types import SimpleNamespace

import pytest

from libazahar import ArgumentError, SlotTimeout, _slots
from proc_helpers import popen_holding, sleeper

CAP = 3


@pytest.fixture
def slots_env(tmp_path, monkeypatch):
    """A private slot folder with cap 3."""
    folder = tmp_path / "slots"
    monkeypatch.setenv("LAZ_SLOT_DIR", str(folder))
    monkeypatch.setenv("LAZ_MAX_INSTANCES", str(CAP))
    return folder


@pytest.fixture
def other_process():
    """``other_process(n)`` lets n other processes hold a slot each; the call it returns ends them."""
    children = []

    def stop():
        while children:
            child = children.pop()
            child.kill()
            child.wait()

    def hold(count):
        for slot in [_slots.acquire(timeout=1) for _ in range(count)]:
            children.append(popen_holding(sleeper(), slot.fd))
            slot.release()                  # the child keeps the lock
        return stop
    yield hold
    stop()


def free_slots(folder):
    """The indexes of the slots nobody holds now."""
    return [index for index in range(CAP) if _slots.probe_free(folder / f"slot-{index}.lock")]


def test_a_waiting_group_holds_nothing_and_then_gets_all(slots_env, other_process, monkeypatch):
    let_go = other_process(2)
    (third,) = free_slots(slots_env)
    seen, naps = [], []

    def nap(seconds):
        """Stands in for the wait between rounds: look at the slots, and end the other processes at the fourth."""
        naps.append(seconds)
        seen.append(free_slots(slots_env))
        if len(naps) == 4:
            let_go()
        assert len(naps) < 10, "the group never got its slots"

    monkeypatch.setattr(_slots, "time", SimpleNamespace(monotonic=time.monotonic, time=time.time, sleep=nap))
    held = _slots.acquire_many(2, timeout=30)
    assert seen == [[third]] * 4, "the free slot is free in every wait"
    assert all(0.2 <= seconds <= 1.0 for seconds in naps) and len(set(naps)) > 1
    assert len({slot.index for slot in held}) == 2 and len(free_slots(slots_env)) == 1
    for slot in held:
        slot.release()
    assert free_slots(slots_env) == [0, 1, 2]


def test_a_group_that_waits_too_long_says_so_and_holds_nothing(slots_env, other_process):
    other_process(2)
    begin = time.monotonic()
    with pytest.raises(SlotTimeout, match=r"no 2 libazahar slots free at once after 0.3 s \(there are 3\)") as err:
        _slots.acquire_many(2, timeout=0.3)
    assert time.monotonic() - begin >= 0.3
    assert len(free_slots(slots_env)) == 1
    again = pickle.loads(pickle.dumps(err.value))
    assert str(again) == str(err.value) and (again.slots, again.wanted, again.op) == (3, 2, "slot")


def test_a_number_that_can_never_fit_is_refused_at_once(slots_env):
    with pytest.raises(ArgumentError, match="4 slots, and the cap is 3: raise LAZ_MAX_INSTANCES"):
        _slots.acquire_many(CAP + 1)
    for bad in (0, -1, True, 1.0):
        with pytest.raises(ArgumentError, match="1 or more"):
            _slots.acquire_many(bad)
    assert not slots_env.exists()
    whole = _slots.acquire_many(CAP, timeout=1)
    assert sorted(slot.index for slot in whole) == [0, 1, 2]
    for slot in whole:
        slot.release()


def test_an_error_half_way_lets_every_slot_go(slots_env, monkeypatch):
    real, rounds = _slots._try_round, []

    def broken_second_time(folder, slots):
        rounds.append(slots)
        if len(rounds) == 2:
            raise OSError("the lock folder is gone")
        return real(folder, slots)
    monkeypatch.setattr(_slots, "_try_round", broken_second_time)
    with pytest.raises(OSError, match="folder is gone"):
        _slots.acquire_many(2, timeout=1)
    assert free_slots(slots_env) == [0, 1, 2]
