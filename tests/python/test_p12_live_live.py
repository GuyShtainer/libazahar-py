"""Phase 12 L4 gate (laz-1113, laz-1114), emulator tier: one live session with ``--stereo`` and ``--mic`` replays from its
recipe to the same right-eye PNG hash and the same guest ``mic`` log rows. Slow: run under the Mac lock or on the PC.
``LAZ_TESTAPP`` names the test app when the worktree has no build/."""
from __future__ import annotations

import json
import struct
from pathlib import Path

import pytest

from libazahar._live_proto import LIVE_PROTOCOL
from test_live_session_live import cli  # noqa: F401  (the real-core fixture)

pytestmark = pytest.mark.slow


def _ramp_wav(path: Path, count: int = 120000) -> Path:
    """A 48 kHz mono 16-bit WAV whose sample i is i mod 32768 (the L3b gate's ramp)."""
    pcm = struct.pack("<%dh" % count, *[i % 32768 for i in range(count)])
    header = (b"RIFF" + struct.pack("<I", 36 + len(pcm)) + b"WAVEfmt " + struct.pack("<IHHIIHH", 16, 1, 1, 48000, 96000, 2, 16)
              + b"data" + struct.pack("<I", len(pcm)))
    path.write_bytes(header + pcm)
    return path


def _mic_rows(path: Path) -> dict:
    import testapp_log
    _, events = testapp_log.parse_log(path)
    return {row["f"]: (row["off"], row["first"], row["last"], row["n"]) for row in events if row["kind"] == "mic"}


def test_live_recipe_with_both_flags_replays_to_the_same_right_shot_and_mic_rows(cli, seed, tmp_path):
    import hashlib
    import os
    import subprocess
    import sys
    from test_live_session_live import MAIN, REPO, b64, note
    app = Path(os.environ.get("LAZ_TESTAPP") or REPO / "build" / "testapp.3dsx")
    if not app.is_file():
        from conftest import _missing
        _missing(app, "the test app: make testapp, or set LAZ_TESTAPP")      # skips, or fails under LAZ_REQUIRE_EMULATOR=1
    from conftest import need_source_app
    need_source_app(app.with_suffix(".elf"))                  # the stereo and mic hooks come from the source-built app
    wav = _ramp_wav(tmp_path / "ramp.wav")
    code, ready, _ = cli("live", "start", "g1", app, "--sd-seed", seed(stereo=1, mic=1), "--log", "testapp/log.txt",
                         "--stereo", "--mic", wav)
    assert code == 0 and ready["protocol"] == LIVE_PROTOCOL, ready
    wav.unlink()                                             # the session keeps its own copy
    code, done, _ = cli("live", "do", "g1", "--b64", b64("wait 100; press A 6; wait 20"), "--embed", "none")
    assert code == 0 and Path(done["shots"][-1]["right"]).is_file(), done
    live_log = tmp_path / "live-log.txt"
    assert cli("live", "copy-sd", "g1", "testapp/log.txt", live_log)[0] == 0
    code, reply, _ = cli("live", "recipe", "g1")
    assert code == 0, reply
    argv = reply["command"]
    assert "--stereo" in argv and Path(argv[argv.index("--mic") + 1]).is_file()
    work = tmp_path / "replay"
    out = subprocess.run([sys.executable, "-I", "-c", MAIN, *argv[3:], "--workdir", str(work), "--json"],
                         capture_output=True, text=True, timeout=900, env=dict(os.environ))
    assert out.returncode == 0, (out.stdout[-800:], out.stderr[-1500:])
    shot = json.loads(out.stdout)["result"]["shots"][str(reply["frames"])]
    live_hash = hashlib.sha256(Path(done["shots"][-1]["right"]).read_bytes()).hexdigest()
    run_hash = hashlib.sha256(Path(shot["right"]).read_bytes()).hexdigest()
    note(f"p12 L4 right: live {live_hash} replay {run_hash}")
    assert live_hash == run_hash, "the right-eye PNG differs"
    live_rows = _mic_rows(live_log)
    replay_rows = _mic_rows(work / "sys" / "Azahar" / "sdmc" / "testapp" / "log.txt")
    common = sorted(set(live_rows) & set(replay_rows))
    note(f"p12 L4 mic rows: live {len(live_rows)} replay {len(replay_rows)} common {len(common)}")
    assert len(common) >= 3 and all(live_rows[f] == replay_rows[f] for f in common), (live_rows, replay_rows)
    assert cli("live", "stop", "g1")[0] == 0
