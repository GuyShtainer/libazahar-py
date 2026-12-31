# SPDX-License-Identifier: GPL-3.0-or-later
"""Phase 57, real GDB going backwards over ``emu.gdb_server()`` (C2, C4 and C5 of the plan) on core lazpy.13."""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import threading
from pathlib import Path
from typing import Any, Dict, List, Sequence

import pytest

from libazahar import Emulator, Rewind, _gdb
from test_p57_back_live import ELF, REPO, boot, sym, value

pytestmark = pytest.mark.slow

GDB = shutil.which("arm-none-eabi-gdb") or shutil.which(
    "arm-none-eabi-gdb", path=os.path.join(os.environ.get("DEVKITARM", ""), "bin")) or ""


@pytest.fixture(autouse=True)
def need_gdb() -> None:
    if not GDB:
        pytest.skip("no arm-none-eabi-gdb")


def debug_with_gdb(emu: Emulator, commands: Sequence[str], monkeypatch: pytest.MonkeyPatch,
                   limit: float = 120) -> Dict[str, str]:
    """Run real GDB's ``commands`` against ``emu``. What GDB printed under each command (the last one of a text wins),
    and under "packets" every payload the server sent. Skips without GDB (a file that
    imports only this has no fixture)."""
    if not GDB:
        pytest.skip("no arm-none-eabi-gdb")
    sent: List[str] = []
    reply = _gdb.Session.reply

    def record(session: Any, payload: bytes) -> None:
        sent.append(payload.decode("latin1"))
        reply(session, payload)

    monkeypatch.setattr(_gdb.Session, "reply", record)
    with emu.gdb_server() as server:
        steps = ["set confirm off", "set pagination off", f"target remote 127.0.0.1:{server.port}"]
        for number, command in enumerate(commands):
            steps += [f"echo \\n@{number}@\\n", command]
        steps += ["echo \\n@end@\\n", "detach"]
        process = subprocess.Popen([GDB, "-nx", "-batch", str(ELF), *[x for s in steps for x in ("-ex", s)]],
                                   stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, cwd=REPO)
        printed: List[str] = []

        def read() -> None:
            try:
                printed.append(process.communicate(timeout=limit)[0])
            except subprocess.TimeoutExpired:              # a GDB that goes round: end it, or the server never does
                process.kill()
                printed.append(f"GDB did not end in {limit} s\n" + process.communicate()[0][-2000:])

        reader = threading.Thread(target=read, daemon=True)
        reader.start()
        try:
            why = server.serve(wait=20)
        finally:
            reader.join(limit + 10)
    assert why == "detached", (why, printed)
    parts = re.split(r"\n@(\d+|end)@\n", printed[0])
    print(printed[0])
    out = {commands[int(mark)]: text.strip() for mark, text in zip(parts[1::2], parts[2::2]) if mark != "end"}
    out["packets"] = "\n".join(sent)
    return out


def pc_of(text: str) -> int:
    return int(re.search(r"\$\d+ = (0x[0-9a-f]+)", text).group(1), 16)


def test_c4_gdb_finishes_nexts_and_steps_backwards(host_paths, lazpy_core, tmp_path: Path, monkeypatch) -> None:
    """Frame 120's bp_frame, inlined into hooks_frame, calls bp_target and then bp_svc_site; GDB starts in the latter."""
    with boot(host_paths, lazpy_core, tmp_path, 100, bp=1) as emu:
        emu.breakpoints.add(sym("bp_svc_site"))
        assert emu.run(40).stopped_by == "breakpoint"
        emu.breakpoints.remove(sym("bp_svc_site"))
        call = emu.regs().r[14] - 4                         # the bl that led here
        said = debug_with_gdb(emu, ["reverse-finish", "print/x $pc", "reverse-next", "print /x $pc", "reverse-stepi",
                                    "print  /x $pc", "stepi", "print   /x $pc"], monkeypatch)
        assert pc_of(said["print/x $pc"]) == call, said
        back = pc_of(said["print /x $pc"])                  # before the call of bp_target, and not inside it
        assert sym("hooks_frame") <= back < call - 8 and "bp_target" not in said["reverse-next"], said
        assert pc_of(said["print  /x $pc"]) != back and pc_of(said["print   /x $pc"]) == back, said
        assert emu.regs().pc == back


def test_c4_gdb_reverse_continues_to_a_watch_and_to_the_start(host_paths, lazpy_core, tmp_path: Path,
                                                              monkeypatch) -> None:
    pub = sym("g_frame_pub")
    with boot(host_paths, lazpy_core, tmp_path, 100, bp=1) as emu:
        emu.run(30)
        now = value(emu, pub)
        said = debug_with_gdb(emu, ["watch *(unsigned*)&g_frame_pub", "reverse-continue",
                                    "print *(unsigned*)&g_frame_pub", "delete", "reverse-continue"], monkeypatch)
        watched = said["reverse-continue"]                  # the second one's text
        assert "No more reverse-execution history" in watched, watched
        assert said["print *(unsigned*)&g_frame_pub"].endswith(f"= {now - 1}"), said
        assert f"watch:{pub:x};" in said["packets"] and "replaylog:begin;" in said["packets"], said["packets"]
        assert emu.frame_total <= emu.rewind_range[0] + 1


def test_c2_a_refused_replay_is_shown_and_the_session_goes_on(host_paths, lazpy_core, tmp_path: Path,
                                                              monkeypatch) -> None:
    with boot(host_paths, lazpy_core, tmp_path, 100) as emu:
        emu.run(30)
        emu._rewind.recorder.quiet = True
        emu.memory.write(sym("origin_file_word"), b"\x5a")   # a byte changed behind the history
        emu._rewind.recorder.quiet = False
        emu.run(5)
        # a breakpoint that is never met: the walk goes back over the whole past
        said = debug_with_gdb(emu, ["break origin_use", "reverse-continue", "print/x $pc",
                                    "print *(unsigned char*)&origin_file_word"], monkeypatch)
        text = said["reverse-continue"]
        assert "backwards: the replay went another way between frame" in text, text
        frame = int(re.search(r"between frame \d+ and (\d+)", text).group(1))
        assert emu.frame_total == frame and pc_of(said["print/x $pc"]) == emu.regs().pc, (frame, emu.frame_total)
        assert said["print *(unsigned char*)&origin_file_word"].endswith("= 90 'Z'"), said


def test_c5_gdb_goes_back_from_a_crash_to_the_copy(host_paths, lazpy_core, tmp_path: Path, monkeypatch) -> None:
    with boot(host_paths, lazpy_core, tmp_path, 100, origin=130) as emu:
        emu.run(20)
        said = debug_with_gdb(emu, ["continue", "watch *(unsigned*)&origin_ptr", "reverse-continue", "bt 1", "delete",
                                    "continue "], monkeypatch)
        assert "SIGSEGV" in said["continue"], said
        assert "origin_copy" in said["reverse-continue"] and "origin_copy" in said["bt 1"], said
        assert "SIGSEGV" in said["continue "], said          # back before the crash, it runs into it again
