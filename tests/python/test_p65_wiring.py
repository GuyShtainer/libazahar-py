# SPDX-License-Identifier: GPL-3.0-or-later
"""The sound check is reachable from the package: ``RunResult.sound()`` and the ``sound`` command. No emulator."""
from __future__ import annotations

import wave
from array import array
from pathlib import Path
from typing import Any

import libazahar
from libazahar import RunResult, _cli, sound_of

RATE = 32728


def test_a_run_and_the_command_reach_the_sound_check(tmp_path: Path, capsys: Any) -> None:
    samples = array("h", [1000, -1000] * 4000 + [0, 0] * 200 + [1000, -1000] * 4000)
    run = RunResult(frames=15, stopped_by="frames", first_frame=1, last_frame=15, frame_total=15, vblanks=15,
                    wall_s=0.0, audio=samples, audio_rate=RATE)
    found = run.sound()
    assert found == sound_of(run) and isinstance(found, libazahar.SoundResult)
    assert [(gap.sample, gap.length) for gap in found.gaps] == [(4000, 200)]

    silent = tmp_path / "silent.wav"
    with wave.open(str(silent), "wb") as out:
        out.setnchannels(2)
        out.setsampwidth(2)
        out.setframerate(RATE)
        out.writeframes(bytes(4 * 1000))
    assert _cli.main(["sound", str(silent)]) == 1
    assert "the whole run was silent" in capsys.readouterr().out
