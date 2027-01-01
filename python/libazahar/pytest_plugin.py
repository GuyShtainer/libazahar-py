"""The pytest part. It loads only when asked::

    pytest_plugins = ["libazahar.pytest_plugin"]        # in the top conftest.py, or: pytest -p libazahar.pytest_plugin

Ini settings (paths relative to the ini file's folder): ``laz_app``, ``laz_elf``, ``laz_states`` (a state library),
``laz_pictures`` (default ``pictures``), ``laz_failures`` (default ``laz-failures``). Fixtures ``emu``,
``laz_emulator``, ``laz_open`` and ``screen_is``, the mark ``laz(state=, app=, elf=, **options)`` and the switch
``--laz-update=missing|failing``. See docs/USING.md.
"""
from __future__ import annotations

import collections
import contextlib
import hashlib
import re
import shutil
import sys
from pathlib import Path
from typing import Any, Callable, Dict, Generator, Iterator, List, NamedTuple, Optional, Sequence, Tuple

import pytest

from . import _model, _pictures
from .emulator import Emulator
from .errors import ArgumentError
from .library import StateLibrary

_LOG_LINES = 200


class _Failed(NamedTuple):
    """A ``screen_is`` that failed: what the failure folder gets."""

    name: str
    width: int
    found: bytes
    wanted: Optional[_pictures.ScreenIs]        # None: there is no stored picture


_MADE = pytest.StashKey[List[Any]]()            # on a test: the emulators laz_emulator opened
_FAILED = pytest.StashKey[List[_Failed]]()      # on a test
_WRITTEN = pytest.StashKey[List[Path]]()        # on the run: pictures that --laz-update wrote


def pytest_addoption(parser: pytest.Parser) -> None:
    """The switch and the ini settings."""
    parser.getgroup("libazahar").addoption(
        "--laz-update", choices=("missing", "failing"), default=None,
        help="screen_is writes stored pictures: 'missing' the ones that are not there, 'failing' the differing ones too")
    for name, default, text in (("laz_app", "", "the app of the emu fixture"), ("laz_elf", "", "its ELF"),
                                ("laz_states", "", "a state library file"),
                                ("laz_pictures", "pictures", "the folder of the stored pictures"),
                                ("laz_failures", "laz-failures", "where a failed test's pictures go")):
        parser.addini(name, text, default=default)


def pytest_configure(config: pytest.Config) -> None:
    """Name the mark."""
    config.addinivalue_line("markers", "laz(state=None, app=None, elf=None, **options): what the emu fixture opens")
    config.stash[_WRITTEN] = []


def _base(config: pytest.Config) -> Path:
    return config.inipath.parent if config.inipath else config.rootpath


def _setting(config: pytest.Config, name: str) -> Optional[Path]:
    text = config.getini(name)
    return _base(config) / text if text else None


def _from_library(config: pytest.Config, file: Path, app: Optional[Path], options: Dict[str, Any]) -> StateLibrary:
    """The library of ``laz_states``; its ``app``, ``model``, ``speedup``, ``strict``, ``times`` and linked files go into
    ``options``, as when it makes a state. ArgumentError when the ini file or the mark says otherwise."""
    library = StateLibrary(file)

    def refuse(what: str, said: object, has: object) -> None:
        raise ArgumentError(f"{what} is {said!r}, and the state library {file} has {has!r}: a state boots only as it "
                            "was made, so take one of the two out")

    for what, given in (("laz_app", _setting(config, "laz_app")), ("app", app)):
        if given is not None and given.resolve() != library.app:
            refuse(what, str(given), str(library.app))
    for name in ("model", "speedup", "strict"):
        if options.get(name) is not None and options[name] != getattr(library, name):
            refuse(name, options[name], getattr(library, name))
    if options.get("times") is not None and _model.times_of(options["times"]) != _model.times_of(library.times):
        refuse("times", options["times"], library.times)
    settings = library._settings
    if settings.model is not None:
        options["model"] = settings.model
    if settings.speedup:
        options["speedup"] = True
    if settings.strict:
        options["strict"] = True
    if settings.times is not None:
        options["times"] = settings.times
    if settings.links:
        options.setdefault("sd_links", list(settings.links))
    return library


def _arguments(request: pytest.FixtureRequest, changes: Dict[str, Any]) -> Tuple[Path, Dict[str, Any]]:
    """``(app, keyword arguments)`` for one emulator: the ini file, then the marks (the closest wins), then
    ``changes``."""
    config = request.config
    options: Dict[str, Any] = {}
    for mark in reversed(list(request.node.iter_markers("laz"))):
        if mark.args:
            raise ArgumentError(f"the laz mark takes names only, such as laz(state=...), not {mark.args!r}")
        options.update(mark.kwargs)
    options.update(changes)
    state, app, elf = (options.pop(name, None) for name in ("state", "app", "elf"))
    base = _base(config)
    app = None if app is None else base / app
    elf = _setting(config, "laz_elf") if elf is None else base / elf
    options.setdefault("log_runs", False)       # else a wait fills the kept log with "batch frames=" lines
    if elf is not None:
        options["elf"] = elf
    states = _setting(config, "laz_states")
    library = None if states is None else _from_library(config, states, app, options)
    if library is not None:
        app = library.app
    elif app is None:
        app = _setting(config, "laz_app")
    if app is None:
        raise ArgumentError("no app: set laz_app in the ini file, or mark the test with laz(app=...)")
    if state is not None:
        if (base / state).is_file():
            options["state"] = base / state
        elif library is not None:
            options["state"] = library.path(str(state), make=True)
        else:
            raise ArgumentError(f"state {str(state)!r}: {base / state} is not a file, and no laz_states library is set")
    return app, options


@pytest.fixture(scope="session")
def laz_open() -> Callable[..., Any]:
    """What opens an emulator: ``libazahar.Emulator``."""
    return Emulator


@pytest.fixture
def laz_emulator(request: pytest.FixtureRequest, tmp_path: Path,
                 laz_open: Callable[..., Any]) -> Iterator[Callable[..., Any]]:
    """A function that opens one more emulator for this test (``state=``, ``app=``, ``elf=`` and ``Emulator``'s other
    keywords, over the mark's). All are closed when the test ends."""
    made: List[Any] = []
    request.node.stash[_MADE] = made
    with contextlib.ExitStack() as closing:
        def open_one(**changes: Any) -> Any:
            app, options = _arguments(request, changes)
            emu = laz_open(app, tmp_path / f"laz-{len(made) + 1}", **options)
            closing.callback(emu.close)
            made.append(emu)
            return emu

        yield open_one


@pytest.fixture
def emu(laz_emulator: Callable[..., Any]) -> Any:
    """An emulator of this test's own, as the ini file and the ``laz`` mark say."""
    return laz_emulator()


@pytest.fixture
def screen_is(request: pytest.FixtureRequest, emu: Any) -> Callable[..., None]:
    """``screen_is(name, screen=, box=, max_delta=, max_pixels=)``: ``emu`` shows the stored picture ``name``, else the
    test fails. ``NAME.<sys.platform>.png`` wins over ``NAME.png``."""
    def check(name: str, *, screen: str = "top", box: Optional[Sequence[int]] = None, max_delta: int = 0,
              max_pixels: int = 0) -> None:
        __tracebackhide__ = True
        config = request.config
        folder = _setting(config, "laz_pictures") or _base(config)
        own = folder / f"{name}.{sys.platform}.png"
        path = own if own.is_file() else folder / f"{name}.png"
        update = config.getoption("laz_update")
        rectangle = _pictures._rectangle(screen, box)
        stored = path.is_file()
        wanted = _pictures.ScreenIs(path, screen=screen, box=box, max_delta=max_delta,
                                    max_pixels=max_pixels) if stored else None
        pixels = _pictures._grab(emu, screen)
        if pixels is None:
            pytest.fail(f"screen_is({name!r}): there is no picture yet, no frame has run since the boot or the load")
        found = _pictures._cut(pixels, _pictures._SIZES[screen][0], rectangle)
        failed = request.node.stash.setdefault(_FAILED, [])
        if wanted is None:
            if update is None:
                failed.append(_Failed(name, rectangle[2], found, None))
                pytest.fail(f"no stored picture {path}: run pytest --laz-update=missing to make it from what the "
                            "screen shows now, then look at it")
            write, width = found, rectangle[2]
        else:
            met, last = wanted._judge(found)
            if met:
                return
            if update != "failing":
                failed.append(_Failed(name, rectangle[2], found, wanted))
                told = last if isinstance(last, str) else (
                    f"{last.pixels} pixels differ, {last.over} by more than max_delta={max_delta} (max_pixels="
                    f"{max_pixels}), the largest difference is {last.largest_delta}")
                pytest.fail(f"the {screen} screen is not {path}: {told}")
            # a stored whole screen stays whole: other boxes may be cut from it
            write, width = (pixels, _pictures._SIZES[screen][0]) if wanted._whole_file else (found, rectangle[2])
        path.parent.mkdir(parents=True, exist_ok=True)
        _pictures._write(path, width, write)
        config.stash[_WRITTEN].append(path)

    return check


def _safe(text: str) -> str:
    """``text`` as part of a file name on every system, at most 60 characters (its end says the most)."""
    return re.sub(r"[^A-Za-z0-9_.-]", "_", text)[-60:].lstrip(".")


def _folder_name(test_id: str) -> str:
    return f"{_safe(test_id)}-{hashlib.sha256(test_id.encode('utf-8', 'surrogatepass')).hexdigest()[:8]}"


@contextlib.contextmanager
def _noting(problems: List[str], what: str) -> Generator[None, None, None]:
    """Keeping is best effort: a failure becomes one line, and the test's own error stays the report."""
    try:
        yield
    except Exception as exc:        # whatever a dead emulator or a full disk raises must not hide the test's error
        lines = str(exc).splitlines()
        problems.append(f"could not keep {what}: {type(exc).__name__}: {lines[0] if lines else ''}")


def _keep(item: pytest.Item, report: pytest.TestReport) -> None:
    """Write both screens, the end of ``host.log`` and the failed pictures to ``laz_failures/<test>/``."""
    emulators = list(item.stash.get(_MADE, []))
    own = getattr(item, "funcargs", {}).get("emu")         # a user's own emu fixture
    if hasattr(own, "screens") and not any(own is one for one in emulators):
        emulators.append(own)
    failed = item.stash.get(_FAILED, [])
    if not emulators and not failed:
        return
    config = item.config
    folder = (_setting(config, "laz_failures") or _base(config)) / _folder_name(item.nodeid)
    problems: List[str] = []
    with _noting(problems, str(folder)):
        if folder.is_dir():
            shutil.rmtree(folder)       # this test's own, from an earlier run
        folder.mkdir(parents=True)
    if not problems:
        for number, emu in enumerate(emulators, 1):
            prefix = "" if number == 1 else f"{number}-"
            with _noting(problems, f"{prefix}host.log"):
                with open(emu.workdir / "host.log", "rb") as log:
                    (folder / f"{prefix}host.log").write_bytes(b"".join(collections.deque(log, _LOG_LINES)))
            for screen, width in (("top", 400), ("bottom", 320)):
                with _noting(problems, f"{prefix}{screen}.png"):
                    pixels = _pictures._grab(emu, screen)
                    if pixels is None:
                        problems.append(f"no {prefix}{screen}.png: no frame has run")
                    else:
                        _pictures._write(folder / f"{prefix}{screen}.png", width, pixels)
        for one in failed:
            stem = _safe(one.name)
            with _noting(problems, f"the pictures of {one.name!r}"):
                _pictures._write(folder / f"{stem}.found.png", one.width, one.found)
                if one.wanted is not None:
                    one.wanted._keep(folder, stem, one.found)
    report.sections.append(("libazahar", "\n".join([f"pictures and log of this failure: {folder}", *problems])))


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item: pytest.Item, call: pytest.CallInfo) -> Generator[None, Any, None]:
    """Keep the evidence of a failure while the emulator is still open (before the fixtures are torn down)."""
    outcome = yield
    report = outcome.get_result()
    if report.failed and report.when in ("setup", "call"):
        _keep(item, report)


def pytest_terminal_summary(terminalreporter: pytest.TerminalReporter, config: pytest.Config) -> None:
    """List what ``--laz-update`` wrote."""
    written = config.stash.get(_WRITTEN, [])
    if written:
        terminalreporter.section("libazahar: stored pictures written")
        for path in written:
            terminalreporter.line(str(path))
