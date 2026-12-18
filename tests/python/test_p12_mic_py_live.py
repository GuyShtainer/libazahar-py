"""laz-1114 L3b gate: the Python side of the microphone on the real host and our core (docs/plans/phase-12.md L3b).

``Emulator(mic=ramp.wav)`` on the test app with its ``mic=1`` hook: the guest buffer shows the ramp at about 87 samples
per frame (546.25 on lazpy.4) with in-chunk steps of about 1.47 (mod 32768), two runs are identical, ``set_mic`` restarts the feed and
``set_mic(None)`` frees it, ``set_mic`` without ``mic=`` is an ArgumentError. LAZ_P12_MIC_OUT names the output folder.
"""
from __future__ import annotations

import hashlib
import os
import shutil
import struct
from pathlib import Path
from typing import Dict

import pytest

import testapp_log
from conftest import need_source_app
from test_p12_mic_host import _mic_rate_bounds
from libazahar import ArgumentError, Emulator

pytestmark = pytest.mark.slow

BUF_BYTES = testapp_log.MIC_BUF
HEAD = struct.pack("<8h", 0, 1, 2, 4, 5, 7, 8, 10)       # the ramp as the core hands it over (48000 -> 32730 Hz)
FRAMES = 300
WINDOW_START, WINDOW_END = 60, 170    # the rate is read here (USING 12c); a wrapped ring offset is no count


def ramp_wav(path: Path, count: int = 200000) -> Path:
    """A 48 kHz mono 16-bit WAV whose sample i is i mod 32768."""
    pcm = struct.pack("<%dh" % count, *[i % 32768 for i in range(count)])
    header = (b"RIFF" + struct.pack("<I", 36 + len(pcm)) + b"WAVEfmt " + struct.pack("<IHHIIHH", 16, 1, 1, 48000, 96000, 2, 16)
              + b"data" + struct.pack("<I", len(pcm)))
    path.write_bytes(header + pcm)
    return path


@pytest.fixture
def out(request: pytest.FixtureRequest, workdir: Path) -> Path:
    base = os.environ.get("LAZ_P12_MIC_OUT")
    if not base:
        return workdir
    folder = Path(base) / request.node.name
    shutil.rmtree(folder, ignore_errors=True)
    folder.mkdir(parents=True)
    return folder


def boot(host_paths, folder: Path, wav):
    need_source_app(host_paths.app.with_suffix(".elf"))      # the mic hook is in the source-built app only
    seed = folder / "seed"
    testapp_log.write_control(seed, mic=1)
    kwargs = {"mic": wav} if wav is not None else {}
    return Emulator(host_paths.app, folder / "emu", sd_seed=seed, core=host_paths.core, **kwargs)


def written(emu, base: int) -> int:
    """Samples written into the guest's mic buffer so far (up to the last non-zero byte)."""
    raw = emu.memory.read(base, BUF_BYTES - 4)
    return (len(raw.rstrip(b"\0")) + 1) // 2


def find_buffer(emu) -> int:
    hits = emu.memory.search(HEAD, domain="heap", align=4096, limit=4)
    assert len(hits) == 1, f"the mic buffer was found {len(hits)} times"
    return hits[0]


def ramp_run(host_paths, folder: Path, wav: Path) -> Dict[str, object]:
    """300 frames with the ramp: per-frame written counts, the in-chunk step statistics, a hash of the samples."""
    with boot(host_paths, folder, wav) as emu:
        emu.run(25)
        base = find_buffer(emu)
        counts, prev = [], written(emu, base)
        for frame in range(26, FRAMES + 1):
            emu.run(1)
            counts.append(written(emu, base))
            if frame == WINDOW_END:     # the ramp before the ring wraps (lazpy.4 fills it by about frame 205)
                raw = emu.memory.read(base, BUF_BYTES - 4)[: counts[-1] * 2]
        info = emu.mic_info()
    samples = struct.unpack("<%dh" % (len(raw) // 2), raw)
    steps = [(b - a) % 32768 for a, b in zip(samples, samples[1:])]
    small = [s for s in steps if s < 10]
    per_frame = (counts[WINDOW_END - 26] - counts[WINDOW_START - 26]) / (WINDOW_END - WINDOW_START)
    return {"counts": counts, "per_frame": per_frame, "mean_step": sum(small) / len(small), "jumps": len(steps) - len(small),
            "hash": hashlib.sha256(raw).hexdigest(), "info": info, "prev": prev}


def test_ramp_wav_shows_the_slope_and_two_runs_are_identical(host_paths, out):
    wav = ramp_wav(out / "ramp.wav")
    first = ramp_run(host_paths, out / "a", wav)
    second = ramp_run(host_paths, out / "b", wav)
    print(f"per_frame={first['per_frame']:.3f} mean_step={first['mean_step']:.4f} jumps={first['jumps']} info={first['info']}")
    low, high = _mic_rate_bounds(host_paths.core)
    assert low <= first["per_frame"] <= high, first["per_frame"]
    assert 1.40 <= first["mean_step"] <= 1.53, first["mean_step"]
    assert first["jumps"] <= 2, "every step is small (mod 32768) but the pair straddling the ramp's own wrap"
    assert first["info"].state == 1 and first["info"].delivered > 30000 and first["info"].bytes == 200000 * 2
    assert first == second, "two runs must be identical"


def test_set_mic_restarts_the_feed_and_none_frees_it(host_paths, out):
    wav = ramp_wav(out / "ramp.wav")
    with boot(host_paths, out, wav) as emu:
        emu.run(60)
        assert emu.mic_info().delivered > 0 and emu.mic_info().bytes == 400000
        emu.set_mic(wav)
        info = emu.mic_info()
        assert info.delivered == 0 and info.bytes == 400000, info
        emu.set_mic(None)
        assert emu.mic_info().bytes == 0
        emu.run(5)
        emu.set_mic(wav)
        assert emu.mic_info().bytes == 400000


def test_set_mic_without_mic_is_refused_and_a_default_boot_has_no_feed(host_paths, out):
    with boot(host_paths, out, None) as emu:
        emu.run(20)
        with pytest.raises(ArgumentError, match="boot with mic="):
            emu.set_mic(None)
        assert emu.mic_info().bytes == 0 and emu.mic_info().state == 0
