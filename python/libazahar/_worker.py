"""The worker process: one libazhost instance, driven over a pipe (docs/plans/phase-d.md 4.3).

Started by ``_client.py`` as ``python -I -c ... main(fd)``. Every request is one ctypes call (except ``start``).
"""
from __future__ import annotations

import ctypes
import hashlib
import faulthandler
import functools
import os
import re
import select
import sys
import threading
import time
from multiprocessing.connection import Connection
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

from . import _abi, _host, _paths
from ._model import TIMES, times_key
from .errors import HostCallError, LibAzaharError
from .nfc import TAG_SIZE

__all__ = ["main", "option_plan"]

_WIN = sys.platform == "win32"
if _WIN:
    from multiprocessing.connection import PipeConnection
MAX_REQUESTS = 1 << 40
_REC_BYTES = 4 * _abi.AZH_INPUT_INTS
MAC_BYTES = 6
NET_TAKE_BYTES = 8 * 1024 * 1024         # as large as the host's own packet buffer, so a take always fits


def _c_str(text: str) -> bytes:
    return text.encode("utf-8")


def option_plan(is_lazpy: bool, lazpy_options: Sequence[Tuple[str, str]],
                options: Sequence[Tuple[str, str]]) -> List[Tuple[str, str]]:
    """The order options are set in: our core's own lines first (only on our core, the stock core refuses them), then
    the profile and the caller's options (later wins)."""
    return (list(lazpy_options) if is_lazpy else []) + list(options)


def _refuse_old_core(lib: ctypes.CDLL, core: str) -> None:
    """A BootError when the core in a default place is older than the pinned release (plan 5.3): an error, not a warning,
    because the version line in ``host.log`` was overlooked. A stock core has no ``lazpy.N`` and goes on."""
    needed = _paths.core_pin(Path(core))
    if needed is None:
        return
    has = re.search(r"lazpy\.(\d+)", _stats(lib)["core_version"])
    if has and int(has.group(1)) < needed:
        raise HostCallError(_abi.AZH_E_BOOT, f"the core at {core} is lazpy.{has.group(1)}, this libazahar needs "
                            f"lazpy.{needed}: run tools/fetch.sh --lazpy-core --force (or python -m libazahar fetch), "
                            "or name a core with LAZ_CORE")


def _op_start(lib: ctypes.CDLL, args: Tuple[Any, ...]) -> Any:
    core, sysdir, log, mapfile, options, app, state, lazpy_options = args[:8]
    mic_raw = args[8] if len(args) > 8 else None        # a 48 kHz mono s16le file: given before the boot, the host answers the core's mic request
    debug_options = args[9] if len(args) > 9 else ()    # boot options only core lazpy.4 knows (home, exact watch)
    _host.call(lib, "azh_open", _c_str(core), _c_str(sysdir), _c_str(log), _c_str(mapfile))
    _refuse_old_core(lib, core)
    for key, value in option_plan(_stats(lib)["is_lazpy_core"], lazpy_options, options):
        _host.call(lib, "azh_set_option", _c_str(key), _c_str(value))
    for key, value in debug_options:
        _set_lazpy4_option(lib, key, value)
    if mic_raw is not None:
        _host.call(lib, "azh_mic_feed", _c_str(mic_raw))
    _host.call(lib, "azh_boot", _c_str(app), _c_str(state) if state else None)
    return _stats(lib)


LAZPY10_OPTIONS = ("citra_lazpy_stay", "citra_lazpy_3dsx_memory", "citra_lazpy_net")


LAZPY11_OPTIONS = ("citra_lazpy_strict", times_key("sd"))


LAZPY12_OPTIONS = tuple(times_key(name) for name in TIMES if name not in ("sd", "draw"))


LAZPY14_OPTIONS = (times_key("draw"),)


LAZPY16_OPTIONS = ("citra_lazpy_align_stop",)


def _set_lazpy4_option(lib: ctypes.CDLL, key: str, value: str) -> None:
    """One boot option of our core; a core that refuses the key is a NeedsLazpyCore (AZH_E_NEEDS_LAZPY_CORE)."""
    since = "lazpy.9" if key == "citra_lazpy_speedup" else "lazpy.4"
    if key in LAZPY10_OPTIONS or (key, value) == ("citra_lazpy_home", "hold"):
        since = "lazpy.10"
    if key in LAZPY11_OPTIONS:
        since = "lazpy.11"
    if key in LAZPY12_OPTIONS:
        since = "lazpy.12"
    if key in LAZPY14_OPTIONS:
        since = "lazpy.14"
    if key in LAZPY16_OPTIONS:
        since = "lazpy.16"
    try:
        _host.call(lib, "azh_set_option", _c_str(key), _c_str(value))
    except HostCallError as exc:
        raise HostCallError(_abi.AZH_E_NEEDS_LAZPY_CORE,
                            f"{key} needs core {since} or later (the core refused it: {exc.text})") from None


def _stats(lib: ctypes.CDLL) -> Dict[str, Any]:
    out = _abi.Stats()
    _host.call(lib, "azh_stats", ctypes.byref(out))
    return {"frames": out.frames, "wall_s": out.wall_s, "user_s": out.user_s, "sys_s": out.sys_s,
            "peak_rss": out.peak_rss, "core_name": out.core_name.decode("utf-8", "replace"),
            "core_version": out.core_version.decode("utf-8", "replace"), "is_lazpy_core": bool(out.is_lazpy_core)}


def _byte_pointer(data: Optional[bytes]) -> Any:
    """A byte pointer to ``data`` itself, no copy (None gives NULL). The caller keeps ``data`` alive while it is used."""
    return None if data is None else ctypes.cast(ctypes.c_char_p(data), ctypes.POINTER(ctypes.c_uint8))


def _event_array(events: Sequence[Tuple[int, int, int, int, int, Optional[bytes]]]) -> Any:
    """The ``azh_event`` array of ``(frame, kind, cam, w, h, bytes or None)`` tuples. Its ``data`` fields point into the
    tuples' bytes, so ``events`` must outlive the ``azh_run`` that reads the array."""
    out = (_abi.Event * len(events))()
    for event, (frame, kind, cam, width, height, data) in zip(out, events):
        event.frame, event.kind, event.cam, event.w, event.h = frame, kind, cam, width, height
        event.len = 0 if data is None else len(data)
        event.data = ctypes.cast(_byte_pointer(data), ctypes.c_void_p) if data is not None else None
    return out


def _run_batch(lib: ctypes.CDLL, records: bytes, batch_bytes: bytes) -> _abi.Result:
    """One ``azh_run`` of the packed input ``records`` and the packed ``azh_batch``."""
    count = len(records) // _REC_BYTES
    buf = ctypes.create_string_buffer(bytes(records), max(len(records), 1))
    batch = _abi.Batch.from_buffer_copy(batch_bytes)
    result = _abi.Result()
    _host.call(lib, "azh_run", buf if count else None, count, ctypes.byref(batch),
               ctypes.byref(result))
    return result


def _op_run(lib: ctypes.CDLL, args: Tuple[Any, ...]) -> Any:
    """One batch. With a third argument (a file path, or None) the batch's audio is captured there and the reply is
    ``(result bytes, stereo frames, rate)``; without it the reply is the result bytes alone. The optional fourth is the
    batch's camera and NFC events, ``(frame, kind, cam, w, h, bytes or None)`` each."""
    records, batch_bytes = args[0], args[1]
    audio_path = args[2] if len(args) > 2 else None
    events = args[3] if len(args) > 3 else ()
    event_array = _event_array(events)      # this and ``events`` stay referenced until azh_run has returned
    if audio_path:
        _host.call(lib, "azh_audio_capture", _c_str(audio_path))
    try:
        if events:
            _host.call(lib, "azh_events", event_array, len(events))
        result = _run_batch(lib, records, batch_bytes)
        if not audio_path:
            return bytes(result)
        frames, rate = ctypes.c_int64(0), ctypes.c_int32(0)
        _host.call(lib, "azh_audio_info", ctypes.byref(frames), ctypes.byref(rate))
        return bytes(result), int(frames.value), int(rate.value)
    finally:
        if audio_path:
            lib.azh_audio_capture(None)     # stop and close the file; a failure here must not hide the real error


def _op_audio_start(lib: ctypes.CDLL, args: Tuple[Any, ...]) -> None:
    """Capture the sound of the batches from now on into the file ``args[0]`` (a split run: one capture, many batches)."""
    (path,) = args
    _host.call(lib, "azh_audio_capture", _c_str(path))


def _audio_info(lib: ctypes.CDLL) -> Tuple[int, int]:
    frames, rate = ctypes.c_int64(0), ctypes.c_int32(0)
    _host.call(lib, "azh_audio_info", ctypes.byref(frames), ctypes.byref(rate))
    return int(frames.value), int(rate.value)


def _op_audio_count(lib: ctypes.CDLL, args: Tuple[Any, ...]) -> Tuple[int, int]:
    """``(stereo frames, rate)`` of the capture so far; the capture stays on."""
    return _audio_info(lib)


def _op_audio_stop(lib: ctypes.CDLL, args: Tuple[Any, ...]) -> Tuple[int, int]:
    """End the capture: ``(stereo frames, rate)``; the file is closed in every case."""
    try:
        return _audio_info(lib)
    finally:
        lib.azh_audio_capture(None)     # a failure here must not hide the real error


def _op_events_check(lib: ctypes.CDLL, args: Tuple[Any, ...]) -> None:
    """Give the host a whole run's camera and NFC events and take them back: an old core, or a list over the limit,
    is refused here, before any frame runs."""
    (events,) = args
    event_array = _event_array(events)
    _host.call(lib, "azh_events", event_array, len(events))
    _host.call(lib, "azh_events", None, 0)


def _op_net_enable(lib: ctypes.CDLL, args: Tuple[Any, ...]) -> None:
    """Switch local wireless on with the 6-byte address ``args[0]``, or off with None. An all-zero address is refused here,
    because the host does not check it: a copy that is still connecting would take another's node list as its own."""
    (mac,) = args
    if mac is not None and (len(mac) != MAC_BYTES or not any(mac)):
        raise ValueError(f"an address is {MAC_BYTES} bytes and not all zero")
    _host.call(lib, "azh_net_enable", _byte_pointer(mac))


def _op_net_state(lib: ctypes.CDLL, args: Tuple[Any, ...]) -> Tuple[int, int, int, int]:
    """``(open, open by the guest, connection status, node id)`` of local wireless."""
    out = (ctypes.c_int32 * 4)()
    _host.call(lib, "azh_net_state", out)
    return int(out[0]), int(out[1]), int(out[2]), int(out[3])


@functools.lru_cache(maxsize=None)
def _net_take_buffer() -> Any:
    """The buffer packets are taken into: made at the first ``net_run``, then used for the worker's whole life."""
    return (ctypes.c_uint8 * NET_TAKE_BYTES)()


def _op_net_run(lib: ctypes.CDLL, args: Tuple[Any, ...]) -> Tuple[bytes, bytes]:
    """One batch between the packets it gets and the packets it sent: ``(records, batch bytes, packets)`` in,
    ``(result bytes, packets out)`` back. No packets, no put: the host refuses even an empty one while a frame is open.
    A failed put raises before the batch runs and must not be sent again (the packets before the refused one are in the
    guest); after a failed batch there is nothing to take."""
    records, batch_bytes, packets = args
    if packets:
        _host.call(lib, "azh_net_put", _byte_pointer(packets), len(packets))
    result = _run_batch(lib, records, batch_bytes)
    buf, length = _net_take_buffer(), ctypes.c_int32(0)
    _host.call(lib, "azh_net_take", buf, NET_TAKE_BYTES, ctypes.byref(length))
    return bytes(result), ctypes.string_at(buf, length.value)


def _op_set_input(lib: ctypes.CDLL, args: Tuple[Any, ...]) -> None:
    (record,) = args
    rec = (ctypes.c_int32 * _abi.AZH_INPUT_INTS)(*record)
    _host.call(lib, "azh_set_input", rec)


def _op_shot(lib: ctypes.CDLL, args: Tuple[Any, ...]) -> None:
    screens, fmt, prefix = args
    _host.call(lib, "azh_shot", screens, fmt, _c_str(prefix) if prefix else None)


def _op_save_state(lib: ctypes.CDLL, args: Tuple[Any, ...]) -> int:
    k = ctypes.c_int32(0)
    _host.call(lib, "azh_save_state", _c_str(args[0]), ctypes.byref(k))
    return int(k.value)


def _op_load_state(lib: ctypes.CDLL, args: Tuple[Any, ...]) -> None:
    _host.call(lib, "azh_load_state", _c_str(args[0]))


def _op_raw_save(lib: ctypes.CDLL, args: Tuple[Any, ...]) -> bytes:
    """An in-memory state as bytes (no SD folder); the host's buffer is copied, then freed."""
    ptr, size, k = ctypes.c_void_p(None), ctypes.c_size_t(0), ctypes.c_int32(0)
    _host.call(lib, "azh_state_mem_save", ctypes.byref(ptr), ctypes.byref(size), ctypes.byref(k))
    try:
        return ctypes.string_at(ptr.value, size.value)
    finally:
        lib.azh_state_mem_free(ptr)


def _op_raw_load(lib: ctypes.CDLL, args: Tuple[Any, ...]) -> None:
    (data,) = args
    if not isinstance(data, (bytes, bytearray, memoryview)):
        raise TypeError("raw_load: a bytes object is required")
    _host.call(lib, "azh_state_mem_load", bytes(data), len(data))


def _op_read(lib: ctypes.CDLL, args: Tuple[Any, ...]) -> bytes:
    addr, length = args
    buf = ctypes.create_string_buffer(length)
    _host.call(lib, "azh_read", addr, length, buf)
    return buf.raw


def _op_write(lib: ctypes.CDLL, args: Tuple[Any, ...]) -> None:
    addr, data = args
    buf = ctypes.create_string_buffer(bytes(data), max(len(data), 1))
    _host.call(lib, "azh_write", addr, len(data), buf)


def _op_threads(lib: ctypes.CDLL, args: Tuple[Any, ...]) -> bytes:
    """Every guest thread as packed azh_thread records; retries with the host's count when the buffer was short."""
    cap = 64
    for _ in range(4):
        buf = (_abi.Thread * cap)()
        count = ctypes.c_int32(0)
        _host.call(lib, "azh_threads", buf, cap, ctypes.byref(count))
        if 0 <= count.value <= cap:
            return bytes(buf)[: count.value * ctypes.sizeof(_abi.Thread)]
        cap = count.value
    raise ValueError("the guest's thread count kept growing between calls")


def _op_fingerprint(lib: ctypes.CDLL, args: Tuple[Any, ...]) -> Dict[str, Any]:
    """Digests of the guest as it is, for a replay's check: one per MiB of each ``(base, size)`` window of ``args[0]``,
    the registers of every thread and the guest clock. No memory leaves the worker."""
    (windows,) = args
    memory = {}
    buf = ctypes.create_string_buffer(1 << 20)
    for base, size in windows:
        digests = []
        for off in range(0, size, 1 << 20):
            length = min(1 << 20, size - off)
            _host.call(lib, "azh_read", base + off, length, buf)
            digests.append(hashlib.blake2b(memoryview(buf)[:length], digest_size=16).digest())
        memory[base] = digests
    record = ctypes.sizeof(_abi.Thread)
    packed = _op_threads(lib, ())
    threads = {}
    for start in range(0, len(packed), record):
        tid = _abi.Thread.from_buffer_copy(packed, start).tid
        threads[tid] = _op_regs(lib, (tid,))
    return {"memory": memory, "threads": threads, "cycles": _op_cycles(lib, ())}


def _op_reset(lib: ctypes.CDLL, args: Tuple[Any, ...]) -> None:
    _host.call(lib, "azh_reset")


def _op_probe(lib: ctypes.CDLL, args: Tuple[Any, ...]) -> bytes:
    """The page bitmap of ``pages`` guest pages from ``addr`` (bit i of byte i // 8: page i is mapped)."""
    addr, pages = args
    buf = ctypes.create_string_buffer(max((pages + 7) // 8, 1))
    _host.call(lib, "azh_mem_probe", addr, pages, buf)
    return buf.raw[: (pages + 7) // 8]


def _op_mic_feed(lib: ctypes.CDLL, args: Tuple[Any, ...]) -> None:
    """Swap the microphone feed to the raw file ``args[0]``; None gives silence. The host copies the file."""
    (path,) = args
    _host.call(lib, "azh_mic_feed", _c_str(path) if path else None)


def _op_mic_info(lib: ctypes.CDLL, args: Tuple[Any, ...]) -> Tuple[int, int, int, int]:
    """``(delivered, due, state, bytes)`` of the microphone feed."""
    delivered, due, state, live = ctypes.c_int64(0), ctypes.c_int64(0), ctypes.c_int32(0), ctypes.c_int64(0)
    _host.call(lib, "azh_mic_info", ctypes.byref(delivered), ctypes.byref(due), ctypes.byref(state), ctypes.byref(live))
    return int(delivered.value), int(due.value), int(state.value), int(live.value)


def _op_camera(lib: ctypes.CDLL, args: Tuple[Any, ...]) -> None:
    """The picture one lens shows from now on: ``(cam, rgb or None, w, h)``; None is black. The host copies the bytes."""
    cam, rgb, width, height = args
    _host.call(lib, "azh_camera", cam, _byte_pointer(rgb), width, height)


def _op_nfc_place(lib: ctypes.CDLL, args: Tuple[Any, ...]) -> None:
    """Put the tag ``args[0]`` (bytes) on the reader; the host copies it."""
    (tag,) = args
    _host.call(lib, "azh_nfc_place", _byte_pointer(tag), len(tag))


def _op_nfc_read(lib: ctypes.CDLL, args: Tuple[Any, ...]) -> bytes:
    """The bytes of the tag on the reader, as the guest last left them."""
    out = (ctypes.c_uint8 * TAG_SIZE)()
    _host.call(lib, "azh_nfc_read", out, TAG_SIZE)
    return bytes(out)


def _op_nfc_remove(lib: ctypes.CDLL, args: Tuple[Any, ...]) -> bytes:
    """Take the tag off the reader; the reply is its bytes, read just before (the host's remove returns none)."""
    data = _op_nfc_read(lib, args)
    _host.call(lib, "azh_nfc_remove")
    return data


def _op_nfc_state(lib: ctypes.CDLL, args: Tuple[Any, ...]) -> Tuple[int, int]:
    """``(reader state 0..6, 1 when a tag is on the reader)``."""
    out = (ctypes.c_int32 * 2)()
    _host.call(lib, "azh_nfc_state", out)
    return int(out[0]), int(out[1])


def _op_regs(lib: ctypes.CDLL, args: Tuple[Any, ...]) -> Tuple[int, ...]:
    """The 84 register words of thread ``tid`` (``AZH_TID_STOPPED``: the stopped thread)."""
    (tid,) = args
    out = (ctypes.c_uint32 * _abi.AZH_REGS_N)()
    _host.call(lib, "azh_regs", tid, out)
    return tuple(int(word) for word in out)


def _op_set_reg(lib: ctypes.CDLL, args: Tuple[Any, ...]) -> None:
    tid, index, value = args
    _host.call(lib, "azh_set_reg", tid, index, value)


def _op_step(lib: ctypes.CDLL, args: Tuple[Any, ...]) -> Tuple[bytes, int]:
    """``n`` single steps; the reply is ``(result bytes, steps taken)``."""
    (count,) = args
    result, done = _abi.Result(), ctypes.c_int32(0)
    _host.call(lib, "azh_step", count, ctypes.byref(result), ctypes.byref(done))
    return bytes(result), int(done.value)


def _op_break(lib: ctypes.CDLL, args: Tuple[Any, ...]) -> int:
    """One breakpoint list change (``AZH_DBG_*``); the reply is the list length after."""
    op, addr = args
    count = ctypes.c_int32(0)
    _host.call(lib, "azh_break", op, addr, ctypes.byref(count))
    return int(count.value)


def _op_watch(lib: ctypes.CDLL, args: Tuple[Any, ...]) -> int:
    """One watchpoint list change (``AZH_DBG_*``); the reply is the list length after."""
    op, addr, length, kind = args
    count = ctypes.c_int32(0)
    _host.call(lib, "azh_watch", op, addr, length, kind, ctypes.byref(count))
    return int(count.value)


def _op_lid_set(lib: ctypes.CDLL, args: Tuple[Any, ...]) -> None:
    (is_open,) = args
    _host.call(lib, "azh_lid_set", is_open)


def _op_lid_get(lib: ctypes.CDLL, args: Tuple[Any, ...]) -> int:
    """1 open, 0 closed."""
    return _host.call(lib, "azh_lid_get")


def _op_battery_set(lib: ctypes.CDLL, args: Tuple[Any, ...]) -> None:
    """``(level, charging, adapter)``; -1 leaves that value."""
    level, charging, adapter = args
    _host.call(lib, "azh_battery_set", level, charging, adapter)


def _op_battery_get(lib: ctypes.CDLL, args: Tuple[Any, ...]) -> Tuple[int, int, int]:
    out = (ctypes.c_int32 * 3)()
    _host.call(lib, "azh_battery_get", out)
    return int(out[0]), int(out[1]), int(out[2])


def _op_power_press(lib: ctypes.CDLL, args: Tuple[Any, ...]) -> None:
    _host.call(lib, "azh_power_press")


def _op_voice_mask(lib: ctypes.CDLL, args: Tuple[Any, ...]) -> None:
    (muted,) = args
    _host.call(lib, "azh_voice_mask", muted)


def _op_voice_table(lib: ctypes.CDLL, args: Tuple[Any, ...]) -> bytes:
    """The voice rows as they are, 40 words for each."""
    words, rows = 40, 24
    out = (ctypes.c_uint32 * (words * rows))()
    written = _host.call(lib, "azh_voice_table", out, words, rows)
    return bytes(out)[: written * words * 4]


def _op_tex_watch(lib: ctypes.CDLL, args: Tuple[Any, ...]) -> None:
    (on,) = args
    _host.call(lib, "azh_tex_watch", on)


def _op_tex_list(lib: ctypes.CDLL, args: Tuple[Any, ...]) -> Tuple[bytes, int]:
    """``(rows, dropped)``: the listed rows as they are, 16 words for each (the core lists at most 1024)."""
    words, rows = 16, 1024
    out, dropped = (ctypes.c_uint32 * (words * rows))(), ctypes.c_uint32(0)
    written = _host.call(lib, "azh_tex_list", out, words, rows, ctypes.byref(dropped))
    return bytes(out)[: written * words * 4], int(dropped.value)


def _op_calls_watch(lib: ctypes.CDLL, args: Tuple[Any, ...]) -> None:
    path, mode = args
    _host.call(lib, "azh_calls_watch", _c_str(path), mode)


def _op_draw_watch(lib: ctypes.CDLL, args: Tuple[Any, ...]) -> None:
    (on,) = args
    _host.call(lib, "azh_draw_watch", on)


def _op_draw_list(lib: ctypes.CDLL, args: Tuple[Any, ...]) -> Tuple[bytes, int]:
    """``(rows, dropped)``: the rows of the last frame as they are, 32 words for each (the core lists at most 2048)."""
    words, rows = 32, 2048
    out, dropped = (ctypes.c_uint32 * (words * rows))(), ctypes.c_uint32(0)
    written = _host.call(lib, "azh_draw_list", out, words, rows, ctypes.byref(dropped))
    return bytes(out)[: written * words * 4], int(dropped.value)


def _op_gpu_load(lib: ctypes.CDLL, args: Tuple[Any, ...]) -> Tuple[int, ...]:
    """The words of the last frame's load (``azh_gpu_load``, host/azhost.h)."""
    words = 9
    out = (ctypes.c_uint32 * words)()
    written = _host.call(lib, "azh_gpu_load", out, words)
    return tuple(out[:written])


def _op_read_phys(lib: ctypes.CDLL, args: Tuple[Any, ...]) -> bytes:
    addr, length = args
    out = (ctypes.c_uint8 * length)()
    _host.call(lib, "azh_read_phys", addr, out, length)
    return bytes(out)


def _op_slider(lib: ctypes.CDLL, args: Tuple[Any, ...]) -> None:
    (percent,) = args
    _host.call(lib, "azh_slider", percent)


def _op_steps(lib: ctypes.CDLL, args: Tuple[Any, ...]) -> None:
    total, per_hour = args
    _host.call(lib, "azh_steps", total, per_hour)


def _op_cycles(lib: ctypes.CDLL, args: Tuple[Any, ...]) -> int:
    out = ctypes.c_uint64(0)
    _host.call(lib, "azh_cycles", ctypes.byref(out))
    return int(out.value)


def _op_cover_watch(lib: ctypes.CDLL, args: Tuple[Any, ...]) -> None:
    start, size = args
    _host.call(lib, "azh_cover_watch", start, size)


def _op_cover_read(lib: ctypes.CDLL, args: Tuple[Any, ...]) -> bytes:
    (length,) = args
    out = (ctypes.c_uint8 * length)()
    written = _host.call(lib, "azh_cover_read", out, length)
    return bytes(out)[:written]


def _op_align(lib: ctypes.CDLL, args: Tuple[Any, ...]) -> Tuple[int, ...]:
    """``(loads, stores, addr, kind, tid)``, the words ``_atomics.bad_atomics`` takes."""
    info = _abi.AlignInfo()
    _host.call(lib, "azh_align", ctypes.byref(info))
    return tuple(int(getattr(info, name)) for name, _ in info._fields_)


def _op_break_call(lib: ctypes.CDLL, args: Tuple[Any, ...]) -> None:
    op, kind, number, port = args
    _host.call(lib, "azh_break_call", op, kind, number, port.encode("ascii"))


def _op_cover_ran_watch(lib: ctypes.CDLL, args: Tuple[Any, ...]) -> None:
    start, size = args
    _host.call(lib, "azh_cover_ran_watch", start, size)


def _op_cover_ran_read(lib: ctypes.CDLL, args: Tuple[Any, ...]) -> bytes:
    (length,) = args
    out = (ctypes.c_uint8 * length)()
    written = _host.call(lib, "azh_cover_ran_read", out, length)
    return bytes(out)[:written]


def _op_busy(lib: ctypes.CDLL, args: Tuple[Any, ...]) -> Tuple[int, ...]:
    out = (ctypes.c_uint64 * 4)()
    _host.call(lib, "azh_busy", out)
    return tuple(int(value) for value in out)


def _op_card_work(lib: ctypes.CDLL, args: Tuple[Any, ...]) -> Tuple[int, ...]:
    out = (ctypes.c_uint64 * _abi.AZH_CARD_WORK)()
    _host.call(lib, "azh_card_work", out)
    return tuple(int(value) for value in out)


def _op_thread_runs(lib: ctypes.CDLL, args: Tuple[Any, ...]) -> List[Tuple[int, int, int]]:
    """``(tid, flags, tick)`` of every guest thread."""
    count, room = ctypes.c_int32(0), 0
    rows = (_abi.ThreadRun * 1)()
    _host.call(lib, "azh_thread_runs", rows, 0, ctypes.byref(count))
    while count.value > room:                       # more threads than the buffer holds: ask again with room
        room = count.value
        rows = (_abi.ThreadRun * room)()
        _host.call(lib, "azh_thread_runs", rows, room, ctypes.byref(count))
    return [(int(row.tid), int(row.flags), int(row.tick)) for row in rows[:count.value]]


def _op_cheat_count(lib: ctypes.CDLL, args: Tuple[Any, ...]) -> int:
    return _host.call(lib, "azh_cheat_count")


def _op_cheat_get(lib: ctypes.CDLL, args: Tuple[Any, ...]) -> Tuple[bytes, int]:
    """``(name, on)`` of cheat ``args[0]``; a name longer than 1023 bytes is cut."""
    (index,) = args
    name, on = (ctypes.c_uint8 * 1024)(), ctypes.c_int32(0)
    _host.call(lib, "azh_cheat_get", index, name, len(name), ctypes.byref(on))
    return bytes(name).split(b"\0", 1)[0], int(on.value)


def _op_cheat_set(lib: ctypes.CDLL, args: Tuple[Any, ...]) -> None:
    index, on = args
    _host.call(lib, "azh_cheat_set", index, on)


def _op_stats(lib: ctypes.CDLL, args: Tuple[Any, ...]) -> Dict[str, Any]:
    return _stats(lib)


def _op_app_events(lib: ctypes.CDLL, args: Tuple[Any, ...]) -> Tuple[List[Dict[str, Any]], int]:
    out = (_abi.AppEvent * _abi.AZH_APP_EVENTS_MAX)()
    dropped = ctypes.c_int32(0)
    count = _host.call(lib, "azh_app_events", out, len(out), ctypes.byref(dropped))
    names = [name for name, _ in _abi.AppEvent._fields_]
    return [{name: getattr(row, name) for name in names} for row in out[:count]], dropped.value


def _op_running(lib: ctypes.CDLL, args: Tuple[Any, ...]) -> Dict[str, Any]:
    out = _abi.Running()
    _host.call(lib, "azh_running", ctypes.byref(out))
    return {name: getattr(out, name) for name, _ in _abi.Running._fields_}


def _op_home_resume(lib: ctypes.CDLL, args: Tuple[Any, ...]) -> None:
    _host.call(lib, "azh_home_resume")


def _op_home_close(lib: ctypes.CDLL, args: Tuple[Any, ...]) -> None:
    _host.call(lib, "azh_home_close")


def _op_net_mode(lib: ctypes.CDLL, args: Tuple[Any, ...]) -> None:
    (mode,) = args
    _host.call(lib, "azh_net_mode", mode)


# The keyboard line as this worker pushed it, place -> (text, button): the core only cuts its line, so a point further on
# than the line now reaches is pushed again from here.
_KEYBOARD_LINE: Dict[int, Tuple[bytes, int]] = {}


def _keyboard_marks(lib: ctypes.CDLL) -> Tuple[int, int, int, int]:
    """``(line first, used, line end, openings made)`` of the answer line and the record."""
    marks = (ctypes.c_uint64 * 4)()
    _host.call(lib, "azh_keyboard_marks", marks, 0)
    return int(marks[0]), int(marks[1]), int(marks[2]), int(marks[3])


def _set_keyboard_marks(lib: ctypes.CDLL, marks: Tuple[int, int, int, int]) -> None:
    _host.call(lib, "azh_keyboard_marks", (ctypes.c_uint64 * 4)(*marks), 1)


def _op_keyboard_answer(lib: ctypes.CDLL, args: Tuple[Any, ...]) -> None:
    text, button = args
    _host.call(lib, "azh_keyboard_answer", text, button)
    _KEYBOARD_LINE[_keyboard_marks(lib)[2] - 1] = (text, button)


def _op_keyboard_clear(lib: ctypes.CDLL, args: Tuple[Any, ...]) -> None:
    _host.call(lib, "azh_keyboard_clear")


def _op_keyboard_marks(lib: ctypes.CDLL, args: Tuple[Any, ...]) -> Tuple[int, int, int, int]:
    """The line's marks; with ``args[0]``, puts them there first."""
    (target,) = args
    if target is None:
        return _keyboard_marks(lib)
    at = _keyboard_marks(lib)[2]
    while at < target[2]:
        _set_keyboard_marks(lib, (at, at, at, target[3]))   # nothing waits: room for a whole line of answers
        for place in range(at, min(at + _abi.AZH_KEY_WAITING_MAX, target[2])):
            _host.call(lib, "azh_keyboard_answer", *_KEYBOARD_LINE[place])
            at = place + 1
    _set_keyboard_marks(lib, target)
    return target


def _op_keyboard_waiting(lib: ctypes.CDLL, args: Tuple[Any, ...]) -> List[Tuple[bytes, int]]:
    """The answers given and not yet used, ``(text, button code)`` in the order they will be."""
    _, used, end, _ = _keyboard_marks(lib)
    return [_KEYBOARD_LINE[place] for place in range(used, end)]


def _op_keyboard_rows(lib: ctypes.CDLL, args: Tuple[Any, ...]) -> Tuple[List[bytes], int, bool]:
    """``(rows as they are, rows missed, whether a refused keyboard waits)``, oldest first."""
    rows = (_abi.KeyboardRow * _abi.AZH_KEY_ROWS_MAX)()
    info = _abi.KeyboardInfo()
    count = _host.call(lib, "azh_keyboard_rows", rows, len(rows), ctypes.byref(info))
    return [bytes(row) for row in rows[:count]], int(info.missed), bool(info.waiting)


_SD_CODE = [0]                                               # the code of the fault in force: the core cannot be asked


def _op_sd_fault(lib: ctypes.CDLL, args: Tuple[Any, ...]) -> None:
    kind, after, code, failed = args
    _host.call(lib, "azh_sd_fault", kind, after, code, failed)
    _SD_CODE[0] = code


def _op_sd_fault_state(lib: ctypes.CDLL, args: Tuple[Any, ...]) -> Tuple[int, int, int, int]:
    """``(kind, bytes left, code, whether a write has failed)``: the arguments that would set it again."""
    kind, left, failed = ctypes.c_int32(0), ctypes.c_uint64(0), ctypes.c_int32(0)
    _host.call(lib, "azh_sd_fault_state", ctypes.byref(kind), ctypes.byref(left), ctypes.byref(failed))
    return int(kind.value), int(left.value), _SD_CODE[0], int(failed.value)


def _op_hot(lib: ctypes.CDLL, args: Tuple[Any, ...]) -> None:
    (action,) = args
    _host.call(lib, "azh_hot", action)


def _op_hot_own(lib: ctypes.CDLL, args: Tuple[Any, ...]) -> None:
    """Hold, resume or clear; an op of its own, so that no history records and replays it."""
    (action,) = args
    _host.call(lib, "azh_hot", action)


def _op_hot_read(lib: ctypes.CDLL, args: Tuple[Any, ...]) -> Tuple[List[Tuple[int, int, int, int]], int, bool]:
    """``(rows of (block, thread, core, ticks), all ticks handed over, whether counting is on)``."""
    rows = (_abi.HotRow * 4096)()
    info = _abi.HotInfo()
    found: List[Tuple[int, int, int, int]] = []
    while True:
        count = _host.call(lib, "azh_hot_read", len(found), rows, len(rows), ctypes.byref(info))
        found.extend((row.block, row.thread, row.core, row.ticks) for row in rows[:count])
        if not count or len(found) >= info.rows:
            return found, int(info.total), bool(info.on)


def _op_pictures(lib: ctypes.CDLL, args: Tuple[Any, ...]) -> None:
    """Start or stop the picture count. In no history: the host's own, and a replay must not clear it."""
    (action,) = args
    _host.call(lib, "azh_pictures", action)


def _op_pictures_read(lib: ctypes.CDLL, args: Tuple[Any, ...]) -> Tuple[int, ...]:
    """The fields of azh_pictures_info in order."""
    info = _abi.PicturesInfo()
    _host.call(lib, "azh_pictures_read", ctypes.byref(info))
    return tuple(int(getattr(info, field[0])) for field in info._fields_)


def _op_close(lib: ctypes.CDLL, args: Tuple[Any, ...]) -> None:
    _host.call(lib, "azh_close")


def _op_past_set(lib: ctypes.CDLL, args: Tuple[Any, ...]) -> None:
    _host.call(lib, "azh_past_set", *args)


def _op_past_aim(lib: ctypes.CDLL, args: Tuple[Any, ...]) -> None:
    """``(on, hits, slices, ticks, flags)``, before a run or a step: count the debugger's hits from here on (``on``) or
    not. ``hits`` stops at the hits-th counted hit from now (0: none), ``ticks`` stops that many ticks into the
    slices-th slice from now (0: none)."""
    on, hits, slices, ticks, flags = args
    if not on:
        _host.call(lib, "azh_past_set", _abi.AZH_PAST_OFF, 0, 0, 0, 0)
        return
    status = _op_past_read(lib, (_abi.AZH_PAST_STATUS, 0, 1))[0]
    counting = bool(status[0])
    base_hits, base_slices = (status[2], status[3]) if counting else (0, 0)
    _host.call(lib, "azh_past_set", _abi.AZH_PAST_TARGET if counting else _abi.AZH_PAST_START,
               base_hits + hits if hits else 0, base_slices + slices if ticks else 0, ticks, flags)


def _op_past_read(lib: ctypes.CDLL, args: Tuple[Any, ...]) -> Optional[List[tuple]]:
    """``(what, first, max_rows)``: the rows of azh_past_read as tuples, None when the row is no longer kept."""
    what, first, max_rows = args
    words = (_abi.AZH_PAST_STATUS_WORDS, _abi.AZH_PAST_HIT_WORDS, _abi.AZH_PAST_SLICE_WORDS)[what]
    out = (ctypes.c_uint64 * (words * max_rows))()
    rows = ctypes.c_int32(0)
    _host.call(lib, "azh_past_read", what, first, out, max_rows, ctypes.byref(rows))
    if rows.value < 0:
        return None
    return [tuple(out[words * i:words * (i + 1)]) for i in range(rows.value)]


_OPS = {"start": _op_start, "run": _op_run, "audio_start": _op_audio_start, "audio_count": _op_audio_count,
        "audio_stop": _op_audio_stop, "events_check": _op_events_check, "net_enable": _op_net_enable, "net_run": _op_net_run,
        "net_state": _op_net_state, "set_input": _op_set_input, "shot": _op_shot, "fingerprint": _op_fingerprint,
        "past_aim": _op_past_aim, "past_set": _op_past_set, "past_read": _op_past_read,
        "save_state": _op_save_state, "load_state": _op_load_state, "raw_save": _op_raw_save,
        "raw_load": _op_raw_load, "read": _op_read, "write": _op_write,
        "threads": _op_threads, "regs": _op_regs, "set_reg": _op_set_reg, "step": _op_step, "break": _op_break,
        "watch": _op_watch, "mic_feed": _op_mic_feed, "mic_info": _op_mic_info, "camera": _op_camera,
        "nfc_place": _op_nfc_place, "nfc_remove": _op_nfc_remove, "nfc_read": _op_nfc_read, "nfc_state": _op_nfc_state,
        "reset": _op_reset, "probe": _op_probe, "stats": _op_stats, "close": _op_close,
        "lid_set": _op_lid_set, "lid_get": _op_lid_get, "battery_set": _op_battery_set,
        "battery_get": _op_battery_get, "power_press": _op_power_press, "voice_mask": _op_voice_mask,
        "voice_table": _op_voice_table, "tex_watch": _op_tex_watch, "tex_list": _op_tex_list,
        "read_phys": _op_read_phys, "slider": _op_slider, "steps": _op_steps, "cycles": _op_cycles,
        "cheat_count": _op_cheat_count, "cheat_get": _op_cheat_get, "cheat_set": _op_cheat_set,
        "calls_watch": _op_calls_watch, "draw_watch": _op_draw_watch, "draw_list": _op_draw_list, "gpu_load": _op_gpu_load,
        "cover_watch": _op_cover_watch, "cover_read": _op_cover_read, "busy": _op_busy,
        "card_work": _op_card_work, "thread_runs": _op_thread_runs,
        "cover_ran_watch": _op_cover_ran_watch, "cover_ran_read": _op_cover_ran_read, "align": _op_align,
        "break_call": _op_break_call,
        "app_events": _op_app_events, "running": _op_running, "home_resume": _op_home_resume,
        "home_close": _op_home_close, "net_mode": _op_net_mode,
        "keyboard_answer": _op_keyboard_answer, "keyboard_clear": _op_keyboard_clear,
        "keyboard_marks": _op_keyboard_marks, "keyboard_rows": _op_keyboard_rows, "keyboard_waiting": _op_keyboard_waiting, "sd_fault": _op_sd_fault,
        "sd_fault_state": _op_sd_fault_state, "hot": _op_hot, "hot_own": _op_hot_own, "hot_read": _op_hot_read,
        "pictures": _op_pictures, "pictures_read": _op_pictures_read}


def _flush_std() -> None:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.flush()
        except (OSError, ValueError, AttributeError):
            pass


def _leave(code: int = 0) -> int:
    """End after ``close`` or on the parent's death (EOF or a broken pipe) without the normal interpreter exit.
    Windows: ``hard_exit``, because the DLL detach of the core and the GPU driver can hang. Elsewhere ``os._exit``: a
    normal exit runs the core's C++ static destructors, and they crash, with the emulator still up (no ``azh_close``:
    SIGSEGV in ``__cxa_finalize_ranges``) and even after ``azh_close`` (SIGABRT: ``~System`` -> ``~CheatEngine``
    faults, and dynarmic's fault thread finds its mutex already destroyed). Each crash is a report and a macOS dialog."""
    if _WIN:
        hard_exit(code)
    _flush_std()
    os._exit(code)
    return code                         # reached only when a test replaces os._exit


def _serve(conn: Connection, lib: ctypes.CDLL) -> int:
    """The bounded request loop; ends on ``close`` or on EOF."""
    for _ in range(MAX_REQUESTS):
        try:
            op, args = conn.recv()
        except (EOFError, OSError):
            return _leave()
        handler = _OPS.get(op)
        if handler is None:
            conn.send(("err", _abi.AZH_E_ARG, f"unknown op {op!r}"))
            continue
        try:
            reply: List[Any] = ["ok", handler(lib, tuple(args))]
        except HostCallError as exc:
            reply = ["err", exc.code, exc.text]
        except (ctypes.ArgumentError, TypeError, ValueError) as exc:
            reply = ["err", _abi.AZH_E_ARG, f"{op}: {exc}"]
        try:
            conn.send(tuple(reply))
        except (BrokenPipeError, OSError):
            return _leave()
        if op == "close":
            return _leave(0)            # only now: azh_close has run and its reply is in the pipe
    return 1


def _say(text: str) -> None:
    """One line to stderr (it lands in ``worker.err``)."""
    try:
        print(f"libazahar worker: {text}", file=sys.stderr, flush=True)
    except (OSError, ValueError):
        pass


PARENT_POLL_S = 0.5                             # the Linux fallback looks at getppid this often


def _watch_mode(sel: Any) -> Optional[str]:
    """How the parent can be watched: ``kqueue`` (macOS, the BSDs), ``pidfd`` (Linux 5.3+: ``os.pidfd_open`` and a
    ``poll`` object), ``ppid`` (Linux without ``os.pidfd_open``: ``getppid`` every half second), or None."""
    if hasattr(sel, "kqueue"):
        return "kqueue"
    if hasattr(os, "pidfd_open"):
        return "pidfd" if hasattr(sel, "poll") else None
    return "ppid" if sys.platform.startswith("linux") else None


def _parent_gone(exit_now: Callable[[int], Any], parent: int) -> bool:
    _say(f"parent {parent} gone: exiting")
    exit_now(0)
    return True


def _watch_ppid(parent: int, exit_now: Callable[[int], Any], sleep: Callable[[float], Any]) -> bool:
    """Wait until ``getppid`` is no longer ``parent`` (a worker is reparented when its parent exits), then exit."""
    while os.getppid() == parent:
        sleep(PARENT_POLL_S)
    return _parent_gone(exit_now, parent)


def _watch_pidfd(parent: int, exit_now: Callable[[int], Any], sel: Any, sleep: Callable[[float], Any]) -> bool:
    """Linux: a pidfd of the parent becomes readable when it exits. ``getppid`` is checked again after the open, so an
    exit between the start and the open (the pid may be reused) is not missed."""
    try:
        fd = os.pidfd_open(parent)
    except ProcessLookupError:                  # the parent is already gone
        return _parent_gone(exit_now, parent)
    except OSError as exc:                      # seccomp, an old kernel, a limit
        _say(f"no pidfd ({exc}); looking at the parent every {PARENT_POLL_S} s")
        return _watch_ppid(parent, exit_now, sleep)
    try:
        if os.getppid() != parent:
            return _parent_gone(exit_now, parent)
        poller = sel.poll()
        poller.register(fd, getattr(sel, "POLLIN", 1))
        poller.poll()                           # no limit: blocks until the exit (the GIL is free while it waits)
        return _parent_gone(exit_now, parent)
    finally:
        try:
            os.close(fd)
        except OSError:
            pass


def wait_for_parent(parent: int, exit_now: Callable[[int], Any] = os._exit, sel: Any = select,
                    sleep: Callable[[float], Any] = time.sleep) -> bool:
    """Block until process ``parent`` exits, then call ``exit_now(0)``. macOS and the BSDs: ``kqueue`` with
    ``EVFILT_PROC`` and ``NOTE_EXIT``. Linux: a pidfd and ``poll``, or without ``os.pidfd_open`` (or when it is refused)
    ``getppid`` every half second. The parent is rechecked with ``getppid`` after the registration, so an exit between
    the start and the registration is not missed. Returns False at once, without waiting, where none of these exists,
    or when the queue cannot be made (said on stderr; the worker then ends on the pipe's EOF between batches only)."""
    mode = _watch_mode(sel)
    if mode is None:
        return False
    if parent <= 1:                             # the parent died before the worker started: it was reparented
        return _parent_gone(exit_now, parent)
    if mode == "pidfd":
        return _watch_pidfd(parent, exit_now, sel, sleep)
    if mode == "ppid":
        return _watch_ppid(parent, exit_now, sleep)
    try:
        queue = sel.kqueue()
    except OSError as exc:                      # for example EMFILE
        _say(f"no parent watch ({exc}); the worker will end on EOF between batches only")
        return False
    event = sel.kevent(parent, filter=sel.KQ_FILTER_PROC, flags=sel.KQ_EV_ADD | sel.KQ_EV_ONESHOT,
                       fflags=sel.KQ_NOTE_EXIT)
    try:
        queue.control([event], 0, 0)            # register only
    except ProcessLookupError:                  # the parent is already gone
        return _parent_gone(exit_now, parent)
    if os.getppid() != parent:
        return _parent_gone(exit_now, parent)
    queue.control(None, 1, None)                # blocks until the exit (the GIL is free while it waits)
    return _parent_gone(exit_now, parent)


def start_parent_watch(parent: int, exit_now: Callable[[int], Any] = os._exit,
                       sel: Any = select) -> Optional[threading.Thread]:
    """Start the daemon thread that runs ``wait_for_parent``; None where the parent cannot be watched. ctypes releases
    the GIL during a batch, so the thread fires mid-batch."""
    if _watch_mode(sel) is None:
        return None
    thread = threading.Thread(target=wait_for_parent, args=(parent, exit_now, sel), name="parent-watch", daemon=True)
    thread.start()
    return thread


def hard_exit(code: int = 0) -> None:
    """Windows: ``TerminateProcess(GetCurrentProcess(), code)``. It skips the DLL detach of the core and the GPU driver,
    which can hang on exit. Call it only after the ``close`` reply has been written to the pipe (``azh_close`` ran
    first). The slot HANDLE closes with the process."""
    _flush_std()
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.GetCurrentProcess.restype = ctypes.c_void_p
    kernel32.TerminateProcess.argtypes = [ctypes.c_void_p, ctypes.c_uint]
    kernel32.TerminateProcess(kernel32.GetCurrentProcess(), code)


def set_error_mode() -> None:
    """Windows: no crash dialog, no error box (FAILCRITICALERRORS | NOGPFAULTERRORBOX | NOOPENFILEERRORBOX)."""
    ctypes.WinDLL("kernel32").SetErrorMode(0x0001 | 0x0002 | 0x8000)


def raise_nice_floor(floor: int = 10) -> int:
    """At least nice 10: raise only when the parent is nicer. getpriority/setpriority, because os.nice(0) raises EPERM at nice 20 on macOS."""
    now = os.getpriority(os.PRIO_PROCESS, 0)
    if now < floor:
        os.setpriority(os.PRIO_PROCESS, 0, floor)
        now = floor
    return now


def quiet_crashes(lib: ctypes.CDLL) -> None:
    """A crash from here on ends the worker with exit code 128 + signal, its place in ``worker.err`` (stderr) and no
    system crash window (host/crash.c). The order matters: the exit handler, then faulthandler, then the host's own,
    which so runs first and sees the true fault address. Before the core is loaded. Nothing changes on Windows, or
    with ``LAZ_CRASH_REPORT=1``."""
    faulthandler.disable()
    _host.call(lib, "azh_crash_quiet", 2, 0)
    faulthandler.enable(file=2)
    _host.call(lib, "azh_crash_quiet", 2, 1)


def main(fd: int) -> int:
    """Worker entry: nice at least 10, faulthandler, hello (or fatal), then the request loop. Returns the exit code."""
    if _WIN:
        set_error_mode()
    faulthandler.enable()
    if not _WIN:
        start_parent_watch(os.getppid())
    if len(sys.argv) > 3:               # the slot's lock fd (argv[3]): keep it here, never hand it to a child
        if _WIN:
            os.set_handle_inheritable(int(sys.argv[3]), False)
        else:
            os.set_inheritable(int(sys.argv[3]), False)
    conn = PipeConnection(fd) if _WIN else Connection(fd)      # Windows: fd is the pipe's HANDLE
    try:
        if not _WIN:                    # Windows: the priority class comes from the parent's creationflags
            raise_nice_floor()
    except OSError as exc:
        conn.send(("fatal", f"cannot set the worker's nice value: {exc}"))
        return 1
    try:
        lib, layout = _host.load(Path(os.environ["LAZ_HOST"]))
        quiet_crashes(lib)
    except (OSError, KeyError, HostCallError, LibAzaharError) as exc:
        conn.send(("fatal", f"cannot load the host: {exc}"))
        return 1
    conn.send(("hello", int(layout.n_fields)))
    return _serve(conn, lib)
