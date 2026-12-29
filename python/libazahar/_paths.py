"""Where things live: the repo root, the host library, the core, MoltenVK and the option profile (all absolute).

In a checkout of the repository they are looked for in its folders. Outside one (an installed wheel) the downloaded files
are in the per-user folder that ``python -m libazahar fetch`` fills, and the option profiles are in ``data/``."""
from __future__ import annotations

import contextlib
import json
import os
import re
import sys
import uuid
from pathlib import Path
from typing import Optional

from .errors import HostError

__all__ = ["repo_root", "in_checkout", "fetched_dir", "fix_hint", "host_path", "core_path", "mvk_path", "profile_path",
           "lazpy_profile", "cache_dir"]

MVK_DEFAULT = "dl/moltenvk/MoltenVK/MoltenVK/dynamic/dylib/macOS/libMoltenVK.dylib"
SUFFIX = ".dylib" if sys.platform == "darwin" else ".dll" if sys.platform == "win32" else ".so"   # shared libraries
LINUX_VULKAN = "libvulkan.so.1"   # Linux: the system Vulkan loader, a bare name for dlopen (never resolved here)
WIN_VULKAN = "vulkan-1.dll"     # Windows: the Vulkan loader, found by the host in System32 (never resolved here)
DATA = Path(__file__).resolve().parent / "data"    # the pins and the two option profiles, shipped in the package
FETCH_COMMAND = "python -m libazahar fetch"


def repo_root() -> Path:
    """``LAZ_ROOT``, else the repo this package sits in (right for an editable install or a run from the tree)."""
    env = os.environ.get("LAZ_ROOT")
    root = Path(env) if env else Path(__file__).resolve().parents[2]
    return root.resolve()


def in_checkout() -> bool:
    """True when ``LAZ_ROOT`` is set, or :func:`repo_root` holds ``core/PIN`` (an editable install, or a run from the
    tree)."""
    return bool(os.environ.get("LAZ_ROOT")) or (repo_root() / "core" / "PIN").is_file()


def fetched_dir() -> Path:
    """The folder ``fetch`` fills for this version of the package: ``cache_dir("bin-<version>")`` (not created)."""
    from . import __version__       # late: the package imports this module while it loads
    return cache_dir(f"bin-{__version__}")


def fix_hint(in_a_checkout: str) -> str:
    """What an error tells the user to do: ``in_a_checkout`` in a checkout, else to run ``fetch``."""
    return in_a_checkout if in_checkout() else f"run `{FETCH_COMMAND}`"


def host_path() -> Path:
    """``LAZ_HOST``, else ``<root>/build/libazhost<suffix>`` in a checkout and ``fetched_dir()/libazhost<suffix>``
    outside one; HostError when it is not there."""
    env = os.environ.get("LAZ_HOST")
    if env:
        path = Path(env)
    else:
        path = (repo_root() / "build" if in_checkout() else fetched_dir()) / f"libazhost{SUFFIX}"
    path = path.resolve()
    if not path.is_file():
        how = (fix_hint("build it with make, set LAZ_ROOT or LAZ_HOST, or install with pip install -e .")
               + ("" if in_checkout() else " (or set LAZ_HOST)"))
        raise HostError(f"host library {path} not found: {how}")
    return path


def core_path(core: Optional[str] = None) -> Path:
    """The core: the argument, else ``LAZ_CORE``, else our core ``azahar_lazpy_libretro<suffix>``: in a checkout in
    ``<root>/dl/lazpy-core/`` (``tools/fetch.sh --lazpy-core``), outside one in :func:`fetched_dir`."""
    chosen = core or os.environ.get("LAZ_CORE")
    if chosen:
        return Path(chosen).resolve()
    folder = repo_root() / "dl" / "lazpy-core" if in_checkout() else fetched_dir()
    return (folder / f"azahar_lazpy_libretro{SUFFIX}").resolve()


def core_pin(path: Path) -> Optional[int]:
    """The N of ``lazpy.N`` that the core file at ``path`` must reach, or None when any core will do. Only a core in a
    default place (``<root>/dl/lazpy-core/`` or :func:`fetched_dir`) with ``LAZ_CORE`` unset is held to the pinned
    release in ``data/pins.json``: it is the one a new release leaves behind. A core that was named is taken as it is."""
    if os.environ.get("LAZ_CORE"):
        return None
    name = f"azahar_lazpy_libretro{SUFFIX}"
    defaults = [repo_root() / "dl" / "lazpy-core" / name] if in_checkout() else [fetched_dir() / name]
    if Path(path).resolve() not in [default.resolve() for default in defaults]:
        return None
    try:
        systems = json.loads((DATA / "pins.json").read_text(encoding="utf-8"))["systems"]
        found = [re.search(r"lazpy\.(\d+)", system["core"]["url"].rsplit("/", 1)[-1])
                 for system in systems.values() if "core" in system]
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return None
    return max((int(match.group(1)) for match in found if match), default=None)


def cache_dir(name: str) -> Path:
    """A per-user cache folder ``libazahar-py/<name>`` (not created): macOS ``~/Library/Caches``; Linux
    ``$XDG_CACHE_HOME`` when it is an absolute path (the XDG rule: a relative one is ignored), else ``~/.cache``;
    Windows ``%LOCALAPPDATA%``."""
    if sys.platform == "win32":
        base = Path(os.environ.get("LOCALAPPDATA") or Path.home() / "AppData" / "Local")
    elif sys.platform.startswith("linux"):
        xdg = os.environ.get("XDG_CACHE_HOME")
        base = Path(xdg) if xdg and os.path.isabs(xdg) else Path.home() / ".cache"
    else:
        base = Path.home() / "Library" / "Caches"
    return base / "libazahar-py" / name


def mvk_path() -> Path:
    """MoltenVK: ``LAZ_MVK``, else the default under ``<root>/dl/moltenvk/`` in a checkout and
    ``fetched_dir()/libMoltenVK.dylib`` outside one. On Windows, with ``LAZ_MVK`` unset, the
    bare name ``vulkan-1.dll`` (not a path: the host loads it from System32); on Linux the bare ``libvulkan.so.1``
    (the system loader, found by the dynamic loader's own search)."""
    env = os.environ.get("LAZ_MVK")
    if not env and sys.platform == "win32":
        return Path(WIN_VULKAN)
    if not env and sys.platform.startswith("linux"):
        return Path(LINUX_VULKAN)
    if env:
        return Path(env).resolve()
    return (repo_root() / MVK_DEFAULT if in_checkout() else fetched_dir() / "libMoltenVK.dylib").resolve()


def profile_path() -> Path:
    """The option profile: ``LAZ_PROFILE``, else ``<root>/host/options-default.txt`` in a checkout and the package's
    ``data/options-default.txt`` outside one."""
    env = os.environ.get("LAZ_PROFILE")
    if env:
        return Path(env).resolve()
    return (repo_root() / "host" if in_checkout() else DATA).joinpath("options-default.txt").resolve()


def lazpy_profile() -> Optional[Path]:
    """The option lines our core adds: ``LAZ_LAZPY_PROFILE`` (the text ``none`` gives None; a missing file it names is a
    HostError), else ``<root>/core/options-lazpy.txt`` in a checkout and the package's ``data/options-lazpy.txt``
    outside one, or None when that file is not there."""
    env = os.environ.get("LAZ_LAZPY_PROFILE")
    if env == "none":
        return None
    if env:
        path = Path(env).resolve()
        if not path.is_file():
            raise HostError(f"LAZ_LAZPY_PROFILE {path} is not a file")
        return path
    path = (repo_root() / "core" if in_checkout() else DATA).joinpath("options-lazpy.txt").resolve()
    return path if path.is_file() else None


def write_whole(path: Path, data: bytes) -> None:
    """Write ``data`` to ``path`` whole or not at all: to a temporary name in the same folder, then ``os.replace``. On an
    error (OSError) the temporary file is removed and an older ``path`` stays as it was."""
    temporary = path.with_name(f".lazpy-{uuid.uuid4().hex}.tmp")
    try:
        temporary.write_bytes(data)
        os.replace(temporary, path)
    except BaseException:
        with contextlib.suppress(OSError):
            temporary.unlink()
        raise
