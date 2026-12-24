"""Row U5 of phase 20 (no callback, no cost): a run with no hook sends the worker exactly what 1.6.0 sent.

``tests/data/p20/run_request.json`` holds that request, taken from the 1.6.0 run path for ``RUN_ARGS`` below. The two
paths inside a request belong to the test's folder: each is checked by itself and left out of the stored bytes.
"""
import ctypes
import json
from pathlib import Path

from libazahar import _abi
from libazahar.inputs import Circle, CStick, Touch, Buttons
from libazahar.nfc import make_test_tag

from test_audio import FakeClient, make_emulator

GOLDEN = Path(__file__).resolve().parents[1] / "data" / "p20" / "run_request.json"
FRAMES_BEFORE = 100
PICTURE = (2, 2, bytes(range(12)))

RUN_ARGS = dict(
    inputs=[(2, Buttons.A | Buttons.UP), (3, Touch(10, 20)), (4, Circle(-300, 400)), (5, CStick(500, -600)),
            (6, Touch.up)],
    shots=[7, 1], stop_file="app/log.txt", stop_text="ready", stop_every=5, stop_new=True, debug_text="boom",
    wall_limit=2.5, timeout=12.5, watch=[(0x00100000, 2), (0x00100100, 1)], watch_every=3, audio=True,
    exact_inputs=True, stop_on_fault=True, camera=[(2, PICTURE, "inner")], nfc=[(3, make_test_tag()), (8, None)])


class RequestClient(FakeClient):
    """test_audio's fake client, for a request that has both a capture file and device events."""

    final_frame_total = FRAMES_BEFORE

    def request(self, op, args, wait, frame_before=0):
        self.requests.append((op, args, wait, frame_before))
        open(args[2], "wb").close()
        return "ok", (bytes(_abi.Result()), 0, 32728)


def sent_request(folder):
    """One run with every argument set, as JSON data (the folder's two paths checked and taken out)."""
    client = RequestClient()
    make_emulator(folder, client).run(10, **RUN_ARGS)
    (op, args, wait, frame_before), = client.requests
    records, batch_bytes, audio_path, events = args
    batch = bytearray(batch_bytes)
    field = _abi.Batch.shot_dir
    assert _abi.Batch.from_buffer_copy(batch_bytes).shot_dir == str(folder / "shots").encode()
    batch[field.offset:field.offset + field.size] = bytes(field.size)
    assert len(batch) == ctypes.sizeof(_abi.Batch)
    assert audio_path == str(folder / "audio.raw")
    return {"op": op, "arguments": len(args), "records": records.hex(), "batch": bytes(batch).hex(),
            "events": [[*event[:5], None if event[5] is None else event[5].hex()] for event in events],
            "wait": [wait.heartbeat, wait.first_heartbeat, wait.total], "frame_before": frame_before}


def test_u5_a_run_with_no_hook_sends_the_1_6_0_request(tmp_path):
    assert sent_request(tmp_path) == json.loads(GOLDEN.read_text(encoding="ascii"))
