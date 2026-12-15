"""``tools/live_remote.py`` against a fake ssh script that records its command and prints canned PC output."""
from __future__ import annotations

import base64
import json
import stat
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List, Tuple

import pytest

pytestmark = pytest.mark.skipif(sys.platform == "win32", reason="macOS-side tool: needs git, a shell-script ssh and POSIX env")

REPO = Path(__file__).resolve().parents[2]
TOOL = REPO / "tools" / "live_remote.py"
PNG = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNkYPhfDwAChwGA60e6kgAAAABJRU5ErkJggg==")
PYTHON = "C:\\Users\\Some One\\Python310\\python.exe"
LAUNCHER = "D:\\lazpy\\live\\live_pc.py"

FAKE = """#!{python}
import json, sys, pathlib
base = pathlib.Path(__file__).parent
(base / "calls.jsonl").open("a").write(json.dumps(sys.argv[1:]) + "\\n")
mode = (base / "mode").read_text()
sys.stderr.write("Unable to create process using conda-script.py shell.powershell hook\\r\\n")
if mode == "none":
    sys.stdout.write("garbage\\r\\n")
elif mode == "empty":
    pass
elif mode == "help":
    sys.stdout.write("usage: libazahar live do NAME STEPS\\r\\n\\r\\noptions:\\r\\n")
elif mode == "probe":
    sys.stdout.write("1\\r\\n0\\r\\n")
elif mode == "probe1":
    sys.stdout.write("0\\r\\n")
else:
    sys.stdout.write("warming up\\r\\n" + (base / "reply.json").read_text() + "\\r\\n")
sys.exit(0 if sys.argv[1] == "-r" else 1)
"""


@pytest.fixture
def fake(tmp_path: Path) -> Tuple[Path, Path]:
    """A config whose ssh is a fake script; returns (config file, folder of the fake)."""
    script = tmp_path / "fakessh"
    script.write_text(FAKE.format(python=sys.executable))
    script.chmod(script.stat().st_mode | stat.S_IXUSR)
    (tmp_path / "mode").write_text("reply")
    config = {"ssh": [str(script), "pc"], "scp": [str(script)], "host": "pc", "python": PYTHON, "launcher": LAUNCHER,
              "live": "D:\\lazpy\\live"}
    path = tmp_path / "remote.json"
    path.write_text(json.dumps(config))
    return path, tmp_path


def _tool(config: Path, *args: str, cwd: Path) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, "-I", str(TOOL), "--config", str(config), *args], capture_output=True, text=True,
                          cwd=cwd)


def _calls(folder: Path) -> List[List[str]]:
    return [json.loads(line) for line in (folder / "calls.jsonl").read_text().splitlines()]


def _reply(**extra: Any) -> Dict[str, Any]:
    shot = {"top": "D:\\lazpy\\live\\sessions\\n1\\shots\\t-1-top.png", "bottom": "D:\\lazpy\\live\\sessions\\n1\\shots\\t-1-bottom.png",
            "top_b64": base64.b64encode(PNG).decode(), "bottom_b64": base64.b64encode(PNG + b"\0").decode()}
    return {"ok": False, "exit_code": 14, "op": "do", "shots": [shot], **extra}


def test_do_sends_one_command_and_writes_both_shots_and_exits_with_the_json_code(fake: Tuple[Path, Path]) -> None:
    config, folder = fake
    (folder / "reply.json").write_text(json.dumps(_reply()))
    done = _tool(config, "--out", "shots", "do", "n1", "press A 6; wait 'x'", "--no-shot", cwd=folder)
    assert done.returncode == 14, done.stdout + done.stderr
    calls = _calls(folder)
    assert len(calls) == 1 and calls[0][0] == "pc"
    steps = base64.b64encode(b"press A 6; wait 'x'").decode()
    assert calls[0][1] == (f"& '{PYTHON}' -X utf8 -I '{LAUNCHER}' live 'do' 'n1' '--b64' '{steps}' '--no-shot'; "
                           "exit $LASTEXITCODE")
    reply = json.loads(done.stdout)
    top, bottom = Path(reply["shots"][0]["top"]), Path(reply["shots"][0]["bottom"])
    assert top == folder / "shots" / "n1" / "t-1-top.png" and top.read_bytes() == PNG
    assert bottom.read_bytes() == PNG + b"\0"
    assert "b64" not in done.stdout and "top_b64" not in reply["shots"][0]


def test_route_b_sets_the_variable_first(fake: Tuple[Path, Path]) -> None:
    config, folder = fake
    (folder / "reply.json").write_text(json.dumps({"ok": True, "exit_code": 0, "sessions": []}))
    done = _tool(config, "--route", "b", "list", "--all", cwd=folder)
    assert done.returncode == 0
    assert _calls(folder)[0][1] == (f"$env:LAZ_LIVE_ROUTE='b'; & '{PYTHON}' -X utf8 -I '{LAUNCHER}' live 'list' '--all'; "
                                    "exit $LASTEXITCODE")


def test_a_quote_in_an_argument_is_doubled(fake: Tuple[Path, Path]) -> None:
    config, folder = fake
    (folder / "reply.json").write_text(json.dumps({"ok": True, "exit_code": 0}))
    _tool(config, "start", "s1", "D:\\it's\\app.3dsx", cwd=folder)
    assert "'D:\\it''s\\app.3dsx'" in _calls(folder)[0][1]


def test_a_reply_without_json_is_exit_13_remote_error(fake: Tuple[Path, Path]) -> None:
    config, folder = fake
    (folder / "mode").write_text("none")
    done = _tool(config, "list", cwd=folder)
    reply = json.loads(done.stdout)
    assert done.returncode == 13 and reply["ok"] is False and reply["error"]["class"] == "RemoteError"
    assert reply["error"]["ssh_exit"] == 1 and "conda" in reply["error"]["stderr_tail"]


def test_a_double_quote_in_an_argument_is_refused_before_ssh(fake: Tuple[Path, Path]) -> None:
    config, folder = fake
    done = _tool(config, "start", "s1", 'a"b', cwd=folder)
    assert done.returncode == 2 and not (folder / "calls.jsonl").exists()


def test_m13_an_empty_argument_or_a_trailing_backslash_is_refused_before_ssh(fake: Tuple[Path, Path]) -> None:
    config, folder = fake
    for bad in ("", "D:\\x y\\"):
        done = _tool(config, "start", "s1", bad, cwd=folder)
        assert done.returncode == 2 and not (folder / "calls.jsonl").exists(), (bad, done.stdout)
    import importlib.util
    spec = importlib.util.spec_from_file_location("live_remote_tool", Path(__file__).resolve().parents[2] / "tools" / "live_remote.py")
    tool = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(tool)
    remote_command = tool.remote_command
    assert "D:\\xy\\" in remote_command({"python": "p", "launcher": "l"}, ["start", "D:\\xy\\"], None)   # no space: fine


def test_put_skips_what_is_there_and_uploads_the_rest(fake: Tuple[Path, Path]) -> None:
    config, folder = fake
    (folder / "mode").write_text("probe")
    one, two = folder / "one.bin", folder / "two.bin"
    one.write_bytes(b"1")
    two.write_bytes(b"2")
    done = _tool(config, "put", str(one), str(two), cwd=folder)
    reply = json.loads(done.stdout)
    assert done.returncode == 0, done.stdout
    assert [p.rsplit("\\", 1)[0] for p in reply["paths"]] == ["D:\\lazpy\\live\\inbox"] * 2
    assert reply["paths"][0].endswith("-one.bin") and reply["paths"][1].endswith("-two.bin")
    scps = [c for c in _calls(folder) if c[0] == "-r"]
    assert len(scps) == 1 and scps[0][1] == str(two) and scps[0][2].startswith("pc:D:/lazpy/live/inbox/")


def test_put_takes_a_relative_path_and_a_missing_one_is_exit_2(fake: Tuple[Path, Path]) -> None:
    config, folder = fake
    (folder / "mode").write_text("probe1")
    (folder / "rel.bin").write_bytes(b"1")
    done = _tool(config, "put", "rel.bin", cwd=folder)
    assert done.returncode == 0, done.stdout
    scps = [c for c in _calls(folder) if c[0] == "-r"]
    assert len(scps) == 1 and scps[0][1] == str(folder / "rel.bin")        # the local path is absolute by then
    gone = _tool(config, "put", "nothere.bin", cwd=folder)
    assert gone.returncode == 2 and "nothere.bin" in gone.stdout


def test_no_config_is_exit_2() -> None:
    done = subprocess.run([sys.executable, "-I", str(TOOL), "list"], capture_output=True, text=True, env={"PATH": "/usr/bin"})
    assert done.returncode == 2 and json.loads(done.stdout)["error"]["class"] == "RemoteError"


def test_a_leading_live_word_is_accepted(fake: Tuple[Path, Path]) -> None:
    config, folder = fake
    (folder / "reply.json").write_text(json.dumps({"ok": True, "exit_code": 0, "sessions": []}))
    assert _tool(config, "live", "list", cwd=folder).returncode == 0
    assert _calls(folder)[0][1].endswith(f"live 'list'; exit $LASTEXITCODE")


def test_help_goes_through_and_prints_the_pcs_text_with_exit_0(fake: Tuple[Path, Path]) -> None:
    config, folder = fake
    (folder / "mode").write_text("help")
    for args in (("do", "-h"), ("live", "do", "--help"), ("start", "--help")):
        done = _tool(config, *args, cwd=folder)
        assert done.returncode == 0, done.stdout + done.stderr
        assert done.stdout.startswith("usage: libazahar live") and "RemoteError" not in done.stdout
    assert "'-h'" in _calls(folder)[0][1] and "'--help'" in _calls(folder)[1][1]


def test_help_with_no_text_is_still_a_remote_error(fake: Tuple[Path, Path]) -> None:
    config, folder = fake
    (folder / "mode").write_text("empty")
    done = _tool(config, "do", "-h", cwd=folder)
    assert done.returncode == 13 and json.loads(done.stdout)["error"]["class"] == "RemoteError"


FAKE_SCP = """#!{python}
import json, sys, pathlib
base = pathlib.Path(__file__).parent
(base / "scp-calls.jsonl").open("a").write(json.dumps(sys.argv[1:]) + "\\n")
if (base / "scp-fail").exists():
    sys.stderr.write("lost connection")
    sys.exit(1)
dest = pathlib.Path(sys.argv[-1])
for src in sys.argv[1:-1]:
    (dest / src.rsplit("/", 1)[1]).write_bytes(b"PNG:" + src.encode())
"""


def test_embed_none_fetches_the_shots_with_one_scp_and_rewrites_the_paths(fake: Tuple[Path, Path]) -> None:
    config, folder = fake
    scp = folder / "fakescp"
    scp.write_text(FAKE_SCP.format(python=sys.executable))
    scp.chmod(scp.stat().st_mode | stat.S_IXUSR)
    settings = json.loads(config.read_text())
    settings.update(scp=[str(scp)])
    config.write_text(json.dumps(settings))
    shots = [{"top": f"D:\\lazpy\\live\\sessions\\n1\\shots\\t-{n}-top.png", "bottom": f"D:\\lazpy\\live\\sessions\\n1\\shots\\t-{n}-bottom.png"}
             for n in (1, 2)]
    (folder / "reply.json").write_text(json.dumps({"ok": True, "exit_code": 0, "op": "do", "shots": shots}))
    done = _tool(config, "--out", "shots", "do", "n1", "wait 2", "--embed", "none", cwd=folder)
    assert done.returncode == 0, done.stdout + done.stderr
    scps = [json.loads(line) for line in (folder / "scp-calls.jsonl").read_text().splitlines()]
    assert len(scps) == 1 and len(scps[0]) == 5 and scps[0][0] == "pc:D:/lazpy/live/sessions/n1/shots/t-1-top.png"
    assert scps[0][-1] == str(folder / "shots" / "n1")
    reply = json.loads(done.stdout)
    assert reply["shots"][1]["bottom"] == str(folder / "shots" / "n1" / "t-2-bottom.png")
    assert Path(reply["shots"][0]["top"]).read_bytes().startswith(b"PNG:pc:D:/lazpy")
    assert reply["shots"][0]["top_remote"].startswith("D:\\lazpy")
    (folder / "scp-fail").write_text("")                      # a failed scp keeps the PC paths and says so
    done = _tool(config, "--out", "shots2", "do", "n1", "wait 2", "--embed=none", cwd=folder)
    reply = json.loads(done.stdout)
    assert reply["shots"][0]["top"].startswith("D:\\lazpy") and "scp of the shots failed" in reply["fetch_error"]
    (folder / "scp-calls.jsonl").unlink()                     # without --embed none nothing is fetched
    (folder / "scp-fail").unlink()
    _tool(config, "do", "n1", "wait 2", cwd=folder)
    assert not (folder / "scp-calls.jsonl").exists()
