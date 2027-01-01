"""pytest setup: import paths, the skip-or-fail rule (LAZ_REQUIRE_EMULATOR), and per-test work folders."""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Callable, NamedTuple

import pytest

REPO = Path(__file__).resolve().parents[2]
for _folder in (REPO / "python", REPO / "tests", Path(__file__).resolve().parent):   # before any import of the package
    if str(_folder) not in sys.path:
        sys.path.insert(0, str(_folder))

from core_kind import is_lazpy_core  # noqa: E402


class HostPaths(NamedTuple):
    """The files an emulator test needs."""

    host: Path
    core: Path
    app: Path


# The skip messages of every core, host or emulator fixture start with this, and the tests that use those fixtures carry
# the needs_core marker (set below). tools/skips_check.py allows exactly such skips in the fast tier.
NEEDS_CORE = "needs_core: "
CORE_FIXTURES = {"host_lib", "host_paths", "stock_core", "lazpy_core", "lazpy3_core", "old_core", "probe_app", "camnfc_app", "uds_app", "sdopen_app",
                 "files_app", "old4_core", "old6_core"}


def pytest_collection_modifyitems(items: list) -> None:
    """Mark every test that asks for a core, host or emulator fixture with ``needs_core``."""
    for item in items:
        if CORE_FIXTURES & set(getattr(item, "fixturenames", ())):
            item.add_marker(pytest.mark.needs_core)


def _optional_inputs() -> set:
    """The fixture names in ``LAZ_OPTIONAL_INPUTS`` (space or comma separated): inputs a runner cannot make, such as
    the probe app (needs devkitARM) or a lazpy.2 core on a CI runner. They skip even under LAZ_REQUIRE_EMULATOR=1."""
    return set(re.split(r"[\s,]+", os.environ.get("LAZ_OPTIONAL_INPUTS", "").strip())) - {""}


def _missing(what: Path, why: str, fixture: str = "") -> None:
    text = f"{what} is missing ({why})"
    if fixture in _optional_inputs():
        pytest.skip(f"{NEEDS_CORE}{text}; optional here (LAZ_OPTIONAL_INPUTS names {fixture})")
    if os.environ.get("LAZ_REQUIRE_EMULATOR") == "1":
        pytest.fail(text)
    pytest.skip(NEEDS_CORE + text)


def need_source_app(elf: Path | None = None, hook: str | None = None, start: str | None = None) -> Path:
    """The ELF of the source-built test app (default build/testapp.elf; the released app ships none, and a runner has
    no devkitARM to build it). Missing: skip naming source_app when LAZ_OPTIONAL_INPUTS lists it, fail under
    LAZ_REQUIRE_EMULATOR=1 otherwise, else a plain needs_core skip. With ``hook``, ``start`` is the app's start line
    (``testapp_log.start_line``) and a hook it does not list goes through the same ``_missing`` call."""
    path = Path(elf) if elf is not None else REPO / "build" / "testapp.elf"
    if not path.is_file():
        _missing(path, "the source-built test app: run make testapp (needs devkitARM)", "source_app")
    if hook is not None:
        if start is None:
            raise ValueError("a hook check needs the app's start line")
        import testapp_log
        reason = testapp_log.hook_skip_reason(start, hook)
        if reason is not None:
            _missing(path, reason, "source_app")
    return path


def need_connect_app() -> Path:
    """``build/testapp-connect.3dsx`` (``make testapp-connect``), or the skip or failure of a missing input
    (``connect_app`` in LAZ_OPTIONAL_INPUTS)."""
    path = REPO / "build" / "testapp-connect.3dsx"
    if not path.is_file():
        _missing(path, "build the network test app (make testapp-connect)", "connect_app")
    return path


@pytest.fixture(scope="session")
def host_lib() -> Path:
    """build/libazhost<suffix> (skip, or fail under LAZ_REQUIRE_EMULATOR=1, when it is not built)."""
    from libazahar import _paths
    path = REPO / "build" / f"libazhost{_paths.SUFFIX}"
    if not path.is_file():
        _missing(path, "run make")
    return path


def _kind(core: Path) -> str:
    """``lazpy`` for our patched core (its exports say so, whatever the file is called), else ``stock``."""
    return "lazpy" if is_lazpy_core(core) else "stock"


def pytest_report_header(config: pytest.Config) -> str:
    """One line at session start: the core the default tests use."""
    from libazahar import _paths
    core = _paths.core_path()
    return f"core={core} kind={_kind(core)}"


@pytest.fixture(scope="session")
def host_paths(host_lib: Path) -> HostPaths:
    """The host library, the core (``LAZ_CORE`` wins) and the test app (skip, or fail under LAZ_REQUIRE_EMULATOR=1)."""
    from libazahar import _paths
    core = _paths.core_path()
    app = REPO / "build" / "testapp.3dsx"
    if not core.is_file():
        _missing(core, "run tools/fetch.sh --lazpy-core or set LAZ_CORE")
    if not app.is_file():
        _missing(app, "run make testapp")
    return HostPaths(host_lib, core, app)


def _stock_core_path() -> Path:
    """``LAZ_STOCK_CORE`` as a path; skip when unset (always, even under LAZ_REQUIRE_EMULATOR=1: the stock core is
    never required); a failure under LAZ_REQUIRE_EMULATOR=1 when it names no file."""
    env = os.environ.get("LAZ_STOCK_CORE")
    if not env:
        pytest.skip(NEEDS_CORE + "set LAZ_STOCK_CORE to Azahar's own core to compare cores")
    core = Path(env)
    if not core.is_file():
        _missing(core, "LAZ_STOCK_CORE names no file")
    return core


@pytest.fixture(scope="session")
def stock_core() -> Path:
    """Azahar's own core, only when ``LAZ_STOCK_CORE`` names it (tests that compare cores; otherwise they skip)."""
    return _stock_core_path()


@pytest.fixture(scope="session")
def lazpy_core() -> Path:
    """Our patched core: ``LAZ_CORE`` when it names one, else build-core/ under the repo, else dl/lazpy-core/."""
    from libazahar import _paths
    chosen = _paths.core_path()
    candidates = [chosen] if _kind(chosen) == "lazpy" else []
    name = f"azahar_lazpy_libretro{_paths.SUFFIX}"
    candidates += [REPO / "build-core" / name, REPO / "dl" / "lazpy-core" / name]
    core = next((c for c in candidates if c.is_file()), candidates[0])
    if not core.is_file():
        _missing(core, "run tools/fetch.sh --lazpy-core, build our core or set LAZ_CORE")
    return core


def _exports(core: Path, *names: str) -> bool:
    """True when the core file holds every name (a byte search of the Mach-O export trie or the PE export names)."""
    import mmap
    with open(core, "rb") as handle, mmap.mmap(handle.fileno(), 0, access=mmap.ACCESS_READ) as blob:
        return all(blob.find(name.encode()) >= 0 for name in names)


@pytest.fixture(scope="session")
def lazpy3_core() -> Path:
    """The core the tests use (``LAZ_CORE``), which must export lazpy_exact_inputs and lazpy_fault (core lazpy.3)."""
    from libazahar import _paths
    core = _paths.core_path()
    if not core.is_file():
        _missing(core, "set LAZ_CORE to a lazpy.3 core")
    if not _exports(core, "lazpy_exact_inputs", "lazpy_fault"):
        _missing(core, "this core has no lazpy_exact_inputs / lazpy_fault: it is older than lazpy.3")
    return core


@pytest.fixture(scope="session")
def old_core() -> Path:
    """A lazpy.2 core for the refusal tests: ``LAZ_CORE_OLD``, else ``build-core/azahar_lazpy_libretro<suffix>``."""
    from libazahar import _paths
    env = os.environ.get("LAZ_CORE_OLD")
    core = Path(env) if env else REPO / "build-core" / f"azahar_lazpy_libretro{_paths.SUFFIX}"
    if not core.is_file():
        _missing(core, "set LAZ_CORE_OLD to a lazpy.2 core", "old_core")
    if _exports(core, "lazpy_exact_inputs", "lazpy_fault"):
        pytest.fail(f"{core} already exports the lazpy.3 names: LAZ_CORE_OLD must name a lazpy.2 core")
    return core


@pytest.fixture(scope="session")
def probe_app() -> tuple:
    """(the probe app's .3dsx, its .elf): ``build/testapp-probe.*`` (``make testapp-probe`` or runs/p9/905/)."""
    app, elf = REPO / "build" / "testapp-probe.3dsx", REPO / "build" / "testapp-probe.elf"
    for path in (app, elf):
        if not path.is_file():
            _missing(path, "build the probe app (make testapp-probe) or copy it from runs/p9/905/", "probe_app")
    return app, elf


@pytest.fixture(scope="session")
def camnfc_app() -> tuple:
    """(the camera and NFC test app's .3dsx, its .elf): ``build/testapp-camnfc.*`` (``make testapp-camnfc``)."""
    app, elf = REPO / "build" / "testapp-camnfc.3dsx", REPO / "build" / "testapp-camnfc.elf"
    for path in (app, elf):
        if not path.is_file():
            _missing(path, "build the camera and NFC app (make testapp-camnfc)", "camnfc_app")
    return app, elf


@pytest.fixture(scope="session")
def uds_app() -> tuple:
    """(the local wireless test app's .3dsx, its .elf): ``build/testapp-uds.*`` (``make testapp-uds``)."""
    app, elf = REPO / "build" / "testapp-uds.3dsx", REPO / "build" / "testapp-uds.elf"
    for path in (app, elf):
        if not path.is_file():
            _missing(path, "build the local wireless test app (make testapp-uds)", "uds_app")
    return app, elf


@pytest.fixture(scope="session")
def sdopen_app() -> tuple:
    """(the SD-open test app's .3dsx, its .elf): ``build/testapp-sdopen.*`` (``make testapp-sdopen``)."""
    app, elf = REPO / "build" / "testapp-sdopen.3dsx", REPO / "build" / "testapp-sdopen.elf"
    for path in (app, elf):
        if not path.is_file():
            _missing(path, "build the SD-open app (make testapp-sdopen)", "sdopen_app")
    return app, elf


@pytest.fixture(scope="session")
def files_app() -> tuple:
    """(the files test app's .cia, its .elf): ``build/testapp-files.*`` (``make testapp-files``)."""
    app, elf = REPO / "build" / "testapp-files.cia", REPO / "build" / "testapp-files.elf"
    for path in (app, elf):
        if not path.is_file():
            _missing(path, "build the files app (make testapp-files, needs makerom)", "files_app")
    return app, elf


@pytest.fixture(scope="session")
def old4_core() -> Path:
    """The kept lazpy.4 core: ``LAZ_CORE_OLD4``, else ``runs/p16/core-lazpy4/azahar_lazpy_libretro<suffix>``. It must
    export lazpy_break and hold exactly 12 ``lazpy_`` names."""
    from libazahar import _paths
    env = os.environ.get("LAZ_CORE_OLD4")
    core = Path(env) if env else REPO / "runs" / "p16" / "core-lazpy4" / f"azahar_lazpy_libretro{_paths.SUFFIX}"
    if not core.is_file():
        _missing(core, "set LAZ_CORE_OLD4 to the kept lazpy.4 core", "old4_core")
    if not _exports(core, "lazpy_break"):
        pytest.fail(f"{core} does not export lazpy_break: LAZ_CORE_OLD4 must name a lazpy.4 core")
    nm = shutil.which("nm")
    if nm is not None and sys.platform == "darwin":
        listing = subprocess.run([nm, "-gU", str(core)], capture_output=True, text=True, check=True).stdout
        count = len({line.split()[-1] for line in listing.splitlines() if "lazpy_" in line})
        if count != 12:
            pytest.fail(f"{core} holds {count} lazpy_ names, not 12: LAZ_CORE_OLD4 must name a lazpy.4 core")
    return core


@pytest.fixture(scope="session")
def old6_core() -> Path:
    """The kept lazpy.6 core: ``LAZ_CORE_OLD6``, else ``runs/p30/core-lazpy6/azahar_lazpy_libretro<suffix>``. It must
    export lazpy_lid_set and hold exactly 39 ``lazpy_`` names."""
    from libazahar import _paths
    env = os.environ.get("LAZ_CORE_OLD6")
    core = Path(env) if env else REPO / "runs" / "p30" / "core-lazpy6" / f"azahar_lazpy_libretro{_paths.SUFFIX}"
    if not core.is_file():
        _missing(core, "set LAZ_CORE_OLD6 to the kept lazpy.6 core", "old6_core")
    if not _exports(core, "lazpy_lid_set"):
        pytest.fail(f"{core} does not export lazpy_lid_set: LAZ_CORE_OLD6 must name a lazpy.6 core")
    nm = shutil.which("nm")
    if nm is not None and sys.platform == "darwin":
        listing = subprocess.run([nm, "-gU", str(core)], capture_output=True, text=True, check=True).stdout
        count = len({line.split()[-1] for line in listing.splitlines() if "lazpy_" in line})
        if count != 39:
            pytest.fail(f"{core} holds {count} lazpy_ names, not 39: LAZ_CORE_OLD6 must name a lazpy.6 core")
    return core


@pytest.fixture
def workdir(request: pytest.FixtureRequest) -> Path:
    """A fresh ``runs/d-pytest/<test name>/``."""
    name = re.sub(r"[^A-Za-z0-9_.-]", "_", request.node.name)
    path = REPO / "runs" / "d-pytest" / name
    if path.exists():
        import shutil
        shutil.rmtree(path)
    path.mkdir(parents=True)
    return path


@pytest.fixture
def seed(workdir: Path) -> Callable[..., Path]:
    """Build an SD seed folder holding the test app's control file (needs ``testapp_log`` from step C)."""
    def make(**control_keys: object) -> Path:
        import testapp_log
        folder = workdir / "seed"
        testapp_log.write_control(folder, **control_keys)
        return folder
    return make


@pytest.fixture
def repo_root() -> Path:
    """The repo root."""
    return REPO


def _linux_pids_naming(folder: str, proc: Path = Path("/proc")) -> list:
    """``_pids_naming`` from ``/proc``: on GitHub's Ubuntu the ``ps -axo`` listing did not show the process (2026-12-23)."""
    found = []
    for entry in proc.iterdir():
        if not entry.name.isdigit() or int(entry.name) == os.getpid():
            continue
        try:
            words = (entry / "cmdline").read_bytes().split(b"\0")
        except OSError:                                     # it ended, or it is not ours to read
            continue
        if folder in " ".join(os.fsdecode(word) for word in words):
            found.append(int(entry.name))
    return found


def _pids_naming(folder: Path) -> list:
    """Pids of processes whose command line names ``folder`` (a holder still booting has no holder.json yet)."""
    import subprocess
    want = str(folder).replace("/", "\\").lower()
    if sys.platform.startswith("linux"):
        return _linux_pids_naming(str(folder))
    if sys.platform == "win32":
        # by full path: the Windows test environment (cenv.sh) has no powershell on PATH, and the lookup silently found
        # nothing (laz-1100 winreap)
        shell = Path(os.environ.get("SYSTEMROOT", r"C:\Windows")) / "System32" / "WindowsPowerShell" / "v1.0" / "powershell.exe"
        cmd = [str(shell), "-NoProfile", "-Command",
               "Get-CimInstance Win32_Process | ForEach-Object { '{0}|{1}' -f $_.ProcessId, $_.CommandLine }"]
    else:
        cmd = ["ps", "-axo", "pid=,command="]
    try:
        text = subprocess.run(cmd, capture_output=True, text=True, errors="replace", timeout=60).stdout
    except (OSError, subprocess.SubprocessError) as exc:
        raise RuntimeError(f"cannot list processes ({cmd[0]}): holders may be left running: {exc!r}") from exc
    found = []
    for line in text.splitlines():
        head, _, rest = line.strip().partition("|" if sys.platform == "win32" else " ")
        if head.isdigit() and int(head) != os.getpid() and want in rest.replace("/", "\\").lower():
            found.append(int(head))
    return found


def _session_folders(root: Path) -> list[Path]:
    """The folders under ``root`` with a ``session.json``. A session that just stopped may still be deleting its folder:
    one that is gone by the time it is read is passed over (Python 3.10's ``rglob`` raises there, laz-5500)."""
    def failed(exc: OSError) -> None:
        if not isinstance(exc, (FileNotFoundError, PermissionError)):       # Windows refuses a folder being deleted
            raise exc
    return sorted(Path(top) for top, _, files in os.walk(root, onerror=failed) if "session.json" in files)


def _stop_leaked_holders(root: Path) -> None:
    """Stop every live session under ``root``: the live stop path for one with a ``holder.json``, then a kill of its pid if
    still alive after 5 s; a session still booting is killed by the pid of the process that names its folder
    (laz-1009 step 5: test runs left 176 holders)."""
    import json
    import time
    import liveproc
    from libazahar import live
    for folder in _session_folders(root):
        pids = []
        try:
            pids.append(int(json.loads((folder / "holder.json").read_text(encoding="utf-8"))["pid"]))
        except (OSError, ValueError, KeyError, TypeError):
            pass
        if pids and liveproc.alive(pids[0]):
            try:
                live.LiveSession(folder.name, folder).call("stop", {"keep": False}, wait=2, timeout=5)
            except Exception:                               # a busy, ended or broken session: the kill below ends it
                pass
            deadline = time.monotonic() + 5
            while liveproc.alive(pids[0]) and time.monotonic() < deadline:
                time.sleep(0.1)
        else:
            # a holder still booting has no holder.json yet, and (a fast test) maybe no holder.lock either: ask by its
            # command line unless the session ended (laz-1100 winreap: test_d's booting holder was left running)
            pids = [] if (folder / "end.json").exists() else _pids_naming(folder)
        liveproc.reap(pids)


@pytest.fixture(autouse=True)
def _no_leaked_holders(tmp_path: Path):
    """After each test, stop the live sessions under that test's ``tmp_path`` (asking for it here makes it outlive us)."""
    yield
    _stop_leaked_holders(tmp_path)


NO_BREAKAWAY = "no breakaway: this process's job forbids it (a GitHub runner); route a runs on the PC"


@pytest.fixture(scope="session")
def _breakaway_ok() -> bool:
    """True when a child may leave this process's job (live route a's CREATE_BREAKAWAY_FROM_JOB). Off Windows, True."""
    if sys.platform != "win32":
        return True
    import subprocess
    from libazahar._live_spawn import ROUTE_A_FLAGS
    try:
        subprocess.Popen([sys.executable, "-c", "pass"], creationflags=ROUTE_A_FLAGS, stdin=subprocess.DEVNULL,
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).wait(30)
    except PermissionError:
        return False
    return True


@pytest.fixture
def route_a(_breakaway_ok: bool) -> None:
    """Skip a test that needs live route a where this process's job refuses breakaway (GitHub's Windows runners)."""
    if not _breakaway_ok:
        pytest.skip(NO_BREAKAWAY)
