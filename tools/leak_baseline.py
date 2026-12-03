"""Handles per ``load_state`` on a core (item laz-906): boot the test app, save a state, load it N times, count the worker's
open handles (Windows) or descriptors (macOS, Linux) after a warm-up, and say which handle types grew (Windows, best effort).

    python -I tools/leak_baseline.py --core <dll> --app build/testapp.3dsx --workdir <dir> [--loads 60] [--warm 10]

The count is the one tests/python/test_handles_live.py uses (GetProcessHandleCount). The by-type table needs
NtQuerySystemInformation, DuplicateHandle and NtQueryObject; if one of them is refused it prints ``types: unavailable``
and the totals still stand. Exit code 0 when the loads were measured, 2 on a wrong argument, 3 when the emulator failed.
"""
from __future__ import annotations

import argparse
import collections
import os
import sys
from pathlib import Path
from typing import Dict, Optional

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "python"))
sys.path.insert(0, str(REPO / "tests" / "python"))

from libazahar import Emulator, LibAzaharError          # noqa: E402
from test_handles_live import open_handles              # noqa: E402  (the one counter, shared with the test)


def handle_types(pid: int) -> Optional[Dict[str, int]]:
    """Open handles of ``pid`` by object type name (Windows only; ``None`` when any step is refused)."""
    if sys.platform != "win32":
        return None
    import ctypes
    import ctypes.wintypes as wt
    nt = ctypes.WinDLL("ntdll")
    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    k32.OpenProcess.restype = wt.HANDLE
    k32.GetCurrentProcess.restype = wt.HANDLE
    k32.DuplicateHandle.argtypes = [wt.HANDLE, wt.HANDLE, wt.HANDLE, ctypes.POINTER(wt.HANDLE), wt.DWORD, wt.BOOL, wt.DWORD]
    k32.CloseHandle.argtypes = [wt.HANDLE]
    size = 1 << 22
    while True:                                          # SystemExtendedHandleInformation = 64
        buf = ctypes.create_string_buffer(size)
        need = wt.ULONG()
        status = nt.NtQuerySystemInformation(64, buf, size, ctypes.byref(need))
        if status == 0:
            break
        if status & 0xFFFFFFFF != 0xC0000004:            # not STATUS_INFO_LENGTH_MISMATCH
            return None
        size = max(size * 2, need.value + (1 << 20))

    class Entry(ctypes.Structure):
        _fields_ = [("obj", ctypes.c_void_p), ("pid", ctypes.c_size_t), ("handle", ctypes.c_size_t),
                    ("access", wt.ULONG), ("backtrace", wt.USHORT), ("type_index", wt.USHORT),
                    ("attrs", wt.ULONG), ("reserved", wt.ULONG)]

    count = ctypes.c_size_t.from_buffer(buf).value
    entries = (Entry * count).from_buffer(buf, 16)       # NumberOfHandles, Reserved, then the array
    mine = [(e.handle, e.type_index) for e in entries if e.pid == pid]
    proc = k32.OpenProcess(0x0040, False, pid)           # PROCESS_DUP_HANDLE
    if not proc:
        return None
    names: Dict[int, str] = {}
    totals: Dict[str, int] = collections.Counter()
    try:
        for handle, type_index in mine:
            if type_index not in names:
                dup = wt.HANDLE()
                if not k32.DuplicateHandle(proc, handle, k32.GetCurrentProcess(), ctypes.byref(dup), 0, False, 2):
                    continue                             # DUPLICATE_SAME_ACCESS; a refused one is counted as "?"
                try:
                    out = ctypes.create_string_buffer(1024)
                    got = wt.ULONG()
                    if nt.NtQueryObject(dup, 2, out, 1024, ctypes.byref(got)) == 0:   # ObjectTypeInformation
                        length = ctypes.c_ushort.from_buffer(out).value
                        ptr = ctypes.c_void_p.from_buffer(out, 8).value or 0
                        if length and ptr:
                            names[type_index] = ctypes.wstring_at(ptr, length // 2)
                finally:
                    k32.CloseHandle(dup)
            totals[names.get(type_index, f"?{type_index}")] += 1
    finally:
        k32.CloseHandle(proc)
    return dict(totals)


def main(argv: Optional[list] = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--core", type=Path, required=True)
    ap.add_argument("--app", type=Path, default=REPO / "build" / "testapp.3dsx")
    ap.add_argument("--workdir", type=Path, required=True)
    ap.add_argument("--loads", type=int, default=60)
    ap.add_argument("--warm", type=int, default=10)
    ap.add_argument("--option", action="append", default=[], metavar="KEY=VALUE", help="a core option override (repeatable)")
    args = ap.parse_args(argv)
    bad_option = [o for o in args.option if "=" not in o]
    if bad_option:
        print(f"leak_baseline: --option needs KEY=VALUE, got {bad_option[0]!r}", file=sys.stderr)
        return 2
    if args.loads < 1 or args.warm < 0 or not args.core.is_file() or not args.app.is_file():
        print("leak_baseline: bad argument (--loads >= 1, --warm >= 0, --core and --app must be files)", file=sys.stderr)
        return 2
    args.workdir.mkdir(parents=True, exist_ok=True)
    os.environ["LAZ_CORE"] = str(args.core.resolve())
    print(f"core={args.core} sys.platform={sys.platform} loads={args.loads} warm={args.warm}")
    try:
        with Emulator(args.app, args.workdir / "leak", options=dict(o.split("=", 1) for o in args.option)) as emu:
            emu.run(60)
            state = args.workdir / "leak.state"
            emu.save_state(state)
            for _ in range(args.warm):
                emu.load_state(state)
            emu.run(1)
            before, types_before = open_handles(emu.pid), handle_types(emu.pid)
            for _ in range(args.loads):
                emu.load_state(state)
            emu.run(1)
            after, types_after = open_handles(emu.pid), handle_types(emu.pid)
    except LibAzaharError as exc:
        print(f"leak_baseline: emulator failed: {exc}", file=sys.stderr)
        return 3
    per_load = (after - before) / args.loads
    print(f"handles before={before} after={after} loads={args.loads} per_load={per_load:.2f} "
          f"bound_5pct={before * 1.05:.1f} {'WITHIN' if after <= before * 1.05 else 'OVER'}")
    if types_before is None or types_after is None:
        print("types: unavailable")
    else:
        for name in sorted(set(types_before) | set(types_after)):
            delta = types_after.get(name, 0) - types_before.get(name, 0)
            print(f"type {name:<24} before={types_before.get(name, 0):<5} after={types_after.get(name, 0):<5} delta={delta:+d}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
