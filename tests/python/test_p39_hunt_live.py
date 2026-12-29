"""The crash hunter with real emulators (plan docs/plans/phase-39.md section 6, H2 and H3)."""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest
from conftest import need_source_app

from libazahar import hunt

pytestmark = pytest.mark.slow

REPO = Path(__file__).resolve().parents[2]
# -I keeps the environment's paths out, so the child is told where this checkout's package is
MAIN = f"import sys; sys.path.insert(0, {str(REPO / 'python')!r}); from libazahar._cli import main; sys.exit(main())"
SEED = 8          # make_events(8, 600, L R): one chord, the fourth event (checked below)


def library(folder: Path, app: Path, control: str, text: str) -> Path:
    """A library of one state, ``start``, of ``app`` with ``control`` as its control file."""
    seed = folder / "seed" / control
    seed.parent.mkdir(parents=True)
    seed.write_text(text, encoding="utf-8")
    ini = folder / "lib.ini"
    ini.write_text(f"[library]\napp = {app}\nfolder = states\nseed = seed\n\n[start]\nshows = the app, started\n"
                   "steps = wait 60\n", encoding="utf-8")
    return ini


def cli(*args: object) -> "subprocess.CompletedProcess[str]":
    return subprocess.run([sys.executable, "-I", "-c", MAIN, "hunt", *map(str, args)], capture_output=True,
                          text=True, timeout=600)


def test_h2_a_two_key_fault_is_found_shortened_and_replayed(probe_app, host_paths, tmp_path):
    chords = [e for e in hunt.make_events(SEED, 600, ["L", "R"]) if "+" in e]
    assert len(chords) == 1
    ini = library(tmp_path, probe_app[0], "probe/control.txt", "fault_keys=L,R\n")
    out = tmp_path / "out"
    # session 0 has the chord; session 1 (seed + 1) runs beside it in the second copy
    done = cli(ini, "--sessions", 2, "--frames", 600, "--seed", SEED, "--keys", "L,R", "--out", out)
    assert done.returncode == 1, done.stdout + done.stderr
    finding = out / "finding-01-fault"
    head, events = hunt.read_finding(finding)
    assert head["key"] == "fault:probe_fault_here" and "unconfirmed" not in head
    assert events == chords
    assert "probe_fault_here" in (finding / "place.txt").read_text(encoding="utf-8")
    again = cli(ini, "--replay", finding)
    assert again.returncode == 1 and "still fails: fault:probe_fault_here" in again.stdout, again.stdout + again.stderr


def test_h3_an_app_that_hangs_is_reported_as_stuck(host_paths, tmp_path):
    need_source_app()                       # the hang key is a hook of the source-built app
    ini = library(tmp_path, host_paths.app, "testapp/control.txt", "draw=2d\nsys=1\nhang=200\n")
    out = tmp_path / "out"
    done = cli(ini, "--sessions", 1, "--frames", 1500, "--keys", "A,B", "--out", out)
    assert done.returncode == 1, done.stdout + done.stderr
    head, _ = hunt.read_finding(out / "finding-01-stuck")
    assert head["key"].startswith("stuck:start:") and "unconfirmed" not in head
    assert "looks stuck" in (out / "report.md").read_text(encoding="utf-8").lower()
