"""Lane p12-mic-py (laz-1114), no emulator: the pure WAV reader (read_wav_48k_mono), ``Emulator(mic=)``, ``set_mic``,
``mic_info``, the worker ops and ``run --mic``. The emulator gate is test_p12_mic_py_live.py."""
from __future__ import annotations

import ctypes
import struct
from array import array
from pathlib import Path

import pytest

from libazahar import ArgumentError, MicInfo, _cli, _paths, _worker
from libazahar import emulator as emulator_module
from libazahar._wav import MIC_MAX_BYTES, read_wav_48k_mono
from libazahar.emulator import Emulator

import test_cli


def make_wav(samples, rate=48000, channels=1, bits=16, extensible=False, extra=b"") -> bytes:
    """A WAV file of ``samples`` (interleaved for stereo): 16-bit as signed ints, 8-bit as unsigned bytes."""
    body = struct.pack("<%d%s" % (len(samples), "h" if bits == 16 else "B"), *samples)
    align = channels * bits // 8
    if extensible:
        guid = struct.pack("<H", 1) + bytes.fromhex("000000001000800000aa00389b71")
        fmt = struct.pack("<HHIIHHHHI", 0xFFFE, channels, rate, rate * align, align, bits, 22, bits, 3) + guid
    else:
        fmt = struct.pack("<HHIIHH", 1, channels, rate, rate * align, align, bits)
    chunks = b"fmt " + struct.pack("<I", len(fmt)) + fmt + extra + b"data" + struct.pack("<I", len(body)) + body
    return b"RIFF" + struct.pack("<I", 4 + len(chunks)) + b"WAVE" + chunks


def s16(raw: bytes) -> list:
    out = array("h")
    out.frombytes(raw)
    return list(out)


# ---- the reader ----
def test_16_bit_mono_48k_is_the_same_samples():
    ramp = [0, 1, -2, 300, -32768, 32767]
    assert s16(read_wav_48k_mono(make_wav(ramp))) == ramp


def test_stereo_is_the_average_of_both_channels():
    left, right = [1000, -2000, 30000], [3000, -4000, 10000]
    pairs = [v for lr in zip(left, right) for v in lr]
    assert s16(read_wav_48k_mono(make_wav(pairs, channels=2))) == [2000, -3000, 20000]
    only_right = [v for lr in zip([0, 0, 0], right) for v in lr]        # the left channel alone would give zeros
    assert s16(read_wav_48k_mono(make_wav(only_right, channels=2))) == [1500, -2000, 5000]


def test_8_bit_is_unsigned_and_centred():
    got = s16(read_wav_48k_mono(make_wav([0, 128, 255], bits=8)))
    assert got == [-128 * 256, 0, 127 * 256]


@pytest.mark.parametrize("rate", [8000, 22050, 44100, 96000])
def test_resample_keeps_the_last_sample_and_the_length(rate):
    samples = [(i * 37) % 2000 - 1000 for i in range(101)]
    out = s16(read_wav_48k_mono(make_wav(samples, rate=rate)))
    assert out[0] == samples[0] and out[-1] == samples[-1], "the tail must not be dropped"
    assert abs(len(out) - 1 - 100 * 48000 / rate) <= 1
    assert max(out) <= max(samples) and min(out) >= min(samples)      # linear: never overshoots


def test_resample_is_linear_between_samples():
    out = s16(read_wav_48k_mono(make_wav([0, 480, 960, 1440], rate=24000)))
    assert out[:7] == [0, 240, 480, 720, 960, 1200, 1440]


def test_extensible_pcm_is_accepted():
    got = s16(read_wav_48k_mono(make_wav([5, -6, 7], extensible=True)))
    assert got == [5, -6, 7]


def test_extra_chunks_before_data_are_skipped_with_padding():
    odd = b"LIST" + struct.pack("<I", 3) + b"abc" + b"\0"
    assert s16(read_wav_48k_mono(make_wav([1, 2], extra=odd))) == [1, 2]


def test_a_path_is_read_too(tmp_path):
    path = tmp_path / "v.wav"
    path.write_bytes(make_wav([4, 5, 6]))
    assert s16(read_wav_48k_mono(path)) == [4, 5, 6]
    assert s16(read_wav_48k_mono(str(path))) == [4, 5, 6]


def test_24_bit_float_and_odd_shapes_are_refused():
    wav24 = bytearray(make_wav([1, 2, 3]))
    struct.pack_into("<H", wav24, 34, 24)
    with pytest.raises(ArgumentError, match="24-bit"):
        read_wav_48k_mono(bytes(wav24))
    floaty = bytearray(make_wav([1, 2, 3]))
    struct.pack_into("<H", floaty, 20, 3)
    with pytest.raises(ArgumentError, match="format 3"):
        read_wav_48k_mono(bytes(floaty))
    with pytest.raises(ArgumentError, match="channels"):
        read_wav_48k_mono(make_wav([1] * 6, channels=3))
    with pytest.raises(ArgumentError, match="sample rate"):
        read_wav_48k_mono(make_wav([1, 2], rate=7999))
    with pytest.raises(ArgumentError, match="sample rate"):
        read_wav_48k_mono(make_wav([1, 2], rate=192001))


@pytest.mark.parametrize("data", [b"", b"RIFF", b"RIFX" + bytes(40), make_wav([1])[:20], make_wav([])])
def test_broken_files_are_argument_errors(data):
    with pytest.raises(ArgumentError):
        read_wav_48k_mono(data)


def test_a_missing_file_is_an_argument_error(tmp_path):
    with pytest.raises(ArgumentError, match="cannot read"):
        read_wav_48k_mono(tmp_path / "nope.wav")


def test_the_8_mib_cap_is_exact():
    limit = MIC_MAX_BYTES // 2
    assert len(read_wav_48k_mono(make_wav([1] * limit))) == MIC_MAX_BYTES
    with pytest.raises(ArgumentError, match="limit"):
        read_wav_48k_mono(make_wav([1] * (limit + 1)))           # 8 MiB + 2 bytes: the next whole sample
    with pytest.raises(ArgumentError, match="limit"):
        read_wav_48k_mono(make_wav([1] * (limit // 2 + 8), rate=24000))     # over the cap only after the resample


# ---- Emulator(mic=) ----
class MicClient:
    def __init__(self):
        self.proc, self.calls = None, []

    def spawn(self, timeout):
        pass

    def request(self, op, args, wait, frame_before=0):
        if op == "running":                      # every boot asks it; not what these tests count
            return "ok", None
        self.calls.append((op, args))
        if op == "start":
            return "ok", {"is_lazpy_core": 1}
        if op == "mic_info":
            return "ok", (10, 20, 1, 4096)
        return "ok", None


@pytest.fixture
def booted(tmp_path, monkeypatch):
    core = tmp_path / "core.dylib"
    core.write_bytes(b"x")
    (tmp_path / "empty.profile").write_bytes(b"")
    app = tmp_path / "a.3dsx"
    app.write_bytes(b"x")
    monkeypatch.setattr(_paths, "core_path", lambda value=None: core)
    monkeypatch.setattr(_paths, "profile_path", lambda: tmp_path / "empty.profile")
    monkeypatch.setattr(_paths, "lazpy_profile", lambda: None)
    monkeypatch.setattr(_paths, "host_path", lambda: tmp_path / "host")
    monkeypatch.setattr(_paths, "mvk_path", lambda: tmp_path / "mvk")
    monkeypatch.setattr(emulator_module, "reap_process", lambda proc: None)
    monkeypatch.setattr(Emulator, "_new_client", lambda self: MicClient())
    monkeypatch.setattr(Emulator, "_live", lambda self: None)

    def make(**kwargs):
        return Emulator(app, tmp_path / "w", **kwargs)
    make.tmp = tmp_path
    return make


def test_mic_converts_the_wav_and_boots_with_the_raw_path(booted):
    wav = booted.tmp / "v.wav"
    wav.write_bytes(make_wav([1, 2, 3], rate=48000))
    emu = booted(mic=wav)
    op, args = emu._client.calls[0]
    assert op == "start" and args[8] == str(emu._workdir / "mic.raw")
    assert s16((emu._workdir / "mic.raw").read_bytes()) == [1, 2, 3]
    assert ("citra_input_type", "frontend") in args[4]


def test_no_mic_sends_no_feed_and_no_option(booted):
    emu = booted()
    _, args = emu._client.calls[0]
    assert args[8] is None and not [p for p in args[4] if p[0] == "citra_input_type"]
    assert not (emu._workdir / "mic.raw").exists()


def test_a_bad_wav_fails_before_the_boot(booted):
    wav = booted.tmp / "v.wav"
    wav.write_bytes(b"not a wav")
    with pytest.raises(ArgumentError):
        booted(mic=wav)
    with pytest.raises(ArgumentError, match="path"):
        booted(mic=12)


def test_set_mic_without_mic_is_an_argument_error(booted):
    emu = booted()
    wav = booted.tmp / "v.wav"
    wav.write_bytes(make_wav([1]))
    with pytest.raises(ArgumentError, match="boot with mic="):
        emu.set_mic(wav)
    with pytest.raises(ArgumentError, match="boot with mic="):
        emu.set_mic(None)
    assert [op for op, _ in emu._client.calls] == ["start"]


def test_set_mic_swaps_the_feed_and_none_is_silence(booted):
    wav = booted.tmp / "v.wav"
    wav.write_bytes(make_wav([1, 2]))
    emu = booted(mic=wav)
    wav.write_bytes(make_wav([7, 8, 9]))
    emu.set_mic(wav)
    assert emu._client.calls[-1] == ("mic_feed", (str(emu._workdir / "mic.raw"),))
    assert s16((emu._workdir / "mic.raw").read_bytes()) == [7, 8, 9]
    emu.set_mic(None)
    assert emu._client.calls[-1] == ("mic_feed", (None,))
    wav.write_bytes(b"junk")
    with pytest.raises(ArgumentError):
        emu.set_mic(wav)
    assert emu._client.calls[-1] == ("mic_feed", (None,)), "a refused file sends nothing"


def test_mic_info_is_a_micinfo(booted):
    assert booted().mic_info() == MicInfo(delivered=10, due=20, state=1, bytes=4096)


# ---- the worker ops, on a fake host ----
class FakeLib:
    def __init__(self):
        self.calls = []

    def azh_open(self, *a):
        self.calls.append("open")
        return 0

    def azh_set_option(self, k, v):
        self.calls.append(("opt", k))
        return 0

    def azh_boot(self, app, state):
        self.calls.append("boot")
        return 0

    def azh_stats(self, out):
        self.calls.append("stats")
        return 0

    def azh_mic_feed(self, path):
        self.calls.append(("feed", path))
        return 0

    def azh_mic_info(self, delivered, due, state, live):
        for ref, value in ((delivered, 5), (due, 6), (state, 1), (live, 8)):
            ref._obj.value = value
        return 0


def start_args(mic):
    base = ("core", "sys", "log", "map", [], "app", None, [])
    return base + (mic,) if mic is not None else base


def test_start_gives_the_feed_after_the_options_and_before_the_boot():
    lib = FakeLib()
    _worker._op_start(lib, start_args("/w/mic.raw"))
    order = [c if isinstance(c, str) else c[0] for c in lib.calls]
    assert order.index("feed") < order.index("boot")
    assert ("feed", b"/w/mic.raw") in lib.calls


def test_start_without_a_feed_never_calls_it():
    lib = FakeLib()
    _worker._op_start(lib, start_args(None))
    assert not [c for c in lib.calls if isinstance(c, tuple) and c[0] == "feed"]


def test_worker_mic_ops():
    lib = FakeLib()
    _worker._op_mic_feed(lib, ("/w/mic.raw",))
    _worker._op_mic_feed(lib, (None,))
    assert lib.calls == [("feed", b"/w/mic.raw"), ("feed", None)]
    assert _worker._op_mic_info(lib, ()) == (5, 6, 1, 8)
    assert {"mic_feed", "mic_info"} <= set(_worker._OPS)


# ---- run --mic ----
def test_run_mic_flag_reaches_the_emulator(tmp_path, monkeypatch):
    test_cli.FakeEmu.outcome, test_cli.FakeEmu.last = None, None
    monkeypatch.setattr(_cli, "Emulator", test_cli.FakeEmu)
    argv = ["run", "a.3dsx", "--frames", "5", "--workdir", str(tmp_path / "w")]
    assert _cli.main(argv + ["--mic", str(tmp_path / "v.wav")]) == 0
    assert test_cli.FakeEmu.last.kwargs["mic"] == tmp_path / "v.wav"
    assert _cli.main(argv) == 0
    assert "mic" not in test_cli.FakeEmu.last.kwargs
