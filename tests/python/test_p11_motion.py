"""Lane p11-motion part 2 (laz-1105), no emulator: the Motion item, the 15-int record, the script reader's 15 fields,
``Emulator(motion=True)`` and ``run --motion``. The live gate is test_p11_motion_live.py."""
from __future__ import annotations

from pathlib import Path

import pytest

from libazahar import ArgumentError, Buttons, CStick, Motion, _abi, _cli, _paths
from libazahar import emulator as emulator_module
from libazahar.emulator import Emulator
from libazahar.inputs import Held, apply_item, fold, held_after

import test_cli

NEUTRAL = (0, 0, -1000, 0, 0, 0)
TILT = Motion(500, -250, -750, 20000, -30000, 40000)
TILT_TAIL = (500, -250, -750, 20000, -30000, 40000)


def test_the_neutral_held_state_is_one_g_down():
    assert Held().as_record(7)[9:] == NEUTRAL and _abi.AZH_ACCEL_NEUTRAL_Z == -1000
    assert Motion() == Motion(0, 0, -1000, 0, 0, 0)


def test_a_record_is_fifteen_ints_with_motion_last():
    out, held = fold([(2, TILT)], 5, Held())
    assert len(out) == _abi.AZH_INPUT_INTS == 15
    assert tuple(out[9:]) == TILT_TAIL and out[_abi.AZH_IN_ACCEL_X] == 500 and out[_abi.AZH_IN_GYRO_Z] == 40000
    assert held == Held(accel_x=500, accel_y=-250, accel_z=-750, gyro_x=20000, gyro_y=-30000, gyro_z=40000)


def test_motion_changes_only_its_part_and_other_items_keep_it():
    out, _ = fold([(1, TILT), (2, Buttons.A), (3, CStick(5, 6))], 5, Held(touch_x=9))
    rows = [tuple(out[i:i + 15]) for i in range(0, 45, 15)]
    assert rows[0][:9] == (1, 0, 9, 0, 0, 0, 0, 0, 0) and rows[0][9:] == TILT_TAIL
    assert rows[1][1] == 1 and rows[1][9:] == TILT_TAIL
    assert rows[2][7:9] == (5, 6) and rows[2][9:] == TILT_TAIL


def test_a_later_motion_replaces_all_six_values():
    held = apply_item(apply_item(Held(), TILT), Motion(gyro_x=7))
    assert (held.accel_x, held.accel_y, held.accel_z, held.gyro_x, held.gyro_y) == (0, 0, -1000, 7, 0)


def test_held_after_returns_the_motion_of_the_last_record():
    out, _ = fold([(2, TILT)], 5, Held())
    assert held_after(out, 3, Held()).accel_x == 500 and held_after(out, 1, Held()).accel_x == 0


@pytest.mark.parametrize("bad", [Motion(accel_x=16001), Motion(accel_z=-16001), Motion(gyro_y=1000001),
                                 Motion(gyro_z=-1000001), Motion(accel_x=1.5), Motion(gyro_x=True), Motion(accel_y="1")])
def test_motion_validation(bad):
    with pytest.raises(ArgumentError):
        apply_item(Held(), bad)
    assert apply_item(Held(), Motion(16000, -16000, 16000, 1000000, -1000000, 0)).accel_x == 16000


# ---- the script reader ----
def test_a_fifteen_field_line_gives_a_motion_item(tmp_path):
    path = test_cli.script(tmp_path, "3 0 0 0 0 0 0 7 8 500 -250 -750 20000 -30000 40000\n")
    pairs = _cli.parse_script(path)
    assert (3, CStick(7, 8)) in pairs and pairs[-1] == (3, TILT)
    out, _ = fold(pairs, 5, Held())
    assert tuple(out) == (3, 0, 0, 0, 0, 0, 0, 7, 8) + TILT_TAIL


@pytest.mark.parametrize("line", ["1 0 0 0 0 0 0", "1 0 0 0 0 0 0 4 5"])
def test_a_seven_or_nine_field_line_leaves_motion_neutral(tmp_path, line):
    pairs = _cli.parse_script(test_cli.script(tmp_path, line + "\n"))
    assert not [item for _, item in pairs if isinstance(item, Motion)]
    out, _ = fold(pairs, 5, Held())
    assert tuple(out[9:]) == NEUTRAL


@pytest.mark.parametrize("count", [8, 10, 11, 12, 13, 14, 16])
def test_other_field_counts_are_refused(tmp_path, count):
    with pytest.raises(ArgumentError, match=rf"expected 7, 9 or 15 fields, got {count}"):
        _cli.parse_script(test_cli.script(tmp_path, " ".join(["1"] + ["0"] * (count - 1)) + "\n"))


# ---- Emulator(motion=True) ----
class StartClient:
    closed = False

    def __init__(self):
        self.proc, self.args = None, None

    def spawn(self, timeout):
        pass

    def request(self, op, args, wait, frame_before=0):
        if op == "running":                      # every boot asks it; not what these tests count
            return "ok", None
        assert op == "start"
        self.args = args
        return "ok", {"is_lazpy_core": 1}


def boot_pairs(tmp_path, monkeypatch, **flags):
    core = tmp_path / "core.dylib"
    core.write_bytes(b"x")
    monkeypatch.setattr(_paths, "core_path", lambda value=None: core)
    (tmp_path / "empty.profile").write_bytes(b"")
    monkeypatch.setattr(_paths, "profile_path", lambda: tmp_path / "empty.profile")
    monkeypatch.setattr(_paths, "lazpy_profile", lambda: None)
    emu = object.__new__(Emulator)
    emu._motion = flags.get("motion", False)
    emu._client, emu._sd, emu._workdir, emu.boot_timeout = StartClient(), tmp_path / "sd", tmp_path, 5.0
    emu._app, emu.timeout = tmp_path / "a.3dsx", 5.0
    monkeypatch.setattr(emulator_module, "reap_process", lambda proc: None)
    emu._boot(None, flags.get("options"), None, None)
    return emu._client.args[4]


def test_motion_true_adds_the_core_option(tmp_path, monkeypatch):
    assert ("citra_enable_motion", "enabled") in boot_pairs(tmp_path, monkeypatch, motion=True)


def test_without_motion_the_option_is_not_sent(tmp_path, monkeypatch):
    assert not [pair for pair in boot_pairs(tmp_path, monkeypatch) if pair[0] == "citra_enable_motion"]
    assert not [pair for pair in boot_pairs(tmp_path, monkeypatch, options={"citra_use_cpu_jit": "enabled"})
                if pair[0] == "citra_enable_motion"]


# ---- run --motion ----
def test_run_motion_flag_reaches_the_emulator(tmp_path, capsys, monkeypatch):
    test_cli.FakeEmu.outcome, test_cli.FakeEmu.last = None, None
    monkeypatch.setattr(_cli, "Emulator", test_cli.FakeEmu)
    path = test_cli.script(tmp_path, "2 0 0 0 0 0 0 0 0 500 -250 -750 20000 -30000 40000\n")
    argv = ["run", "a.3dsx", "--frames", "5", "--inputs", str(path), "--workdir", str(tmp_path / "w")]
    assert _cli.main(argv + ["--motion"]) == 0
    assert test_cli.FakeEmu.last.kwargs["motion"] is True
    assert (2, TILT) in test_cli.FakeEmu.last.ran[1]["inputs"]
    assert _cli.main(argv) == 0
    assert "motion" not in test_cli.FakeEmu.last.kwargs
