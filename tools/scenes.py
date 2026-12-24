# SPDX-License-Identifier: GPL-3.0-or-later
"""The scenes of phase 19's measurements (docs/plans/phase-19.md section 3), shared by its scripts.

    emu = scenes.open_scene(spec, workdir, core, base=None)   # booted and standing at the scene's start
    emu.run(n, inputs=scenes.walk(spec, n))

``spec`` is ``testapp-2d``, ``testapp-3d``, ``tone`` or the path of a scene JSON (keys ``app``, ``seed``, ``start``,
``ready_file``, ``ready_text``, ``ready_max``, ``settle``, ``walk``). The test apps are read from ``LAZ_APPS``, else
``<repo>/build``, else (in a lane worktree) the main checkout's ``build``.
"""
from __future__ import annotations

import json
import os
import shutil
import sys
from pathlib import Path
from typing import List, Optional, Tuple, Union

REPO = Path(__file__).resolve().parents[1]
for _folder in (REPO / "python", REPO / "tests", REPO / "tests" / "python"):
    if str(_folder) not in sys.path:
        sys.path.insert(0, str(_folder))
import testapp_log  # noqa: E402
from dsp_component import write_component  # noqa: E402
from libazahar import Buttons, Emulator, _cfg  # noqa: E402

WARMUP_FRAMES = 300             # test-app scenes stop here
BASE_FRAMES = 60                # the short boot that makes a base
TESTAPP_SCENES = {"testapp-2d": ("testapp.3dsx", "2d"), "testapp-3d": ("testapp.3dsx", "3d"),
                  "tone": ("testapp-tone.3dsx", None)}
WALK = {"frames": 360, "presses": [{"frame": 1 + 90 * i, "keys": key, "length": 40}
                                   for i, key in enumerate(("LEFT", "RIGHT", "DOWN", "UP"))]}
Spec = Union[str, Path]
Inputs = List[Tuple[int, Buttons]]


def apps_dir() -> Path:
    """The folder with the built test apps."""
    env = os.environ.get("LAZ_APPS")
    if env:
        return Path(env).resolve()
    if not (REPO / "build" / "testapp.3dsx").is_file() and REPO.parent.name == "worktrees":
        return REPO.parents[2] / "build"            # <main>/.claude/worktrees/<lane>
    return REPO / "build"


def load_scene(spec: Spec) -> dict:
    """The scene as a dict in the JSON's shape; a JSON scene's relative ``app`` and ``seed`` are taken from its folder.

    Raises FileNotFoundError for an unknown name or path and KeyError for a JSON without a needed key."""
    if str(spec) in TESTAPP_SCENES:
        app, _ = TESTAPP_SCENES[str(spec)]
        return {"app": str(apps_dir() / app), "walk": WALK}
    path = Path(spec)
    scene = json.loads(path.read_text(encoding="utf-8"))
    for key in ("app", "seed", "start", "ready_file", "ready_text", "ready_max", "settle", "walk"):
        if key not in scene:
            raise KeyError(f"{path}: the scene has no {key!r}")
    for key in ("app", "seed"):
        scene[key] = str(path.resolve().parent / scene[key])        # an absolute value stays itself
    return scene


def movie(presses: list, frames: int) -> Inputs:
    """``[{frame, keys, length}]`` as ``run`` inputs within 1..``frames``; nothing is held after frame ``frames``."""
    out: Inputs = []
    for press in presses:
        if press["frame"] < frames:
            out.append((press["frame"], getattr(Buttons, press["keys"])))
            out.append((min(press["frame"] + press["length"], frames), Buttons(0)))
    return sorted(out, key=lambda item: item[0])


def walk(spec: Spec, frames: int) -> Inputs:
    """The inputs of one batch of ``frames`` frames: the scene's walk, repeated until ``frames``."""
    pattern = load_scene(spec)["walk"]
    period = pattern["frames"]
    presses = [dict(press, frame=press["frame"] + start)
               for start in range(0, frames, period) for press in pattern["presses"]]
    return movie(presses, frames)


def _seed(spec: Spec, scene: dict, folder: Path) -> Path:
    """The SD seed folder: the JSON scene's own (only read), or one made in ``folder`` for a test-app scene."""
    if str(spec) not in TESTAPP_SCENES:
        return Path(scene["seed"])
    seed = folder / "seed"
    seed.mkdir(parents=True, exist_ok=True)
    draw = TESTAPP_SCENES[str(spec)][1]
    if draw is None:
        write_component(seed)
    else:
        testapp_log.write_control(seed, draw=draw)
    return seed


def _make_base(spec: Spec, scene: dict, base: Path, core: Spec) -> None:
    """Boot once so that the console id and the config exist; ``base`` appears only when that worked."""
    making = base.with_name(base.name + ".making")
    shutil.rmtree(making, ignore_errors=True)
    making.mkdir(parents=True)
    with Emulator(scene["app"], making, sd_seed=_seed(spec, scene, making), core=core, fresh_sd=True) as emu:
        emu.run(BASE_FRAMES)
        sd = emu.sd
    if not _cfg.config_file(making).is_file():
        raise RuntimeError(f"the base boot left no config file in {making}")
    shutil.rmtree(sd)                      # never copied: a run empties and seeds its own card
    making.rename(base)


def open_scene(spec: Spec, workdir: Spec, core: Spec, base: Optional[Spec] = None) -> Emulator:
    """An open Emulator standing at the scene's start: frame 300 for a test-app scene; for a JSON scene the ready
    frame + ``settle``. The caller closes it.

    ``base`` is a folder for this scene and this core: made by a short boot when it is not there, then its ``sys/``
    (console id, config, shader cache; not the SD card) is copied into ``workdir``, which must be new or empty.
    Without ``base`` the console id is drawn anew for a new ``workdir``. The SD card is always emptied and seeded.
    Raises RuntimeError when a JSON scene never shows its ready text, FileExistsError for a used ``workdir``."""
    scene = load_scene(spec)
    workdir = Path(workdir).resolve()
    if base is not None:
        base = Path(base).resolve()
        if workdir.exists() and any(workdir.iterdir()):
            raise FileExistsError(f"{workdir} is not empty: a run from a base needs a new folder")
        if not base.is_dir():
            _make_base(spec, scene, base, core)
        shutil.copytree(base / "sys", workdir / "sys", ignore=shutil.ignore_patterns("sdmc"), dirs_exist_ok=True)
    workdir.mkdir(parents=True, exist_ok=True)
    elf = apps_dir() / "testapp.elf"
    emu = Emulator(scene["app"], workdir, sd_seed=_seed(spec, scene, workdir), core=core, fresh_sd=True,
                   elf=elf if str(spec) in ("testapp-2d", "testapp-3d") and elf.is_file() else None)
    try:
        if str(spec) in TESTAPP_SCENES:
            emu.run(WARMUP_FRAMES)
            return emu
        result = emu.run(scene["ready_max"], inputs=movie(scene["start"], scene["ready_max"]),
                         stop_file=scene["ready_file"], stop_text=scene["ready_text"], stop_every=1)
        if result.stopped_by != "sd_text":
            raise RuntimeError(f"{spec}: no {scene['ready_text']!r} after {emu.frame_total} frames "
                               f"(stopped by {result.stopped_by})")
        emu.run(scene["settle"], inputs=[(1, Buttons(0))])
        return emu
    except BaseException:
        emu.close()
        raise
