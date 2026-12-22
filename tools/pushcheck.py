#!/usr/bin/env python3
"""The p9 push check (phase 9 plan, section 4): what the main loop runs before every `git push origin p9`.

Usage:
    printf '%s\\n' <word> ... | python3 -I tools/pushcheck.py --needles - [--repo DIR] [--base origin/main]
        [--head HEAD] [--out FILE] [--skip-status]

The private words come ONLY from stdin (`--needles -`), one per line; a blank line is skipped, a `regex:` prefix makes
the rest a case-insensitive regular expression, anything else is a case-insensitive substring. They are never written
anywhere: a hit is reported as the needle's number, the commit and the place (message, file name, file:line), never
the matched text. Empty stdin is a FAIL, so a forgotten pipe cannot pass.

Parts (the plan's numbering; every line starts PASS, FAIL, or MANUAL):
  1  git ls-files, and every file the commits add, against rules.md 1's stop list
  2  release_check.py check 13 (key-bytes history scan): MANUAL, run it alone on the Mac
  3  commits base..head (messages, added lines, file names): home paths, emails but the no-reply, console
     identifiers (MAC, private IPv4), and the private words
  4  every commit's author and committer are the no-reply identity
  5  status_check.py --strict-handoff (unless --skip-status)
  6  `make check` and the fast tests passed on the PC for this commit: MANUAL

Exit 0 when no line is FAIL (MANUAL lines are for the main loop), 1 otherwise, 2 for a usage error.
"""
from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path

NOREPLY = "293649481+GuyShtainer@users.noreply.github.com"
# author names allowed beside the identity, and addresses allowed in text (the co-author trailer)
ALLOWED_MAILS = {NOREPLY, "noreply@anthropic.com", "noreply@github.com"}
STOP_SUFFIXES = (".3ds", ".cci", ".cxi", ".cia", ".3dsx", ".gba", ".nds", ".dylib", ".dll", ".exe", ".zip", ".tar",
                 ".xz", ".gz", ".tgz", ".sav", ".elf", ".smdh", ".shbin")
STOP_NAMES = {"aes_keys.txt", "seeddb.bin", "keys.txt"}
STOP_DIRS = ("roms/", "sdmc/", "nand/", "sysdata/", "dl/", "cores/", "vendor/", "build/", "runs/")
HOME_PLACEHOLDERS = {"you", "someone", "name", "user", "username", "me", "example", "runner", "public", "default",
                     "<user>", "<name>", "x"}
HOME_RES = (re.compile(r"/Users/([^/\s'\"`:]+)/"), re.compile(r"/home/([^/\s'\"`:]+)/"),
            re.compile(r"[A-Za-z]:[\\/]+Users[\\/]+([^\\/\s'\"`:]+)[\\/]", re.IGNORECASE))
MAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+")
# One separator throughout, so a time range (hh:mm:ss-hh:mm:ss) does not count.
MAC_RE = re.compile(r"\b[0-9A-Fa-f]{2}([:-])[0-9A-Fa-f]{2}(?:\1[0-9A-Fa-f]{2}){4}\b")
# This tool and its tests hold made-up paths, addresses and the patterns themselves, so the built-in patterns skip
# their added lines; the private words still apply there.
SELF_FILES = {"tools/pushcheck.py", "tests/python/test_pushcheck.py"}
IPV4_RE = re.compile(r"\b(?:192\.168|10\.\d{1,3}|172\.(?:1[6-9]|2\d|3[01])|100\.(?:6[4-9]|[7-9]\d|1[01]\d|12[0-7]))"
                     r"\.\d{1,3}\.\d{1,3}\b")


class Needle:
    """One private word: a case-insensitive substring or regex. Never prints its own text."""

    def __init__(self, number: int, raw: str) -> None:
        self.number = number
        self.pattern: re.Pattern[str] | None = None
        self.text = ""
        if raw.startswith("regex:"):
            try:
                self.pattern = re.compile(raw[len("regex:"):], re.IGNORECASE)
            except re.error as err:
                raise ValueError(f"needle {number}: not a valid regex ({err.msg})") from None
        else:
            self.text = raw.lower()

    def hits(self, line: str) -> bool:
        """Return True when the line holds this word."""
        if self.pattern is not None:
            return self.pattern.search(line) is not None
        return self.text in line.lower()


def git(repo: Path, *args: str) -> str:
    """Run git in repo and return stdout; a failure raises with git's own message."""
    done = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, check=False)
    if done.returncode != 0:
        raise RuntimeError(f"git {args[0]} failed: {done.stderr.decode('utf-8', 'replace').strip()}")
    return done.stdout.decode("utf-8", "replace")


def stop_listed(path: str) -> str | None:
    """Return why a path is on rules.md 1's stop list, or None."""
    lower = path.lower()
    base = lower.rsplit("/", 1)[-1]
    if base in STOP_NAMES:
        return "key or system data name"
    if any(lower.startswith(prefix) or f"/{prefix}" in f"/{lower}" for prefix in STOP_DIRS):
        return "ignored data folder"
    if "moltenvk" in lower and not lower.endswith((".md", ".sh", ".txt", ".py")):
        return "MoltenVK file"
    if lower.endswith(STOP_SUFFIXES):
        return "binary or game file type"
    return None


def scan_line(line: str, needles: list[Needle], builtin: bool = True) -> list[str]:
    """Return the kinds of finding in one line of text (never the text itself); ``builtin=False`` checks only the
    private words."""
    kinds = [f"private word {n.number}" for n in needles if n.hits(line)]
    if builtin:
        kinds.extend(builtin_kinds(line))
    return sorted(set(kinds))


def builtin_kinds(line: str) -> list[str]:
    """Return the built-in pattern kinds in one line: home paths, emails, MAC-like and private IPv4 addresses."""
    kinds: list[str] = []
    for regex in HOME_RES:
        for match in regex.finditer(line):
            if match.group(1).lower() not in HOME_PLACEHOLDERS:
                kinds.append("home path")
    for mail in MAIL_RE.findall(line):
        if mail.lower() not in {m.lower() for m in ALLOWED_MAILS}:
            kinds.append("email address")
    if MAC_RE.search(line):
        kinds.append("MAC-like address")
    if IPV4_RE.search(line):
        kinds.append("private IPv4 address")
    return kinds


def commit_findings(repo: Path, sha: str, needles: list[Needle]) -> list[str]:
    """Return 'kind in <place>' findings for one commit: message, file names, added lines."""
    short = sha[:9]
    found: list[str] = []
    message = git(repo, "show", "-s", "--format=%B", sha)
    for kind in {k for line in message.splitlines() for k in scan_line(line, needles)}:
        found.append(f"{kind} in {short} message")
    names = git(repo, "diff-tree", "--no-commit-id", "-r", "--name-only", "--root", sha).splitlines()
    for name in names:
        found.extend(f"{kind} in {short} a file name" for kind in scan_line(name, needles))
        why = stop_listed(name)
        if why:
            found.append(f"stop-list file added in {short}: {name} ({why})")
    path = ""
    line_no = 0
    parents = 0                                     # 0 outside a hunk; a merge's hunk has one +/- column per parent
    for line in git(repo, "show", "--format=", "-U0", "--no-color", "--no-ext-diff", sha).splitlines():
        if line.startswith("diff "):
            parents = 0
        elif line.startswith("@@"):
            parents = len(line) - len(line.lstrip("@")) - 1
            hunk = re.match(r"@@+ (?:-\S+ )+\+(\d+)", line)
            line_no = int(hunk.group(1)) - 1 if hunk else 0
        elif parents == 0:
            if line.startswith("+++ "):
                path = line[6:] if line.startswith("+++ b/") else line[4:]
        elif "-" not in line[:parents] and not line.startswith("\\"):
            line_no += 1
            if "+" in line[:parents]:
                for kind in scan_line(line[parents:], needles, builtin=path not in SELF_FILES):
                    found.append(f"{kind} in {short} {path}:{line_no}")
    return found


def run_checks(repo: Path, base: str, head: str, needles: list[Needle], skip_status: bool) -> list[str]:
    """Run every part and return the report lines."""
    out: list[str] = []
    tracked = [p for p in git(repo, "ls-files").splitlines() if p]
    bad = [f"{p} ({stop_listed(p)})" for p in tracked if stop_listed(p)]
    out.append(f"{'FAIL' if bad else 'PASS'} 1 git ls-files: {len(tracked)} files, {len(bad)} on the stop list"
               + ("".join(f"\n     {b}" for b in bad)))
    out.append("MANUAL 2 release_check.py check 13 (key-bytes history scan): run alone on the Mac, record its line")
    shas = git(repo, "rev-list", "--reverse", f"{base}..{head}").split()
    findings = [f for sha in shas for f in commit_findings(repo, sha, needles)]
    out.append(f"{'FAIL' if findings else 'PASS'} 3 text scan of {len(shas)} commit(s) {base}..{head}: "
               f"{len(findings)} finding(s), {len(needles)} private word(s) used"
               + "".join(f"\n     {f}" for f in findings))
    wrong = []
    for sha in shas:
        names = git(repo, "show", "-s", "--format=%ae|%ce", sha).strip().split("|")
        if names != [NOREPLY, NOREPLY]:
            wrong.append(sha[:9])
    out.append(f"{'FAIL' if wrong else 'PASS'} 4 author and committer are the no-reply on {len(shas)} commit(s)"
               + (f": wrong on {' '.join(wrong)}" if wrong else ""))
    if skip_status:
        out.append("MANUAL 5 status_check.py --strict-handoff skipped (--skip-status)")
    else:
        done = subprocess.run([sys.executable, "-I", str(repo / "tools" / "status_check.py"), "--strict-handoff"],
                              capture_output=True, text=True, check=False, cwd=repo)
        tail = (done.stdout + done.stderr).strip().splitlines()[-1:] or [""]
        out.append(f"{'PASS' if done.returncode == 0 else 'FAIL'} 5 status_check --strict-handoff rc={done.returncode}"
                   f" {tail[0]}")
    out.append("MANUAL 6 `make check` and the fast tests passed on the PC for this commit (test-windows.yml "
               "expected green)")
    return out


def main(argv: list[str]) -> int:
    """Parse arguments, read the needles from stdin, print and return the verdict."""
    parser = argparse.ArgumentParser(description="the p9 push check")
    parser.add_argument("--needles", required=True, choices=["-"], help="the private words are read from stdin")
    parser.add_argument("--repo", default=".")
    parser.add_argument("--base", default="origin/main")
    parser.add_argument("--head", default="HEAD")
    parser.add_argument("--out", help="also write the report to this file (it holds no private word)")
    parser.add_argument("--skip-status", action="store_true")
    args = parser.parse_args(argv)
    raw = [line.rstrip("\r\n") for line in sys.stdin.read().splitlines()]
    try:
        needles = [Needle(i, line) for i, line in enumerate((r for r in raw if r.strip()), start=1)]
    except ValueError as err:
        print(f"FAIL needles: {err}")
        return 1
    if not needles:
        print("FAIL needles: stdin held no private word; pipe the list in (a forgotten pipe must not pass)")
        return 1
    try:
        lines = run_checks(Path(args.repo).resolve(), args.base, args.head, needles, args.skip_status)
    except RuntimeError as err:
        print(f"FAIL pushcheck: {err}")
        return 1
    report = "\n".join(lines)
    print(report)
    if args.out:
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(report + "\n", encoding="utf-8")
    return 1 if any(line.startswith("FAIL") for line in lines) else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
