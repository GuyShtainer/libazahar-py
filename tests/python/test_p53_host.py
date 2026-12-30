"""Phase 53, the worker's end (plan 5.2). A1: a crash of the worker is quiet, named and carries the true address. The
worker is the real one over the built host library, with no core; its two extra ops are in fakeworker.py."""
import os
import re
import signal
import sys
from pathlib import Path

import pytest

from libazahar._client import Wait, WorkerClient, worker_env, worker_python
from libazahar.errors import HostCrashed

pytestmark = pytest.mark.skipif(sys.platform == "win32", reason="Windows keeps its own crash handling")

FAKE = Path(__file__).resolve().parent / "fakeworker.py"
PKG = Path(__file__).resolve().parents[2] / "python"
BAD = 0x10                              # in the zero page: a write here is a real segmentation fault
LOG = "[info] core libazahar version 0.0 lazpy.10\n"


def crashed(workdir: Path, host_lib: Path, op: str, args: tuple) -> HostCrashed:
    def argv(fd):
        return [worker_python(), "-I", str(FAKE), "crashworker", str(fd), str(workdir / "host.map"), str(PKG)]

    (workdir / "host.log").write_text(LOG)
    env = dict(os.environ, LAZ_HOST=str(host_lib))
    env.pop("LAZ_CRASH_REPORT", None)
    client = WorkerClient(workdir, workdir / "host.map", workdir / "host.log", env, argv=argv)
    client.spawn(30.0)
    with pytest.raises(HostCrashed) as caught:
        client.request(op, args, Wait(total=30.0))
    return caught.value


@pytest.mark.parametrize("op, args, number", [
    ("poke", (BAD,), signal.SIGSEGV), ("sigbus", (), getattr(signal, "SIGBUS", 0))])      # Windows has no SIGBUS
def test_a_crash_of_the_worker_is_named_with_its_place(tmp_path, host_lib, op, args, number):
    error = crashed(tmp_path, host_lib, op, args)
    assert error.signal == number and error.returncode == 128 + number
    text = str(error)
    assert f"azh crash: signal {int(number)} at address 0x" in text and "core: libazahar version 0.0 lazpy.10" in text
    if op == "poke":
        assert f"at address 0x{BAD:x}\n" in text
    frame = error.detail.splitlines()[-1]
    if sys.platform == "darwin":
        assert " 0x" in frame and ("memset" if op == "poke" else "kill") in frame
    else:                                           # glibc: library(name+offset)[address], newer ones with a space between; its memset has no public name
        assert re.search(r"libc\S*\(%s\+0x[0-9a-f]+\) ?\[0x[0-9a-f]+\]" % ("" if op == "poke" else "kill"), frame), frame
    assert "File " in (tmp_path / "worker.err").read_text(errors="replace")          # faulthandler's traceback too


@pytest.mark.parametrize("platform, free, given, want", [
    ("darwin", True, {}, "0"), ("darwin", False, {}, None), ("darwin", True, {"MallocLargeCache": "1"}, "1"),
    ("linux", True, {}, None), ("win32", True, {}, None)])
def test_free_state_buffers_is_a_malloc_setting_of_the_worker_on_macos(platform, free, given, want):
    env = dict(given)
    assert worker_env(env, free, platform).get("MallocLargeCache") == want
    assert env == given                             # the caller's own dict is left as it was


def test_the_worker_process_gets_that_environment(tmp_path, monkeypatch):
    monkeypatch.delenv("MallocLargeCache", raising=False)
    show = "import os; print(os.environ.get('MallocLargeCache', 'unset'))"
    client = WorkerClient(tmp_path, tmp_path / "map", tmp_path / "host.log", dict(os.environ),
                          argv=lambda fd: [sys.executable, "-c", show], free_state_buffers=True)
    assert client._popen(0, None).wait(timeout=30) == 0
    assert client.err_path.read_text().strip() == ("0" if sys.platform == "darwin" else "unset")
    assert "MallocLargeCache" not in os.environ
