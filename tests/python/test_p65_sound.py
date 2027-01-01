"""The sound check on made-up samples: each number and answer, and a WAV file through the command."""
from __future__ import annotations

import argparse
import json
import struct
from array import array

import pytest

from libazahar import _sound, _sound_cli, _wav
from libazahar.errors import ArgumentError
from libazahar.results import RunResult

RATE = 32728
PAIRS = 30000
FRAMES = 55          # 30,000 pairs at 547 a frame


def _made_up() -> "array[int]":
    """A square tone of 1000 with one thing of each kind in it, as left, right, left, right."""
    left = [1000 if i // 20 % 2 == 0 else -1000 for i in range(PAIRS)]
    right = list(left)

    def put(start, count, value, sides=(left, right)):
        for side in sides:
            side[start:start + count] = [value] * count

    put(1000, 18000, 0)                                  # a silence of 0.55 s: too long to be a gap
    put(20000, 160, 8)                                   # a cut gap, at the edge of quiet
    put(20000, 80, -8)
    put(21000, 100, 200)                                 # a faded rest: soft before it ...
    put(21100, 200, 0)                                   # ... so no gap
    put(22000, 31, 0)                                    # one pair short of a gap
    put(22500, 200, 0, (left,))                          # one side only is quiet: no gap
    put(23000, 2, 32767, (left,))                        # two at the limit: not clipped
    put(23500, 3, -32768, (right,))                      # three: clipped
    data = array("h", bytes(4 * PAIRS))
    data[0::2] = array("h", left)
    data[1::2] = array("h", right)
    return data


def _run(audio, frames=FRAMES, first=101) -> RunResult:
    return RunResult(frames=frames, stopped_by="frames", first_frame=first, last_frame=first + frames - 1,
                     frame_total=first + frames - 1, vblanks=frames, wall_s=0.0, audio=audio, audio_rate=RATE)


def test_numbers_and_answers():
    data = _made_up()
    got = _sound.sound_of(_run(data))                    # array('h'), what a run gives without numpy
    assert (got.rate, got.seconds, got.why_no_frames) == (RATE, PAIRS / RATE, None)
    assert got.silent == (18000 + 160 + 200 + 31) / PAIRS
    assert got.longest_silence == _sound.Place(1000, 1000 / RATE, 102, 18000, 0)
    assert got.gaps == (_sound.Place(20000, 20000 / RATE, 137, 160, 1000),)
    assert got.clipped == (_sound.Place(23500, 23500 / RATE, 143, 3, 32768),)
    assert got.clipped_share == 3 / PAIRS

    assert got.check().answer == "pass"
    assert got.check(silence=1.0, clipped=1, gaps=1).answer == "pass"
    for limits in ({"silence": 0.5}, {"clipped": 0}, {"gaps": 0}):
        assert got.check(**limits).answer == "fail", limits
    for bad in ({"silence": -1}, {"gaps": 1.5}, {"clipped": True}):
        with pytest.raises(ArgumentError):
            got.check(**bad)

    assert _sound.sound_of([_run(data[:2 * 12000], 22), _run(data[2 * 12000:], 33, first=123)]) == got

    quiet = _sound.sound_of(_run(array("h", bytes(4 * 1000)), 2))
    assert quiet.check().answer == "fail" and "the whole run was silent" in str(quiet.check())
    nothing = _sound.sound_of(_run(array("h"), 60))
    assert nothing.check().answer == "cannot tell" and "3ds/dspfirm.cdc" in str(nothing.check())
    assert "no sound came in this run" in str(nothing.check())

    short = _sound.sound_of(_run(data, FRAMES + 5))      # too few samples for its frames
    assert short.why_no_frames == "the sound library was not on for the whole run"
    assert [p.frame for p in (short.longest_silence, *short.gaps, *short.clipped)] == [None] * 3

    with pytest.raises(ArgumentError, match="audio=True"):
        _sound.sound_of(_run(None))

    try:
        import numpy
    except ImportError:
        return
    assert _sound.sound_of(_run(numpy.frombuffer(data, dtype="=i2").reshape(-1, 2))) == got


def _command(capsys, *argv):
    parser = argparse.ArgumentParser()
    _sound_cli.add_parser(parser.add_subparsers())
    code = _sound_cli.command_sound(parser.parse_args(["sound", *map(str, argv)]))
    return code, capsys.readouterr()


def test_a_wav_gives_what_the_samples_give(tmp_path, capsys):
    data = _made_up()
    path = tmp_path / "made-up.wav"
    path.write_bytes(_wav.wav_bytes(data, RATE))
    from_run, got = _sound.sound_of(_run(data)), _sound.sound_of_file(path)
    for name in ("seconds", "rate", "silent", "clipped_share"):
        assert getattr(got, name) == getattr(from_run, name), name
    for name in ("clipped", "gaps"):
        assert [(p.sample, p.length, p.level, p.frame) for p in getattr(got, name)] == \
               [(p.sample, p.length, p.level, None) for p in getattr(from_run, name)], name
    assert (got.longest_silence.sample, got.longest_silence.length, got.longest_silence.frame) == (1000, 18000, None)

    assert _command(capsys, path)[0] == 0
    code, out = _command(capsys, path, "--gaps", "0")
    assert code == 1 and "check: fail; gaps: 1, over 0" in out.out
    body = json.loads(_command(capsys, path, "--json")[1].out)
    assert body["ok"] is True and body["gaps"][0]["sample"] == 20000

    eight = tmp_path / "eight.wav"                       # one channel, 8 bit: 128 is zero, 255 and 0 are the limits
    pcm = bytes([200] * 100 + [128] * 40 + [200] * 100 + [255] * 3 + [200] * 10 + [0] * 3 + [200] * 10)
    eight.write_bytes(b"RIFF" + struct.pack("<I", 36 + len(pcm)) + b"WAVEfmt "
                      + struct.pack("<IHHIIHH", 16, 1, 1, 8000, 8000, 1, 8) + b"data" + struct.pack("<I", len(pcm)) + pcm)
    mono = _sound.sound_of_file(eight)
    assert (mono.seconds, mono.rate) == (len(pcm) / 8000, 8000)
    assert [(p.sample, p.length) for p in mono.gaps] == [(100, 40)]
    assert [(p.sample, p.length) for p in mono.clipped] == [(240, 3), (253, 3)]

    bad = tmp_path / "not-a.wav"
    bad.write_bytes(b"text")
    code, out = _command(capsys, bad)
    assert code not in (0, 1) and "not-a.wav" in out.err


def _eight_bit(path, pcm):
    path.write_bytes(b"RIFF" + struct.pack("<I", 36 + len(pcm)) + b"WAVEfmt "
                     + struct.pack("<IHHIIHH", 16, 1, 1, 8000, 8000, 1, 8) + b"data" + struct.pack("<I", len(pcm)) + pcm)
    return path


@pytest.mark.parametrize("pcm", (bytes([127] * 4000), bytes([127, 128] * 2000), bytes([129, 127] * 2000)),
                         ids=("one-step-low", "127-and-128", "one-step-both-ways"))
def test_one_step_of_an_8_bit_file_is_quiet(tmp_path, pcm):
    assert _sound.sound_of_file(_eight_bit(tmp_path / "eight.wav", pcm)).silent == 1.0


def test_the_json_has_the_exit_code_and_at_most_1000_places(tmp_path, capsys):
    unit = [1000] * 40 + [0] * 40 + [32767] * 3 + [1000] * 5
    data = array("h", [value for value in unit * 1002 for _side in (0, 1)])
    path = tmp_path / "many.wav"
    path.write_bytes(_wav.wav_bytes(data, RATE))
    for words, code in (((), 0), (("--gaps", "0"), 1)):
        got, out = _command(capsys, path, "--json", *words)
        body = json.loads(out.out)
        assert (got, body["exit_code"]) == (code, code)
        for name in ("gaps", "clipped"):
            assert len(body[name]) == 1000 and body[f"{name}_count"] == 1002, name
    assert "up to 1,000" in _command(capsys, path)[1].out
