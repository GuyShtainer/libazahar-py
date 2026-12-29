"""The command line (libazahar._cli) against a fake Emulator: fast, no emulator. One live run of each command is at the end."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest

from libazahar import (BootError, Buttons, Circle, CStick, Motion, GuestError, HostCrashed, HostError, HostTimeout, RunResult, Shot,
                       SlotTimeout, StateError, Touch, _cli, errors)
from libazahar.results import SaveInfo

REPO = Path(__file__).resolve().parents[2]


class FakeList:
    def __init__(self):
        self.added = []

    def add(self, *args):
        self.added.append(args)


class FakeEmu:
    """Stands in for Emulator: records its call and plays one scripted outcome (a RunResult or an exception)."""

    outcome = None
    last = None

    def __init__(self, app, workdir, **kwargs):
        FakeEmu.last = self
        self.app, self.workdir, self.kwargs, self.ran, self.closed = app, Path(workdir), kwargs, None, False
        if isinstance(FakeEmu.outcome, BaseException) and getattr(FakeEmu.outcome, "at_boot", False):
            raise FakeEmu.outcome

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.closed = True

    def run(self, frames, **kwargs):
        self.ran = (frames, kwargs)
        if isinstance(FakeEmu.outcome, BaseException):
            raise FakeEmu.outcome
        if FakeEmu.outcome is not None:
            if FakeEmu.outcome.stopped_by == "guest_exited":
                self.closed = True          # like the real Emulator: the guest is gone, so there is nothing to save
            return FakeEmu.outcome
        shots = {f: Shot(f, Path(f"shots/a{f}_top.png"), Path(f"shots/a{f}_bottom.png"), f) for f in kwargs["shots"]}
        return RunResult(frames=frames, stopped_by="frames", first_frame=1, last_frame=frames, frame_total=frames,
                         vblanks=frames, wall_s=0.5, shots=shots)

    def save_state(self, path):
        return SaveInfo(Path(path), 2, 12)

    def __getattr__(self, name):                       # breakpoints / watchpoints record what the CLI adds
        if name in ("breakpoints", "watchpoints"):
            lst = FakeList()
            setattr(self, name, lst)
            return lst
        raise AttributeError(name)

    def regs(self):
        from libazahar.results import Registers
        return Registers(r=tuple(range(16)), cpsr=0x60000010, fpscr=0, fpexc=0, vfp=(0,) * 64, tid=7)

    @property
    def memory(self):
        from libazahar.memory import Domain

        class Mem:
            @staticmethod
            def domains():
                return (Domain("heap", 0x08000000, 0x4000), Domain("stack", 0x0FFFC000, 0x4000))
        return Mem()


@pytest.fixture(autouse=True)
def fake(monkeypatch):
    FakeEmu.outcome, FakeEmu.last = None, None
    monkeypatch.setattr(_cli, "Emulator", FakeEmu)


def run_cli(capsys, *argv):
    code = _cli.main(list(argv))
    out = capsys.readouterr()
    return code, out.out, out.err


# ---- the script parser: the examples of USING 4a ----
def script(tmp_path, text):
    path = tmp_path / "in.txt"
    path.write_bytes(text.encode())
    return path


def test_script_whole_state_becomes_items(tmp_path):
    path = script(tmp_path, "# a comment\n\n1 0x1 0 0 0 0 0\n30, 0, 10\t20, 1, -5, 0x7FFF  # touch\r\n")
    assert _cli.parse_script(path) == [
        (1, Buttons.A), (1, Touch.up), (1, Circle(0, 0)),
        (30, Buttons(0)), (30, Touch(10, 20)), (30, Circle(-5, 0x7FFF))]


def test_script_nine_fields_add_a_cstick_and_a_later_seven_centres_it(tmp_path):
    path = script(tmp_path, "1 0 0 0 0 0 0 100 -200\n5 0 0 0 0 0 0\n")
    assert _cli.parse_script(path) == [
        (1, Buttons(0)), (1, Touch.up), (1, Circle(0, 0)), (1, CStick(100, -200)),
        (5, Buttons(0)), (5, Touch.up), (5, Circle(0, 0)), (5, CStick(0, 0))]      # host/input.c:309 resets it too


def test_script_a_seven_field_line_alone_emits_no_cstick_or_motion(tmp_path):
    pairs = _cli.parse_script(script(tmp_path, "5 0 0 0 0 0 0\n"))
    assert not [item for _, item in pairs if isinstance(item, (CStick, Motion))]


def test_script_a_short_line_after_fifteen_fields_returns_motion_and_cstick_to_neutral(tmp_path):
    tilt = Motion(500, -250, -750, 20000, -30000, 40000)
    path = script(tmp_path, "1 0 0 0 0 0 0 7 8 500 -250 -750 20000 -30000 40000\n2 0 0 0 0 0 0\n")
    pairs = _cli.parse_script(path)
    assert (1, tilt) in pairs and (1, CStick(7, 8)) in pairs
    assert [item for frame, item in pairs if frame == 2 and isinstance(item, (CStick, Motion))] == [CStick(0, 0), Motion()]
    nine = _cli.parse_script(script(tmp_path, "1 0 0 0 0 0 0 7 8 500 -250 -750 20000 -30000 40000\n2 0 0 0 0 0 0 3 4\n"))
    assert [item for frame, item in nine if frame == 2 and isinstance(item, (CStick, Motion))] == [CStick(3, 4), Motion()]


def test_script_leading_zero_is_decimal_and_hex_is_hex(tmp_path):
    (_, first), = [p for p in _cli.parse_script(script(tmp_path, "5 010 0 0 0 0 0\n")) if isinstance(p[1], Buttons)]
    (_, second), = [p for p in _cli.parse_script(script(tmp_path, "5 0x10 0 0 0 0 0\n")) if isinstance(p[1], Buttons)]
    assert int(first) == 10 and int(second) == 16


@pytest.mark.parametrize("text, match", [
    ("1 2 3\n", r"line 1: expected 7, 9 or 15 fields, got 3"),
    ("\n1 0x0x10 0 0 0 0 0\n", r"line 2: .*0x0x10"),
    ("1 0 0 0 0 0 99999999999\n", r"line 1: .*int32"),
    ("1 0 0 0 0 0 0 0\n", r"line 1: expected 7, 9 or 15 fields, got 8"),
    ("1 0 0 0 0 0 0 0 0 0\n", r"line 1: expected 7, 9 or 15 fields, got 10"),
    ("1 0 0 0 0 0 0\x00\n", r"line 1: NUL"),
    ("1 0 0 0 0 0 0 #" + "x" * 520 + "\n", r"line 1: the line is .* over the 511"),
])
def test_script_bad_lines_name_the_line(tmp_path, text, match):
    with pytest.raises(errors.ArgumentError, match=match):
        _cli.parse_script(script(tmp_path, text))


def test_script_unreadable_is_an_argument_error(tmp_path):
    with pytest.raises(errors.ArgumentError, match="cannot read the input script"):
        _cli.parse_script(tmp_path / "missing.txt")


# ---- JSON ----
def test_to_jsonable_drops_arrays_and_bytes_and_keeps_the_rest():
    import array
    assert _cli.to_jsonable({"a": b"x", "b": array.array("h", [1]), "c": (1, b"y", "z"), "d": Path("p")}) == \
        {"c": [1, "z"], "d": "p"}


def test_every_runresult_field_reaches_the_json(tmp_path, capsys):
    import dataclasses
    code, out, _ = run_cli(capsys, "run", "app.3dsx", "--frames", "3", "--shot", "2", "--json", "--workdir", str(tmp_path))
    assert code == 0
    result = json.loads(out)["result"]
    wanted = {f.name for f in dataclasses.fields(RunResult)}
    assert set(result) == wanted
    assert Path(result["shots"]["2"]["top"]) == Path("shots/a2_top.png")


# ---- run ----
def test_run_passes_the_options(tmp_path, capsys):
    inputs = script(tmp_path, "2 0x1 0 0 0 0 0\n")
    code, out, _ = run_cli(capsys, "run", "a.3dsx", "--frames", "5", "--inputs", str(inputs), "--shot", "1", "--shot", "5",
                           "--state", "s", "--timeout", "7", "--workdir", str(tmp_path / "w"), "--save", "st")
    frames, kwargs = FakeEmu.last.ran
    assert code == 0 and frames == 5 and kwargs["shots"] == [1, 5]
    assert kwargs["inputs"][0] == (2, Buttons.A)
    assert FakeEmu.last.kwargs == {"state": Path("s"), "sd_seed": None, "timeout": 7.0}
    assert "frames=5 stop=frames" in out and "shot 5:" in out and "saved k=2 frame=12" in out


def test_run_domains_text_and_json(tmp_path, capsys):
    code, out, _ = run_cli(capsys, "run", "app.3dsx", "--workdir", str(tmp_path / "w"), "--frames", "5", "--domains")
    assert code == 0
    assert "domain heap base=0x08000000 size=0x4000" in out and "domain stack base=0x0fffc000" in out
    code, out, _ = run_cli(capsys, "run", "app.3dsx", "--workdir", str(tmp_path / "w2"), "--frames", "5", "--domains", "--json")
    assert json.loads(out)["domains"][1] == {"name": "stack", "base": 0x0FFFC000, "size": 0x4000}
    code, out, _ = run_cli(capsys, "run", "app.3dsx", "--workdir", str(tmp_path / "w3"), "--frames", "5", "--json")
    assert "domains" not in json.loads(out)


def test_run_json_success_keys(tmp_path, capsys):
    code, out, _ = run_cli(capsys, "run", "a", "--frames", "2", "--json", "--workdir", str(tmp_path), "--save", "st")
    body = json.loads(out)
    assert code == 0 and body["ok"] is True and body["exit_code"] == 0 and body["workdir"] == str(tmp_path.resolve())
    assert body["saved"] == {"path": "st", "k": 2, "frame_total": 12}


def err(cls, *args, evidence=True):
    exc = cls(*args)
    if evidence:
        exc.workdir, exc.log_path = Path("/w"), Path("/w/host.log")
    return exc


@pytest.mark.parametrize("exc, code", [
    (errors.ArgumentError("bad"), 2),
    (err(BootError, "no boot"), 3),
    (err(GuestError, "fatal"), 11),
    (err(HostTimeout, "run", 3.0), 12),
    (err(HostCrashed, -11, 11), 13),
    (err(HostError, "no host"), 13),
    (err(StateError, "bad state"), 13),
    (SlotTimeout(1.0, 2, Path("/slots")), 13),
])
def test_exit_codes_by_the_table(exc, code, tmp_path, capsys):
    FakeEmu.outcome = exc
    got, out, _ = run_cli(capsys, "run", "a", "--frames", "2", "--json", "--workdir", str(tmp_path))
    body = json.loads(out)
    assert got == code == body["exit_code"] and body["ok"] is False
    expected = None if exc.workdir is None else str(exc.workdir)
    assert body["error"]["class"] == type(exc).__name__ and body["error"]["workdir"] == expected and "message" in body["error"]
    assert body["error"]["log_path"] == (None if exc.log_path is None else str(exc.log_path))


def test_error_without_json_goes_to_stderr(tmp_path, capsys):
    FakeEmu.outcome = err(BootError, "no boot")
    code, out, errtext = run_cli(capsys, "run", "a", "--frames", "2", "--workdir", str(tmp_path))
    assert code == 3 and out == "" and errtext.startswith("BootError: no boot")


def test_guest_exit_is_code_10(tmp_path, capsys):
    FakeEmu.outcome = RunResult(frames=4, stopped_by="guest_exited", first_frame=1, last_frame=4, frame_total=4, vblanks=4, wall_s=0.0)
    code, out, _ = run_cli(capsys, "run", "a", "--frames", "9", "--json", "--workdir", str(tmp_path), "--save", "st")
    body = json.loads(out)
    assert code == 10 and body["result"]["stopped_by"] == "guest_exited"
    assert body["result"] is not None and body["ok"] is False and body["exit_code"] == 10 and body["saved"] is None and "error" not in body
    assert FakeEmu.last.closed


def test_bad_script_exits_2(tmp_path, capsys):
    code, _, errtext = run_cli(capsys, "run", "a", "--frames", "2", "--inputs", str(script(tmp_path, "1 2\n")), "--workdir", str(tmp_path))
    assert code == 2 and "expected 7, 9 or 15 fields" in errtext and FakeEmu.last is None


def test_missing_script_exits_2_and_makes_no_folder(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(tempfile, "tempdir", str(tmp_path))
    code, _, errtext = run_cli(capsys, "run", "a", "--frames", "2", "--inputs", str(tmp_path / "none.txt"))
    assert code == 2 and "cannot read the input script" in errtext and FakeEmu.last is None
    assert list(tmp_path.iterdir()) == []


def test_default_workdir_is_made_after_the_script_and_kept(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(tempfile, "tempdir", str(tmp_path))
    code, out, _ = run_cli(capsys, "run", "a", "--frames", "2", "--json")
    folder = Path(json.loads(out)["workdir"])
    assert code == 0 and folder.is_dir() and folder.parent.resolve() == tmp_path.resolve()
    code, out, _ = run_cli(capsys, "run", "a", "--frames", "2", "--inputs", str(script(tmp_path, "1 2\n")), "--json")
    body = json.loads(out)
    assert code == 2 and body["workdir"] is None and len(list(tmp_path.glob("libazahar-run-*"))) == 1


@pytest.mark.parametrize("argv", [["--frames", "0"], ["--frames", "-3"], ["--frames", "2", "--shot", "0"]])
def test_non_positive_counts_exit_2_before_any_boot(argv, capsys):
    with pytest.raises(SystemExit) as caught:
        _cli.main(["run", "a", *argv])
    assert caught.value.code == 2 and FakeEmu.last is None
    capsys.readouterr()


def test_shot_or_input_frame_beyond_the_batch_exits_2_before_any_boot(tmp_path, capsys):
    code, _, errtext = run_cli(capsys, "run", "a", "--frames", "3", "--shot", "4", "--workdir", str(tmp_path / "w"))
    assert code == 2 and "--shot 4" in errtext and FakeEmu.last is None
    code, _, errtext = run_cli(capsys, "run", "a", "--frames", "3", "--inputs", str(script(tmp_path, "9 0 0 0 0 0 0\n")),
                               "--workdir", str(tmp_path / "w"))
    assert code == 2 and "frame 9" in errtext and FakeEmu.last is None and not (tmp_path / "w").exists()


def test_a_folder_that_cannot_be_made_exits_13_not_a_traceback(tmp_path, capsys):
    blocker = tmp_path / "file"
    blocker.write_text("x")
    FakeEmu.outcome = PermissionError(13, "Permission denied")
    code, out, _ = run_cli(capsys, "run", "a", "--frames", "2", "--json", "--workdir", str(blocker))
    body = json.loads(out)
    assert code == 13 == body["exit_code"] and body["ok"] is False and body["error"]["class"] == "PermissionError"
    code, _, errtext = run_cli(capsys, "run", "a", "--frames", "2", "--workdir", str(blocker))
    assert code == 13 and errtext.startswith("PermissionError:")


def test_usage_errors_exit_2(capsys):
    for argv in (["run", "a"], ["run", "a", "--frames", "x"], [], ["bogus"]):
        with pytest.raises(SystemExit) as caught:
            _cli.main(argv)
        assert caught.value.code == 2
    capsys.readouterr()


def test_help_works_on_both_commands(capsys):
    for argv in (["--help"], ["doctor", "--help"], ["run", "--help"]):
        with pytest.raises(SystemExit) as caught:
            _cli.main(argv)
        assert caught.value.code == 0
    out = capsys.readouterr().out
    assert "--frames" in out and "doctor" in out


# ---- doctor (no emulator: the boot part is skipped without the test app) ----
def test_doctor_reports_the_parts_and_fails_without_a_host(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("LAZ_ROOT", str(tmp_path))
    monkeypatch.delenv("LAZ_HOST", raising=False)
    monkeypatch.setenv("LAZ_SLOT_DIR", str(tmp_path / "slots"))
    monkeypatch.setenv("LAZ_MAX_INSTANCES", "2")
    code, out, _ = run_cli(capsys, "doctor")
    assert code == 1 and "host: FAILED: HostError" in out and "[FAIL]" in out
    assert "slots: 0 of 2 in use" in out and "vulkan: unknown" in out and out.rstrip().endswith("doctor: FAILED")


def test_doctor_counts_a_held_slot(tmp_path, monkeypatch):
    monkeypatch.setenv("LAZ_SLOT_DIR", str(tmp_path / "slots"))
    monkeypatch.setenv("LAZ_MAX_INSTANCES", "2")
    from libazahar import _slots
    with _slots.acquire(1.0) as held:
        text, ok = _cli.slot_report()
    assert ok and text.splitlines()[0].startswith("1 of 2 in use")
    line = next(l for l in text.splitlines() if l.startswith(f"  slot {held.index}:"))
    if sys.platform == "win32" or shutil.which("lsof"):
        assert line == f"  slot {held.index}: pid {os.getpid()}"
    else:
        assert line.endswith("pid unknown")
    # the probe let go of every slot it tried: both are free again
    with _slots.acquire(0.0) as first, _slots.acquire(0.0) as second:
        assert {first.index, second.index} == {0, 1}


def test_doctor_probe_holds_at_most_one_slot_at_a_time(tmp_path, monkeypatch):
    monkeypatch.setenv("LAZ_SLOT_DIR", str(tmp_path / "slots"))
    monkeypatch.setenv("LAZ_MAX_INSTANCES", "3")
    from libazahar import _slots
    seen = []
    real = _cli._slot_is_free

    def spy(folder, index):
        free = real(folder, index)
        # right after one probe returns, nothing is held: all 3 slots can be taken at once
        with _slots.acquire(0.0) as a, _slots.acquire(0.0) as b, _slots.acquire(0.0) as c:
            seen.append({a.index, b.index, c.index})
        return free

    monkeypatch.setattr(_cli, "_slot_is_free", spy)
    text, _ = _cli.slot_report()
    assert text.startswith("0 of 3 in use") and seen == [{0, 1, 2}] * 3


def test_holder_pid_survives_a_slow_or_broken_lsof(monkeypatch, tmp_path):
    if sys.platform == "win32":
        pytest.skip("no lsof on Windows: the answer is always unknown")
    monkeypatch.setattr(shutil, "which", lambda name: "/bin/lsof")
    for exc in (subprocess.TimeoutExpired("lsof", 20), PermissionError(13, "no")):
        def boom(*a, _exc=exc, **k):
            raise _exc
        monkeypatch.setattr(subprocess, "run", boom)
        assert _cli._holder_pid(tmp_path / "slot-0.lock") == "unknown"


def test_doctor_without_a_boot_says_so_in_the_last_line(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(_cli._paths, "fetched_dir", lambda: tmp_path / "nothing-fetched")
    monkeypatch.setattr(_cli, "_check_host", lambda: ("host", True))
    monkeypatch.setattr(_cli, "_check_core", lambda: ("core", True))
    monkeypatch.setattr(_cli, "slot_report", lambda: ("0 of 1 in use", True))
    monkeypatch.setattr(_cli._paths, "repo_root", lambda: tmp_path)
    code, out, _ = run_cli(capsys, "doctor")
    assert code == 0 and out.rstrip().endswith("doctor: ok (boot skipped: no test app)")


def test_vulkan_lines(tmp_path):
    log = tmp_path / "host.log"
    log.write_text('[info] negotiation: version 2\n[info] vulkan device: index=0 of 2 name="GPU A" type=2\n'
                   '[info] vulkan device ready, queue family 0\n')
    assert _cli.vulkan_lines(log) == ['vulkan device: index=0 of 2 name="GPU A" type=2']
    assert _cli.vulkan_lines(tmp_path / "none.log") == []


# ---- --elf and --watch (E6) ----
def elf_file(tmp_path, name="app.elf"):
    from test_elf import GOOD, make_elf
    path = tmp_path / name
    path.write_bytes(make_elf(GOOD))
    return path


def watch_result(frames=3, stopped_by="frames"):
    from libazahar import WatchRow
    rows = (WatchRow(1, 0, (b"\x01\x00\x00\x00", b"\xaa\xbb\xcc\xdd\x00\x00\x00\x00")),
            WatchRow(3, 0, (b"\x02\x00\x00\x00", b"\x11\x22\x33\x44\x55\x66\x77\x88")))
    return RunResult(frames=frames, stopped_by=stopped_by, first_frame=1, last_frame=frames, frame_total=frames,
                     vblanks=frames, wall_s=0.1, watch=rows)


def test_watch_passes_resolved_entries_and_prints_the_last_row(tmp_path, capsys):
    FakeEmu.outcome = watch_result()
    code, out, _ = run_cli(capsys, "run", str(elf_file(tmp_path)), "--frames", "3", "--workdir", str(tmp_path / "w"),
                           "--watch", "counter:1", "--watch", "0x1F000000:2", "--watch-every", "2")
    frames, kwargs = FakeEmu.last.ran
    assert code == 0 and kwargs["watch"] == [(0x08000000, 1), (0x1F000000, 2)] and kwargs["watch_every"] == 2
    assert "watch frame=3 status=0 counter=02000000 0x1F000000=1122334455667788" in out
    assert "frame=1 " not in out.split("watch frame=")[1]


def test_watch_names_use_the_elf_option_and_offsets(tmp_path, capsys):
    FakeEmu.outcome = watch_result()
    code, _, _ = run_cli(capsys, "run", "a.3dsx", "--elf", str(elf_file(tmp_path, "x.elf")), "--frames", "3",
                         "--workdir", str(tmp_path / "w"), "--watch", "main+0x10:4")
    assert code == 0 and FakeEmu.last.ran[1]["watch"] == [(0x100010, 4)]
    assert FakeEmu.last.kwargs["elf"] == tmp_path / "x.elf"


def test_watch_json_key_on_success_and_guest_exit(tmp_path, capsys):
    FakeEmu.outcome = watch_result()
    code, out, _ = run_cli(capsys, "run", "a.3dsx", "--frames", "3", "--json", "--workdir", str(tmp_path / "w"),
                           "--watch", "0x100:1", "--watch", "0x200:2")
    body = json.loads(out)
    assert code == 0 and body["watch"][-1] == {"frame": 3, "status": 0, "data": ["02000000", "1122334455667788"]}
    assert "watch" not in body["result"]                    # one ``watch`` key, with the data
    FakeEmu.outcome = watch_result(stopped_by="guest_exited")
    code, out, _ = run_cli(capsys, "run", "a.3dsx", "--frames", "3", "--json", "--workdir", str(tmp_path / "w2"),
                           "--watch", "0x100:1", "--watch", "0x200:2")
    body = json.loads(out)
    assert code == 10 and body["watch"][0]["frame"] == 1
    FakeEmu.outcome = None
    code, out, _ = run_cli(capsys, "run", "a.3dsx", "--frames", "3", "--json", "--workdir", str(tmp_path / "w3"))
    assert "watch" not in json.loads(out)


def test_watch_on_an_error_is_null_in_json(tmp_path, capsys):
    from libazahar import NeedsLazpyCore
    FakeEmu.outcome = NeedsLazpyCore("needs our core")
    code, out, _ = run_cli(capsys, "run", "a.3dsx", "--frames", "3", "--json", "--workdir", str(tmp_path / "w"),
                           "--watch", "0x100:1")
    body = json.loads(out)
    assert code == 13 and body["watch"] is None and body["error"]["class"] == "NeedsLazpyCore"


@pytest.mark.parametrize("watch,match", [
    (["0x100"], "expected TARGET:WORDS"),
    ([":4"], "expected TARGET:WORDS"),
    (["0x100:0"], "WORDS must be a decimal number 1..256"),
    (["0x100:257"], "WORDS must be a decimal number 1..256"),
    (["0x100:x"], "WORDS must be a decimal number"),
    (["0x100000000:1"], "0xFFFFFFFF"),
    (["main:1"], "needs --elf or an .elf APP"),
    (["0x100:1"] * 33, "at most 32"),
])
def test_watch_errors_exit_2_before_any_boot(tmp_path, capsys, watch, match):
    argv = ["run", "a.3dsx", "--frames", "3", "--workdir", str(tmp_path / "w")]
    for entry in watch:
        argv += ["--watch", entry]
    code, _, errtext = run_cli(capsys, *argv)
    assert code == 2 and errtext.startswith("UsageError: ") and match in errtext
    assert FakeEmu.last is None and not (tmp_path / "w").exists()


def test_watch_unknown_name_and_bad_elf_exit_2(tmp_path, capsys):
    code, _, errtext = run_cli(capsys, "run", "a.3dsx", "--elf", str(elf_file(tmp_path)), "--frames", "3",
                               "--watch", "nope:1", "--workdir", str(tmp_path / "w"))
    assert code == 2 and "--watch 'nope:1'" in errtext and "no symbol 'nope'" in errtext
    (tmp_path / "bad.elf").write_bytes(b"junk")
    code, _, errtext = run_cli(capsys, "run", "a.3dsx", "--elf", str(tmp_path / "bad.elf"), "--frames", "3",
                               "--watch", "0x1:1", "--workdir", str(tmp_path / "w"))
    assert code == 2 and "not an ELF file" in errtext and FakeEmu.last is None


def test_watch_splits_at_the_last_colon(tmp_path, capsys):
    from test_elf import make_elf
    path = tmp_path / "c.elf"
    path.write_bytes(make_elf([("ns:var", 0x08000010, 4, (1 << 4) | 1, 0, 2)]))
    FakeEmu.outcome = watch_result()
    code, _, _ = run_cli(capsys, "run", str(path), "--frames", "3", "--workdir", str(tmp_path / "w"), "--watch", "ns:var:2")
    assert code == 0 and FakeEmu.last.ran[1]["watch"] == [(0x08000010, 2)]


def test_watch_every_is_bounded(capsys):
    with pytest.raises(SystemExit) as info:
        _cli.main(["run", "a", "--frames", "3", "--watch-every", "100001"])
    assert info.value.code == 2


# ---- live (needs the host, a core and the test app) ----
def module_run(*argv, cwd):
    env = dict(os.environ, PYTHONPATH=str(REPO / "python"))
    return subprocess.run([sys.executable, "-m", "libazahar", *argv], capture_output=True, text=True, env=env, cwd=cwd,
                          timeout=600, check=False)


@pytest.mark.slow
def test_live_run_json(host_paths, tmp_path):
    done = module_run("run", str(host_paths.app), "--frames", "30", "--shot", "30", "--json", "--workdir", str(tmp_path / "w"), cwd=tmp_path)
    assert done.returncode == 0, done.stderr
    body = json.loads(done.stdout)
    assert body["ok"] and body["result"]["frames"] == 30 and body["result"]["stopped_by"] == "frames"
    assert Path(body["result"]["shots"]["30"]["top"]).is_file()


@pytest.mark.slow
def test_live_run_break(host_paths, lazpy_core, tmp_path):
    """Row 15: ``run --break bp_target`` on the test app ends on the breakpoint and prints the stop and r0-r15."""
    import testapp_log as tl
    from conftest import need_source_app
    elf = need_source_app()
    tl.write_control(tmp_path / "seed", bp=1)
    env = dict(os.environ, PYTHONPATH=str(REPO / "python"), LAZ_CORE=str(lazpy_core))
    done = subprocess.run([sys.executable, "-m", "libazahar", "run", str(host_paths.app), "--frames", "200", "--elf", str(elf),
                           "--break", "bp_target", "--sd-seed", str(tmp_path / "seed"), "--json", "--workdir", str(tmp_path / "w")],
                          capture_output=True, text=True, env=env, cwd=tmp_path, timeout=600, check=False)
    assert done.returncode == 0, done.stderr
    body = json.loads(done.stdout)
    from libazahar import elf as elfmod
    target = elfmod.symbols(elf)["bp_target"].addr
    assert body["result"]["stopped_by"] == "breakpoint" and body["stop"]["reason"] == "breakpoint"
    assert body["stop"]["pc"] == target and len(body["regs"]["r"]) == 16 and body["regs"]["r"][15] == target


@pytest.mark.slow
def test_live_doctor(host_paths, tmp_path):
    done = module_run("doctor", cwd=tmp_path)
    assert done.returncode == 0, done.stdout + done.stderr
    assert "boot: 60 frames" in done.stdout and "doctor: ok" in done.stdout
    print(done.stdout)


def test_run_stereo_reaches_the_emulator_and_prints_the_right_path(tmp_path, capsys, monkeypatch):
    import libazahar._cli as cli

    class StereoEmu(FakeEmu):
        def run(self, frames, **kwargs):
            if not self.kwargs.get("stereo"):
                return super().run(frames, **kwargs)
            shots = {f: Shot(f, Path(f"s/a{f}_top.png"), Path(f"s/a{f}_bottom.png"), f, Path(f"s/a{f}_right.png"))
                     for f in kwargs["shots"]}
            return RunResult(frames=frames, stopped_by="frames", first_frame=1, last_frame=frames, frame_total=frames,
                             vblanks=frames, wall_s=0.5, shots=shots)
    monkeypatch.setattr(cli, "Emulator", StereoEmu)
    code, out, _ = run_cli(capsys, "run", "a.3dsx", "--frames", "3", "--shot", "2", "--stereo", "--workdir", str(tmp_path / "w"))
    assert code == 0 and StereoEmu.last.kwargs["stereo"] is True
    assert f"shot 2: {Path('s/a2_top.png')} {Path('s/a2_bottom.png')} {Path('s/a2_right.png')}" in out
    code, out, _ = run_cli(capsys, "run", "a.3dsx", "--frames", "3", "--shot", "2", "--workdir", str(tmp_path / "w2"))
    assert "stereo" not in StereoEmu.last.kwargs and "_right" not in out


# ---- --break, --watchpoint, --home, --exact-watch (USING 12d) ----
def stop_result(reason="breakpoint"):
    from libazahar.results import StopInfo
    return RunResult(frames=120, stopped_by=reason, first_frame=1, last_frame=120, frame_total=120, vblanks=120, wall_s=0.5,
                     stop=StopInfo(reason, 0x100000, 0, 0, 0x100000, False, 7))


def test_break_and_watchpoint_options_reach_the_emulator(tmp_path, capsys):
    code, out, _ = run_cli(capsys, "run", "a.3dsx", "--frames", "5", "--break", "bp_target", "--break", "0x100004",
                           "--watchpoint", "watch_word", "--watchpoint", "0x2000:16:rw", "--watchpoint", "0x3000:r",
                           "--home", "--exact-watch", "--workdir", str(tmp_path))
    assert code == 0
    emu = FakeEmu.last
    assert emu.breakpoints.added == [("bp_target",), (0x100004,)]
    assert emu.watchpoints.added == [("watch_word", 4, "w"), (0x2000, 16, "rw"), (0x3000, 4, "r")]
    assert emu.kwargs["home"] is True and emu.kwargs["exact_watch"] is True


def test_debug_stop_prints_stop_and_regs_in_json_and_text(tmp_path, capsys):
    FakeEmu.outcome = stop_result()
    code, out, _ = run_cli(capsys, "run", "a.3dsx", "--frames", "200", "--break", "x", "--json", "--workdir", str(tmp_path))
    body = json.loads(out)
    assert code == 0 and body["stop"]["reason"] == "breakpoint" and body["stop"]["pc"] == 0x100000 and body["stop"]["tid"] == 7
    assert body["regs"]["r"] == list(range(16)) and body["regs"]["cpsr"] == 0x60000010
    code, out, _ = run_cli(capsys, "run", "a.3dsx", "--frames", "200", "--break", "x", "--workdir", str(tmp_path))
    assert "stop breakpoint addr=0x100000" in out and "pc_exact=False tid=7" in out and "r15=0xf cpsr=0x60000010" in out


def test_no_stop_means_null_stop_and_regs(tmp_path, capsys):
    code, out, _ = run_cli(capsys, "run", "a.3dsx", "--frames", "3", "--json", "--workdir", str(tmp_path))
    body = json.loads(out)
    assert body["stop"] is None and body["regs"] is None


@pytest.mark.parametrize("flag,value", [("--watchpoint", "x:0"), ("--watchpoint", "x:4097"), ("--watchpoint", "x:4:q"),
                                        ("--watchpoint", "x:4:w:z"), ("--watchpoint", ":4"), ("--break", "")])
def test_bad_break_and_watchpoint_exit_2_before_any_boot(flag, value, tmp_path, capsys):
    code, _, err = run_cli(capsys, "run", "a.3dsx", "--frames", "3", flag, value, "--workdir", str(tmp_path / "w"))
    assert code == 2 and "UsageError" in err and FakeEmu.last is None
