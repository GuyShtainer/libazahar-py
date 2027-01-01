"""Worker side only: load libazhost with ctypes, set the prototypes, check the layout, turn failures into errors."""
from __future__ import annotations

import ctypes
from pathlib import Path
from typing import Any, Tuple

from . import _abi
from .errors import HostCallError, HostError

__all__ = ["load", "call", "last_error"]

_C = ctypes
_BYTES = _C.POINTER(_C.c_uint8)     # picture and tag bytes: always with a length, never a C string (they hold zero bytes)
_PROTOTYPES = {
    "azh_open": (_C.c_int, [_C.c_char_p, _C.c_char_p, _C.c_char_p, _C.c_char_p]),
    "azh_close": (_C.c_int, []),
    "azh_set_option": (_C.c_int, [_C.c_char_p, _C.c_char_p]),
    "azh_boot": (_C.c_int, [_C.c_char_p, _C.c_char_p]),
    "azh_run": (_C.c_int, [_C.c_void_p, _C.c_int32, _C.POINTER(_abi.Batch), _C.POINTER(_abi.Result)]),
    "azh_shot": (_C.c_int, [_C.c_int32, _C.c_int32, _C.c_char_p]),
    "azh_save_state": (_C.c_int, [_C.c_char_p, _C.POINTER(_C.c_int32)]),
    "azh_load_state": (_C.c_int, [_C.c_char_p]),
    "azh_state_mem_save": (_C.c_int, [_C.POINTER(_C.c_void_p), _C.POINTER(_C.c_size_t), _C.POINTER(_C.c_int32)]),
    "azh_state_mem_free": (None, [_C.c_void_p]),
    "azh_state_mem_load": (_C.c_int, [_C.c_char_p, _C.c_size_t]),
    "azh_read": (_C.c_int, [_C.c_uint32, _C.c_uint32, _C.c_void_p]),
    "azh_write": (_C.c_int, [_C.c_uint32, _C.c_uint32, _C.c_void_p]),
    "azh_threads": (_C.c_int, [_C.c_void_p, _C.c_int32, _C.POINTER(_C.c_int32)]),
    "azh_set_input": (_C.c_int, [_C.POINTER(_C.c_int32)]),
    "azh_audio_capture": (_C.c_int, [_C.c_char_p]),
    "azh_audio_info": (_C.c_int, [_C.POINTER(_C.c_int64), _C.POINTER(_C.c_int32)]),
    "azh_reset": (_C.c_int, []),
    "azh_mem_probe": (_C.c_int, [_C.c_uint32, _C.c_uint32, _C.c_void_p]),
    "azh_mic_feed": (_C.c_int, [_C.c_char_p]),
    "azh_mic_info": (_C.c_int, [_C.POINTER(_C.c_int64), _C.POINTER(_C.c_int64), _C.POINTER(_C.c_int32),
                                _C.POINTER(_C.c_int64)]),
    "azh_regs": (_C.c_int, [_C.c_uint32, _C.POINTER(_C.c_uint32)]),
    "azh_set_reg": (_C.c_int, [_C.c_uint32, _C.c_uint32, _C.c_uint32]),
    "azh_step": (_C.c_int, [_C.c_uint32, _C.POINTER(_abi.Result), _C.POINTER(_C.c_int32)]),
    "azh_break": (_C.c_int, [_C.c_int32, _C.c_uint32, _C.POINTER(_C.c_int32)]),
    "azh_watch": (_C.c_int, [_C.c_int32, _C.c_uint32, _C.c_uint32, _C.c_int32, _C.POINTER(_C.c_int32)]),
    "azh_camera": (_C.c_int, [_C.c_int32, _BYTES, _C.c_int32, _C.c_int32]),
    "azh_nfc_place": (_C.c_int, [_BYTES, _C.c_int32]),
    "azh_nfc_remove": (_C.c_int, []),
    "azh_nfc_state": (_C.c_int, [_C.POINTER(_C.c_int32)]),
    "azh_nfc_read": (_C.c_int, [_BYTES, _C.c_int32]),
    "azh_net_enable": (_C.c_int, [_BYTES]),
    "azh_net_put": (_C.c_int, [_BYTES, _C.c_int32]),
    "azh_net_take": (_C.c_int, [_BYTES, _C.c_int32, _C.POINTER(_C.c_int32)]),
    "azh_net_state": (_C.c_int, [_C.POINTER(_C.c_int32)]),
    "azh_events": (_C.c_int, [_C.POINTER(_abi.Event), _C.c_int32]),
    "azh_lid_set": (_C.c_int, [_C.c_int32]),
    "azh_lid_get": (_C.c_int, []),
    "azh_battery_set": (_C.c_int, [_C.c_int32, _C.c_int32, _C.c_int32]),
    "azh_battery_get": (_C.c_int, [_C.POINTER(_C.c_int32)]),
    "azh_power_press": (_C.c_int, []),
    "azh_voice_mask": (_C.c_int, [_C.c_uint32]),
    "azh_voice_table": (_C.c_int, [_C.POINTER(_C.c_uint32), _C.c_uint32, _C.c_uint32]),
    "azh_tex_watch": (_C.c_int, [_C.c_int32]),
    "azh_tex_list": (_C.c_int, [_C.POINTER(_C.c_uint32), _C.c_uint32, _C.c_uint32, _C.POINTER(_C.c_uint32)]),
    "azh_calls_watch": (_C.c_int, [_C.c_char_p, _C.c_int32]),
    "azh_draw_watch": (_C.c_int, [_C.c_int32]),
    "azh_draw_list": (_C.c_int, [_C.POINTER(_C.c_uint32), _C.c_uint32, _C.c_uint32, _C.POINTER(_C.c_uint32)]),
    "azh_gpu_load": (_C.c_int, [_C.POINTER(_C.c_uint32), _C.c_uint32]),
    "azh_read_phys": (_C.c_int, [_C.c_uint32, _BYTES, _C.c_uint32]),
    "azh_slider": (_C.c_int, [_C.c_int32]),
    "azh_steps": (_C.c_int, [_C.c_int32, _C.c_int32]),
    "azh_cycles": (_C.c_int, [_C.POINTER(_C.c_uint64)]),
    "azh_cover_watch": (_C.c_int, [_C.c_uint32, _C.c_uint32]),
    "azh_cover_read": (_C.c_int, [_C.POINTER(_C.c_uint8), _C.c_uint32]),
    "azh_cover_ran_watch": (_C.c_int, [_C.c_uint32, _C.c_uint32]),
    "azh_cover_ran_read": (_C.c_int, [_C.POINTER(_C.c_uint8), _C.c_uint32]),
    "azh_align": (_C.c_int, [_C.POINTER(_abi.AlignInfo)]),
    "azh_break_call": (_C.c_int, [_C.c_int32, _C.c_uint32, _C.c_uint32, _C.c_char_p]),
    "azh_busy": (_C.c_int, [_C.POINTER(_C.c_uint64)]),
    "azh_past_set": (_C.c_int, [_C.c_int32, _C.c_uint64, _C.c_uint64, _C.c_uint32, _C.c_uint32]),
    "azh_past_read": (_C.c_int, [_C.c_uint32, _C.c_uint64, _C.POINTER(_C.c_uint64), _C.c_uint32,
                                 _C.POINTER(_C.c_int32)]),
    "azh_cheat_count": (_C.c_int, []),
    "azh_cheat_get": (_C.c_int, [_C.c_int32, _BYTES, _C.c_uint32, _C.POINTER(_C.c_int32)]),
    "azh_cheat_set": (_C.c_int, [_C.c_int32, _C.c_int32]),
    "azh_stats": (_C.c_int, [_C.POINTER(_abi.Stats)]),
    "azh_abi_layout_sized": (_C.c_int, [_C.c_void_p, _C.c_uint32]),
    "azh_crash_quiet": (ctypes.c_int, [ctypes.c_int, ctypes.c_int]),
    "azh_app_events": (ctypes.c_int, [ctypes.POINTER(_abi.AppEvent), ctypes.c_int32, ctypes.POINTER(ctypes.c_int32)]),
    "azh_running": (ctypes.c_int, [ctypes.POINTER(_abi.Running)]),
    "azh_home_resume": (ctypes.c_int, []),
    "azh_home_close": (ctypes.c_int, []),
    "azh_net_mode": (ctypes.c_int, [ctypes.c_int32]),
    "azh_keyboard_answer": (_C.c_int, [_C.c_char_p, _C.c_int32]),
    "azh_keyboard_clear": (_C.c_int, []),
    "azh_keyboard_rows": (_C.c_int, [_C.POINTER(_abi.KeyboardRow), _C.c_int32, _C.POINTER(_abi.KeyboardInfo)]),
    "azh_keyboard_marks": (_C.c_int, [_C.POINTER(_C.c_uint64), _C.c_int32]),
    "azh_sd_fault": (_C.c_int, [_C.c_int32, _C.c_uint64, _C.c_uint32, _C.c_int32]),
    "azh_sd_fault_state": (_C.c_int, [_C.POINTER(_C.c_int32), _C.POINTER(_C.c_uint64), _C.POINTER(_C.c_int32)]),
    "azh_hot": (_C.c_int, [_C.c_int32]),
    "azh_hot_read": (_C.c_int, [_C.c_uint64, _C.POINTER(_abi.HotRow), _C.c_int32, _C.POINTER(_abi.HotInfo)]),
    "azh_pictures": (_C.c_int, [_C.c_int32]),
    "azh_pictures_read": (_C.c_int, [_C.POINTER(_abi.PicturesInfo)]),
    "azh_card_work": (_C.c_int, [_C.POINTER(_C.c_uint64)]),
    "azh_thread_runs": (_C.c_int, [_C.POINTER(_abi.ThreadRun), _C.c_int32, _C.POINTER(_C.c_int32)]),
    "azh_error": (_C.c_char_p, []),
}


def load(path: Path) -> Tuple[ctypes.CDLL, _abi.Layout]:
    """Load the host, set every prototype and check the ABI layout; raises HostError on any mismatch."""
    lib = ctypes.CDLL(str(path))
    for name, (restype, argtypes) in _PROTOTYPES.items():
        try:
            fn = getattr(lib, name)
        except AttributeError:
            raise HostError(f"host {path} lacks {name}: an older libazhost (this Python needs ABI "
                            f"{_abi.AZH_ABI_VERSION}); rebuild with make") from None
        fn.restype = restype
        fn.argtypes = argtypes
    layout = _abi.Layout()
    rc = lib.azh_abi_layout_sized(ctypes.byref(layout), ctypes.sizeof(layout))
    if rc != 0:                     # another size of azh_layout: nothing was written
        raise HostError(f"ABI mismatch: {last_error(lib)}; rebuild with make")
    _abi.check_layout(layout)
    return lib, layout


def last_error(lib: ctypes.CDLL) -> str:
    """The host's last error text."""
    raw = lib.azh_error()
    return raw.decode("utf-8", "replace") if raw else ""


def call(lib: ctypes.CDLL, name: str, *args: Any) -> int:
    """Call ``azh_<name>``; a negative return raises HostCallError(code, host text). Returns the code otherwise."""
    rc = getattr(lib, name)(*args)
    if rc < 0:
        raise HostCallError(rc, last_error(lib))
    return rc
