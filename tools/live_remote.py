#!/usr/bin/env python3
"""Drive live sessions on a Windows PC from this machine, one ssh call per verb (docs/plans/phase-10.md D3, laz-1003).

    python3 -I tools/live_remote.py [--config FILE] [--route a|b] [--out DIR] VERB ARGS...

VERB is any ``live`` verb (start, wait, do, shot, peek, save-state, load-state, last, stop, list, clean, recipe), or ``put``
and ``copy-sd``, which also use scp. The config (``--config``, else the ``LAZ_LIVE_REMOTE`` variable) is one JSON file::

    {"ssh": [ssh argv ending with the host], "scp": [scp argv without the host], "host": "user@host",
     "python": "the PC's base python.exe", "launcher": "the PC's live_pc.py", "live": "the PC's live folder"}

A user name with a space cannot go in ``host`` (scp refuses it): put the bare host in ``host`` and add
``"-o", "User=\"the name\""`` to the ``scp`` argv (the ssh argv takes ``user@host`` as it is).

The program prints one JSON object and exits with its ``exit_code`` (through PowerShell a bare exit code arrives as 1,
so the PC side ends with ``exit $LASTEXITCODE`` and the reply carries the code too). Shots come back as files in
``--out/<NAME>/``; the base64 fields are dropped. With ``--embed none`` the reply holds only the PC's shot paths, so
one scp call fetches them into the same ``--out/<NAME>/`` and the reply's paths become the local files. ``-h`` or
``--help`` among ARGS (``live_remote.py do -h``) prints the PC's own help text and exits 0. Standard library only.
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import json
import ntpath
import os
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

EXIT_REMOTE = 13
SSH_LIMIT_S = 1500.0
QUOTES = "'‘’‚‛"


def ps_quote(text: str) -> str:
    """``text`` as one PowerShell single-quoted literal (every quote character doubled)."""
    return "'" + "".join(ch * 2 if ch in QUOTES else ch for ch in text) + "'"


def remote_command(config: Dict[str, Any], argv: Sequence[str], route: Optional[str]) -> str:
    """The one PowerShell line of a verb: ``& 'python' -X utf8 -I 'launcher' live ARGS...; exit $LASTEXITCODE``."""
    for item in argv:
        if '"' in item:
            raise ValueError("a double quote in an argument cannot cross the ssh shell (use --b64 for steps)")
        if item == "":
            raise ValueError("an empty argument is dropped by PowerShell 5.1 on its way to the program: give it a value")
        if item.endswith("\\") and (" " in item or "\t" in item):
            raise ValueError(f"an argument with a space that ends in a backslash is mangled by PowerShell 5.1: {item!r} "
                             "(drop the trailing backslash)")
    head = f"$env:LAZ_LIVE_ROUTE={ps_quote(route)}; " if route else ""
    words = " ".join(ps_quote(item) for item in argv)
    return f"{head}& {ps_quote(config['python'])} -X utf8 -I {ps_quote(config['launcher'])} live {words}; exit $LASTEXITCODE"


def failure(message: str, code: int = EXIT_REMOTE, **extra: Any) -> Dict[str, Any]:
    """The reply of a call that never got a JSON answer from the PC."""
    return {"ok": False, "exit_code": code, "error": {"class": "RemoteError", "message": message, **extra}}


def last_json_object(text: str) -> Optional[Dict[str, Any]]:
    """The last line of ``text`` that parses as a JSON object (CRs removed first), else None."""
    for line in reversed(text.replace("\r", "").split("\n")):
        line = line.strip()
        if line.startswith("{"):
            try:
                value = json.loads(line)
            except ValueError:
                continue
            if isinstance(value, dict):
                return value
    return None


def run_ssh(config: Dict[str, Any], command: str) -> subprocess.CompletedProcess:
    """One ssh call; stdout and stderr are kept apart (the PC's profile prints a conda line on stderr)."""
    return subprocess.run([*config["ssh"], command], capture_output=True, text=True, encoding="utf-8", errors="replace",
                          stdin=subprocess.DEVNULL, timeout=SSH_LIMIT_S)


def save_shots(reply: Dict[str, Any], out: Path, name: str) -> None:
    """Write each ``top_b64`` / ``bottom_b64`` of the reply's shots to ``out/name/<remote file name>`` and point
    ``top`` / ``bottom`` at the local files; the base64 fields are removed."""
    folder = out / name
    for shot in reply.get("shots") or []:
        for side in ("top", "bottom"):
            data = shot.pop(f"{side}_b64", None)
            if data and shot.get(side):
                folder.mkdir(parents=True, exist_ok=True)
                target = folder / ntpath.basename(str(shot[side]).replace("/", "\\"))
                target.write_bytes(base64.b64decode(data))
                shot[side] = str(target)


def embeds_none(argv: Sequence[str]) -> bool:
    """True when the verb's arguments say ``--embed none`` (or ``--embed=none``)."""
    for index, word in enumerate(argv):
        if word == "--embed=none" or (word == "--embed" and argv[index + 1:index + 2] == ["none"]):
            return True
    return False


def fetch_shots(config: Dict[str, Any], reply: Dict[str, Any], out: Path, name: str) -> None:
    """``--embed none``: scp every shot path of the reply from the PC into ``out/name/`` (one call) and point the
    reply at the local files. A failed scp leaves the PC paths and adds ``fetch_error``."""
    shots = [shot for shot in reply.get("shots") or [] if isinstance(shot, dict)]
    wanted = []
    for shot in shots:
        for side in ("top", "bottom"):
            if shot.get(side):
                wanted.append((shot, side, str(shot[side])))
    if not wanted:
        return
    folder = out / name
    folder.mkdir(parents=True, exist_ok=True)
    try:
        done = subprocess.run([*config["scp"], *[scp_arg(config, path) for _, _, path in wanted], str(folder)],
                              capture_output=True, text=True, timeout=SSH_LIMIT_S, stdin=subprocess.DEVNULL)
    except (OSError, subprocess.TimeoutExpired) as exc:
        reply["fetch_error"] = f"scp of the shots did not finish: {exc}"
        return
    if done.returncode != 0:
        reply["fetch_error"] = f"scp of the shots failed (exit {done.returncode}): {done.stderr[-300:]}"
        return
    for shot, side, path in wanted:
        shot[f"{side}_remote"] = path
        shot[side] = str(folder / ntpath.basename(path.replace("/", "\\")))


def help_text(config: Dict[str, Any], argv: List[str], route: Optional[str]) -> Dict[str, Any]:
    """The PC's help for ``argv`` (it holds -h/--help): ``{"exit_code": 0, "text": ...}``, or a failure reply."""
    try:
        done = run_ssh(config, remote_command(config, argv, route))
    except ValueError as exc:
        return failure(str(exc), 2)
    except (OSError, subprocess.TimeoutExpired) as exc:
        return failure(f"ssh did not finish: {exc}")
    text = done.stdout.replace("\r", "")
    if not text.strip():
        return failure(f"no help text from the PC (ssh exit {done.returncode})", ssh_exit=done.returncode,
                       stderr_tail=done.stderr.replace("\r", "")[-500:])
    return {"exit_code": 0, "text": text}


def call_verb(config: Dict[str, Any], argv: List[str], route: Optional[str], out: Path) -> Dict[str, Any]:
    """Run one ``live`` verb on the PC and return its reply (shots saved under ``out``)."""
    try:
        done = run_ssh(config, remote_command(config, argv, route))
    except ValueError as exc:
        return failure(str(exc), 2)
    except (OSError, subprocess.TimeoutExpired) as exc:
        return failure(f"ssh did not finish: {exc}")
    reply = last_json_object(done.stdout)
    if reply is None:
        return failure(f"no JSON from the PC (ssh exit {done.returncode})", ssh_exit=done.returncode,
                       stdout_tail=done.stdout.replace("\r", "")[-500:], stderr_tail=done.stderr.replace("\r", "")[-500:])
    session = argv[1] if len(argv) > 1 and not argv[1].startswith("-") else "session"
    save_shots(reply, out, session)
    if embeds_none(argv):
        fetch_shots(config, reply, out, session)
    reply.setdefault("exit_code", 0 if reply.get("ok") else EXIT_REMOTE)
    return reply


def tree_digest(path: Path) -> str:
    """A sha256 of a file, or of a folder (sorted relative names and file hashes)."""
    digest = hashlib.sha256()
    if path.is_file():
        with open(path, "rb") as handle:
            for chunk in iter(lambda: handle.read(1 << 20), b""):
                digest.update(chunk)
        return digest.hexdigest()
    for item in sorted(p for p in path.rglob("*") if p.is_file()):
        digest.update(item.relative_to(path).as_posix().encode("utf-8") + b"\0")
        digest.update(tree_digest(item).encode("ascii"))
    return digest.hexdigest()


def scp_arg(config: Dict[str, Any], remote_path: str) -> str:
    """``host:path`` with forward slashes, the form the PC's scp accepts for a drive path."""
    return f"{config['host']}:{remote_path.replace(chr(92), '/')}"


def put(config: Dict[str, Any], locals_: List[str]) -> Dict[str, Any]:
    """Upload files or folders to ``<live>/inbox/<sha12>-<name>`` (skipped when already there); returns their PC paths."""
    live = config["live"]
    targets = []
    for item in locals_:
        path = Path(item).resolve()          # a relative path is taken against the current directory
        if not path.exists():
            return failure(f"{item} does not exist", 2)
        targets.append((path, f"{live}\\inbox\\{tree_digest(path)[:12]}-{path.name}"))
    listing = "; ".join(f"if (Test-Path -LiteralPath {ps_quote(t)}) {{ '1' }} else {{ '0' }}" for _, t in targets)
    probe = f"$null = New-Item -Force -ItemType Directory {ps_quote(live + chr(92) + 'inbox')}; {listing}"
    try:
        seen = run_ssh(config, probe).stdout.replace("\r", "").split()
        if len(seen) != len(targets):
            return failure("could not look at the PC's inbox", stdout_tail=" ".join(seen)[-300:])
        for (path, target), there in zip(targets, seen):
            if there == "1":
                continue
            done = subprocess.run([*config["scp"], "-r", str(path), scp_arg(config, target)], capture_output=True,
                                  text=True, timeout=SSH_LIMIT_S, stdin=subprocess.DEVNULL)
            if done.returncode != 0:
                return failure(f"scp of {path.name} failed", scp_exit=done.returncode, stderr_tail=done.stderr[-400:])
    except (OSError, subprocess.TimeoutExpired) as exc:
        return failure(f"put did not finish: {exc}")
    return {"ok": True, "exit_code": 0, "op": "put", "paths": [t for _, t in targets]}


def copy_sd(config: Dict[str, Any], name: str, rel: str, dest: str, route: Optional[str], out: Path) -> Dict[str, Any]:
    """Copy ``rel`` out of the session's SD card on the PC to ``<live>/pull/<NAME>/<file>``, then scp it to ``dest``."""
    leaf = ntpath.basename(rel.replace("/", "\\")) or "file"
    remote = f"{config['live']}\\pull\\{name}\\{leaf}"
    reply = call_verb(config, ["copy-sd", name, rel, remote], route, out)
    if not reply.get("ok"):
        return reply
    done = subprocess.run([*config["scp"], scp_arg(config, remote), dest], capture_output=True, text=True,
                          timeout=SSH_LIMIT_S, stdin=subprocess.DEVNULL)
    if done.returncode != 0:
        return failure("scp of the copy failed", scp_exit=done.returncode, stderr_tail=done.stderr[-400:])
    reply["dest"] = dest
    reply["remote"] = remote
    return reply


def _load_config(path: Optional[str]) -> Dict[str, Any]:
    text = path or os.environ.get("LAZ_LIVE_REMOTE")
    if not text:
        raise ValueError("no config: pass --config FILE or set LAZ_LIVE_REMOTE")
    config = json.loads(Path(text).read_text(encoding="utf-8"))
    for key in ("ssh", "scp", "host", "python", "launcher", "live"):
        if key not in config:
            raise ValueError(f"the config has no {key!r}")
    return config


def main(argv: Optional[List[str]] = None) -> int:
    """The command line; prints one JSON object and returns its ``exit_code``."""
    parser = argparse.ArgumentParser(prog="live_remote.py", description=__doc__.split("\n\n")[0])
    parser.add_argument("--config", help="the JSON config (else $LAZ_LIVE_REMOTE)")
    parser.add_argument("--route", choices=("a", "b"), help="the holder start route on the PC (LAZ_LIVE_ROUTE)")
    parser.add_argument("--out", default="live-remote-out", help="where shots are written (default ./live-remote-out)")
    parser.add_argument("verb", metavar="VERB")
    parser.add_argument("rest", nargs=argparse.REMAINDER, metavar="ARGS")
    args = parser.parse_args(argv)
    try:
        config = _load_config(args.config)
    except (OSError, ValueError) as exc:
        reply = failure(f"config: {exc}", 2)
        print(json.dumps(reply))
        return 2
    out = Path(args.out).resolve()
    verb, rest = args.verb, list(args.rest)
    if verb == "live" and rest:                         # `live_remote.py live list` reads like the PC's own command line
        verb, rest = rest[0], rest[1:]
    if verb not in ("put", "copy-sd") and any(word in ("-h", "--help") for word in rest):
        reply = help_text(config, [verb, *rest], args.route)
        if "text" in reply:
            sys.stdout.write(reply["text"])
            return 0
    elif verb == "put":
        reply = put(config, rest)
    elif verb == "copy-sd" and len(rest) == 3:
        reply = copy_sd(config, rest[0], rest[1], rest[2], args.route, out)
    elif verb == "do" and len(rest) >= 2 and not rest[1].startswith("-"):
        encoded = base64.b64encode(rest[1].encode("utf-8")).decode("ascii")
        reply = call_verb(config, ["do", rest[0], "--b64", encoded, *rest[2:]], args.route, out)
    else:
        reply = call_verb(config, [verb, *rest], args.route, out)
    print(json.dumps(reply, ensure_ascii=True))
    return int(reply.get("exit_code", EXIT_REMOTE))


if __name__ == "__main__":
    sys.exit(main())
