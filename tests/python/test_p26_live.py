"""Phase 26's live rows V1 to V5 (docs/plans/phase-26.md section 5): the texture and depth viewers, Azahar's own
texture options, a live session with its replay, and the sound of each voice, on the real core.

One module fixture a row boots once, does the whole input, keeps what it saw and closes. One small function a part then
only reads, so a row costs one boot and a fault shows in the function of the part it breaks. V4 replays V3's recipe,
and V2 takes one file name and one picture from V1: five boots in all.

Needs our core lazpy.6 (LAZ_CORE) and the two source-built test apps in build/. LAZ_P26_RUN names where the runs go
(default runs/p26/v)."""
from __future__ import annotations

import json
import math
import os
import re
import shutil
import struct
import subprocess
import sys
import wave
import zlib
from array import array
from pathlib import Path
from typing import Any, Dict, Iterator, List, Tuple

import pytest

import testapp_log
from conftest import _missing, need_source_app
from dsp_component import write_component
from libazahar._apng import FPS_DEN
from libazahar import Emulator, images
from libazahar.emulator import sd_folder
from test_live_session_live import MAIN

pytestmark = pytest.mark.slow

REPO = Path(__file__).resolve().parents[2]
NO_APP = "the source-built test app: run make testapp testapp-tone (needs devkitARM)"
FORMATS = ("RGBA8", "RGB8", "RGB5A1", "RGB565", "RGBA4", "IA8", "RG8", "I8", "A8", "IA4", "I4", "A4", "ETC1", "ETC1A4")
# screen places (x, y from the top) of testapp's view=1, from testapp/README.md
QUADS = [(280 + 36 * (n % 3), 184 - 20 * (n // 3), 32, 16) for n in range(14)]
NEAR, FAR = (280, 58, 32, 32), (316, 58, 32, 32)
BACKGROUND = (356, 58, 32, 32)
DUMP_NAME = re.compile(r"tex1_32x16_[0-9A-Fa-f]+_(\d+)_mip0\.png$")
NEW_COLOUR = bytes((255, 0, 255, 255))
BATTERY, SLIDER = 1, 0.5
STEM_FRAMES, STATE_FRAME = 75, 90


# ---- files ----
def _core(core: Path) -> Path:
    if b"lazpy_lid_set" not in Path(core).read_bytes():
        _missing(core, "set LAZ_CORE to a lazpy.6 core", "lazpy_core")
    return core


def _app(name: str) -> Path:
    if name == "testapp":       # its rows use scenes and hooks that the released app lacks
        need_source_app()
    path = REPO / "build" / f"{name}.3dsx"
    if not path.is_file():
        _missing(path, NO_APP, "source_app")
    return path


def _work(row: str) -> Path:
    path = Path(os.environ.get("LAZ_P26_RUN") or REPO / "runs" / "p26" / "v").resolve() / row
    shutil.rmtree(path, ignore_errors=True)
    path.mkdir(parents=True)
    return path


def _view_seed(work: Path, **keys: object) -> Path:
    testapp_log.write_control(work / "seed", draw="3d", view=1, **keys)
    return work / "seed"


# ---- pictures ----
def _unfilter(raw: bytes, height: int, line: int, step: int) -> Iterator[bytes]:
    """The scanlines of a PNG's inflated data with the five filters undone; ``step`` is the bytes of one pixel."""
    before = bytearray(line)
    for y in range(height):
        start = y * (line + 1)
        kind, row = raw[start], bytearray(raw[start + 1:start + 1 + line])
        assert kind <= 4, f"PNG filter {kind}"
        for i in range(line):
            left = row[i - step] if i >= step else 0
            up, corner = before[i], before[i - step] if i >= step else 0
            if kind == 4:
                guess = left + up - corner
                add = min((left, up, corner), key=lambda value: abs(guess - value))       # ties: left, up, corner
            else:
                add = (0, left, up, (left + up) // 2)[kind]
            row[i] = (row[i] + add) & 0xFF
        yield bytes(row)
        before = row


def _read_png(path: Path) -> Tuple[int, int, bytes]:
    """``(width, height, rgba)`` of a PNG as Azahar's writer makes them: colour types 0, 2, 3, 4 and 6, 1 to 8 bits,
    PLTE and tRNS, all five filters; not interlaced."""
    data = path.read_bytes()
    assert data[:8] == b"\x89PNG\r\n\x1a\n", path
    chunks: Dict[bytes, bytes] = {}
    at = 8
    while at < len(data):
        size, kind = struct.unpack_from(">I4s", data, at)
        chunks[kind] = chunks.get(kind, b"") + data[at + 8:at + 8 + size]
        at += 12 + size
    width, height, depth, colour, _, _, interlace = struct.unpack(">IIBBBBB", chunks[b"IHDR"])
    assert depth <= 8 and not interlace, (depth, interlace)
    samples = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}[colour]
    line = (width * samples * depth + 7) // 8
    raw = zlib.decompress(chunks[b"IDAT"])
    top, clear = (1 << depth) - 1, chunks.get(b"tRNS")
    out = bytearray()
    for row in _unfilter(raw, height, line, max(1, samples * depth // 8)):
        values = row if depth == 8 else [row[i * depth // 8] >> (8 - depth - i * depth % 8) & top
                                         for i in range(width * samples)]
        for x in range(width):
            found = tuple(values[x * samples:(x + 1) * samples])
            if colour == 3:
                index = found[0]
                alpha = clear[index] if clear is not None and index < len(clear) else 255
                out += chunks[b"PLTE"][index * 3:index * 3 + 3] + bytes((alpha,))
                continue
            scaled = [value * 255 // top for value in found]
            keyed = clear is not None and colour in (0, 2) and found == struct.unpack(f">{samples}H", clear)
            alpha = scaled.pop() if colour in (4, 6) else 0 if keyed else 255
            out += bytes(scaled * 3 if colour in (0, 4) else scaled) + bytes((alpha,))
    return width, height, bytes(out)


def _cut(width: int, rgba: bytes, box: Tuple[int, int, int, int]) -> bytes:
    x, y, wide, high = box
    return b"".join(rgba[(row * width + x) * 4:(row * width + x + wide) * 4] for row in range(y, y + high))


def _rgb(rgba: bytes) -> bytes:
    return bytes(value for i, value in enumerate(rgba) if i % 4 != 3)


def _top_shot(emu: Emulator, work: Path) -> Tuple[int, int, bytes]:
    return images._decode_png(emu.shot(work / "shot")[0])


# ---- V1: one boot, four parts ----
@pytest.fixture(scope="module")
def v1(lazpy_core: Path) -> Dict[str, Any]:
    app, work, core = _app("testapp"), _work("v1"), _core(lazpy_core)
    got: Dict[str, Any] = {}
    with Emulator(app, work / "w", core=core, sd_seed=_view_seed(work), options={"citra_dump_textures": "enabled"}) as emu:
        dump = work / "w" / "sys" / "Azahar" / "dump" / "textures"
        emu.gpu.watch()
        for ran in range(10, 130, 10):
            emu.run(10)
            if len([p for p in dump.glob("*/*.png") if DUMP_NAME.match(p.name)]) >= 14:
                break
        got["ran"] = ran
        rows = [row for row in emu.gpu.textures() if (row.width, row.height) == (32, 16)]
        got["pictures"] = {row.format: emu.gpu.picture(row) for row in rows}
        got["sheet"] = emu.gpu.save_textures(work / "sheet.png")
        got["rows"] = rows
        screens = [row for row in emu.gpu.targets() if max(row.width, row.height) == 400]
        got["depth"] = emu.gpu.depth_image(next(row for row in screens if row.kind == 4))
        got["target"] = emu.gpu.picture(next(row for row in screens if row.kind == 3))
        got["shot"] = _top_shot(emu, work)
    got["files"] = {int(DUMP_NAME.match(p.name).group(1)): p for p in dump.glob("*/*.png") if DUMP_NAME.match(p.name)}
    return got


def test_v1_formats(v1: Dict[str, Any]) -> None:
    assert sorted(v1["files"]) == list(range(14)), f"after {v1['ran']} frames Azahar dumped {sorted(v1['files'])}"
    assert sorted(v1["pictures"]) == sorted(FORMATS)
    wrong = []
    for number, name in enumerate(FORMATS):
        theirs, ours = _read_png(v1["files"][number]), v1["pictures"][name]
        assert theirs[:2] == (ours.width, ours.height) == (32, 16), name
        different = [i for i in range(32 * 16) if theirs[2][i * 4:i * 4 + 4] != ours.rgba[i * 4:i * 4 + 4]]
        if different:
            i = different[0]
            wrong.append(f"{name}: {len(different)} texels, first at {i % 32},{i // 32}: Azahar "
                         f"{theirs[2][i * 4:i * 4 + 4].hex()}, ours {ours.rgba[i * 4:i * 4 + 4].hex()}")
    assert not wrong, wrong


def test_v1_sheet(v1: Dict[str, Any]) -> None:
    sheet = v1["sheet"]
    assert not sheet.skipped, sheet.skipped
    drawn = {row.address for _, row, _ in sheet.drawn}
    assert len(v1["rows"]) == 14 and {row.address for row in v1["rows"]} <= drawn
    assert images._decode_png(sheet.path)[0] > 0


def test_v1_depth(v1: Dict[str, Any]) -> None:
    image = v1["depth"]
    assert (image.width, image.height) == (400, 240)

    def inside(box: Tuple[int, int, int, int]) -> set:
        x, y, wide, high = box
        return {image.values[row * 400 + column] for row in range(y + 1, y + high - 1)
                for column in range(x + 1, x + wide - 1)}

    near, far, background = inside(NEAR), inside(FAR), inside(BACKGROUND)
    assert min(near) > max(far), (sorted(near)[:4], sorted(far)[:4])
    assert not (near | far) & background, (sorted(background)[:4],)


def test_v1_target(v1: Dict[str, Any]) -> None:
    target, (width, height, shot) = v1["target"], v1["shot"]
    assert (target.width, target.height) == (width, height) == (400, 240)
    wrong = [box for box in QUADS + [NEAR, FAR] if _rgb(_cut(width, target.rgba, box)) != _rgb(_cut(width, shot, box))]
    assert not wrong, f"the colour target differs from the screen inside {wrong}"


# ---- V2: a picture of ours in place of the app's ----
@pytest.fixture(scope="module")
def v2(lazpy_core: Path, v1: Dict[str, Any]) -> Dict[str, Any]:
    app, work, core = _app("testapp"), _work("v2"), _core(lazpy_core)
    dumped = v1["files"][FORMATS.index("RGB565")]
    load = work / "w" / "sys" / "Azahar" / "load" / "textures" / dumped.parent.name
    load.mkdir(parents=True)
    (load / "pack.json").write_text(json.dumps(
        {"options": {"skip_mipmap": True, "flip_png_files": True, "use_new_hash": True}}))
    images._write_png_rows(load / dumped.name, 32, [NEW_COLOUR * 32] * 16)
    quad = QUADS[FORMATS.index("RGB565")]
    got: Dict[str, Any] = {}
    with Emulator(app, work / "w", core=core, sd_seed=_view_seed(work),
                  options={"citra_custom_textures": "enabled"}) as emu:
        for ran in range(10, 130, 10):
            emu.run(10)
            width, _, shot = _top_shot(emu, work)
            if _cut(width, shot, quad) == NEW_COLOUR * (32 * 16):
                break
        got["ran"], got["shot"] = ran, shot
    return got


def test_v2_replaced(v1: Dict[str, Any], v2: Dict[str, Any]) -> None:
    quad, beside = QUADS[FORMATS.index("RGB565")], QUADS[FORMATS.index("RGBA4")]
    seen = _cut(400, v2["shot"], quad)
    assert seen == NEW_COLOUR * (32 * 16), f"after {v2['ran']} frames the quad starts {seen[:16].hex()}"
    assert _cut(400, v1["shot"][2], quad) != seen
    assert _cut(400, v2["shot"], beside) == _cut(400, v1["shot"][2], beside)


# ---- V3 and V4: a live session and its replay ----
def _python(args: List[str]) -> Tuple[int, Any]:
    done = subprocess.run([sys.executable, "-I", "-c", MAIN, *args], capture_output=True, text=True, timeout=600,
                          env=dict(os.environ))
    try:
        return done.returncode, json.loads(done.stdout)
    except ValueError:
        raise AssertionError(f"not JSON (exit {done.returncode}): {done.stdout[-500:]} {done.stderr[-1500:]}") from None


def _live(*args: Any) -> Dict[str, Any]:
    code, reply = _python(["live", *map(str, args)])
    assert code == 0, (args, reply)
    return reply


def _log_lines(path: Path) -> List[str]:
    return path.read_bytes().replace(b"\0", b"").decode("utf-8", "replace").splitlines()


@pytest.fixture(scope="module")
def v3(lazpy_core: Path) -> Iterator[Dict[str, Any]]:
    app, work, core = _app("testapp"), _work("v3"), _core(lazpy_core)
    got: Dict[str, Any] = {"film": work / "film.png"}
    with pytest.MonkeyPatch.context() as patch:
        patch.setenv("LAZ_LIVE_DIR", str(work / "live"))
        patch.setenv("LAZ_CORE", str(core))
        _live("start", "v3", app, "--sd-seed", _view_seed(work, sys=1), "--log", "testapp/log.txt", "--rewind")

        def do(frames: int) -> Dict[str, Any]:
            return _live("do", "v3", f"wait {frames}", "--embed", "none")

        try:
            do(60)
            got["unwatched"] = _python(["live", "textures", "v3"])
            _live("set", "v3", "textures=on", f"battery={BATTERY}", f"slider={SLIDER}")
            _live("record", "v3", got["film"])
            do(30)
            got["textures"] = _live("textures", "v3")
            got["depth"] = _live("depth", "v3")
            do(30)
            got["record"] = _live("record", "v3", "--stop")
            _live("set", "v3", "lid=closed")
            do(20)
            got["back"] = _live("back", "v3", 30)
            got["status"] = _live("status", "v3")
            got["last"] = do(40)
            got["recipe"] = _live("recipe", "v3")
        finally:
            _python(["live", "stop", "v3", "--keep"])
        _live("copy-sd", "v3", "testapp/log.txt", work / "log.txt")    # after the end: the log is whole
        got["log"] = _log_lines(work / "log.txt")
        got["env"] = {"LAZ_CORE": str(core)}
    print("v3 recipe:", got["recipe"]["command_text"], got["recipe"]["caveats"], file=sys.stderr)
    print(Path(got["recipe"]["path"]).read_text(), file=sys.stderr)
    yield got


def test_v3_unwatched(v3: Dict[str, Any]) -> None:
    code, reply = v3["unwatched"]
    assert code == 2 and reply["error"]["message"] == \
        "switch it on first: live set v3 textures=on, then run a frame", reply


def test_v3_files(v3: Dict[str, Any]) -> None:
    textures, depth = v3["textures"], v3["depth"]
    assert not textures["skipped"] and len([row for row in textures["drawn"] if row["size"] == [32, 16]]) == 14
    assert images._decode_png(textures["path"])[0] > 0
    assert images._decode_png(depth["path"])[:2] == (depth["size"][0], depth["size"][1])


def test_v3_film(v3: Dict[str, Any]) -> None:
    assert v3["record"]["frames_recorded"] == 60                    # the frames that ran while the film was on
    data = v3["film"].read_bytes()                                 # an animated PNG: acTL holds its frame count
    assert data.startswith(b"\x89PNG")
    at, covered = 8, 0                          # equal pictures are stored once and shown longer: add up the delays
    while at < len(data):
        length, kind = struct.unpack_from(">I4s", data, at)
        if kind == b"fcTL":
            covered += struct.unpack_from(">H", data, at + 8 + 20)[0] // FPS_DEN
        at += 12 + length
    assert covered == v3["record"]["frames_recorded"], covered


def test_v3_log(v3: Dict[str, Any]) -> None:
    frames = [dict(part.split("=", 1) for part in line.split()[1:]) for line in v3["log"] if line.startswith("sys f=")]
    assert frames, v3["log"][-5:]
    offset = int(frames[-1]["f"]) - 150                            # the app's frame counter against the session's
    first = 61 + offset                                            # the first frame after the set
    wrong = [(row["f"], row["batt"], row["slider"]) for row in frames
             if (row["batt"] == str(BATTERY), row["slider"] == "500") != (int(row["f"]) >= first,) * 2]
    assert not wrong, f"first frame after the set is {first}; wrong lines: {wrong[:4]}"


def test_v3_lid(v3: Dict[str, Any]) -> None:
    frames = [line for line in v3["log"] if line.startswith("sys f=")]
    assert frames and all(" shell=1 " in line for line in frames)
    assert not [line for line in v3["log"] if line.startswith("sleep")]


def test_v3_status(v3: Dict[str, Any]) -> None:
    status = v3["status"]
    assert v3["back"]["frame"] == 110
    assert (status["lid"], status["battery"]["level"], status["slider"]) == ("open", BATTERY, SLIDER), status


@pytest.fixture(scope="module")
def v4(v3: Dict[str, Any]) -> Dict[str, Any]:
    work = _work("v4")
    reply = v3["recipe"]
    with pytest.MonkeyPatch.context() as patch:
        for key, value in v3["env"].items():
            patch.setenv(key, value)
        code, body = _python([*reply["command"][3:], "--workdir", str(work / "w"), "--json"])
    assert code == 0, body
    return {"body": body, "log": _log_lines(sd_folder(work / "w") / "testapp" / "log.txt")}


def _timeless(lines: List[str]) -> List[str]:
    return [line for line in lines if not line.startswith("start ")]        # the start line holds heap addresses


def test_v4_replay(v3: Dict[str, Any], v4: Dict[str, Any]) -> None:
    drains = [line for line in Path(v3["recipe"]["path"]).read_text().splitlines() if "drain" in line]
    live, replay = _timeless(v3["log"]), _timeless(v4["log"])
    different = next(((a, b) for a, b in zip(live, replay) if a != b), None)
    assert different is None and len(live) == len(replay), \
        f"first difference (live, replay): {different}; {len(live)} and {len(replay)} lines; drain lines: {drains}"
    shot = v4["body"]["result"]["shots"][str(v3["recipe"]["frames"])]
    for side in ("top", "bottom"):
        compared = images.compare(v3["last"]["shots"][-1][side], shot[side], max_delta=0)
        assert compared.within, f"{side} differs: {compared}; drain lines: {drains}"


# ---- V5: one file a voice ----
def _samples(audio: Any) -> "array[int]":
    return array("h", audio.tobytes())


def _left(path: Path) -> Tuple[List[int], int]:
    with wave.open(str(path), "rb") as handle:
        data = array("h", handle.readframes(handle.getnframes()))
        return data[0::2].tolist(), handle.getframerate()


def _level(path: Path, hertz: float) -> float:
    """The amplitude of the tone at ``hertz`` on the left channel (one bin of a Fourier transform)."""
    samples, rate = _left(path)
    assert samples, f"no sound in {path}"
    step = 2.0 * math.pi * hertz / rate
    real = sum(value * math.cos(step * n) for n, value in enumerate(samples))
    imag = sum(value * math.sin(step * n) for n, value in enumerate(samples))
    return 2.0 * math.hypot(real, imag) / len(samples)


@pytest.fixture(scope="module")
def v5(lazpy_core: Path) -> Dict[str, Any]:
    app, work, core = _app("testapp-tone"), _work("v5"), _core(lazpy_core)
    seed = work / "seed"
    write_component(seed)
    (seed / "tone").mkdir(parents=True, exist_ok=True)
    (seed / "tone" / "control.txt").write_text("voices=2\n")
    with Emulator(app, work / "w", core=core, sd_seed=seed) as emu:
        emu.run(STATE_FRAME)
        state = emu.save_raw_state()
        before = emu.frame_total
        made = emu.voices.stems(work / "stems", STEM_FRAMES)
        drained = emu.frame_total - before
        after = _samples(emu.run(10, audio=True).audio)
        emu.load_raw_state(state)
        if drained:
            emu.run(drained)
        plain = _samples(emu.run(10, audio=True).audio)
    print(f"v5: drained {drained}, rest {made.rest}, clipped {made.clipped}, voices {sorted(made.files)}",
          file=sys.stderr)
    return {"made": made, "after": after, "plain": plain}


def test_v5_stems(v5: Dict[str, Any]) -> None:
    made = v5["made"]
    assert sorted(made.files) == [0, 1] and made.rest <= 2, made
    assert _level(made.files[1], 880) > 2000 and _level(made.files[0], 880) < 200
    assert _level(made.mix, 880) > 2000


def test_v5_after(v5: Dict[str, Any]) -> None:
    after, plain = v5["after"], v5["plain"]
    assert max(after, default=0) > 1000, "no sound after the stems"
    different = sum(a != b for a, b in zip(after, plain))
    assert len(after) == len(plain) and not different, f"{len(after)} and {len(plain)} samples, {different} differ"
