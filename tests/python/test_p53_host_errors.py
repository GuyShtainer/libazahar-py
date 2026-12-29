"""A3's fast half: the crash details of a batch reply reach ``GuestError``, its first line, and a pickled copy."""
import pickle

from libazahar import _abi
from libazahar._client import WorkerClient
from libazahar.errors import GuestError
from libazahar.results import MemoryFault, RunResult


def reply(err_type=b"Undefined Instruction", tid=1):
    raw = _abi.Result()
    raw.err_type, raw.err_pc, raw.err_lr, raw.err_tid = err_type, 0x00111510, 0x001019E8, tid
    return bytes(raw)


def crash(tmp_path, payload, fault=None):
    client = WorkerClient(tmp_path, tmp_path / "map", tmp_path / "host.log", {})
    client._proc = client._conn = type("Pipe", (), {"send": lambda self, message: None})()
    client._wait = lambda op, wait, before: ("ok", payload)
    client.request("run", (), None)
    result = RunResult(frames=3, stopped_by="guest_error", first_frame=1, last_frame=3, frame_total=3, vblanks=3,
                       wall_s=0.0, message="Fatal Error encountered (14): Thread: x", fault=fault)
    return client.annotate(GuestError(result.message, result))


def test_the_first_line_names_type_place_thread_and_fault(tmp_path):
    fault = MemoryFault(addr=0, pc=0x00111500, kind="load", size=4, frame=3, count=1)
    error = crash(tmp_path, reply(), fault)
    assert (error.exception, error.pc, error.lr, error.thread, error.fault) == \
        ("Undefined Instruction", 0x00111510, 0x001019E8, 1, fault)
    assert str(error).splitlines()[:2] == [
        "the program crashed: Undefined Instruction at 0x00111510, thread 1; "
        "first fault: read of 0x00000000 near 0x00111500", "Fatal Error encountered (14): Thread: x"]
    error.where = "hidScanInput+0x8"
    assert "at 0x00111510 (hidScanInput+0x8), thread 1" in str(error)
    copy = pickle.loads(pickle.dumps(error))
    assert str(copy) == str(error) and (copy.where, copy.pc, copy.fault) == (error.where, error.pc, fault)


def test_without_a_report_the_message_stays_as_it_was(tmp_path):
    error = crash(tmp_path, (reply(err_type=b"", tid=-1), b""))     # also the shape of a wireless batch's reply
    assert (error.exception, error.pc, error.thread, error.where) == (None, None, None, None)
    assert str(error).startswith("Fatal Error encountered")
