"""Phase 53 row C7 (docs/plans/phase-53.md section 9): the network of one copy with core patch 0054, on, loopback,
off and on again while the app runs.

testapp-connect repeats one connect, one lookup and one HTTP GET. One boot aims at a small server on 127.0.0.1, one
at a server on this computer's own LAN address and `.local` name. Nothing leaves the computer. Neither the address nor
the name is printed, and the run folders that hold them are deleted. The mode is set through the core's own export
`lazpy_net_mode`, from a worker operation this file adds. Needs LAZ_CORE (core lazpy.10) and build/testapp-connect.3dsx."""
from __future__ import annotations

import http.server
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
from pathlib import Path
from typing import Dict, List

import pytest

import libazahar._client as _client
from core_kind import is_lazpy_core
from libazahar import Emulator


REPO = Path(__file__).resolve().parents[2]
APP = REPO / "build" / "testapp-connect.3dsx"
CORE = os.environ.get("LAZ_CORE", "")
MODES = {"on": 0, "off": 1, "loopback": 2}
ORDER = ("on", "loopback", "off", "on again")
EVERY = 30

# the worker operation of this test: the export is found in the core the host has already loaded
_OP = """import ctypes, os, sys
sys.path.insert(0, sys.argv[2])
from libazahar import _worker
_worker._OPS["p53_net"] = lambda lib, args: ctypes.CDLL(os.environ["LAZ_CORE"]).lazpy_net_mode(args[0])
"""

pytestmark = [pytest.mark.slow, pytest.mark.skipif(not is_lazpy_core(CORE) or not APP.is_file(),
                                                   reason="needs LAZ_CORE (a lazpy core) and build/testapp-connect.3dsx")]


class _Server(http.server.ThreadingHTTPServer):
    daemon_threads = True
    seen = 0                                                    # connections accepted

    def get_request(self):  # type: ignore[no-untyped-def]
        request = super().get_request()
        self.seen += 1
        return request


class _Answer(http.server.BaseHTTPRequestHandler):
    def do_GET(self) -> None:  # noqa: N802
        self.send_response(200)
        self.send_header("Content-Length", "0")
        self.end_headers()

    def log_message(self, *args: object) -> None:
        pass


def _lan_address() -> str:
    """This computer's address on its own network, by a UDP connect, which sends nothing."""
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as probe:
        try:
            probe.connect(("192.0.2.1", 9))           # an address kept for documentation
        except OSError:
            return ""
        address = probe.getsockname()[0]
    return "" if address.startswith("127.") or address == "0.0.0.0" else address


def _local_name() -> str:
    if sys.platform == "darwin":
        name = subprocess.run(["scutil", "--get", "LocalHostName"], capture_output=True, text=True).stdout.strip()
    else:
        name = socket.gethostname().split(".")[0]
    return name + ".local"


def _firewall_on() -> bool:
    if sys.platform != "darwin":
        return False
    tool = "/usr/libexec/ApplicationFirewall/socketfilterfw"
    return "disabled" not in subprocess.run([tool, "--getglobalstate"], capture_output=True, text=True).stdout


def _words(log: Path) -> Dict[str, str]:
    """The last whole `net` line: {'connect': word, 'lookup': word, 'http': word}."""
    rows: List[str] = [line for line in log.read_text().split("\n")[:-1] if line.startswith("net ")]
    assert rows, "testapp-connect wrote no net line"
    return dict(part.split("=", 1) for part in rows[-1].split()[2:])


def _walk(host: str, name: str = "") -> Dict[str, object]:
    """One boot aimed at `host`: the words of the three calls in each mode, and the connections the server saw."""
    server = _Server((host, 0), _Answer)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    folder = Path(tempfile.mkdtemp(prefix="p53net-", dir=os.environ.get("LAZ_P53_RUN")))
    before = _client._WORKER_SNIPPET
    _client._WORKER_SNIPPET = _OP + before
    seen: Dict[str, object] = {}
    try:
        control = folder / "seed" / "connect" / "control.txt"
        control.parent.mkdir(parents=True)
        lines = [f"port={server.server_address[1]}", "mode=walk", f"every={EVERY}"]
        lines += [f"addr={host}", f"name={name}"] if name else []
        control.write_text("\n".join(lines) + "\n")
        with Emulator(APP, folder / "run", sd_seed=folder / "seed") as emu:
            for step in ORDER:
                mode = MODES[step.split()[0]]
                _, said = emu._client.request("p53_net", (mode,), _client.Wait(total=30.0))
                assert said == 0
                emu.run(EVERY)                                  # a probe under way ends
                count = server.seen
                emu.run(10 * EVERY)
                seen[step] = _words(emu.sd / "connect" / "log.txt")
                seen[step + " seen"] = server.seen - count
    finally:
        _client._WORKER_SNIPPET = before
        server.shutdown()
        server.server_close()
        shutil.rmtree(folder, ignore_errors=True)
    print("C7", "lan" if name else "loopback host", seen)
    return seen


@pytest.fixture(scope="module")
def local() -> Dict[str, object]:
    return _walk("127.0.0.1")


@pytest.fixture(scope="module")
def lan() -> Dict[str, object]:
    address = _lan_address()
    if not address:
        pytest.skip("no LAN address")
    if _firewall_on():
        pytest.skip("the macOS firewall is on: a listener could open a dialog")
    return _walk(address, _local_name())


def _all_fine(words: Dict[str, str]) -> bool:
    return words == {"connect": "OK", "lookup": "OK", "http": "200"}


def _all_refused(words: Dict[str, str]) -> bool:
    return words["connect"] == "ENETUNREACH" and words["lookup"].startswith("gai=") and words["http"] != "200"


@pytest.mark.parametrize("step", ["on", "loopback", "on again"])
def test_c7_this_computer_by_loopback_stays_reachable(local: Dict[str, object], step: str) -> None:
    assert _all_fine(local[step])
    assert local[step + " seen"] > 0


def test_c7_off_refuses_the_loopback_server(local: Dict[str, object]) -> None:
    assert _all_refused(local["off"])
    assert local["off seen"] == 0


@pytest.mark.parametrize("step", ["on", "on again"])
def test_c7_on_reaches_the_lan(lan: Dict[str, object], step: str) -> None:
    assert _all_fine(lan[step])
    assert lan[step + " seen"] > 0


@pytest.mark.parametrize("step", ["loopback", "off"])
def test_c7_the_lan_is_refused(lan: Dict[str, object], step: str) -> None:
    assert _all_refused(lan[step])
    assert lan[step + " seen"] == 0
