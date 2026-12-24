#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Run a command when the machine is quiet and say afterwards whether it stayed so (docs/plans/phase-19.md section 4).

    python3 -I tools/quiet_run.py --log F [--max-wait S] [--max-load L] -- CMD ...

Quiet, Mac: 1-minute load under 6 and mains power. Quiet, Windows: CPU of programs that are not ours under 10 %, no
other emulator, no ``C:\\lazpy\\ALONE``; 30 s of that before the start. It waits at most ``--max-wait`` seconds
(3600), then runs anyway. It samples every 10 s into ``--log`` (appended, tab separated) and ends with
``quiet_run: quiet`` or ``quiet_run: loaded (...)`` on stderr; the exit code is the command's. It takes no lock and
stops no program but its own child. The child finds the log in ``LAZ_QUIET_LOG``; ``verdict_so_far`` reads it.
The Windows branch has not been run yet.
"""
from __future__ import annotations

import argparse
import datetime
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path
from typing import Iterable, List, NamedTuple, Optional, Set, Tuple

WINDOWS = sys.platform == "win32"
INTERVAL_S = 10.0
MAX_LOAD = 10.0 if WINDOWS else 6.0         # Windows: per cent of the whole CPU; else the 1-minute load average
WINDOW_S = 30.0 if WINDOWS else 0.0         # quiet needed before the start (the load average is already a mean)
ALONE = Path(r"C:\lazpy\ALONE")
EMULATOR_NAMES = re.compile(r"^(azahar|azahar-qt|citra|citra-qt|lime3ds|azhost|retroarch)(\.exe)?$", re.IGNORECASE)
WORKER_MARK = "libazahar._worker"           # in the command line of every libazahar-py worker
HEADER = "time\tphase\tload\tpower\tother_emulators\talone\tok\tbusiest"


class Process(NamedTuple):
    """One row of the process list; ``cpu`` is per cent of one core."""

    pid: int
    ppid: int
    name: str
    command: str
    cpu: float


class Sample(NamedTuple):
    """What the quiet rule reads."""

    load: float
    power: str
    emulators: int
    alone: bool


def why_loaded(sample: Sample, max_load: float, windows: bool) -> List[str]:
    """The reasons this sample is not quiet (empty when it is). On a Mac other emulators are only noted."""
    reasons = []
    if not sample.load < max_load:
        reasons.append(f"{'other CPU %' if windows else 'load'} {sample.load:.1f} is not under {max_load:g}")
    if windows:
        if sample.emulators:
            reasons.append(f"{sample.emulators} other emulator(s)")
        if sample.alone:
            reasons.append(f"{ALONE} is there")
    elif sample.power != "AC":
        reasons.append(f"power source {sample.power}")
    return reasons


def own_tree(processes: Iterable[Process], root: int, seen: Set[int]) -> Set[int]:
    """``root``, its descendants and every pid in ``seen`` (ours in an earlier sample, so a lost parent stays ours)."""
    ours = set(seen) | {root}
    rows = list(processes)
    grew = True
    while grew:
        more = {p.pid for p in rows if p.ppid in ours and p.pid not in ours}
        ours |= more
        grew = bool(more)
    return ours


def is_emulator(process: Process) -> bool:
    """True for an emulator program or a libazahar-py worker."""
    return bool(EMULATOR_NAMES.match(process.name)) or WORKER_MARK in process.command


def _output(argv: List[str]) -> str:
    """A system tool's text; raises when it fails."""
    return subprocess.run(argv, capture_output=True, text=True, errors="replace", check=True, timeout=60).stdout


def _mac_processes() -> List[Process]:
    names = {}
    for line in _output(["ps", "-Ao", "pid=,comm="]).splitlines():
        pid, _, comm = line.strip().partition(" ")
        names[int(pid)] = os.path.basename(comm.strip())
    rows = []
    for line in _output(["ps", "-Ao", "pid=,ppid=,pcpu=,command="]).splitlines():
        parts = line.split(None, 3)
        if len(parts) == 4:
            pid = int(parts[0])
            rows.append(Process(pid, int(parts[1]), names.get(pid, "?"), parts[3], float(parts[2])))
    return rows


def _mac_power() -> str:
    try:
        return "AC" if "'AC Power'" in _output(["pmset", "-g", "batt"]) else "battery"
    except (OSError, subprocess.SubprocessError):
        return "unknown"


def _windows_snapshot() -> List[dict]:
    script = ("Get-CimInstance Win32_Process | Select-Object ProcessId,ParentProcessId,Name,CommandLine,"
              "KernelModeTime,UserModeTime | ConvertTo-Json -Compress")
    return json.loads(_output(["powershell", "-NoProfile", "-NonInteractive", "-Command", script]))


class Sampler:
    """Takes samples. On Windows a process's CPU is its time since the previous sample, so the first one needs a
    second of its own, and a program that starts and ends between two samples is not seen."""

    def __init__(self) -> None:
        self._ours: Set[int] = set()
        self._before: dict = {}
        self._then = 0.0
        if WINDOWS:
            self._processes()
            time.sleep(1.0)

    def _processes(self) -> List[Process]:
        if not WINDOWS:
            return _mac_processes()
        snapshot, now = _windows_snapshot(), time.monotonic()
        span, rows, times = max(now - self._then, 0.001), [], {}
        for row in snapshot:
            pid = int(row["ProcessId"])
            if pid == 0:                            # the idle process
                continue
            times[pid] = (int(row["KernelModeTime"] or 0) + int(row["UserModeTime"] or 0)) / 1e7
            cpu = 100.0 * max(times[pid] - self._before.get(pid, 0.0), 0.0) / span
            rows.append(Process(pid, int(row["ParentProcessId"]), row["Name"] or "?", row["CommandLine"] or "", cpu))
        self._before, self._then = times, now
        return rows

    def take(self) -> Tuple[Sample, str]:
        """(the sample, the five busiest programs as ``name:cpu``, ours marked ``*``)."""
        rows = self._processes()
        self._ours = own_tree(rows, os.getpid(), self._ours)
        others = [p for p in rows if p.pid not in self._ours]
        busiest = " ".join(f"{p.name.replace(' ', '_')}{'*' if p.pid in self._ours else ''}:{p.cpu:.0f}"
                           for p in sorted(rows, key=lambda p: -p.cpu)[:5])
        load = sum(p.cpu for p in others) / (os.cpu_count() or 1) if WINDOWS else os.getloadavg()[0]
        sample = Sample(load, "AC" if WINDOWS else _mac_power(), sum(is_emulator(p) for p in others),
                        WINDOWS and ALONE.exists())
        return sample, busiest


def _record(log, phase: str, sampler: Sampler, max_load: float) -> List[str]:
    """Take one sample, write its row, return why it is not quiet."""
    sample, busiest = sampler.take()
    reasons = why_loaded(sample, max_load, WINDOWS)
    stamp = datetime.datetime.now().isoformat(timespec="seconds")
    log.write(f"{stamp}\t{phase}\t{sample.load:.2f}\t{sample.power}\t{sample.emulators}\t{int(sample.alone)}\t"
              f"{int(not reasons)}\t{busiest}\n")
    log.flush()
    return reasons


def verdict_so_far(log: Path) -> str:
    """``quiet`` or ``loaded`` for the last run in ``log``: its result line; before there is one, ``loaded`` when the
    wait ran out or a sample since the start was not quiet. For the child, whose run has not ended: the result line
    can still turn a ``quiet`` into ``loaded``."""
    last = Path(log).read_text(encoding="utf-8").rsplit("# start", 1)[-1].splitlines()
    for line in last:
        if line.startswith("# result "):
            return line.split()[2]
    rows = [line.split("\t") for line in last]
    loaded = any(line.startswith("# waited out") for line in last) or any(
        len(row) > 6 and row[1] == "run" and row[6] == "0" for row in rows)
    return "loaded" if loaded else "quiet"


def _wait_for_quiet(log, sampler: Sampler, max_load: float, max_wait: float) -> Optional[str]:
    """Sample until ``WINDOW_S`` of quiet; None then, else why the wait ran out."""
    begin = time.monotonic()
    since: Optional[float] = None
    while True:
        reasons = _record(log, "wait", sampler, max_load)
        now = time.monotonic()
        since = None if reasons else (now if since is None else since)
        if since is not None and now - since >= WINDOW_S:
            return None
        if now - begin >= max_wait:
            return "not quiet within --max-wait: " + ("; ".join(reasons) or f"under {WINDOW_S:g} s of quiet")
        time.sleep(INTERVAL_S)


def _parse(argv: Optional[List[str]]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--log", type=Path, required=True)
    parser.add_argument("--max-wait", type=float, default=3600.0)
    parser.add_argument("--max-load", type=float, default=MAX_LOAD)
    parser.add_argument("command", nargs=argparse.REMAINDER)
    args = parser.parse_args(argv)
    if args.command[:1] == ["--"]:
        del args.command[0]
    if not args.command:
        parser.error("no command after --")
    return args


def main(argv: Optional[List[str]] = None) -> int:
    """Wait, run, sample, write the result; returns the command's exit code."""
    args = _parse(argv)
    log_path = args.log.resolve()
    log_path.parent.mkdir(parents=True, exist_ok=True)
    sampler = Sampler()
    with log_path.open("a", encoding="utf-8") as log:
        plan = _output(["powercfg", "/getactivescheme"]).strip() if WINDOWS else "not read"
        log.write(f"# start max_load={args.max_load:g} max_wait={args.max_wait:g} power_plan={plan}\n{HEADER}\n")
        waited = _wait_for_quiet(log, sampler, args.max_load, args.max_wait)
        bad = [waited] if waited else []
        if waited:
            log.write(f"# waited out: {waited}\n")
            log.flush()
        child = subprocess.Popen(args.command, env=dict(os.environ, LAZ_QUIET_LOG=str(log_path)))
        try:
            while True:
                try:
                    child.wait(timeout=INTERVAL_S)
                except subprocess.TimeoutExpired:
                    bad += _record(log, "run", sampler, args.max_load)
                    continue
                bad += _record(log, "run", sampler, args.max_load)
                break
        finally:
            if child.poll() is None:
                child.terminate()
                child.wait()
        verdict = "loaded" if bad else "quiet"
        text = f"{verdict} ({bad[0]})" if bad else verdict
        log.write(f"# result {verdict} exit={child.returncode} {bad[0] if bad else ''}\n")
    print(f"quiet_run: {text}", file=sys.stderr, flush=True)
    return child.returncode


if __name__ == "__main__":
    sys.exit(main())
