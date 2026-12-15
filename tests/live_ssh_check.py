#!/usr/bin/env python3
"""End-to-end check of live sessions on a Windows PC, driven over ssh (docs/plans/phase-10.md D3, laz-1003 step 8).

    python3 -I tests/live_ssh_check.py --config CONFIG [--launcher PATH] [--survive-min 35] [--out DIR]

Needs a PC with the code installed by ``tools/win/stage_live.py`` and ``tools/live_remote.py``'s config. It uses session
names ``p10chk-*`` only and stops only those. Run it in the background (it takes about 40 minutes); it prints one line:
``ssh-check: ok route=a start=<s>s do=<s>s survive35m=yes ...`` or ``ssh-check: FAIL <what>`` (exit 1).
"""
from __future__ import annotations

import argparse
import base64
import json
import subprocess
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import live_remote as remote  # noqa: E402

NAMES = ("p10chk-a", "p10chk-b", "p10chk-i")
PNG_MAGIC = b"\x89PNG\r\n\x1a\n"
START_LIMIT_S = 60.0
GONE_LIMIT_S = 15.0


class Fail(Exception):
    """A check that did not hold; the message goes after ``ssh-check: FAIL``."""


class Check:
    """One run: the config, the output folder and the calls."""

    def __init__(self, config: Dict[str, Any], out: Path) -> None:
        self.config, self.out = config, out

    def verb(self, *argv: str, route: Optional[str] = None) -> Dict[str, Any]:
        """One ``live`` verb through ``live_remote.call_verb`` (one ssh call)."""
        return remote.call_verb(self.config, list(argv), route, self.out)

    def do(self, name: str, steps: str) -> Dict[str, Any]:
        encoded = base64.b64encode(steps.encode("utf-8")).decode("ascii")
        return self.verb("do", name, "--b64", encoded)

    def rows(self) -> Dict[str, Dict[str, Any]]:
        reply = self.verb("list")
        if not reply.get("ok"):
            raise Fail(f"list failed: {json.dumps(reply)[:300]}")
        return {row["name"]: row for row in reply["sessions"]}

    def need_alive(self, name: str, when: str) -> Dict[str, Any]:
        row = self.rows().get(name)
        if row is None or row["state"] != "alive":
            raise Fail(f"session died after {when}" if when == "call 1" else f"{name} not alive at {when}: {row}")
        return row

    def app_path(self) -> str:
        """The test app inside the staged code folder, from ``live_pc.py where`` (one ssh call)."""
        cfg = self.config
        command = f"& {remote.ps_quote(cfg['python'])} -X utf8 -I {remote.ps_quote(cfg['launcher'])} where; exit $LASTEXITCODE"
        done = remote.run_ssh(cfg, command)
        info = remote.last_json_object(done.stdout)
        if info is None:
            raise Fail(f"launcher where gave no JSON: {done.stdout[-200:]} {done.stderr[-200:]}")
        return f"{info['code']}\\build\\testapp.3dsx"

    def gone(self, pids: List[int]) -> bool:
        """One ssh call: ``tasklist`` for each pid; True when none is running."""
        parts = "; ".join(f"tasklist /FI 'PID eq {pid}'" for pid in pids)
        text = remote.run_ssh(self.config, parts).stdout
        return text.count("No tasks are running") == len(pids)

    def wait_gone(self, pids: List[int], limit_s: float = GONE_LIMIT_S, step_s: float = 1.0) -> bool:
        """``gone`` polled every ``step_s`` for up to ``limit_s``: the holder and worker exit after ``stop`` replies
        (review F10), so the instant after it a process may still be listed. True as soon as none is."""
        deadline = time.monotonic() + limit_s
        while True:
            if self.gone(pids):
                return True
            if time.monotonic() >= deadline:
                return False
            time.sleep(step_s)


def check_shots(reply: Dict[str, Any]) -> None:
    shots = reply.get("shots") or []
    if not shots:
        raise Fail("do returned no shot")
    for side in ("top", "bottom"):
        path = Path(shots[-1][side])
        if not path.is_file() or not path.read_bytes().startswith(PNG_MAGIC) or path.stat().st_size < 200:
            raise Fail(f"shot {side} is not a PNG on the Mac: {path}")


def run(check: Check, survive_min: float, short_wait_min: float) -> str:
    app = check.app_path()
    log = ("--log", "testapp/log.txt")
    t0 = time.monotonic()
    began = time.monotonic()
    start_a = check.verb("start", "p10chk-a", app, *log, "--idle", "45", route="a")
    start_s = time.monotonic() - began
    if not start_a.get("ok") or start_s > START_LIMIT_S:
        raise Fail(f"start a: {json.dumps(start_a)[:300]} after {start_s:.1f}s")
    if start_a.get("route") != "win-a-breakaway":
        raise Fail(f"start a used route {start_a.get('route')}")
    check.need_alive("p10chk-a", "call 1")
    began = time.monotonic()
    first = check.do("p10chk-a", "press A 6; wait 30")
    do_s = time.monotonic() - began
    if first.get("exit_code") != 0 or int(first.get("frame_total", 0)) <= int(start_a.get("frame_total", 0)):
        raise Fail(f"do a: {json.dumps(first)[:300]}")
    check_shots(first)
    if not first.get("log"):
        raise Fail("do a reported no log lines")
    pids = [int(start_a["pid"]), int(start_a["worker_pid"])]
    t_b = time.monotonic()
    start_b = check.verb("start", "p10chk-b", app, *log, "--idle", "10", route="b")
    if not start_b.get("ok") or start_b.get("route") != "win-b-wmi":
        raise Fail(f"start b: {json.dumps(start_b)[:300]}")
    pids += [int(start_b["pid"]), int(start_b["worker_pid"])]
    if check.do("p10chk-b", "press A 6; wait 30").get("exit_code") != 0:
        raise Fail("do b failed")
    time.sleep(max(0.0, t_b + short_wait_min * 60 - time.monotonic()))
    check.need_alive("p10chk-b", "5 min (route b)")
    check.need_alive("p10chk-a", "5 min")
    stopped_b = check.verb("stop", "p10chk-b")
    if not stopped_b.get("ok"):
        raise Fail(f"stop b: {json.dumps(stopped_b)[:300]}")
    time.sleep(max(0.0, t0 + survive_min * 60 - time.monotonic()))
    check.need_alive("p10chk-a", f"{survive_min:g} min")
    if check.do("p10chk-a", "press B 4; wait 20").get("exit_code") != 0:
        raise Fail(f"do a at {survive_min:g} min failed")
    if not check.verb("stop", "p10chk-a").get("ok"):
        raise Fail("stop a failed")
    if not check.wait_gone(pids):
        raise Fail(f"processes left of {pids} after {GONE_LIMIT_S:g} s")
    start_i = check.verb("start", "p10chk-i", app, "--idle", "1", route="a")
    if not start_i.get("ok"):
        raise Fail(f"start i: {json.dumps(start_i)[:300]}")
    time.sleep(90)
    after = check.do("p10chk-i", "wait 2")
    state = check.rows().get("p10chk-i", {}).get("state")
    if after.get("exit_code") != 14 or state != "ended:idle":
        raise Fail(f"idle session: do exit {after.get('exit_code')}, state {state}")
    return (f"ssh-check: ok route=a start={start_s:.1f}s do={do_s:.1f}s survive35m=yes do35=ok stop=clean gone=yes "
            f"route=b=ok idle=ended")


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(prog="live_ssh_check.py")
    parser.add_argument("--config", required=True)
    parser.add_argument("--launcher", help="the PC's live_pc.py to use instead of the config's")
    parser.add_argument("--survive-min", type=float, default=35.0)
    parser.add_argument("--short-min", type=float, default=5.0, help="the route-b wait (default 5)")
    parser.add_argument("--out", default="live-ssh-check-out")
    args = parser.parse_args(argv)
    config = json.loads(Path(args.config).read_text(encoding="utf-8"))
    if args.launcher:
        config["launcher"] = args.launcher
    check = Check(config, Path(args.out).resolve())
    try:
        line = run(check, args.survive_min, min(args.short_min, args.survive_min) if args.survive_min else 0.0)
        code = 0
    except Fail as exc:
        line, code = f"ssh-check: FAIL {exc}", 1
    finally:
        for name in NAMES:                              # our own names only, whatever happened
            check.verb("stop", name)
    print(line, flush=True)
    return code


if __name__ == "__main__":
    sys.exit(main())
