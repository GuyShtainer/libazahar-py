"""Lane p13-p (laz-1300, part 1), fast tier: registers, step, breakpoints, watchpoints, HOME and the error mapping, on a
fake client (no emulator; the live checks are in test_p13_debug_live.py)."""
from __future__ import annotations

import warnings
from pathlib import Path
from types import SimpleNamespace
from typing import Any, Dict, List, Tuple

import pytest

from libazahar import (ArgumentError, Buttons, Emulator, LoadWarning, NeedsLazpyCore, StateError, Touch, _abi, _paths)
from libazahar import emulator as emulator_module
from libazahar._client import WorkerClient
from libazahar.errors import HostError, from_code
from libazahar.results import Registers, StopInfo

TID = 0x1234


class FakeClient:
    """Records every request; ``fail`` maps an op to an exception raised once per call, ``replies`` an op to its reply."""

    def __init__(self) -> None:
        self.requests: List[Tuple[str, Tuple[Any, ...]]] = []
        self.replies: Dict[str, Any] = {}
        self.fail: Dict[str, Exception] = {}
        self.proc = None
        self.closed = False
        self.final_frame_total = 0

    def spawn(self, boot_timeout: float) -> None:
        return None

    def request(self, op: str, args: Any, wait: Any, frame_before: int = 0) -> Tuple[str, Any]:
        if op == "running":                      # every boot asks it; not what these tests count
            return "ok", None
        self.requests.append((op, tuple(args)))
        if op in self.fail:
            raise self.fail[op]
        if op == "start":
            return "ok", {"is_lazpy_core": True}
        return "ok", self.replies.get(op)

    def host_map(self) -> None:
        return None

    def annotate(self, exc: BaseException) -> BaseException:
        return exc

    def close(self, *a: Any, **k: Any) -> None:
        self.closed = True

    def ops(self, name: str) -> List[Tuple[Any, ...]]:
        return [args for op, args in self.requests if op == name]


@pytest.fixture
def make(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    app, core = tmp_path / "app.3dsx", tmp_path / "core.dylib"
    app.write_bytes(b"3DSX")
    core.write_bytes(b"x")
    monkeypatch.setattr(_paths, "host_path", lambda: tmp_path / "host")
    monkeypatch.setattr(_paths, "mvk_path", lambda: tmp_path / "mvk")
    (tmp_path / "profile.txt").write_text("")
    monkeypatch.setattr(_paths, "profile_path", lambda: tmp_path / "profile.txt")
    monkeypatch.setattr(_paths, "lazpy_profile", lambda: None)
    monkeypatch.setattr(Emulator, "_new_client", lambda self: FakeClient())
    monkeypatch.setattr(emulator_module, "reap_process", lambda proc: None)

    def build(**kwargs: Any) -> Emulator:
        return Emulator(app, tmp_path / "w", core=core, **kwargs)
    return build


def result_bytes(reason: int, **fields: int) -> bytes:
    raw = _abi.Result()
    raw.stop_reason = reason
    for name, value in fields.items():
        setattr(raw, name, value)
    return bytes(raw)


# ---- boot options and HOME (test plan rows 10 setup, 12) ----
def test_home_and_exact_watch_are_boot_options_for_the_worker(make):
    emu = make(home=True, exact_watch=True)
    op, args = emu._client.requests[0]
    assert op == "start" and list(args[9]) == [("citra_lazpy_home", "on"), ("citra_lazpy_exact_watch", "on")]
    assert list(make()._client.requests[0][1][9]) == []


def test_home_is_refused_without_home_true(make):
    emu = make()
    with pytest.raises(ArgumentError, match=r"HOME needs Emulator\(home=True\)"):
        emu.set_input(buttons=Buttons.HOME)
    with pytest.raises(ArgumentError, match="HOME needs"):
        emu.run(5, inputs=[(2, Buttons.A | Buttons.HOME)])
    with pytest.raises(ArgumentError, match="HOME needs"):
        emu.set_keys(1 << 12)
    assert [op for op, _ in emu._client.requests] == ["start"], "nothing reached the worker"


def test_home_is_accepted_with_home_true_and_the_mask_is_0xdfff(make):
    emu = make(home=True)
    emu.set_input(buttons=Buttons.HOME | Buttons.A)
    assert emu._client.requests[-1][0] == "set_input" and emu._client.requests[-1][1][0][1] == (1 << 12) | 1
    with pytest.raises(ArgumentError, match="0xdfff"):
        emu.set_input(buttons=1 << 13)
    assert Buttons.HOME == 1 << 12


# ---- limits (row 12) ----
def test_breakpoint_limits_and_the_list(make):
    emu = make()
    for index in range(64):
        emu.breakpoints.add(0x100000 + 4 * index)
    assert len(emu.breakpoints) == 64
    with pytest.raises(ArgumentError, match="at most 64"):
        emu.breakpoints.add(0x200000)
    emu.breakpoints.add(0x100000)                       # already set: no second call
    assert len(emu._client.ops("break")) == 64
    assert list(emu.breakpoints) == sorted(emu.breakpoints) and 0x100004 in emu.breakpoints
    emu.breakpoints.remove(0x100004)
    with pytest.raises(ArgumentError, match="no breakpoint"):
        emu.breakpoints.remove(0x100004)
    emu.breakpoints.clear()
    assert len(emu.breakpoints) == 0 and emu._client.ops("break")[-1] == (_abi.AZH_DBG_CLEAR, 0)


def test_watchpoint_limits_kinds_and_iteration(make):
    emu = make()
    for bad in (0, 4097, -1, 2.5, True):
        with pytest.raises(ArgumentError):
            emu.watchpoints.add(0x100000, bad)
    with pytest.raises(ArgumentError, match="kind"):
        emu.watchpoints.add(0x100000, 4, "x")
    with pytest.raises(ArgumentError, match="4 GiB"):
        emu.watchpoints.add(0xFFFFFFFE, 4)
    assert emu._client.ops("watch") == []
    emu.watchpoints.add(0x100010, 4096, "rw")
    emu.watchpoints.add(0x100000)
    assert emu._client.ops("watch") == [(_abi.AZH_DBG_ADD, 0x100010, 4096, 3), (_abi.AZH_DBG_ADD, 0x100000, 4, 2)]
    assert list(emu.watchpoints) == [(0x100000, 4, "w"), (0x100010, 4096, "rw")]
    with pytest.raises(ArgumentError, match="already set"):
        emu.watchpoints.add(0x100000, 8, "r")
    for index in range(14):
        emu.watchpoints.add(0x300000 + 0x10 * index, 1, "r")
    with pytest.raises(ArgumentError, match="at most 16"):
        emu.watchpoints.add(0x400000)
    emu.watchpoints.remove(0x100010)
    assert emu._client.ops("watch")[-1] == (_abi.AZH_DBG_DEL, 0x100010, 4096, 3)
    emu.watchpoints.clear()
    assert list(emu.watchpoints) == []


def test_step_and_register_arguments(make):
    emu = make()
    for bad in (0, 10001, -1, 1.5, True, "3"):
        with pytest.raises(ArgumentError):
            emu.step(bad)
    with pytest.raises(ArgumentError):
        emu.set_reg(83, 0)
    with pytest.raises(ArgumentError):
        emu.set_reg(0, 1 << 32)
    with pytest.raises(ArgumentError):
        emu.regs(tid=-5)
    assert [op for op, _ in emu._client.requests] == ["start"]
    emu._client.replies["step"] = (result_bytes(0, stop_pc=0x1004, stop_tid=TID), 3)
    stop = emu.step(10000)
    assert stop == StopInfo("frames", 0, 0, 0, 0x1004, False, TID)
    assert emu._client.ops("step") == [(10000,)]


def test_regs_shape_pc_and_tid_from_the_last_stop(make):
    emu = make()
    words = tuple(range(83)) + (0xFFFFFFFF,)      # an older core leaves word 83: Python keeps the stop's tid
    emu._client.replies["regs"] = words
    emu._client.replies["step"] = (result_bytes(10, stop_pc=0x2000, stop_tid=TID), 1)
    assert emu.step().reason == "thread_switch"
    regs = emu.regs()
    assert isinstance(regs, Registers) and len(regs.r) == 16 and len(regs.vfp) == 64
    assert (regs.pc, regs.cpsr, regs.fpscr, regs.fpexc, regs.tid) == (15, 16, 81, 82, TID)
    assert regs.vfp[0] == 17 and regs.vfp[63] == 80
    assert emu._client.ops("regs")[-1] == (_abi.AZH_TID_STOPPED,)
    assert emu.regs(tid=7).tid == 7 and emu._client.ops("regs")[-1] == (7,)
    emu._client.replies["regs"] = tuple(range(83)) + (TID + 5,)       # a core that says the tid it read wins
    assert emu.regs().tid == TID + 5 and emu.regs(tid=7).tid == TID + 5
    emu.set_reg(0, 0x12345678)
    assert emu._client.ops("set_reg") == [(_abi.AZH_TID_STOPPED, 0, 0x12345678)]


# ---- results (row 1, 7, 8 shape) ----
def test_result_carries_stop_only_for_debug_reasons(make):
    emu = make()
    raw = _abi.Result.from_buffer_copy(result_bytes(9, stop_addr=0x300, stop_value=0xC0FFEE96, stop_size=4,
                                                    stop_pc=0x2000, stop_pc_exact=1, stop_tid=TID))
    result = emu._result(raw, [], 0)
    assert result.stopped_by == "watchpoint"
    assert result.stop == StopInfo("watchpoint", 0x300, 0xC0FFEE96, 4, 0x2000, True, TID)
    assert emu._stop is result.stop
    plain = emu._result(_abi.Result.from_buffer_copy(result_bytes(0, stop_pc=5)), [], 0)
    assert plain.stop is None and emu._stop is None
    assert emu._result(_abi.Result.from_buffer_copy(result_bytes(8)), [], 0).stopped_by == "breakpoint"
    assert emu._result(_abi.Result.from_buffer_copy(result_bytes(10)), [], 0).stopped_by == "thread_switch"


# ---- re-apply (row 13) ----
def lists(emu: Emulator) -> None:
    emu.breakpoints.add(0x100008)
    emu.breakpoints.add(0x100000)
    emu.watchpoints.add(0x200000, 8, "rw")
    emu._client.requests.clear()


def readds(emu: Emulator) -> List[Tuple[str, Tuple[Any, ...]]]:
    return [(op, args) for op, args in emu._client.requests if op in ("break", "watch")]


EXPECTED = [("break", (_abi.AZH_DBG_ADD, 0x100000)), ("break", (_abi.AZH_DBG_ADD, 0x100008)),
            ("watch", (_abi.AZH_DBG_ADD, 0x200000, 8, 3))]


def test_lists_are_reapplied_after_load_state_load_raw_state_and_reset(make, tmp_path):
    emu = make()
    lists(emu)
    emu.load_state(tmp_path / "s")
    assert readds(emu) == EXPECTED
    emu._client.requests.clear()
    emu.load_raw_state(b"raw")
    assert readds(emu) == EXPECTED
    emu._client.requests.clear()
    emu.reset()
    assert readds(emu) == EXPECTED
    assert emu._client.requests[0][0] == "reset", "the re-add comes after the reset"


def test_empty_lists_add_no_calls_and_a_failed_load_does_not_reapply(make, tmp_path):
    emu = make()
    emu.load_raw_state(b"raw")
    assert [op for op, _ in emu._client.requests] == ["start", "raw_load"]
    lists(emu)
    emu._client.fail["raw_load"] = StateError("bad")
    with pytest.raises(StateError):
        emu.load_raw_state(b"raw")
    assert readds(emu) == []


def test_a_range_that_no_longer_maps_is_dropped_with_a_load_warning(make):
    emu = make()
    lists(emu)
    emu.watchpoints.add(0x300000)
    emu._client.requests.clear()
    emu._client.fail["watch"] = ArgumentError("not mapped")
    with pytest.warns(LoadWarning, match="dropped"):
        emu.reset()
    assert list(emu.watchpoints) == [] and len(emu.breakpoints) == 2


# ---- error mapping (row 14) ----
def reply_error(op: str, code: int, text: str) -> Exception:
    """The exception the real client raises for an ("err", code, text) reply to ``op``."""
    try:
        WorkerClient._reply(SimpleNamespace(reply_pending=True), op, ("err", code, text), 0)  # type: ignore[arg-type]
    except Exception as exc:    # noqa: BLE001 - the one under test
        return exc
    raise AssertionError("no error raised")


def test_interpreter_refusal_names_the_interpreter():
    exc = reply_error("break", _abi.AZH_E_UNSUPPORTED, "azh_break: breakpoints need the JIT")
    assert isinstance(exc, ArgumentError) and "interpreter" in str(exc) and "citra_use_cpu_jit=disabled" in str(exc)
    assert not isinstance(reply_error("threads", _abi.AZH_E_UNSUPPORTED, "x"), ArgumentError)


def test_older_core_maps_to_needs_lazpy_core():
    for op in ("regs", "set_reg", "step", "break", "watch"):
        assert isinstance(reply_error(op, _abi.AZH_E_NEEDS_LAZPY_CORE, "needs a newer core"), NeedsLazpyCore)


def test_save_while_stopped_is_a_state_error_that_says_what_to_do():
    for op in ("save_state", "raw_save"):
        exc = reply_error(op, _abi.AZH_E_ORDER, "azh_save_state: the guest is stopped")
        assert isinstance(exc, StateError) and "continue it first with run() or step()" in str(exc)
    assert type(reply_error("shot", _abi.AZH_E_ORDER, "x")) is HostError
    assert isinstance(from_code(_abi.AZH_E_ORDER, "x", op="save_state"), StateError)


def test_a_boot_flag_on_an_older_core_raises_needs_lazpy_core():
    from libazahar import _worker
    from libazahar.errors import HostCallError

    class Lib:
        def azh_set_option(self, key: bytes, value: bytes) -> int:
            return _abi.AZH_E_ARG
        def azh_error(self) -> bytes:
            return b"unknown option"
    with pytest.raises(HostCallError) as caught:
        _worker._set_lazpy4_option(Lib(), "citra_lazpy_home", "on")       # type: ignore[arg-type]
    assert caught.value.code == _abi.AZH_E_NEEDS_LAZPY_CORE and "lazpy.4" in caught.value.text


def test_touch_under_stereo_reaches_the_worker(make):
    emu = make(stereo=True)
    emu.set_input(touch=Touch(200, 100))
    assert emu._client.requests[-1][0] == "set_input"
