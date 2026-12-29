"""A stand-in worker for the ``_client.py`` tests. Run as: fakeworker.py <mode> <fd> <map> <pkg_parent>.

Modes: crashworker (the real worker loop with two ops that crash it), ok, p20, exit10, exit11, segv, hang, eof, die_at_start. It speaks the real protocol (hello first, then
(op, args) requests, replies ("ok", payload)) and keeps a small ``host.map`` at the real offsets.
"""
import json
import mmap
import os
import signal
import struct
import sys
import time

MODE, FD, MAP_PATH, PKG = sys.argv[1], int(sys.argv[2]), sys.argv[3], sys.argv[4]
sys.path.insert(0, PKG)
if sys.platform == "win32":
    import ctypes
    from multiprocessing.connection import PipeConnection as Connection  # noqa: E402

    ctypes.WinDLL("kernel32").SetErrorMode(0x8003)      # a crash ends the process at once: no WER box
else:
    from multiprocessing.connection import Connection  # noqa: E402

from libazahar import _abi, _map  # noqa: E402

if sys.platform != "win32":         # like the real worker: end when the parent dies, even inside a batch
    from libazahar import _worker  # noqa: E402

    _worker.start_parent_watch(os.getppid())


def open_map():
    """Create a full-size map with the magic; returns the writable mmap."""
    with open(MAP_PATH, "wb") as handle:
        handle.truncate(_map.SIZE)
    handle = open(MAP_PATH, "r+b")
    view = mmap.mmap(handle.fileno(), 0)
    view[:8] = _map.MAGIC
    struct.pack_into("<I", view, _map.PID, os.getpid())
    return view


def put(view, fmt, offset, value):
    struct.pack_into(fmt, view, offset, value)


def message(view, text):
    raw = text.encode()
    view[_map.MSG:_map.MSG + len(raw)] = raw
    put(view, "<I", _map.MSG_LEN, len(raw))


def sidecar(name):
    with open(MAP_PATH + "." + name, "w") as handle:
        handle.write(repr(time.time()))


def beat(view):
    (value,) = struct.unpack_from("<Q", view, _map.HEARTBEAT)
    put(view, "<Q", _map.HEARTBEAT, value + 1)


def frames_total(view):
    return struct.unpack_from("<q", view, _map.FRAME_TOTAL)[0]


def handle_run(view, conn):
    total = frames_total(view)
    if MODE == "exit10":
        put(view, "<q", _map.FRAME_TOTAL, total + 7)
        message(view, "boom")
        put(view, "<i", _map.EXIT_CODE, 10)
        os._exit(10)
    if MODE == "exit11":
        message(view, "Fatal Error encountered (14)")
        os._exit(11)
    if MODE == "segv":
        sidecar("died")
        if sys.platform == "win32":
            # ctypes turns a real access violation into a Python exception, so end the process with that NTSTATUS
            kernel32 = ctypes.WinDLL("kernel32")
            kernel32.GetCurrentProcess.restype = ctypes.c_void_p
            kernel32.TerminateProcess.argtypes = [ctypes.c_void_p, ctypes.c_uint]
            kernel32.TerminateProcess(kernel32.GetCurrentProcess(), 0xC0000005)
        else:
            os.kill(os.getpid(), signal.SIGUSR2)   # not SIGSEGV: no crash report (proc_helpers.CRASH_SIGNAL)
        time.sleep(30)
    if MODE == "hang":
        for _ in range(5):
            beat(view)
            time.sleep(0.1)
        sidecar("stopped")
        time.sleep(3600)
    if MODE == "eof":
        conn.close()
        os._exit(0)
    beat(view)
    put(view, "<q", _map.FRAME_TOTAL, total + 5)
    return b"result"


CAPTURE = {"path": None, "frames": 0}


def scripted_run(view, args):
    """One batch of mode p20: the reply of the next script step."""
    with open(MAP_PATH + ".script") as handle:
        steps = json.load(handle)
    step = steps.pop(0) if steps else {}
    with open(MAP_PATH + ".script", "w") as handle:
        json.dump(steps, handle)
    if "err" in step:
        return ("err", *step["err"])
    frames = step.get("frames", _abi.Batch.from_buffer_copy(args[1]).frames)
    total = frames_total(view)
    beat(view)
    put(view, "<q", _map.FRAME_TOTAL, total + frames)
    if CAPTURE["path"]:
        CAPTURE["frames"] += frames
        with open(CAPTURE["path"], "ab") as handle:
            handle.write(struct.pack("<hh", 1, -1) * frames)
    result = _abi.Result(frames_run=frames, stop_reason=step.get("stop", 0), first_frame=total + 1,
                         last_frame=total + frames, vblanks=frames, wall_s=0.001, frame_open=step.get("open", 0))
    return "ok", bytes(result)


def scripted(view, op, args):
    """The reply of one request in mode p20."""
    with open(MAP_PATH + ".ops", "a") as handle:
        handle.write(op + "\n")
    if op == "run":
        return scripted_run(view, args)
    if op == "audio_start":
        CAPTURE.update(path=args[0], frames=0)
        open(args[0], "wb").close()
    if op in ("audio_count", "audio_stop"):
        reply = CAPTURE["frames"], 32728
        if op == "audio_stop":
            CAPTURE["path"] = None
        return "ok", reply
    return "ok", None


def crash_worker():
    """The real ``_worker.main`` with the real host library and no core. First a C exit handler on the crash signals:
    no run of this opens a crash window, whatever the worker installs after it is broken or not."""
    import ctypes

    from libazahar import _worker

    libc = ctypes.CDLL(None)
    libc.signal.argtypes = [ctypes.c_int, ctypes.c_void_p]
    for number in (signal.SIGILL, signal.SIGTRAP, signal.SIGABRT, signal.SIGFPE, signal.SIGBUS, signal.SIGSEGV):
        libc.signal(number, ctypes.cast(libc._exit, ctypes.c_void_p))
    _worker._OPS["poke"] = lambda lib, args: ctypes.memset(args[0], 0, 1)
    _worker._OPS["sigbus"] = lambda lib, args: os.kill(os.getpid(), signal.SIGBUS) or time.sleep(30)
    del sys.argv[3:]                    # the worker reads argv[3] as its slot's lock fd
    return _worker.main(FD)


def main():
    if MODE == "crashworker":
        sys.exit(crash_worker())
    if MODE == "die_at_start":
        os._exit(3)
    view = open_map()
    conn = Connection(FD)
    conn.send(("hello", 0))
    for _ in range(1 << 20):
        try:
            op, args = conn.recv()
        except EOFError:
            return 0
        if MODE == "p20" and op != "close":
            conn.send(scripted(view, op, args))
            continue
        if op == "run":
            reply = handle_run(view, conn)
        elif op == "net_run":
            reply = handle_run(view, conn), args[2]
        elif op == "save_state" and MODE == "exit10":
            message(view, "exiting during the drain")
            os._exit(10)
        elif op == "probe":
            reply = bytes((args[1] + 7) // 8)
        elif op == "echo":
            reply = args
        else:
            reply = None
        conn.send(("ok", reply))
        if op == "close":
            return 0
    return 1


sys.exit(main())
