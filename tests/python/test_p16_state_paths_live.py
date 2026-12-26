"""Patch 0025 (item laz-530): a restored state finds its own SD and NAND folder. Rows S1-S4 of phase-16-b section 2.

The test app (testapp-sdopen) makes new files on a button press: B (SD, the archive kept open), X (SD, a fresh archive),
L (an SD extra-data archive kept open), R (the NAND archive kept open). Each state is saved in folder ``saver`` and
restored in ``other`` (names that are no prefix of each other)."""
from __future__ import annotations

import hashlib
import shutil
import struct
import subprocess
from pathlib import Path

import pytest

from libazahar import Buttons, Emulator

pytestmark = pytest.mark.slow

REC = struct.Struct("<IIIII32s")
NREC = 64
ZSTD_MAGIC = b"\x28\xb5\x2f\xfd"
# the write kinds that must give 0 (the read kinds 1, 2, 6 and 9 look for a seed file that is not there)
OK_KINDS = {"B": (3, 5, 4), "X": (11, 8, 7, 10), "L": (12, 13), "R": (14, 15)}


def loops(emu: Emulator, count: int) -> None:
    """Run until the app went ``count`` more times around its main loop. On Windows its file calls take real time, and
    50 to 100 frames pass meanwhile, so a fixed number of frames is not enough."""
    def seen() -> int:
        return struct.unpack("<I", emu.memory.read("g_sd530", 12)[8:])[0]
    target = seen() + count
    for _ in range(6000):
        if seen() >= target:
            return
        emu.run(1)
    raise AssertionError(f"the app went around its loop {seen() - target + count} times in 6000 frames, not {count}")


def press(emu: Emulator, button: Buttons) -> None:
    """One press, and the file work it starts done."""
    loops(emu, 1)
    emu.set_input(button)
    loops(emu, 3)
    emu.set_input(Buttons(0))
    loops(emu, 3)


def records(emu: Emulator) -> list:
    """(seq, press, kind, rc, nbytes, text) of the app's records, oldest first."""
    raw = emu.memory.read("g_sd530", 16 + NREC * REC.size)
    count = struct.unpack_from("<I", raw, 4)[0]
    out = [REC.unpack_from(raw, 16 + i * REC.size) for i in range(min(count, NREC))]
    return sorted((s, p, k, rc, nb, d.split(b"\0")[0].decode("latin1")) for s, p, k, rc, nb, d in out)


def press_and_check(emu: Emulator, name: str, button: Buttons) -> list:
    """Press once; the problems found (empty when the button's write kinds all gave 0)."""
    before = records(emu)[-1][0]
    press(emu, button)
    new = [r for r in records(emu) if r[0] > before]
    seen = {r[2]: r[3] for r in new}
    problems = []
    for kind in OK_KINDS[name]:
        if kind not in seen:
            problems.append(f"{name}: kind {kind} missing")
        elif seen[kind] != 0:
            problems.append(f"{name}: kind {kind} rc {seen[kind]:#x}")
    return problems


def hash_tree(folder: Path) -> dict:
    return {str(p.relative_to(folder)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(folder.rglob("*")) if p.is_file()}


def files_of(workdir: Path) -> dict:
    """The new files of a workdir by app name."""
    root = workdir / "sys" / "Azahar"
    found = {}
    for pattern in ("sdmc/sd530/wf_*.txt", "sdmc/sd530/ws_*.txt", "sdmc/Nintendo 3DS/**/ext_*.txt", "nand/**/nd_*.txt"):
        for path in root.glob(pattern):
            found[path.name] = path.read_bytes()
    return found


def make_state(app, workdir: Path, name: str, core=None, presses: int = 1) -> Path:
    """Boot in ``workdir/name``, press B ``presses`` times, save a state; the emulator is closed after."""
    state = workdir / "st" / f"{name}.state"
    with Emulator(app[0], workdir / name, elf=app[1], core=core) as emu:
        emu.run(90)
        for _ in range(presses):
            press(emu, Buttons.B)
        emu.save_state(state)
    return state


def all_buttons(emu: Emulator) -> list:
    problems = []
    for name, button in (("B", Buttons.B), ("X", Buttons.X), ("L", Buttons.L), ("R", Buttons.R)):
        problems += press_and_check(emu, name, button)
    return problems


def check_new_files(other: Path, first: int) -> list:
    """After B, X, L, R pressed with the app's counter at ``first``..``first + 3``: every file is in ``other``."""
    have = files_of(other)
    want = {f"wf_{first}.txt": b"WF", f"ws_{first}.txt": b"WS", f"wf_{first + 1}.txt": b"WF",
            f"ws_{first + 1}.txt": b"WS", f"ext_{first + 2}.txt": b"EX", f"nd_{first + 3}.txt": b"ND"}
    problems = []
    for fname, head in want.items():
        if fname not in have:
            problems.append(f"{fname} not in the new workdir")
        elif not have[fname].startswith(head + str(int(fname.split("_")[1].split(".")[0])).encode()):
            problems.append(f"{fname} holds {have[fname][:8]!r}")
    return problems


def restore_and_check(app, workdir: Path, state: Path, saver: Path, core=None) -> None:
    """S1 / S3: restore ``state`` in ``other`` and press B, X, L, R; the saver's folder is not touched."""
    before = hash_tree(saver)
    assert before, "the saver's folder is empty"
    other = workdir / "other"
    with Emulator(app[0], other, elf=app[1], state=state, core=core) as emu:
        emu.run(10)
        problems = all_buttons(emu)
    problems += check_new_files(other, 2)
    after = hash_tree(saver)
    if after != before:
        problems.append("the saver's folder changed: " + ", ".join(sorted(set(after) ^ set(before) |
                        {k for k in after if k in before and after[k] != before[k]})))
    assert not problems, "; ".join(problems)


def test_s1_restore_uses_its_own_folders(sdopen_app, lazpy_core, workdir):
    """S1: B, X, L and R after a restore write into the new workdir; the saver's whole folder is unchanged."""
    state = make_state(sdopen_app, workdir, "saver")
    restore_and_check(sdopen_app, workdir, state, workdir / "saver")


def test_s2_other_ways_in_with_the_saver_gone(sdopen_app, lazpy_core, workdir):
    """S2: with the saver's folder deleted, load_state and then load_raw_state of a third copy's bytes."""
    state = make_state(sdopen_app, workdir, "saver")
    with Emulator(sdopen_app[0], workdir / "third", elf=sdopen_app[1]) as emu:
        emu.run(90)
        for _ in range(3):
            press(emu, Buttons.B)
        raw = emu.save_raw_state()
    shutil.rmtree(workdir / "saver")
    shutil.rmtree(workdir / "third")
    other = workdir / "other"
    problems = []
    with Emulator(sdopen_app[0], other, elf=sdopen_app[1]) as emu:
        emu.run(30)                                   # the app has made its folder
        emu.load_state(state)
        emu.run(10)
        problems += press_and_check(emu, "B", Buttons.B) + press_and_check(emu, "X", Buttons.X)
        names = set(files_of(other))
        if not {"wf_2.txt", "ws_2.txt", "wf_3.txt", "ws_3.txt"} <= names:
            problems.append(f"load_state: new files missing: {sorted(names)}")
        emu.load_raw_state(raw)
        emu.run(10)
        problems += press_and_check(emu, "B", Buttons.B) + press_and_check(emu, "X", Buttons.X)
        names = set(files_of(other))
        if not {"wf_4.txt", "ws_4.txt", "wf_5.txt", "ws_5.txt"} <= names:
            problems.append(f"load_raw_state: new files missing: {sorted(names)}")
    for gone in ("saver", "third"):
        if (workdir / gone).exists():
            problems.append(f"the deleted folder {gone} is back")
    assert not problems, "; ".join(problems)


def test_s3_a_lazpy4_state_follows_too(sdopen_app, lazpy_core, old4_core, workdir):
    """S3: a state saved by the kept lazpy.4 core, restored by the core under test."""
    state = make_state(sdopen_app, workdir, "saver", core=old4_core)
    restore_and_check(sdopen_app, workdir, state, workdir / "saver", core=lazpy_core)


def _unpack(data: bytes) -> bytes:
    zstd = shutil.which("zstd") or "/opt/homebrew/bin/zstd"
    start = data.find(ZSTD_MAGIC, 0, 4096)
    assert start > 0, "no zstd stream in the state's first 4096 bytes"
    return subprocess.run([zstd, "-d", "-q", "-c"], input=data[start:], capture_output=True, check=True).stdout


def test_s4_no_archive_path_was_forgotten(sdopen_app, lazpy_core, workdir):
    """S4: a state saved from the restored copy does not hold the first workdir's path (except in a load/ path)."""
    state = make_state(sdopen_app, workdir, "saver")
    saver = workdir / "saver"
    other = workdir / "other"
    with Emulator(sdopen_app[0], other, elf=sdopen_app[1], state=state) as emu:
        emu.run(10)
        problems = all_buttons(emu)
        raw = emu.save_raw_state()
    assert not problems, "; ".join(problems)
    stream = _unpack(raw)
    bad = []
    for needle in {str(saver).encode(), str(saver.resolve()).encode()}:
        at = stream.find(needle)
        while at >= 0:
            end = at + len(needle)
            while end < len(stream) and 32 <= stream[end] < 127:
                end += 1
            text = stream[at:end]
            if b"/Azahar/load/" not in text[len(needle):]:
                bad.append(text[:200])
            at = stream.find(needle, at + 1)
    assert not bad, f"the first workdir's path is still in the state: {bad[:3]}"
