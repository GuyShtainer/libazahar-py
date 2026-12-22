"""Phase 16 lane QL, emulator tier: a live session's camera and tag changes replay exactly with the recipe's ``run`` command
(T14), and a lazpy.4 core refuses them while the session lives on (T15).

The guest is ``testapp-camnfc``. The witness of a replay is its ``g_camnfc`` (42 words, read after the last frame), the
last frame's picture and, for the tag, the guest's own log. Slow: run under the Mac lock."""
from __future__ import annotations

import os
import struct
from pathlib import Path
from typing import Any, Dict, List

import pytest

import gate_p16_a
import gate_p16_c
from libazahar import images, make_test_tag
from libazahar.emulator import sd_folder
from p16live import need_p16_core
from test_live_recipe_live import do, replay
from test_live_session_live import cli, note  # noqa: F401  (cli is a fixture)
from test_p16_camera_live import noise, write_png
from test_p16_nfc_live import APP_AREA, serial_of

pytestmark = pytest.mark.slow

WORDS = struct.calcsize(gate_p16_a.FMT)
OLD_CORE = "camera / nfc needs core lazpy.5"


def start(cli: Any, app: tuple, tmp_path: Path, name: str, control: str, *flags: Any) -> None:
    """A session of the camera and NFC test app that reads ``g_camnfc`` after every ``do``."""
    program, elf = app
    code, ready, _ = cli("live", "start", name, program, "--elf", elf, "--watch", f"g_camnfc:{WORDS}",
                         "--sd-seed", gate_p16_a.seed(tmp_path, name, control), *flags)
    assert code == 0, ready


def ok(cli: Any, *args: Any) -> Dict[str, Any]:
    code, reply, _ = cli("live", *args)
    assert code == 0, reply
    return reply


def guest_words(data: str) -> Dict[str, int]:
    return dict(zip(gate_p16_a.NAMES, struct.unpack(gate_p16_a.FMT, bytes.fromhex(data))))


def assert_replays(cli: Any, name: str, tmp_path: Path, last: Dict[str, Any], segment: int) -> Dict[str, int]:
    """Run the segment's recipe command: its guest words and its last picture equal ``last``, the segment's last ``do``.
    Returns the words."""
    folder = tmp_path / f"segment-{segment}"
    folder.mkdir()
    reply, body, _ = replay(cli, name, folder, segment)
    note(f"p16 {name} segment {segment}: T={reply['frames']} caveats={reply['caveats']} command={reply['command_text']}")
    assert body["returncode"] == 0 and body["result"]["frames"] == reply["frames"], body
    live, again = guest_words(last["watch"][0]["hex"]), guest_words(body["watch"][-1]["data"][0])
    assert live == again, {key: (live[key], again[key]) for key in live if live[key] != again[key]}
    shot = body["result"]["shots"][str(reply["frames"])]
    for side in ("top", "bottom"):
        compared = images.compare(last["shots"][-1][side], shot[side], max_delta=0)
        assert compared.within and compared.pixels == 0, f"{side} differs: {compared}"
    return live


def test_t14_a_picture_change_replays_in_both_segments(cli, camnfc_app, tmp_path: Path) -> None:
    need_p16_core(Path(os.environ["LAZ_CORE"]))
    first, second = noise(141), noise(142)
    a, b = write_png(tmp_path / "a.png", first), write_png(tmp_path / "b.png", second)
    state = tmp_path / "s.state"
    start(cli, camnfc_app, tmp_path, "cam", "mode=camera\n", "--camera", a)
    assert guest_words(do(cli, "cam", "wait 60")["watch"][0]["hex"])["crc"] == gate_p16_c.r565(first)
    ok(cli, "save-state", "cam", state, "--embed", "none")
    ok(cli, "camera", "cam", b)
    end_1 = do(cli, "cam", "wait 60")
    ok(cli, "load-state", "cam", state, "--embed", "none")
    end_2 = do(cli, "cam", "wait 60")
    for segment, last in ((1, end_1), (2, end_2)):
        words = assert_replays(cli, "cam", tmp_path, last, segment)
        assert words["crc"] == gate_p16_c.r565(second), f"segment {segment} does not show the second picture"
    lines = Path(ok(cli, "recipe", "cam", "--segment", "2")["path"]).read_text(encoding="utf-8").splitlines()
    shown = [line for line in lines if line.startswith("# camera: ")]
    copy = ok(cli, "camera", "cam", b)["picture"]           # the session's copy of the second picture
    assert len(shown) == 3 and all(f"={copy} sha256=" in line for line in shown), shown


def test_t14_a_tag_placed_and_taken_off_replays(cli, camnfc_app, tmp_path: Path) -> None:
    need_p16_core(Path(os.environ["LAZ_CORE"]))
    path, out = tmp_path / "tag.bin", tmp_path / "after.bin"
    tag = make_test_tag(path, serial=0x14000007)
    start(cli, camnfc_app, tmp_path, "tag", gate_p16_c.NFC_CONTROL)
    do(cli, "tag", "wait 60")
    placed = ok(cli, "nfc", "tag", "place", path)
    do(cli, "tag", "wait 120")
    assert ok(cli, "nfc", "tag", "state")["tag_on"] is True
    removed = ok(cli, "nfc", "tag", "remove", "--out", out)
    last = do(cli, "tag", "wait 30")
    assert (placed["frame"], removed["frame"]) == (61, 181)
    assert out.read_bytes()[APP_AREA] == b"\xD8" * 0xD8, "what the guest wrote is in the file"
    copied = tmp_path / "live-log.txt"
    ok(cli, "copy-sd", "tag", "camnfc/log.txt", copied)
    assert_replays(cli, "tag", tmp_path, last, 1)
    live = copied.read_text(encoding="utf-8")
    again = (sd_folder(tmp_path / "segment-1" / "replay-tag") / "camnfc" / "log.txt").read_text(encoding="utf-8")
    assert gate_p16_c.log_words(live, "serial") == [serial_of(tag)]
    rows: List[str] = live.splitlines()
    note(f"p16 tag log: live {len(rows)} lines, replay {len(again.splitlines())}")
    assert rows == again.splitlines()[:len(rows)]
    assert len(again.splitlines()) - len(rows) <= 1, "only the live copy's last line may still be on its way to the card"


def test_t15_an_older_core_refuses_and_the_session_lives_on(cli, monkeypatch, camnfc_app, old4_core, tmp_path: Path) -> None:
    monkeypatch.setenv("LAZ_CORE", str(old4_core))
    picture, tag = write_png(tmp_path / "a.png", noise(151)), tmp_path / "tag.bin"
    make_test_tag(tag)
    start(cli, camnfc_app, tmp_path, "old", gate_p16_c.NFC_CONTROL)
    do(cli, "old", "wait 10")
    for words in (("camera", "old", picture), ("nfc", "old", "place", tag), ("nfc", "old", "state")):
        code, reply, _ = cli("live", *words)
        assert code == 13 and OLD_CORE in reply["error"]["message"], reply
    assert do(cli, "old", "wait 10")["frame_total"] == 20
    code, reply, _ = cli("run", camnfc_app[0], "--workdir", tmp_path / "run", "--frames", 5, "--nfc", tag, "--json")
    assert code == 13 and OLD_CORE in str(reply), reply
