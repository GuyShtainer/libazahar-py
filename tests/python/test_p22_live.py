"""Lane p22-G2 (laz-2200), live: rows V1 to V3 of docs/plans/phase-22.md on the source-built test app (core lazpy.4 or later).

V1 walks real stacks. V2 lets arm-none-eabi-gdb drive the real core, and V3 is a small client of our own, in the same
boot after V2: Ctrl-C while the guest runs, then a client that vanishes. Every row that waits for another program or
thread ends itself after TIME_LIMIT_S: it kills GDB and this test's own worker, never anything else.
"""
from __future__ import annotations

import contextlib
import importlib.util
import os
import re
import shutil
import socket
import subprocess
import threading
import time
from pathlib import Path
from typing import Callable, Iterator

import pytest

from libazahar import Emulator
from libazahar.errors import ArgumentError
from test_p22_code import _run, app_chain

REPO = Path(__file__).resolve().parents[2]
ELF = REPO / "build" / "testapp.elf"
DEVKITARM_DIRS = ("/opt/devkitpro/devkitARM/bin", "C:/devkitPro/devkitARM/bin", "C:/devkitPro-r67.1/devkitARM/bin")
TIME_LIMIT_S = 60.0
ADD_100 = 0xE2833064            # add r3, r3, #100, over the "#1" at bp_core1+8
ADD_1 = 0xE2833001
SVC_SLEEP = 0xEF00000A          # svc 0x0a: svcSleepThread
STORED = 0xC0FFEE96             # watch_word as frame 150 stores it

pytestmark = pytest.mark.slow


@pytest.fixture(scope="module", autouse=True)
def _source_app() -> None:
    """Every row needs the source-built test app for its symbols."""
    from conftest import need_source_app
    need_source_app()


@pytest.fixture(scope="module")
def debug_core(lazpy_core: Path) -> Path:
    """Our core with the debug exports (skip, or fail under LAZ_REQUIRE_EMULATOR=1, on an older one)."""
    from conftest import _exports, _missing
    if not _exports(lazpy_core, "lazpy_break", "lazpy_watch", "lazpy_step", "lazpy_regs"):
        _missing(lazpy_core, "this core has no debug exports: it is older than lazpy.4")
    return lazpy_core


@contextlib.contextmanager
def _boot(folder: Path, core: Path, control: str, **options: object) -> Iterator[Emulator]:
    """The test app with its hooks switched on by ``control``."""
    seed = folder / "seed"
    (seed / "testapp").mkdir(parents=True)
    (seed / "testapp" / "control.txt").write_text(control)
    with Emulator(REPO / "build" / "testapp.3dsx", folder / "run", sd_seed=seed, elf=ELF, core=core,
                  **options) as emu:
        yield emu


@contextlib.contextmanager
def _time_limit(emu: Emulator, end_other: Callable[[], None] = lambda: None) -> Iterator[None]:
    """After TIME_LIMIT_S end ``end_other`` and our own worker, so that ``serve`` raises, and fail with these words."""
    fired = threading.Event()

    def end() -> None:
        fired.set()
        end_other()
        emu._client.kill_own_worker()

    timer = threading.Timer(TIME_LIMIT_S, end)
    timer.start()
    failed = f"no answer within {TIME_LIMIT_S:.0f} s"
    try:
        yield
    except Exception:
        if fired.is_set():
            pytest.fail(failed)
        raise
    finally:
        timer.cancel()
    if fired.is_set():
        pytest.fail(failed)


# ---- V1: the walk on a real stack ----

def _run_to(emu: Emulator, name: str) -> None:
    """Run until the guest stands on the breakpoint at ``name``."""
    result = emu.run(200)
    assert result.stopped_by == "breakpoint" and result.stop.pc == emu.symbols[name].addr & ~1, (name, result.stop)


def _walk_is(emu: Emulator, names: list) -> None:
    """The stopped thread's stack begins with ``names``, and none of these frames is a guess."""
    frames = emu.backtrace()
    front = frames[:len(names)]
    assert [f.function for f in front] == names, frames
    assert not any(f.guessed for f in front), frames


def test_v1_backtrace_on_a_real_stack(host_paths, debug_core, tmp_path):
    """Each breakpoint is added at the stop before it: the two newlib functions run all the time."""
    app_frames = [name for name, _size in app_chain(_run("objdump", "-d", str(ELF)))]
    with _boot(tmp_path, debug_core, "bp=1\n") as emu:
        emu.breakpoints.add("bp_target")
        _run_to(emu, "bp_target")
        first_pc = emu.regs().pc
        _walk_is(emu, ["bp_target", *app_frames])
        app = emu.regs().tid
        pid = next(t.pid for t in emu.threads() if t.tid == app)
        stacks = {t.tid: [f.function for f in emu.backtrace(t.tid)] for t in emu.threads() if t.pid == pid}
        assert [tid for tid, names in stacks.items() if "aptEventHandler" in names and tid != app], stacks
        first = emu.disasm(count=1)[0] if importlib.util.find_spec("capstone") else None

        emu.breakpoints.add("bp_thumb_leaf")
        _run_to(emu, "bp_thumb_leaf")
        _walk_is(emu, ["bp_thumb_leaf", "bp_thumb", *app_frames])
        emu.breakpoints.add("_svfprintf_r")
        _run_to(emu, "_svfprintf_r")
        emu.breakpoints.add("_localeconv_r")
        _run_to(emu, "_localeconv_r")
        _walk_is(emu, ["_localeconv_r", "_svfprintf_r", "snprintf", "record_fmt_bp", *app_frames])

        emu.breakpoints.clear()                 # after a run that ended on its frame count: no stopped thread
        assert emu.run(60).stopped_by == "frames"
        current = [t.tid for t in emu.threads() if t.is_current and t.core == 0]
        if current:
            assert emu.backtrace() == emu.backtrace(current[0])
        else:
            with pytest.raises(ArgumentError):
                emu.backtrace()
        later = [f.function for f in emu.backtrace(app)]
        assert later[0] == "svcArbitrateAddressNoTimeout" and later[-1] == "main", later
    if first is None:
        pytest.skip("capstone is not installed")
    assert (first.addr, first.symbol) == (first_pc, "bp_target"), first


# ---- V2 and V3: one boot ----

@pytest.fixture(scope="module")
def gdb_emu(host_paths, debug_core, tmp_path_factory) -> Iterator[Emulator]:
    """One boot for V2 and V3. ``exact_watch``: GDB expects a watch to stop at the storing instruction."""
    with _boot(tmp_path_factory.mktemp("p22-gdb"), debug_core, "bp=2\nwatch=1\n", exact_watch=True) as emu:
        yield emu


def _find_gdb() -> str:
    name = "arm-none-eabi-gdb"
    places = [None, *DEVKITARM_DIRS]
    if os.environ.get("DEVKITARM"):
        places.insert(1, os.path.join(os.environ["DEVKITARM"], "bin"))
    path = next((found for place in places if (found := shutil.which(name, path=place))), None)
    if path is None:
        pytest.skip(f"no {name}")
    return path


# In the order the app runs: bp_core1 every 10 frames, bp_target, bp_svc_site and bp_thumb once at frame 120, the watched
# store at frame 150. Every break has its "*": without it GDB stops behind the prologue, perhaps behind the patched word.
SCRIPT = f"""\
set pagination off
set confirm off
target remote 127.0.0.1:%d
break *bp_core1
continue
continue
echo @before\\n
p g_core1_counter
echo @x\\n
p $r0
echo @thread_core1\\n
p $_thread
set {{int}}((unsigned)&bp_core1+8) = {ADD_100:#x}
continue
echo @after\\n
p g_core1_counter
delete
break *bp_target
continue
echo @bt\\n
bt
echo @endbt\\n
break *bp_svc_site
continue
set $n = 0
while *(unsigned *)$pc != {SVC_SLEEP:#x} && $n < 8
  stepi
  set $n = $n + 1
end
echo @word\\n
p/x *(unsigned *)$pc
echo @svc_pc\\n
p/x $pc
echo @svc_thread\\n
p $_thread
stepi
echo @next_pc\\n
p/x $pc
echo @next_thread\\n
p $_thread
break *bp_thumb_leaf
continue
echo @thumb\\n
p/x $pc
delete
watch watch_word
continue
echo @watched\\n
p/x watch_word
delete
detach
"""


def _value(text: str, marker: str) -> int:
    """The number GDB printed right behind the line ``@marker``."""
    found = re.search(rf"^@{marker}\n\$\d+ = (0x[0-9a-f]+|\d+)", text, re.MULTILINE)
    assert found, f"no value behind @{marker}:\n{text}"
    return int(found[1], 0)


def test_v2_gdb_drives_the_core(gdb_emu, tmp_path):
    gdb, emu = _find_gdb(), gdb_emu
    script, output = tmp_path / "v2.gdb", tmp_path / "v2.out"
    with emu.gdb_server() as server:
        script.write_text(SCRIPT % server.port)
        with open(output, "wb") as sink, subprocess.Popen(
                [gdb, "-nx", "-batch", "-iex", "set history save off", str(ELF), "-x", str(script)],
                stdin=subprocess.DEVNULL, stdout=sink, stderr=subprocess.STDOUT) as child:
            try:
                with _time_limit(emu, child.kill):
                    why = server.serve(wait=30)
                    child.wait(timeout=30)
            finally:
                child.kill()                    # our own child; nothing happens when it has ended
    text = output.read_text(errors="replace")
    print(text)

    grown = (_value(text, "after") - _value(text, "before")) % (1 << 32)
    assert grown == _value(text, "x") + 100, f"the counter grew by {grown}, x is {_value(text, 'x')}:\n{text}"
    assert emu.memory.read(emu.symbols["bp_core1"].addr + 8, 4) == ADD_100.to_bytes(4, "little")
    trace = text[text.index("@bt\n"):text.index("@endbt\n")]
    names = re.findall(r"^#\d+\s+(?:0x[0-9a-f]+ in )?(\w+) \(", trace, re.MULTILINE)
    assert names[:4] == ["bp_target", "bp_frame", "hooks_frame", "run_hooks"] and "main" in names, trace
    assert _value(text, "word") == SVC_SLEEP, text
    assert _value(text, "next_pc") == _value(text, "svc_pc") + 4, text
    assert _value(text, "next_thread") == _value(text, "svc_thread"), text
    assert _value(text, "thumb") == emu.symbols["bp_thumb_leaf"].addr & ~1, text
    assert re.search(rf"New value = {STORED}\b", text), text
    assert re.search(r"hooks\.c:\d+", text[text.index("New value"):text.index("@watched")]), text
    assert _value(text, "watched") == STORED, text
    assert why == "detached", (why, text)
    assert not list(emu.breakpoints)
    assert not list(emu.watchpoints)
    emu.memory.write(emu.symbols["bp_core1"].addr + 8, ADD_1.to_bytes(4, "little"))


def _packet(data: bytes) -> bytes:
    return b"$%s#%02x" % (data, sum(data) % 256)


def _reply(sock: socket.socket) -> bytes:
    """The next packet's payload, acknowledged."""
    data = b""
    while not re.search(rb"\$[^#]*#..", data):
        more = sock.recv(4096)
        assert more, f"the server closed the connection after {data!r}"
        data += more
    sock.sendall(b"+")
    return re.search(rb"\$([^#]*)#", data)[1]


def _client(port: int, seen: dict) -> None:
    """Continue, Ctrl-C, read the registers, then drop the connection without a word."""
    try:
        with socket.create_connection(("127.0.0.1", port), timeout=10) as sock:
            sock.sendall(_packet(b"vCont;c"))
            time.sleep(0.1)                     # let frames run
            sent = time.monotonic()
            sock.sendall(b"\x03")
            seen["stop"] = _reply(sock)
            seen["seconds"] = time.monotonic() - sent
            sock.sendall(_packet(b"g"))
            seen["g"] = _reply(sock)
    except Exception as exc:  # handed to the test's thread, which fails with it
        seen["error"] = exc


def test_v3_ctrl_c_and_a_client_that_vanishes(gdb_emu):
    emu, seen = gdb_emu, {}
    with emu.gdb_server() as server:
        client = threading.Thread(target=_client, args=(server.port, seen), daemon=True)
        client.start()
        with _time_limit(emu):
            why = server.serve(wait=30)
        client.join(timeout=15)
    assert "error" not in seen and not client.is_alive(), seen
    assert seen["stop"].startswith(b"T02"), seen
    assert seen["seconds"] < 1.0, seen
    pc = int.from_bytes(bytes.fromhex(seen["g"][15 * 8:16 * 8].decode()), "little")
    assert len(emu.memory.read(pc, 4)) == 4         # a mapped address
    assert why == "vanished", why
    assert emu.run(10).stopped_by == "frames"
