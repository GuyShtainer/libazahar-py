"""Shared by the live tests of the camera and the NFC reader (phase 16): the core check, a boot of the camera and NFC test
app, and waits that go by what the guest says, never by a frame number worked out beforehand.

The app's control file, its ``g_camnfc`` words and its log are read with ``tests/gate_p16_a.py``; pictures and the script's
own colour conversion come from ``tests/gate_p16_c.py``.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any, Callable, Dict

import gate_p16_a
from conftest import _exports, _missing

from libazahar import Emulator

CAP_FRAMES = 900            # no wait in these tests may take longer; the app needs well under 100


def need_p16_core(core: Path) -> None:
    """The core must export the camera and NFC calls: a failure under LAZ_REQUIRE_EMULATOR=1, else a skip. Decided by the
    export, never by the version text."""
    if not _exports(core, "lazpy_nfc_place"):
        _missing(core, "this core has no camera / NFC exports: it is older than lazpy.5", "p16_core")


def boot(host_paths: Any, app: tuple, workdir: Path, control: str, **kwargs: Any) -> Emulator:
    """An Emulator on the camera and NFC test app with this control file, before its first frame."""
    need_p16_core(host_paths.core)
    program, elf = app
    seed = gate_p16_a.seed(workdir, "sd", control)
    return Emulator(program, workdir / "run", sd_seed=seed, core=host_paths.core, elf=elf, **kwargs)


def restore(host_paths: Any, app: tuple, folder: Path, state: Path, **kwargs: Any) -> Emulator:
    """An Emulator in a new process that starts from ``state``."""
    program, elf = app
    return Emulator(program, folder, state=state, core=host_paths.core, elf=elf, **kwargs)


def run_until_guest(emu: Emulator, ready: Callable[[Dict[str, int]], bool], what: str) -> Dict[str, int]:
    """Run frame by frame until ``ready(g_camnfc)``; returns the words."""
    for _ in range(CAP_FRAMES):
        emu.run(1)
        words = gate_p16_a.read_state(emu)
        if ready(words):
            return words
    raise AssertionError(f"{what} did not happen in {CAP_FRAMES} frames; the guest: {words}")


def run_until_log(emu: Emulator, text: str) -> str:
    """Run frame by frame until the guest's log holds ``text``, then five more frames; returns the log."""
    for _ in range(CAP_FRAMES):
        emu.run(1)
        if text in gate_p16_a.log_text(emu):
            emu.run(5)
            return gate_p16_a.log_text(emu)
    raise AssertionError(f"no {text!r} in the log in {CAP_FRAMES} frames: {gate_p16_a.log_text(emu)[-300:]!r}")


def capture(emu: Emulator, count: int) -> Dict[str, int]:
    """Run until at least ``count`` captures are done and the guest waits for the next one. Only then do ``crc`` and the
    corners belong to the last capture: the guest raises ``count`` first and computes them after."""
    return run_until_guest(emu, lambda words: words["count"] >= count and words["waiting"] == 1, f"capture {count}")
