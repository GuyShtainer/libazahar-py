#!/usr/bin/env python3
"""mkpins.py: write python/libazahar/data/pins.json from the pins in tools/fetch.sh. Standard library only.

    python3 -I tools/mkpins.py           # write pins.json and the two option-profile copies (asks GitHub for the sizes)
    python3 -I tools/mkpins.py --check   # offline: URLs, sums and names equal fetch.sh, every size is there, copies equal

    python3 -I tools/mkpins.py --from DIR   # sizes of a staged release folder: it is not public yet

Run it after any pin in tools/fetch.sh changes. ``python -m libazahar fetch`` downloads what pins.json names.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import sys
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence

ROOT = Path(__file__).resolve().parents[1]
DATA = "python/libazahar/data"
PROFILES = (("host/options-default.txt", "options-default.txt"), ("core/options-lazpy.txt", "options-lazpy.txt"),
            ("docs/AGENTS.md", "AGENTS.md"))
RELEASES = "https://github.com/GuyShtainer/libazahar-py/releases"
_ASSIGN = re.compile(r'^([A-Z][A-Z0-9_]*)=("?)([^"\s;]*)\2\s*(?:#.*)?$')
_USE = re.compile(r"\$\{?([A-Z][A-Z0-9_]*)\}?")

CORE_DOCS = ["LICENSE", "NOTICES.md", "SOURCE.md", "COPYING-azahar.txt", "build.inputs"]
CORE_NAMES = {"macos-arm64": ["azahar_lazpy_libretro.dylib", *CORE_DOCS],
              "windows-x64": ["azahar_lazpy_libretro.dll", *CORE_DOCS],
              "linux-x64": ["azahar_lazpy_libretro.so", *CORE_DOCS]}
HOST_NAMES = {"macos-arm64": ["libazhost.dylib", "azhost", "LICENSE", "SOURCE.md"],
              "windows-x64": ["libazhost.dll", "azhost.exe", "LICENSE", "NOTICES.md", "SOURCE.md"],
              "linux-x64": ["libazhost.so", "azhost", "LICENSE", "SOURCE.md"]}
MVK_NAMES = ["MoltenVK/MoltenVK/dynamic/dylib/macOS/libMoltenVK.dylib", "MoltenVK/LICENSE"]


def shell_pins(text: str) -> Dict[str, str]:
    """The plain ``NAME=value`` lines of fetch.sh, with ``$OTHER`` in a value filled in; the first line of a name wins."""
    values: Dict[str, str] = {}
    for line in text.splitlines():
        match = _ASSIGN.match(line)
        if match and match.group(1) not in values:
            values[match.group(1)] = _USE.sub(lambda use: values.get(use.group(1), use.group(0)), match.group(3))
    return values


def pins_from_fetch(text: str) -> Dict[str, Any]:
    """pins.json without the sizes, from the text of fetch.sh; KeyError when a pin is not there.

    ``linux-x64`` is listed only when both Linux sums are filled: a release without Linux files leaves them ``TBD``.
    ValueError when only one of the two is filled."""
    pin = shell_pins(text)
    tag = pin["REL_TAG"]
    base = f"{RELEASES}/download/{tag}"

    def entry(url: str, sha: str, names: List[str]) -> Dict[str, Any]:
        return {"url": url, "sha256": sha, "names": names}

    testapp = entry(f"{base}/testapp.3dsx", pin["TESTAPP_SHA"], [])
    systems: Dict[str, Any] = {}
    released = [("macos-arm64", "LAZPY_CORE_ZIP", "LAZPY_CORE_SHA", "LAZPY_HOST_SHA_MAC"),
                ("windows-x64", "LAZPY_CORE_ZIP_WIN", "LAZPY_CORE_SHA_WIN", "LAZPY_HOST_SHA_WIN")]
    unfilled = [pin[key].startswith("TBD") for key in ("LAZPY_CORE_SHA_LINUX", "LAZPY_HOST_SHA_LINUX")]
    if not any(unfilled):
        released.append(("linux-x64", "LAZPY_CORE_ZIP_LINUX", "LAZPY_CORE_SHA_LINUX", "LAZPY_HOST_SHA_LINUX"))
    elif not all(unfilled):
        raise ValueError("only one of LAZPY_CORE_SHA_LINUX and LAZPY_HOST_SHA_LINUX is filled")
    for system, zip_key, sha_key, host_key in released:
        host_zip = f"libazahar-py-host-{tag[1:]}-{system}.zip"
        systems[system] = {"core": entry(f"{base}/{pin[zip_key]}", pin[sha_key], CORE_NAMES[system]),
                           "host": entry(f"{base}/{host_zip}", pin[host_key], HOST_NAMES[system]),
                           "testapp": dict(testapp)}
    systems["macos-arm64"]["moltenvk"] = entry(pin["MVK_URL"], pin["MVK_SHA"], MVK_NAMES)
    return {"release": tag, "release_url": f"{RELEASES}/tag/{tag}", "systems": systems}


def size_of(url: str) -> int:
    """The size the server gives for ``url`` (HTTP HEAD); ValueError when it gives none."""
    request = urllib.request.Request(url, method="HEAD", headers={"User-Agent": "libazahar-mkpins"})
    with urllib.request.urlopen(request, timeout=60) as reply:
        length = reply.headers.get("Content-Length")
    if not length or int(length) <= 0:
        raise ValueError(f"{url}: the server gives no size")
    return int(length)


def size_in(staged: Optional[Path], entry: Dict[str, Any]) -> int:
    """The size of the file of ``entry``: of the one in ``staged`` when it is there (ValueError when its sha256 is not
    the pinned one), else as the server gives it."""
    file = None if staged is None else staged / entry["url"].rsplit("/", 1)[1]
    if file is None or not file.is_file():
        return size_of(entry["url"])
    data = file.read_bytes()
    if hashlib.sha256(data).hexdigest() != entry["sha256"]:
        raise ValueError(f"{file} is not the file tools/fetch.sh pins (sha256)")
    return len(data)


def write(root: Path, staged: Optional[Path] = None) -> None:
    """Write pins.json and the profile copies under ``root``."""
    pins = pins_from_fetch((root / "tools/fetch.sh").read_text(encoding="utf-8"))
    sizes: Dict[str, int] = {}
    for entries in pins["systems"].values():
        for entry in entries.values():
            if entry["url"] not in sizes:
                sizes[entry["url"]] = size_in(staged, entry)
                print(f"{sizes[entry['url']]:>10}  {entry['url']}")
            entry["size"] = sizes[entry["url"]]
    folder = root / DATA
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "pins.json").write_text(json.dumps(pins, indent=2) + "\n", encoding="utf-8", newline="\n")
    for original, copy in PROFILES:
        shutil.copyfile(root / original, folder / copy)


def check(root: Path) -> List[str]:
    """The problems of the files under ``root`` (empty: all good). No network."""
    folder = root / DATA
    try:
        pins = json.loads((folder / "pins.json").read_text(encoding="utf-8"))
        wanted = pins_from_fetch((root / "tools/fetch.sh").read_text(encoding="utf-8"))
        problems = []
        for system, entries in pins["systems"].items():
            for name, entry in entries.items():
                size = entry.pop("size", None)
                if not isinstance(size, int) or size <= 0:
                    problems.append(f"{system} {name}: no size")
        if pins != wanted:
            problems.append("pins.json differs from tools/fetch.sh: run python3 -I tools/mkpins.py")
    except (OSError, ValueError, KeyError, AttributeError, TypeError) as exc:
        return [f"cannot compare: {type(exc).__name__}: {exc}"]
    for original, copy in PROFILES:
        if not (folder / copy).is_file() or (folder / copy).read_bytes() != (root / original).read_bytes():
            problems.append(f"{DATA}/{copy} differs from {original}")
    return problems


def main(argv: Optional[Sequence[str]] = None) -> int:
    """Run the tool; returns the exit code (0 ok, 1 a failed check)."""
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--check", action="store_true", help="compare only, no network")
    parser.add_argument("--from", dest="staged", metavar="DIR", type=Path,
                        help="the staged release folder: sizes and sums of its files, the server for the others")
    args = parser.parse_args(argv)
    if args.staged and not args.staged.is_dir():
        parser.error(f"{args.staged} is not a folder")
    if not args.check:
        write(ROOT, args.staged)
    problems = check(ROOT)
    for problem in problems:
        print(f"mkpins: {problem}", file=sys.stderr)
    if not problems:
        print("mkpins: ok")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
