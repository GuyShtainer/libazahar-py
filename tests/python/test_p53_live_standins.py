"""The stand-in emulator of ``test_p53_live.py``. A file of its own because the holder imports it under ``python -I``,
where pytest may not be importable."""
from __future__ import annotations

import json
import os
from types import SimpleNamespace
from typing import Any

from fakeemu import FakeEmu, FakeRegs
from libazahar.results import ThreadInfo


def _thread(tid: int, pid: int, pc: int) -> ThreadInfo:
    return ThreadInfo(tid=tid, pid=pid, status=1, status_name="running", core=0, priority=48, is_current=False, pc=pc,
                      lr=0x100105, sp=0x0FFFF000, cpsr=0x10)


class Emu(FakeEmu):
    """``FakeEmu`` with what protocol 13 calls."""

    def __init__(self, app: Any, workdir: Any, *, installed: Any = None, **kwargs: Any) -> None:
        super().__init__(app, workdir, **kwargs)
        (self.workdir / "installed.json").write_text(json.dumps(None if installed is None else [str(p) for p in installed]))

    def threads(self) -> Any:                       # a system thread with the lowest tid, then the program's two
        return (_thread(1, 2, 0x900000), _thread(6, 7, 0x100100), _thread(4, 7, 0x100004))

    def regs(self, tid: Any = None) -> Any:
        r = (0,) * 14 + (0x100105, 0x100004)
        return FakeRegs(r=r, cpsr=0x10, fpscr=0, fpexc=0, vfp=(0,) * 64, tid=tid or 4)

    def reboot(self) -> None:
        self.note("reboot")
        os.environ.pop("LAZ_FAKE_STOP", None)       # the new boot does not fail
        self.closed, self.frame_total = False, 0

    def inject(self, kind: str, *, tid: Any = None) -> Any:
        self.note("inject", kind, tid)
        return SimpleNamespace(kind=kind, tid=tid or 4, undo=lambda: self.note("undo"))
