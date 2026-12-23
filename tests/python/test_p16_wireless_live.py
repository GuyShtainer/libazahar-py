"""Lane p16-w5b (laz-1620), live: ``Wireless`` on the wireless test app (testapp-uds) and a core with local wireless. One test
per row of the plan's table (docs/plans/phase-16-b.md, docs/briefs/p16-w5b.md step 6); the row's name is in the test's name.

The app reads ``uds/role.txt`` when A is pressed, then hosts or joins and sends a numbered packet every 6 turns. What it saw
is in its global ``g_uds``; every byte it sends can be worked out, so ``crc`` is checked against bytes made here."""
from __future__ import annotations

import shutil
import struct
import subprocess
import sys
import time
import zlib
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

import pytest

from conftest import _exports, _missing
from libazahar import Buttons, Emulator, HostCrashed, StateError, _cfg, _client, _live_win
from libazahar.wireless import Wireless, WirelessResult

pytestmark = pytest.mark.slow

WORDS = ("magic size frame opened_at role stage status reason node_id nodes node_mask joins sent bad pull_max f_linked "
         "f_first_data f_lost lost_status lost_reason rc_init rc_last opt_quit opt_eject opt_flood opt_bad").split()
PEER = "first last count missing crc".split()
LAYOUT = struct.Struct("<41I")
MAGIC, PACKET_MAGIC = 0x4C5A5531, 0x4C5A5550
OPEN = [(60, Buttons.A), (65, 0)]           # frame 60: the app is up and opens wireless
DATA = 4                                    # g_uds.stage: packets of another copy came in
CONNECTED = (6, 9)                          # g_uds.status of a host and of a joiner
SPECTATING = 10
PACKET_TYPE_AT, DATA_PACKET = 4, 1          # in a packet of WirelessResult.packets: where its type is, and the type of app data

# A worker that dies in these tests must not show macOS's "quit unexpectedly" window (rules.md rule 5): the signals of a
# crash end it with their number as its exit code. faulthandler.enable() puts its own handlers in, so this comes after it.
NO_POPUP = """import ctypes, faulthandler
def _quiet(enable=faulthandler.enable):
    enable()
    libc = ctypes.CDLL(None)
    libc.signal.argtypes = [ctypes.c_int, ctypes.c_void_p]
    for number in (4, 5, 6, 10, 11):
        libc.signal(number, ctypes.cast(libc._exit, ctypes.c_void_p))
faulthandler.enable = _quiet
"""

Folder = Callable[..., Path]


@pytest.fixture(autouse=True)
def _no_crash_popup(monkeypatch: pytest.MonkeyPatch) -> None:
    if sys.platform != "win32":
        monkeypatch.setattr(_client, "_WORKER_SNIPPET", NO_POPUP + _client._WORKER_SNIPPET)


@pytest.fixture
def boot(host_paths: Any, uds_app: tuple) -> Dict[str, Any]:
    """The keywords every copy here is opened with. A core without local wireless fails here
    under LAZ_REQUIRE_EMULATOR=1, else skips."""
    if not _exports(host_paths.core, "lazpy_net_enable"):
        _missing(host_paths.core, "this core has no local wireless: it is older than lazpy.5", "p16_core")
    return {"core": host_paths.core, "elf": uds_app[1]}


def seeds(folder: Path, roles: Sequence[str]) -> List[Path]:
    """One SD seed folder per role, holding its role.txt."""
    made = []
    for index, role in enumerate(roles):
        seed = folder / f"seed{index}"
        (seed / "uds").mkdir(parents=True)
        (seed / "uds" / "role.txt").write_text(role)
        made.append(seed)
    return made


def open_link(uds_app: tuple, boot: Dict[str, Any], folder: Path, roles: Sequence[str], *, step: int = 1,
              **more: Any) -> Wireless:
    each = [{"sd_seed": seed} for seed in seeds(folder, roles)]
    return Wireless.open(uds_app[0], [folder / f"copy{index}" for index in range(len(roles))], each=each, step=step,
                         **boot, **more)


def uds(emu: Emulator) -> Dict[str, Any]:
    """The app's g_uds: its words by name, and ``peer`` as one dict per node id minus 1."""
    words = LAYOUT.unpack(emu.memory.read("g_uds", LAYOUT.size))
    state: Dict[str, Any] = dict(zip(WORDS, words))
    state["peer"] = [dict(zip(PEER, words[at:at + 5])) for at in range(len(WORDS), len(words), 5)]
    assert (state["magic"], state["size"]) == (MAGIC, LAYOUT.size), state
    return state


def log_of(emu: Emulator) -> List[str]:
    return (emu.sd / "uds" / "log.txt").read_text().splitlines()


def packet_crc(node: int, first: int, last: int) -> int:
    """What the app's crc must be after it took the packets ``first`` to ``last`` of ``node``."""
    crc = 0
    for counter in range(first, last + 1):
        body = bytes((counter * 7 + node * 31 + at) & 0xFF for at in range(20))
        crc = zlib.crc32(struct.pack("<3I", PACKET_MAGIC, node, counter) + body, crc)
    return crc


def heard(state: Dict[str, Any], node: int, least: int) -> None:
    """The copy took at least ``least`` packets of ``node``, all of them from the first on, each with the right bytes."""
    peer = state["peer"][node - 1]
    assert peer["count"] >= least and peer["missing"] == 0 and state["bad"] == 0, state
    assert peer["count"] == peer["last"] - peer["first"] + 1, state
    assert peer["crc"] == packet_crc(node, peer["first"], peer["last"]), state


def say(name: str, *what: Any) -> None:
    """A measured number for the report (shown with ``-rP`` or ``-s``)."""
    print(f"MEASURED {name}:", *what)


def opens(link: Wireless, at: Optional[Dict[int, int]] = None) -> Dict[Emulator, Any]:
    """Inputs that press A on every copy, at frame 60 or at the frame ``at`` gives a copy's index."""
    at = at or {}
    return {emu: [(at.get(index, 60), Buttons.A), (at.get(index, 60) + 5, 0)] for index, emu in enumerate(link.copies)}


def run_until(link: Wireless, ready: Callable[[List[Dict[str, Any]]], bool], what: str, cap: int = 600) -> Tuple[int, list]:
    """Run frame by frame until ``ready(g_uds of every copy)``: ``(frames run, the states)``."""
    states: List[Dict[str, Any]] = []
    for frame in range(1, cap + 1):
        link.run(1)
        states = [uds(emu) for emu in link.copies]
        if ready(states):
            return frame, states
    raise AssertionError(f"{what} did not happen in {cap} frames: {states}")


# Windows: one line per internet socket of a process. A query that finds nothing raises an error whose id starts with
# "CmdletizationQuery_NotFound"; that one means "none", and every other error fails the test. Without the last "exit 0",
# Windows PowerShell ends with exit code 1 after a caught error too; a rethrown error ends the script before it.
WINDOWS_QUERIES = (("Get-NetTCPConnection", "TCP"), ("Get-NetUDPEndpoint", "UDP"))
WINDOWS_SCRIPT = ("$ErrorActionPreference = 'Stop'; try {{ {cmdlet} -OwningProcess {pid} | "
                  "ForEach-Object {{ '{kind} ' + $_.LocalAddress + ':' + $_.LocalPort }} }} catch {{ "
                  "if ($_.FullyQualifiedErrorId -notlike 'CmdletizationQuery_NotFound*') {{ throw }} }}; exit 0")

# The control of N9: a process that holds one listening TCP and one bound UDP socket on 127.0.0.1, and says which.
SOCKET_HOLDER = """import os, socket, sys
tcp = socket.socket()
tcp.bind(("127.0.0.1", 0))
tcp.listen()
udp = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
udp.bind(("127.0.0.1", 0))
print(os.getpid(), tcp.getsockname()[1], udp.getsockname()[1], flush=True)
sys.stdin.read()
"""


def internet_sockets(pid: int) -> str:
    """The process's internet sockets (IPv4 and IPv6), one per line; an empty text when it has none."""
    return windows_sockets(pid) if sys.platform == "win32" else lsof_sockets(pid)


def lsof_sockets(pid: int) -> str:
    """What lsof lists for the process; first that lsof can see it at all."""
    tool = shutil.which("lsof") or "/usr/sbin/lsof"
    files = subprocess.run([tool, "-a", "-p", str(pid)], capture_output=True, text=True, timeout=60)
    assert str(pid) in files.stdout, files.stderr
    return subprocess.run([tool, "-a", "-n", "-P", "-i", "-p", str(pid)], capture_output=True, text=True,
                          timeout=60).stdout


def windows_sockets(pid: int) -> str:
    """What Windows lists for the process, TCP and UDP; a failed query fails the test."""
    found = []
    for cmdlet, kind in WINDOWS_QUERIES:
        script = WINDOWS_SCRIPT.format(cmdlet=cmdlet, kind=kind, pid=pid)
        done = subprocess.run([_live_win.powershell_path(), "-NoProfile", "-NonInteractive", "-Command", script],
                              capture_output=True, text=True, timeout=120, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        assert done.returncode == 0 and not done.stderr.strip(), f"{cmdlet}: {done.returncode} {done.stderr}"
        found.append(done.stdout.strip())
    return "\n".join(part for part in found if part)


def assert_sockets_are_seen() -> None:
    """``internet_sockets`` finds both sockets of a child that holds them: an empty list is then a real answer."""
    # worker_python(): on Windows a venv's python.exe is a stub, and the sockets would belong to its child.
    with subprocess.Popen([_client.worker_python(), "-I", "-c", SOCKET_HOLDER], stdin=subprocess.PIPE,
                          stdout=subprocess.PIPE, text=True) as child:
        try:
            pid, tcp, udp = (int(word) for word in child.stdout.readline().split())
            listed = internet_sockets(pid)
        finally:
            child.stdin.close()
    assert f"127.0.0.1:{tcp}" in listed and f"127.0.0.1:{udp}" in listed, (tcp, udp, listed)


# ---- N1 and N9: a link carries every packet, with no internet socket ----
def test_n1_n9_two_copies_hear_each_other_without_an_internet_socket(uds_app, boot, workdir):
    with open_link(uds_app, boot, workdir, ["host", "join"]) as link:
        link.run(450, inputs=opens(link))
        assert_sockets_are_seen()
        assert [internet_sockets(emu.pid) for emu in link.copies] == ["", ""]
        result = link.run(450)
        assert (result.frames, result.stopped_by, result.stopped) == (450, "frames", None)
        host, join = (uds(emu) for emu in link.copies)
    say("N1", "linked at", (host["f_linked"], join["f_linked"]), "first data", (host["f_first_data"], join["f_first_data"]),
        "heard", (host["peer"][1]["count"], join["peer"][0]["count"]))
    assert (host["stage"], join["stage"]) == (DATA, DATA), (host, join)
    heard(host, 2, 100)
    heard(join, 1, 100)


# ---- N2: equal runs are equal ----
def first_difference(one: WirelessResult, two: WirelessResult) -> str:
    """The first packet that is not the same in both runs, or an empty text."""
    for at, (a, b) in enumerate(zip(one.packets, two.packets)):
        if a != b:
            return f"packet {at}: (frame {a[0]}, copy {a[1]}, {a[2].hex()}) and (frame {b[0]}, copy {b[1]}, {b[2].hex()})"
    if len(one.packets) != len(two.packets):
        return f"{len(one.packets)} and {len(two.packets)} packets, the shorter list equal"
    return ""


def same_twice(run: Callable[[str], Tuple[WirelessResult, list, list]]) -> Tuple[WirelessResult, list]:
    """Two runs in new folders with equal packets, last screens and g_uds; the first run's result and states."""
    result, states, screens = run("one")
    result2, states2, screens2 = run("two")
    assert first_difference(result, result2) == ""
    assert states == states2
    assert screens == screens2
    assert result.packets and [state["stage"] for state in states] == [DATA, DATA], states
    return result, states


def pixels(link: Wireless) -> List[Tuple[bytes, bytes]]:
    return [tuple(bytes(screen) for screen in emu.screens()) for emu in link.copies]


def test_n2a_two_equal_runs_from_boot_are_equal(uds_app, boot, workdir):
    def run(name: str) -> Tuple[WirelessResult, list, list]:
        with open_link(uds_app, boot, workdir / name, ["host", "join"]) as link:
            result = link.run(600, inputs=opens(link))
            return result, [uds(emu) for emu in link.copies], pixels(link)

    result, states = same_twice(run)
    say("N2a", len(result.packets), "packets, linked at", [state["f_linked"] for state in states])


def console_id_senders(packets: Sequence[Tuple[int, int, bytes]], console_id: bytes) -> set:
    """The copies that sent this console id in the clear, in either byte order."""
    return {copy for _, copy, raw in packets if console_id in raw or console_id[::-1] in raw}


def test_n2b_two_equal_runs_from_one_lobby_state_are_equal(uds_app, boot, workdir):
    """Both copies start from one state, each with its own role.txt. They then share one console id, the state's: the link
    does not mind."""
    lobby = workdir / "lobby.state"
    with Emulator(uds_app[0], workdir / "lobby", **boot) as emu:
        emu.run(55)
        emu.save_state(lobby)
        config = _cfg.config_file(emu.workdir).read_bytes()
    at = _cfg._data_at(config, 0x90000)
    state_id = config[at:at + 8]

    def run(name: str) -> Tuple[WirelessResult, list, list]:
        with open_link(uds_app, boot, workdir / name, ["host", "join"], step=4, state=lobby) as link:
            result = link.run(600, inputs={emu: [(5, Buttons.A), (10, 0)] for emu in link.copies})
            return result, [uds(emu) for emu in link.copies], pixels(link)

    result, states = same_twice(run)
    assert [state["role"] for state in states] == [1, 2]                    # each read its own folder's role.txt
    heard(states[0], 2, 60)
    heard(states[1], 1, 60)
    say("N2b", len(result.packets), "packets; the state's console id sent by", console_id_senders(result.packets, state_id),
        "; the copies' own ids sent by", [console_id_senders(result.packets, _cfg.console_ids(i)[0x90000]) for i in (0, 1)])


# ---- N4: a host that ends its network, and one that throws a member out ----
def test_n4_the_joiner_sees_the_host_end_the_network(uds_app, boot, workdir):
    with open_link(uds_app, boot, workdir, ["host quit_after=300", "join"]) as link:
        link.run(340, inputs=opens(link))
        assert uds(link.copies[0])["stage"] == DATA
        run_until(link, lambda s: s[0]["stage"] == 1, "the host's end")
        frames, (_, join) = run_until(link, lambda s: s[1]["f_lost"] != 0, "the joiner's loss", cap=10)
    say("N4 quit", "lost after", frames, "frames")
    assert (join["lost_status"], join["lost_reason"]) == (3, 4), join


def test_n4_an_ejected_member_comes_back_with_new_counters(uds_app, boot, workdir):
    with open_link(uds_app, boot, workdir, ["host eject_at=300", "join"]) as link:
        link.run(340, inputs=opens(link))
        assert uds(link.copies[0])["nodes"] == 2
        run_until(link, lambda s: s[0]["nodes"] == 1, "the eject")
        before = uds(link.copies[0])["sent"]
        frames, _ = run_until(link, lambda s: s[0]["nodes"] == 2, "the way back", cap=60)
        link.run(120)
        host, join = (uds(emu) for emu in link.copies)
    say("N4 eject", "back after", frames, "frames")
    assert (host["joins"], join["joins"]) == (2, 2), (host, join)
    assert join["peer"][0]["first"] >= before, (before, join)               # cleared at the new join
    heard(host, 2, 10)
    heard(join, 1, 10)


# ---- N6: one copy ends ----
def test_n6_a_guest_that_exits_ends_the_link_and_not_the_other_copy(uds_app, boot, workdir):
    with open_link(uds_app, boot, workdir, ["host", "join"]) as link:
        a, b = link.copies
        begin = time.monotonic()
        result = link.run(900, inputs={a: OPEN, b: [*OPEN, (200, Buttons.START)]})
        assert (result.stopped_by, result.stopped) == ("guest_exited", 1), result
        assert 200 <= result.frames < 400, result
        assert a.memory.u32("g_uds") == MAGIC
        assert b.closed
        with pytest.raises(StateError, match="the link has ended"):
            link.run(1)
        assert time.monotonic() - begin < 60


def test_n6_a_copy_that_crashes_is_named_and_the_other_lives(uds_app, boot, workdir):
    with open_link(uds_app, boot, workdir, ["host", "join bad=1"]) as link:
        a, _ = link.copies
        begin = time.monotonic()
        with pytest.raises(HostCrashed) as caught:
            link.run(900, inputs=opens(link))
        say("N6 bad", str(caught.value).splitlines()[0])
        assert str(caught.value).startswith("copy 1 (copy1), step from frame "), caught.value
        assert a.memory.u32("g_uds") == MAGIC
        assert time.monotonic() - begin < 60


# ---- N7 and N12: states and a link ----
def test_n7_n12_no_state_holds_a_link_and_both_copies_run_on_alone(uds_app, boot, workdir):
    one, two = seeds(workdir, ["host", "join"])
    with Emulator(uds_app[0], workdir / "a", sd_seed=one, **boot) as a, \
            Emulator(uds_app[0], workdir / "b", sd_seed=two, **boot) as b:
        with Wireless([a, b]) as link:
            link.run(300, inputs={a: OPEN, b: OPEN})
            assert [uds(emu)["stage"] for emu in (a, b)] == [DATA, DATA]
            for emu in (a, b):
                with pytest.raises(StateError, match="link.close"):
                    emu.save_state(workdir / f"{emu.workdir.name}.state")
            assert not list(workdir.glob("*.state*"))
        turns = [uds(emu)["frame"] for emu in (a, b)]
        for emu, turn in zip((a, b), turns):
            emu.save_state(workdir / f"{emu.workdir.name}.state")
            assert (workdir / f"{emu.workdir.name}.state").is_file()
            assert emu.run(300).stopped_by == "frames"
            assert uds(emu)["frame"] > turn, "the app stands still after the link was closed"


def test_n7_a_copy_that_never_joined_saves_with_wireless_open(uds_app, boot, workdir):
    with Emulator(uds_app[0], workdir / "a", sd_seed=seeds(workdir, ["host"])[0], **boot) as emu:
        emu.run(200, inputs=OPEN)
        assert uds(emu)["stage"] == 2                                       # its network is up, nobody joined
        emu.save_state(workdir / "alone.state")
    assert (workdir / "alone.state").is_file()


# ---- N8: a copy that never joins a link is as before ----
def test_n8_a_copy_that_never_joined_runs_as_on_the_core_before(uds_app, boot, old4_core, workdir):
    def alone(name: str, core: Path) -> Tuple[List[str], List[bytes]]:
        with Emulator(uds_app[0], workdir / name, sd_seed=seeds(workdir / f"{name}-sd", ["host"])[0],
                      **{**boot, "core": core}) as emu:
            emu.run(600, inputs=OPEN)
            return log_of(emu), [bytes(screen) for screen in emu.screens()]

    log, screens = alone("new", boot["core"])
    old_log, old_screens = alone("old", old4_core)
    assert any("stage=2" in line for line in log), log
    assert log == old_log
    assert screens == old_screens


# ---- N10: a burst ----
def test_n10_a_burst_of_600_packets_arrives_whole(uds_app, boot, workdir):
    with open_link(uds_app, boot, workdir, ["host flood=1", "join"], step=4) as link:
        result = link.run(900, inputs=opens(link))
        assert result.stopped_by == "frames"
        join = uds(link.copies[1])
    per_frame: Dict[int, int] = {}
    for frame, copy, _ in result.packets:
        per_frame[frame] = per_frame.get(frame, 0) + (copy == 0)
    say("N10", "heard", join["peer"][0], "most in one turn", join["pull_max"], "most sent in one frame", max(per_frame.values()))
    heard(join, 1, 600)


# ---- N15 to N17: more than one pair, a full network, a spectator ----
@pytest.mark.skipif(sys.platform == "win32", reason="three and four copies run on the Mac only")
def test_n15_two_pairs_in_one_link_do_not_hear_each_other(uds_app, boot, workdir):
    roles = ["host id=1 seats=2", "join id=1", "host id=2 seats=2", "join id=2"]
    with open_link(uds_app, boot, workdir, roles) as link:
        link.run(600, inputs=opens(link))
        states = [uds(emu) for emu in link.copies]
    assert [(state["stage"], state["nodes"], state["node_mask"], state["bad"]) for state in states] == [(DATA, 2, 3, 0)] * 4, states
    for state in states:
        heard(state, 3 - state["node_id"], 60)
    # Both hosts are node 1 and send the same bytes, so the bytes cannot tell them apart; a repeated counter would be "bad".
    assert [state["node_id"] for state in states] == [1, 2, 1, 2]


@pytest.mark.skipif(sys.platform == "win32", reason="three copies: the test PC's limit is two")
def test_n16_a_full_network_lets_one_of_two_joiners_in(uds_app, boot, workdir):
    with open_link(uds_app, boot, workdir, ["host seats=2", "join", "join"]) as link:
        link.run(900, inputs=opens(link))                                   # no HostCrashed
        host, *joiners = (uds(emu) for emu in link.copies)
    say("N16", "joiners' (stage, nodes, joins, last rc)",
        [(j["stage"], j["nodes"], j["joins"], f"{j['rc_last']:08X}") for j in joiners])
    assert (host["nodes"], host["node_mask"], host["joins"]) == (2, 3, 1), host
    inside = [j for j in joiners if j["nodes"] == 2]
    outside = [j for j in joiners if j["nodes"] == 0]
    assert (len(inside), len(outside)) == (1, 1), joiners
    heard(inside[0], 1, 60)
    assert outside[0]["joins"] == 0 and outside[0]["peer"][0]["count"] == 0, outside[0]


@pytest.mark.skipif(sys.platform == "win32", reason="three and four copies run on the Mac only")
def test_n17_a_spectator_hears_both_and_sends_nothing(uds_app, boot, workdir):
    with open_link(uds_app, boot, workdir, ["host", "join", "join spec=1"]) as link:
        link.run(600, inputs=opens(link, {2: 200}))
        host, join, watcher = (uds(emu) for emu in link.copies)
    say("N17", "spectator heard", [peer["count"] for peer in watcher["peer"]], "its nodes", watcher["nodes"])
    assert (watcher["status"], watcher["node_id"], watcher["sent"]) == (SPECTATING, 0, 0), watcher
    heard(watcher, 1, 50)
    heard(watcher, 2, 50)
    heard(host, 2, 60)
    heard(join, 1, 60)
    assert host["nodes"] == 2, host


# ---- N14: a breakpoint in a linked copy ----
def test_n14_a_break_in_one_copy_loses_no_packet(uds_app, boot, workdir):
    """302 frames first: the step that the break cuts then holds a data packet of the host (the app sends every 6 frames)."""
    with open_link(uds_app, boot, workdir, ["host", "join"], step=4) as link:
        _, b = link.copies
        link.run(302, inputs=opens(link))
        assert [uds(emu)["stage"] for emu in link.copies] == [DATA, DATA]
        b.breakpoints.add("udsSendTo")
        result = link.run(60)
        assert (result.stopped_by, result.stopped) == ("breakpoint", 1), result
        assert b.regs().pc == next(iter(b.breakpoints))
        at_stop = uds(b)
        assert at_stop["status"] in CONNECTED, at_stop
        b.breakpoints.remove("udsSendTo")
        rest = link.run(300)
        assert rest.stopped_by == "frames"
        # the host had finished the cut step (frames 1 to 4 of this call) before the break was reported
        early = [raw[PACKET_TYPE_AT] for frame, copy, raw in rest.packets if copy == 0 and frame <= 4]
        assert DATA_PACKET in early, f"the cut step held no data packet of the host: {early}"
        host, join = (uds(emu) for emu in link.copies)
    say("N14", "stopped after", result.frames, "whole frames; statuses", (host["status"], join["status"]))
    assert join["sent"] > at_stop["sent"] and join["f_lost"] == 0 and join["nodes"] == 2, join
    heard(host, 2, 60)
    heard(join, 1, 60)


# ---- N3: three copies, and one leaves ----
@pytest.mark.skipif(sys.platform == "win32", reason="three copies: the test PC's limit is two")
def test_n3_three_copies_and_one_leaves(uds_app, boot, workdir):
    """Node 3 leaves with B: ``quit_after=`` works for a host only."""
    leave = 450
    with open_link(uds_app, boot, workdir, ["host", "join to=3 to_at=480", "join"]) as link:
        _, second, third = link.copies
        link.run(leave - 1, inputs=opens(link, {2: 120}))
        states = [uds(emu) for emu in link.copies]
        assert [state["node_id"] for state in states] == [1, 2, 3], states
        assert [(state["nodes"], state["node_mask"]) for state in states] == [(3, 7)] * 3, states
        third.set_input(buttons=Buttons.B)
        seen: Dict[int, int] = {}
        for frame in range(1, 61):
            link.run(1)
            for index in (0, 1):
                state = uds(link.copies[index])
                if index not in seen and (state["nodes"], state["node_mask"]) == (2, 3):
                    seen[index] = frame
            if len(seen) == 2:
                break
        assert len(seen) == 2, seen
        say("N3", "host and node 2 saw the leave after", seen, "frames")
        assert 0 <= seen[1] - seen[0] <= 1, seen
        assert not any(line.startswith("to node") for line in log_of(second)), "node 2 sent to node 3 before it left"
        link.run(900 - leave + 1 - frame)
        host, two, three = (uds(emu) for emu in link.copies)
        sends = [line.split() for line in log_of(second) if line.startswith("to node")]
    assert [(line[1], line[3]) for line in sends] == [("node=3", "rc=C90113FA"), ("node=1", "rc=00000000")], sends
    assert (two["nodes"], two["node_mask"]) == (2, 3), two
    heard(two, 3, 40)
    heard(two, 1, 100)
    heard(host, 2, 100)
    heard(host, 3, 40)
    assert three["stage"] == 0, three
