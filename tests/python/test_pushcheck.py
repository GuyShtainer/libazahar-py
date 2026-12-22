"""tools/pushcheck.py on throwaway repos: a clean range passes, each planted hit makes it RED, no hit echoes the word."""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
SCRIPT = REPO / "tools" / "pushcheck.py"
NOREPLY = "293649481+GuyShtainer@users.noreply.github.com"
NEEDLE = "zorblax"   # made up; no real private word is ever written into the repo


def git(repo: Path, *args: str, email: str = NOREPLY) -> None:
    """Run git in a throwaway repo with the given identity."""
    env = {"GIT_AUTHOR_NAME": "T", "GIT_AUTHOR_EMAIL": email, "GIT_COMMITTER_NAME": "T",
           "GIT_COMMITTER_EMAIL": email, "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin", "HOME": str(repo)}
    subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True, env=env)


def commit(repo: Path, name: str, text: str, message: str = "add a file", email: str = NOREPLY) -> None:
    """Write a file and commit it."""
    (repo / name).parent.mkdir(parents=True, exist_ok=True)
    (repo / name).write_text(text, encoding="utf-8")
    git(repo, "add", name, email=email)
    git(repo, "commit", "-q", "-m", message, email=email)


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    """A repo whose tag `base` stands for origin/main, with one clean commit on top of it."""
    git(tmp_path, "init", "-q", "-b", "main")
    commit(tmp_path, "README.md", "hello\n", "base")
    git(tmp_path, "tag", "base")
    return tmp_path


def check(repo: Path, needles: str = NEEDLE + "\n") -> tuple[int, str]:
    """Run the check on base..HEAD with the needles on stdin; return (exit code, output)."""
    done = subprocess.run([sys.executable, "-I", str(SCRIPT), "--needles", "-", "--repo", str(repo), "--base", "base",
                           "--skip-status"], input=needles, capture_output=True, text=True, check=False)
    return done.returncode, done.stdout + done.stderr


def test_clean_range_passes(repo: Path) -> None:
    commit(repo, "docs/a.md", "nothing private; co-author noreply@anthropic.com is allowed\n")
    code, out = check(repo)
    assert code == 0, out
    assert "PASS 3" in out and "PASS 4" in out and "MANUAL 2" in out


@pytest.mark.parametrize("kind", ["line", "message", "name", "regex"])
def test_planted_private_word_is_red_and_never_echoed(repo: Path, kind: str) -> None:
    needles = NEEDLE + "\n"
    if kind == "line":
        commit(repo, "a.md", f"see {NEEDLE.upper()} here\n")
    elif kind == "message":
        commit(repo, "a.md", "ok\n", f"fix for {NEEDLE}")
    elif kind == "name":
        commit(repo, f"{NEEDLE}-notes.md", "ok\n")
    else:
        needles = "regex:zor.lax\n"
        commit(repo, "a.md", f"{NEEDLE}\n")
    code, out = check(repo, needles)
    assert code == 1, out
    assert "FAIL 3" in out and "private word 1" in out
    assert NEEDLE not in out.lower()


@pytest.mark.parametrize("text", ["/Users/jdoe/proj\n", "mail me at a.b@example.org\n", "ip 192.168.1.20\n",
                                  "aa:bb:cc:dd:ee:ff\n", "C:\\Users\\someone\\x\n"])
def test_builtin_patterns_are_red(repo: Path, text: str) -> None:
    commit(repo, "a.md", text)
    code, out = check(repo)
    assert code == 1 and "FAIL 3" in out, out
    assert "someone" not in out and "example.org" not in out


def test_own_files_skip_builtin_patterns(repo: Path) -> None:
    """The tool and its tests hold made-up paths and addresses: the built-in patterns skip them there."""
    commit(repo, "tests/python/test_pushcheck.py", "/Users/jdoe/proj a.b@example.org 192.168.1.20\n")
    commit(repo, "tools/pushcheck.py", "aa:bb:cc:dd:ee:ff C:\\Users\\someone\\x\n")
    code, out = check(repo)
    assert code == 0 and "PASS 3" in out, out


def test_own_files_still_check_private_words(repo: Path) -> None:
    """A private word in the tool's own files stays RED."""
    commit(repo, "tests/python/test_pushcheck.py", f"see {NEEDLE} here\n")
    code, out = check(repo)
    assert code == 1 and "FAIL 3" in out and "private word 1" in out, out


def test_same_name_elsewhere_is_red(repo: Path) -> None:
    """Only the two exact paths are exempt: a file of the same name in another folder is scanned."""
    commit(repo, "docs/test_pushcheck.py", "/Users/jdoe/proj\n")
    code, out = check(repo)
    assert code == 1 and "FAIL 3" in out, out


def test_wrong_identity_is_red(repo: Path) -> None:
    commit(repo, "a.md", "ok\n", email="someone@example.org")
    code, out = check(repo)
    assert code == 1 and "FAIL 4" in out, out


def test_stop_list_file_is_red(repo: Path) -> None:
    commit(repo, "game.3dsx", "x\n")
    code, out = check(repo)
    assert code == 1 and "stop-list file added" in out, out


def test_empty_stdin_is_red(repo: Path) -> None:
    code, out = check(repo, needles="\n")
    assert code == 1 and "no private word" in out, out


@pytest.mark.parametrize("text, red", [("at 01:20:09-01:20:33 it switched", False), ("aa:bb:cc:dd:ee:0f", True),
                                       ("AA-BB-CC-DD-EE-0F", True)])
def test_a_time_range_is_not_an_address(repo: Path, text: str, red: bool) -> None:
    """Six pairs with one separator are an address; hh:mm:ss-hh:mm:ss is not."""
    commit(repo, "notes.md", text + "\n")
    _, out = check(repo)
    assert ("MAC-like address" in out) is red, out


@pytest.mark.parametrize("text, red", [("@pytest.mark.skipif(True)", False), (f"see {NEEDLE}", True),
                                       ("write to someone@example.com", True)])
def test_a_line_added_in_a_merge_is_read_without_its_plus_signs(repo: Path, text: str, red: bool) -> None:
    """A merge's own line has one plus sign per parent: ``+@pytest.mark`` is not an email, a real hit is still found."""
    commit(repo, "a.py", "one\ntwo\nthree\n")
    git(repo, "checkout", "-q", "-b", "lane")
    commit(repo, "a.py", "one\ntwo\nthree\nlane\n")
    git(repo, "checkout", "-q", "main")
    commit(repo, "a.py", "main\none\ntwo\nthree\n")
    git(repo, "merge", "-q", "--no-ff", "--no-commit", "lane")
    commit(repo, "a.py", f"main\none\n{text}\ntwo\nthree\nlane\n", "merge lane")
    code, out = check(repo)
    assert code == int(red), out
    assert ("a.py:3" in out) is red, out


@pytest.mark.parametrize(("text", "red"), [("/home/someone/a.cpp\n", False), ("/home/jdoe/a.cpp\n", True)])
def test_a_made_up_home_folder_is_not_a_home_path(repo: Path, text: str, red: bool) -> None:
    commit(repo, "a.txt", text)
    _, out = check(repo)
    assert ("home path" in out) is red, out
