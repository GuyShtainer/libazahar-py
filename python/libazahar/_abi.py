"""ctypes mirrors of host/azhost.h (ABI 20) and the layout check against ``azh_abi_layout_sized()``.

The constants below are plain module integers on purpose: ``check_layout`` reads them by name at call time, so a
changed value is caught by its ``const.<NAME>`` row of the host's table.
"""
from __future__ import annotations

import ctypes
from typing import Callable, Dict, Optional, Tuple

__all__ = ["ShotReq", "Watch", "Batch", "Result", "Stats", "Thread", "Field", "Layout", "check_layout", "STOP_NAMES",
           "THREAD_STATUS_NAMES"]

# ---- error codes, exit codes, screens, formats, stop reasons ----
AZH_OK = 0
AZH_E_ARG = -1
AZH_E_ORDER = -2
AZH_E_CORE = -3
AZH_E_BOOT = -4
AZH_E_VULKAN = -5
AZH_E_IO = -6
AZH_E_NOMEM = -7
AZH_E_UNSUPPORTED = -8
AZH_E_NEEDS_LAZPY_CORE = -9
AZH_E_SAVESTATE = -10
AZH_E_UNMAPPED = -11
AZH_EXIT_OK = 0
AZH_EXIT_USAGE = 2
AZH_EXIT_BOOT = 3
AZH_EXIT_CORE = 4
AZH_EXIT_VULKAN = 5
AZH_EXIT_IO = 6
AZH_EXIT_NEEDS_LAZPY = 7
AZH_EXIT_UNSUPPORTED = 8
AZH_EXIT_STATE = 9
AZH_EXIT_GUEST_EXITED = 10
AZH_EXIT_GUEST_ERROR = 11
AZH_SCREEN_TOP = 1
AZH_SCREEN_BOTTOM = 2
AZH_SCREEN_BOTH = 3
AZH_SCREEN_RIGHT = 4
AZH_SCREEN_ALL = 7
AZH_FMT_PNG = 0
AZH_FMT_RAW = 1
AZH_STOP_FRAMES = 0
AZH_STOP_SD_TEXT = 1
AZH_STOP_DEBUG_TEXT = 2
AZH_STOP_GUEST_BREAK = 3
AZH_STOP_GUEST_EXITED = 4
AZH_STOP_GUEST_ERROR = 5
AZH_STOP_WALL_LIMIT = 6
AZH_STOP_FAULT = 7
AZH_STOP_BREAKPOINT = 8
AZH_STOP_WATCHPOINT = 9
AZH_STOP_THREAD_SWITCH = 10
AZH_STOP_APP_ENDED = 11
AZH_STOP_APP_CRASHED = 12
AZH_APP_START = 1
AZH_APP_END = 2
AZH_APP_JUMP = 3
AZH_APP_SUSPEND = 4
AZH_APP_RESUME = 5
AZH_APP_CRASH = 6
AZH_RUNNING_NONE = 0
AZH_RUNNING_ON = 1
AZH_RUNNING_SUSPENDED = 2
AZH_RUNNING_ENDED = 3
AZH_RUNNING_CRASHED = 4
AZH_APP_EVENTS_MAX = 64
AZH_DBG_ADD = 1
AZH_DBG_DEL = 2
AZH_DBG_CLEAR = 3
AZH_WATCH_READ = 1
AZH_WATCH_WRITE = 2
AZH_WATCH_RW = 3
AZH_REGS_N = 84
AZH_STEP_MAX = 10000
AZH_TID_STOPPED = 0xFFFFFFFF
AZH_BREAK_MAX = 64
AZH_FAULT_LOAD = 1
AZH_FAULT_STORE = 2
AZH_ABI_VERSION = 20
AZH_HOT_STOP, AZH_HOT_START, AZH_HOT_CLEAR, AZH_HOT_HOLD, AZH_HOT_RESUME = range(5)
# ABI 18 (core lazpy.15): scripted keyboard answers and SD card failures, azhost.h's AZH_KEY_* and AZH_SD_* blocks
AZH_STOP_KEYBOARD = 13
# ABI 20: new pictures per screen, azhost.h's azh_pictures
AZH_PICTURES_STOP, AZH_PICTURES_START = range(2)
# ABI 19 (core lazpy.16): a stop before a chosen system call, azhost.h's AZH_CALLSTOP_* and azh_break_call
AZH_STOP_CALL = 14
AZH_CALLSTOP_SVC, AZH_CALLSTOP_PORT, AZH_CALLSTOP_PORT_WORD, AZH_CALLSTOP_WORD = 1, 2, 3, 4
AZH_CALL_STOPS_MAX = 8
AZH_KEY_OK, AZH_KEY_CANCEL, AZH_KEY_MIDDLE = 0, 1, 2
AZH_KEY_SCRIPTED, AZH_KEY_GIVEN, AZH_KEY_REFUSED, AZH_KEY_APP_AGAIN, AZH_KEY_APP_CLOSED = 1, 2, 4, 8, 16
(AZH_KEY_RULE_NONE, AZH_KEY_RULE_LENGTH, AZH_KEY_RULE_MEMORY, AZH_KEY_RULE_EMPTY, AZH_KEY_RULE_BLANK,
 AZH_KEY_RULE_FIXED, AZH_KEY_RULE_DIGITS, AZH_KEY_RULE_AT, AZH_KEY_RULE_PERCENT, AZH_KEY_RULE_BACKSLASH,
 AZH_KEY_RULE_BUTTON, AZH_KEY_RULE_USUAL) = range(12)
AZH_KEY_WAITING_MAX = 64
AZH_KEY_ROWS_MAX = 64
AZH_KEY_TEXT_BYTES = 4096
AZH_SD_OK, AZH_SD_FULL, AZH_SD_WRITE, AZH_SD_LOCKED, AZH_SD_OUT = 0, 1, 2, 3, 4
# ABI 16 (core lazpy.13): counted hits and numbered slices, azhost.h's AZH_PAST_* block
AZH_PAST_OFF, AZH_PAST_START, AZH_PAST_TARGET = 0, 1, 2
AZH_PAST_FAULTS = 1
AZH_PAST_STATUS, AZH_PAST_HITS, AZH_PAST_SLICES = 0, 1, 2
AZH_PAST_STATUS_WORDS, AZH_PAST_HIT_WORDS, AZH_PAST_SLICE_WORDS = 12, 9, 4
AZH_PAST_GONE = -1
AZH_STATE_META_ABI = 3
AZH_THREAD_CURRENT = 1
AZH_MAX_SHOTS = 64
AZH_PATH_MAX = 1024
AZH_INPUT_INTS = 15
AZH_SCRIPT_INTS = 7
AZH_IN_ACCEL_X = 9
AZH_IN_ACCEL_Y = 10
AZH_IN_ACCEL_Z = 11
AZH_IN_GYRO_X = 12
AZH_IN_GYRO_Y = 13
AZH_IN_GYRO_Z = 14
AZH_ACCEL_NEUTRAL_Z = -1000
AZH_IN_FRAME = 0
AZH_IN_BUTTONS = 1
AZH_IN_TOUCH_X = 2
AZH_IN_TOUCH_Y = 3
AZH_IN_TOUCH_DOWN = 4
AZH_IN_CIRCLE_X = 5
AZH_IN_CIRCLE_Y = 6
AZH_IN_CSTICK_X = 7
AZH_IN_CSTICK_Y = 8
AZH_MAX_INPUTS = 1000000
AZH_BUTTONS_MASK = 0x0000CFFF
AZH_CIRCLE_MAX = 32767
AZH_SD_EVERY_DEFAULT = 30
AZH_MSG_MAX = 256
AZH_MAX_FIELDS = 256
AZH_MEM_MAX_LEN = 0x4000000
AZH_MAX_WATCH = 32
AZH_WATCH_MAX_WORDS = 256
AZH_WATCH_EVERY_MAX = 100000
AZH_WATCH_AREA_OFF = 696320
AZH_WATCH_AREA_BYTES = 4194304
AZH_WATCH_HDR_BYTES = 64
AZH_WATCH_ROW_HDR = 16

STOP_NAMES: Dict[int, str] = {
    AZH_STOP_FRAMES: "frames", AZH_STOP_SD_TEXT: "sd_text", AZH_STOP_DEBUG_TEXT: "debug_text",
    AZH_STOP_GUEST_BREAK: "guest_break", AZH_STOP_GUEST_EXITED: "guest_exited",
    AZH_STOP_GUEST_ERROR: "guest_error", AZH_STOP_WALL_LIMIT: "wall_limit",
    AZH_STOP_FAULT: "fault", AZH_STOP_BREAKPOINT: "breakpoint", AZH_STOP_WATCHPOINT: "watchpoint",
    AZH_STOP_THREAD_SWITCH: "thread_switch",
    AZH_STOP_APP_ENDED: "app_ended", AZH_STOP_APP_CRASHED: "app_crashed", AZH_STOP_KEYBOARD: "keyboard",
    AZH_STOP_CALL: "call",
}


class ShotReq(ctypes.Structure):
    """azh_shot_req."""

    _fields_ = [("frame", ctypes.c_int32), ("screens", ctypes.c_int32), ("format", ctypes.c_int32)]


class Watch(ctypes.Structure):
    """azh_watch: a guest virtual address and a count of u32 words."""

    _fields_ = [("addr", ctypes.c_uint32), ("words", ctypes.c_uint32)]


class Batch(ctypes.Structure):
    """azh_batch."""

    _fields_ = [("frames", ctypes.c_int32), ("n_shots", ctypes.c_int32), ("shots", ShotReq * AZH_MAX_SHOTS),
                ("shot_dir", ctypes.c_char * AZH_PATH_MAX), ("sd_file", ctypes.c_char * AZH_PATH_MAX),
                ("sd_text", ctypes.c_char * 256), ("sd_every", ctypes.c_int32),
                ("debug_text", ctypes.c_char * 256), ("wall_limit_ms", ctypes.c_int32),
                ("sd_from_end", ctypes.c_int32), ("n_watch", ctypes.c_int32), ("watch_every", ctypes.c_int32),
                ("watch", Watch * AZH_MAX_WATCH), ("exact_inputs", ctypes.c_int32), ("stop_on_fault", ctypes.c_int32)]


class Result(ctypes.Structure):
    """azh_result."""

    _fields_ = [("frames_run", ctypes.c_int64), ("first_frame", ctypes.c_int64), ("last_frame", ctypes.c_int64),
                ("stop_reason", ctypes.c_int32), ("shots_done", ctypes.c_int32), ("wall_s", ctypes.c_double),
                ("vblanks", ctypes.c_int64), ("message", ctypes.c_char * AZH_MSG_MAX),
                ("watch_rows", ctypes.c_int32), ("watch_status", ctypes.c_int32), ("fault_frame", ctypes.c_int64),
                ("fault_count", ctypes.c_int32), ("fault_addr", ctypes.c_uint32), ("fault_pc", ctypes.c_uint32),
                ("fault_kind", ctypes.c_int32), ("fault_size", ctypes.c_int32),
                ("stop_addr", ctypes.c_uint32), ("stop_value", ctypes.c_uint32), ("stop_size", ctypes.c_uint32),
                ("stop_pc", ctypes.c_uint32), ("stop_pc_exact", ctypes.c_uint32), ("stop_tid", ctypes.c_uint32),
                ("frame_open", ctypes.c_int32), ("err_type", ctypes.c_char * 32), ("err_pc", ctypes.c_uint32),
                ("err_lr", ctypes.c_uint32), ("err_tid", ctypes.c_int32), ("app_events", ctypes.c_int32)]


class AppEvent(ctypes.Structure):
    """azh_app_event (ABI 15): one thing the application did."""

    _fields_ = [("frame", ctypes.c_int64), ("title_id", ctypes.c_uint64), ("kind", ctypes.c_int32),
                ("pc", ctypes.c_uint32), ("lr", ctypes.c_uint32), ("tid", ctypes.c_int32),
                ("name", ctypes.c_char * 16), ("detail", ctypes.c_char * 64)]


class Running(ctypes.Structure):
    """azh_running_t (ABI 15): what runs now."""

    _fields_ = [("title_id", ctypes.c_uint64), ("state", ctypes.c_int32), ("pid", ctypes.c_uint32),
                ("name", ctypes.c_char * 16)]


class Event(ctypes.Structure):
    """azh_event (ABI 11): one camera or NFC change inside a batch; data points at the caller's bytes."""

    _fields_ = [("frame", ctypes.c_int32), ("kind", ctypes.c_int32), ("cam", ctypes.c_int32), ("w", ctypes.c_int32),
                ("h", ctypes.c_int32), ("len", ctypes.c_int32), ("data", ctypes.c_void_p)]


class Stats(ctypes.Structure):
    """struct azh_stats."""

    _fields_ = [("frames", ctypes.c_int64), ("wall_s", ctypes.c_double), ("user_s", ctypes.c_double),
                ("sys_s", ctypes.c_double), ("peak_rss", ctypes.c_int64), ("core_name", ctypes.c_char * 64),
                ("core_version", ctypes.c_char * 128), ("is_lazpy_core", ctypes.c_int32)]


class Thread(ctypes.Structure):
    """azh_thread: one guest thread (ABI 4, core lazpy.2)."""

    _fields_ = [(name, ctypes.c_uint32) for name in
                ("tid", "pid", "status", "core", "priority", "flags", "pc", "lr", "sp", "cpsr")]


# Azahar's Kernel::ThreadStatus by value (src/core/hle/kernel/thread.h, enum class ThreadStatus)
THREAD_STATUS_NAMES: Dict[int, str] = {
    0: "running", 1: "ready", 2: "wait_arb", 3: "wait_sleep", 4: "wait_ipc", 5: "wait_synch_any",
    6: "wait_synch_all", 7: "wait_hle_event", 8: "dormant", 9: "dead",
}


class Field(ctypes.Structure):
    """azh_field."""

    _fields_ = [("name", ctypes.c_char * 32), ("offset", ctypes.c_int32), ("size", ctypes.c_int32)]


class Layout(ctypes.Structure):
    """azh_layout."""

    _fields_ = [("abi", ctypes.c_uint32), ("size_batch", ctypes.c_uint32), ("size_result", ctypes.c_uint32),
                ("size_stats", ctypes.c_uint32), ("size_layout", ctypes.c_uint32), ("map_size", ctypes.c_uint32),
                ("map_px_off", ctypes.c_uint32), ("map_px_size", ctypes.c_uint32),
                ("off_heartbeat", ctypes.c_uint32), ("off_stop", ctypes.c_uint32), ("off_msg", ctypes.c_uint32),
                ("off_px_frame", ctypes.c_uint32), ("n_fields", ctypes.c_int32),
                ("fields", Field * AZH_MAX_FIELDS)]


class KeyboardRow(ctypes.Structure):
    """azh_keyboard_row (ABI 18): one asking of the software keyboard. The host's size is checked by the core."""

    _fields_ = [("seq", ctypes.c_uint64), ("frame", ctypes.c_uint64)] + [
        (name, ctypes.c_uint32) for name in (
            "answer", "flags", "rule", "button", "buttons", "submits", "max_length", "max_digits", "valid_input",
            "filter_flags", "password_mode", "type", "multiline", "memory_chars")] + [
        ("hint", ctypes.c_char * 256), ("button_text", (ctypes.c_char * 64) * 3), ("initial", ctypes.c_char * 512),
        ("text", ctypes.c_char * AZH_KEY_TEXT_BYTES), ("app_said", ctypes.c_char * 1024)]


class KeyboardInfo(ctypes.Structure):
    """azh_keyboard_info (ABI 18)."""

    _fields_ = [("total", ctypes.c_uint64), ("missed", ctypes.c_uint64), ("waiting", ctypes.c_uint32),
                ("refused", ctypes.c_uint32)]


class HotRow(ctypes.Structure):
    """azh_hot_row (ABI 18): one block of one guest thread on one processor core."""

    _fields_ = [("block", ctypes.c_uint32), ("thread", ctypes.c_uint32), ("core", ctypes.c_uint32),
                ("zero", ctypes.c_uint32), ("ticks", ctypes.c_uint64)]


class HotInfo(ctypes.Structure):
    """azh_hot_info (ABI 18)."""

    _fields_ = [("total", ctypes.c_uint64), ("rows", ctypes.c_uint64), ("on", ctypes.c_uint32),
                ("held", ctypes.c_uint32)]


class PicturesInfo(ctypes.Structure):
    """azh_pictures_info (ABI 20)."""

    _fields_ = [*((name, ctypes.c_int64) for name in ("compared", "new_top", "new_bottom", "still_top",
                                                      "still_top_at", "still_bottom", "still_bottom_at")),
                ("on", ctypes.c_int32), ("cuts", ctypes.c_int32)]


AZH_CARD_WORK = 15                      # the numbers of azh_card_work
AZH_RUN_SCHEDULABLE = 1                 # azh_thread_run.flags


class ThreadRun(ctypes.Structure):
    """azh_thread_run (ABI 20, core lazpy.17)."""

    _fields_ = [("tid", ctypes.c_uint32), ("flags", ctypes.c_uint32), ("tick", ctypes.c_uint64)]


class AlignInfo(ctypes.Structure):
    """azh_align_info (ABI 19): 64-bit atomics at an address that does not divide by 8, since the boot."""

    _fields_ = [("loads", ctypes.c_uint32), ("stores", ctypes.c_uint32), ("addr", ctypes.c_uint32),
                ("kind", ctypes.c_uint32), ("tid", ctypes.c_uint32)]


_STRUCTS: Dict[str, type] = {"shot": ShotReq, "watch": Watch, "batch": Batch, "result": Result, "stats": Stats,
                             "thread": Thread, "layout": Layout, "event": Event,
                             "app_event": AppEvent, "running": Running}


def _stale() -> str:
    from . import _paths  # late: _paths imports errors, which imports this module's constants
    fix = _paths.fix_hint("run `make` or `tools/fetch.sh --host`")
    if not _paths.in_checkout():
        fix = fix[:-1] + " --force`"
    return f": the host and the Python code are of different versions: {fix}"


def _fail(text: str) -> Exception:
    from .errors import HostError  # late: errors imports this module's constants
    return HostError(f"ABI mismatch: {text}")


def _check_struct_row(cls: type, name: str, field: str, offset: int, size: int) -> None:
    if field == "__size__":
        if ctypes.sizeof(cls) != size:
            raise _fail(f"{name}: host size {size}, ctypes size {ctypes.sizeof(cls)}{_stale()}")
        return
    member = getattr(cls, field, None)
    if member is None or not hasattr(member, "offset"):
        raise _fail(f"{name}: no such field on the Python side")
    if member.offset != offset or member.size != size:
        raise _fail(f"{name}: host offset {offset} size {size}, ctypes offset {member.offset} size {member.size}")


def _check_map_row(name: str, offset: int, size: int, rows: Dict[str, Tuple[int, int]],
                   host_data: Tuple[int, int]) -> None:
    if name not in rows:
        raise _fail(f"{name}: unknown to _map.py")
    if name == "map.watch_data":      # the area's size is the host's to resize: check its shape, not its value
        floor = AZH_WATCH_ROW_HDR + 4 * AZH_MAX_WATCH * AZH_WATCH_MAX_WORDS
        if offset != rows[name][0] or size < floor:
            raise _fail(f"{name}: host offset {offset} size {size}, _map.py offset {rows[name][0]}, "
                        f"size at least {floor}")
        return
    if name == "map.__size__":
        data_offset, data_size = host_data
        if offset != 0 or size != data_offset + data_size:
            raise _fail(f"{name}: host size {size} is not the watch data's offset {data_offset} plus its "
                        f"size {data_size}")
        return
    if rows[name] != (offset, size):
        raise _fail(f"{name}: host offset {offset} size {size}, _map.py {rows[name]}")


def _check_const_row(name: str, value: int, host_data: Tuple[int, int]) -> None:
    python_name = name.split(".", 1)[1]
    mine = globals().get(python_name)
    if not isinstance(mine, int):
        raise _fail(f"{name}: unknown to _abi.py")
    if name == "const.AZH_WATCH_AREA_BYTES":  # the area's size is host-only: it must fit the host's map size
        if value != host_data[0] + host_data[1] - AZH_WATCH_AREA_OFF:
            raise _fail(f"{name}: host {value} is not the map size minus the area offset {AZH_WATCH_AREA_OFF}")
        return
    if mine != value:
        raise _fail(f"{name}: host {value}, _abi.py {mine}")


def _host_watch_data(layout: Layout, n_fields: int) -> Tuple[int, int]:
    """The host's (offset, size) of ``map.watch_data``; (0, 0) when the row is missing (the row loop then fails)."""
    for index in range(n_fields):
        if layout.fields[index].name == b"map.watch_data":
            return int(layout.fields[index].offset), int(layout.fields[index].size)
    return 0, 0


def check_layout(layout: Layout, structs: Optional[Dict[str, type]] = None,
                 map_rows: Optional[Callable[[], Dict[str, Tuple[int, int]]]] = None) -> None:
    """Compare the host's ``azh_layout`` with this module and ``_map.py``; raises HostError("ABI mismatch: ...").

    Order: ``size_layout`` and ``abi`` first (so ``fields[]`` is read from the right place), then every row.
    ``structs`` (merged over the defaults) and ``map_rows`` exist so tests can pass altered copies.
    """
    classes = dict(_STRUCTS)
    classes.update(structs or {})
    if map_rows is None:
        from . import _map
        map_rows = _map.rows
    if layout.size_layout != ctypes.sizeof(Layout):
        raise _fail(f"size_layout {layout.size_layout}, ctypes {ctypes.sizeof(Layout)}{_stale()}")
    if layout.abi != AZH_ABI_VERSION:
        raise _fail(f"host abi {layout.abi}, Python abi {AZH_ABI_VERSION}{_stale()}")
    n_fields = layout.n_fields
    if not 0 < n_fields <= AZH_MAX_FIELDS:
        raise _fail(f"n_fields {n_fields}")
    mapping = map_rows()
    host_data = _host_watch_data(layout, n_fields)
    for index in range(n_fields):
        row = layout.fields[index]
        name = row.name.decode("ascii", "replace")
        prefix, _, rest = name.partition(".")
        if prefix in classes:
            _check_struct_row(classes[prefix], name, rest, row.offset, row.size)
        elif prefix == "map":
            _check_map_row(name, row.offset, row.size, mapping, host_data)
        elif prefix == "const":
            _check_const_row(name, row.offset, host_data)
        else:
            raise _fail(f"{name}: unknown row")

