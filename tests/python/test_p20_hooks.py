"""Row U13 of phase 20: on_log hands out whole lines only; on_save_written does not report what the script itself wrote
between two runs. Real files, a fake emulator, the cutters called as the splitter calls them.
"""
from test_audio import FakeClient, make_emulator


def cut(emu, frame):
    for cutter in emu._cutters:
        cutter.at_cut(frame, False)


def test_u13_half_a_line_is_handed_out_once_when_it_is_whole(tmp_path):
    log = tmp_path / "host.log"
    log.write_bytes(b"[info] before the hook\n")
    emu = make_emulator(tmp_path, FakeClient())
    lines = []
    emu.on_log(lines.append, every=1)
    with log.open("ab", buffering=0) as handle:
        handle.write(b"[info] batch frames=1 wall_ms=1.0\n[debug] half ")
        cut(emu, 1)
        assert lines == []
        handle.write(b"a line \xff\n")
        cut(emu, 2)
    assert lines == ["[debug] half a line \ufffd"]


def test_u13_only_what_changed_during_a_run_is_reported(tmp_path):
    emu = make_emulator(tmp_path, FakeClient())
    emu._sd = tmp_path / "sd"
    (emu._sd / "app").mkdir(parents=True)
    names = []
    emu.on_save_written(names.append, every=1)
    hook, = emu._cutters

    hook.run_started(1, 1)
    (emu._sd / "app" / "save.bin").write_bytes(b"guest")
    cut(emu, 1)
    hook.run_ended(None, None, 0)
    assert names == ["app/save.bin"]

    names.clear()
    (emu._sd / "seed.txt").write_bytes(b"written by the script, between the runs")
    hook.run_started(2, 1)
    cut(emu, 2)         # nothing changes in this run
    hook.run_ended(None, None, 0)
    assert names == []
