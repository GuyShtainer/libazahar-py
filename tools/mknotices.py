#!/usr/bin/env python3
"""Write NOTICES.md for the libazahar-py core and test app, from what the core really links and includes.

Usage: python3 -I tools/mknotices.py --link LINK.txt --deps BUILD --tree TREE --src SRC --inputs build.inputs
           --openssl openssl-3.6.5.tar.gz --sysarch citra_system_archives.tar.gz --newlib COPYING.NEWLIB [--ofl FILE] [--unifont FILE] > NOTICES.md
       python3 -I tools/mknotices.py --target win64 --link link.all --deps build-core/build --tree TREE --src TREE
           --inputs build-core/build.inputs --openssl openssl-3.6.5.tar.gz --sysarch citra_system_archives.tar.gz
           --fonts-from-notices NOTICES.md --runtime-copyright PKG=FILE [--runtime-copyright ...] > NOTICES-windows-x64.md
       python3 -I tools/mknotices.py --target linux --link link.txt --deps build-core/deps.txt --tree TREE --src TREE
           --inputs build-core/build.inputs --openssl openssl-3.6.5.tar.gz --sysarch citra_system_archives.tar.gz
           --fonts-from-notices NOTICES.md > NOTICES-linux-x64.md
The linux form covers the Linux core .so only. There --deps is the file `ninja -t deps` wrote (ninja keeps no .d
files), --link the `LINK_LIBRARIES =` lines of build.ninja, and `<repo>` in build.inputs' openssl_prefix means this
checkout. The win64 form covers the Windows core DLL only (no test app, no newlib). --fonts-from-notices takes the OFL and
Unifont texts out of the macOS release's NOTICES.md, which holds them verbatim, so CI needs no font files.
--runtime-copyright adds one named text, verbatim: an Ubuntu package's copyright file, and the two files the win64
form requires, `winpthreads-COPYING` and `COPYING.MinGW-w64-runtime.txt`, unpacked from the mingw-w64 source (D13).

Reads the link line's static libraries and every compile dependency file (*.o.d, *.obj.d on win64) under BUILD, sorts each path into a
component (table COMPONENTS), a src/ notice (table SRC_NOTICES), OpenSSL (the Cellar path in build.inputs), generated
or system. An unknown path, an unknown component or any externals/libressl path exits 1 naming it. Licence texts are
copied verbatim from SRC, the OpenSSL tarball and the snapshot (tarfile, nothing extracted). Output has no dates.
"""
from __future__ import annotations

import argparse
import hashlib
import os
import re
import sys
import tarfile
from pathlib import Path

# name -> (folder under externals/, licence sources, short name, libs from the link line, extra required text)
# A licence source is a path under externals/, or (path, first line, last line) for a header's licence comment, or
# ("MIT-BODY", path, comment path, a, b): the header's copyright lines plus the MIT body of another component's file.
C = "dynarmic/externals/"
COMPONENTS = {
    "boost": ("boost", ["boost/LICENSE_1_0.txt"], "BSL-1.0", ["boost_iostreams", "boost_serialization"], ""),
    "cryptopp": ("cryptopp", ["cryptopp/LICENSE"], "BSL-1.0 (Crypto++)", ["cryptopp"], ""),
    "dds-ktx": ("dds-ktx", ["dds-ktx/LICENSE"], "BSD-2-Clause", [], ""),
    "dynarmic": ("dynarmic", ["dynarmic/LICENSE.txt"], "0BSD", ["dynarmic"], ""),
    "enet": ("enet", ["enet/LICENSE"], "MIT", ["enet"], ""),
    "faad2": ("faad2", [("faad2/faad2/README", 12, 39)], "GPL-2.0-or-later", ["faad2"],
              "Code from FAAD2 is copyright (c) Nero AG, www.nero.com"),
    "fmt": ("fmt", ["fmt/LICENSE"], "MIT", ["fmt"], ""),
    "glad": ("glad", [("glad/include/KHR/khrplatform.h", 4, 25)],  # win64: Azahar turns ENABLE_OPENGL on there
             "Public Domain, WTFPL or CC0 (the glad 0.1.36 output); Khronos notice for khrplatform.h", ["glad"],
             "glad is a generated OpenGL loader and ships no licence file. glad's README (tag v0.1.36, the version that "
             "generated these files) says: \"The glad generated code itself is any of Public Domain, WTFPL or CC0, the "
             "source files for the generated code are under various licenses from Khronos\"; for GL that is Apache "
             "Version 2.0 (the Apache-2.0 text is in the vulkan-headers section). The Khronos header khrplatform.h carries "
             "the notice above."),
    "gamemode": ("gamemode", [("gamemode/include/gamemode_client.h", 1, 33)], "BSD-3-Clause", ["gamemode"],  # linux
                 "The GameMode client header by Feral Interactive: it looks for the system's libgamemode at run time and "
                 "ships no library of it."),
    "glslang": ("glslang", ["glslang/LICENSE.txt"], "BSD-3-Clause and others (see text)", ["glslang", "SPIRV"], ""),
    "httplib": ("httplib", [("MIT-BODY", "httplib/httplib.h", 3, 5)], "MIT", [], ""),
    "json": ("json", [("MIT-BODY", "json/json.hpp", 6, 7)], "MIT", [], ""),
    "library-headers": ("library-headers", ["library-headers/ffmpeg/LICENSE.md"], "LGPL-2.1-or-later (FFmpeg headers)", [], ""),
    "libretro-common": ("libretro-common", [("libretro-common/libretro-common/include/libretro.h", 1, 28)], "MIT", [], ""),
    "lodepng": ("lodepng", ["lodepng/lodepng/LICENSE"], "Zlib", ["lodepng"], ""),
    "mcl": (C + "mcl", [C + "mcl/LICENSE"], "MIT", ["mcl"], ""),
    "microprofile": ("microprofile", [("microprofile/microprofile.h", 2, 22)], "Unlicense", [], ""),
    "nihstro": ("nihstro", ["nihstro/license.txt"], "BSD-3-Clause", [], ""),
    "oaknut": ("oaknut", ["oaknut/LICENSE"], "MIT", [], ""),
    "open_source_archives": ("open_source_archives", [], "see the system archives section", [], ""),
    "robin-map": (C + "robin-map", [C + "robin-map/LICENSE"], "MIT", [], ""),
    "sirit": ("sirit", ["sirit/sirit/LICENSE.txt"], "BSD-3-Clause", ["sirit"], ""),
    "soundtouch": ("soundtouch", ["soundtouch/COPYING.TXT"], "LGPL-2.1", ["SoundTouch"],
                   "LGPL-2.1: this release's complete corresponding source of the whole work lets you relink"),
    "spirv-headers": ("spirv-headers", ["spirv-headers/LICENSE"], "MIT (Khronos)", [], ""),
    "spirv-tools": ("spirv-tools", ["spirv-tools/LICENSE"], "Apache-2.0", ["SPIRV-Tools", "SPIRV-Tools-opt"], ""),
    "teakra": ("teakra", ["teakra/LICENSE"], "MIT", ["teakra"], ""),
    "vma": ("vma", ["vma/LICENSE.txt"], "MIT", [], ""),
    "vulkan-headers": ("vulkan-headers", ["vulkan-headers/LICENSE.md", "vulkan-headers/LICENSES/Apache-2.0.txt",
                                          "vulkan-headers/LICENSES/MIT.txt"], "Apache-2.0 OR MIT", [], ""),
    "xbyak": ("xbyak", ["xbyak/COPYRIGHT"], "BSD-3-Clause", [], ""),  # win64: the x86-64 backend of dynarmic
    "xxHash": ("xxHash", ["xxHash/LICENSE"], "BSD-2-Clause", ["xxhash"], ""),
    "zstd": ("zstd", ["zstd/LICENSE"], "BSD-3-Clause", ["zstd", "zstd_seekable"], ""),
    "zycore": (C + "zycore", [C + "zycore/LICENSE"], "MIT", ["Zycore"], ""),  # win64, with zydis
    "zydis": (C + "zydis", [C + "zydis/LICENSE"], "MIT", ["Zydis"], ""),  # win64: dynarmic's x86-64 disassembler
}
OWN_LIBS = {"audio_core", "citra_common", "citra_core", "network", "video_core"}
OPENSSL_LIBS = {"ssl", "crypto"}
MIT_BODY_FROM = "dynarmic/externals/robin-map/LICENSE"

# regex on a src/ notice block -> (holder, short name, verbatim?); GPL-family notices name their holder only
SRC_NOTICES = [
    (r"yuzu [Ee]mulator", "yuzu Emulator Project", "GPL-2.0-or-later", False),
    (r"Dolphin Emulator|Gekko Emulator|PPSSPP", "Dolphin, Gekko and PPSSPP projects", "GPL-2.0-or-later", False),
    (r"Skyeye|Advanced RISC Machines|ARM Limited|Michael\.Kang", "SkyEye, ARM and ARMulator authors",
     "GPL-2.0-or-later", False),
    (r"Google, Inc\.", "Google, Inc. (CityHash)", "MIT", True),
    (r"Tony Wasserka", "Tony Wasserka", "BSD-3-Clause", True),
    (r"Kyle Lutz", "Kyle Lutz", "BSL-1.0", True),
    (r"Robert Ramey", "Robert Ramey and Matthias Troyer (Boost.Serialization)", "BSL-1.0", True),
    (r"bloc97", "bloc97", "MIT", True),
    (r"BreadFish64", "BreadFish64", "MIT", True),
    (r"Pixellizer", "The Pixellizer Group", "MIT", True),
    (r"Copyright 20\d\d libazahar-py", "libazahar-py (our own new files, added by the patches in core/patches)",
     "GPL-2.0-or-later", False),
    (r"Advanced Micro Devices", "Advanced Micro Devices, Inc. (the VMA SRW-lock class in vk_common.cpp, patch 0013)", "MIT", True),
]
# Other projects' code inside a compiled file whose own notice is another project's (a second header). The scan reads
# every header block of every compiled file, in src/ and in externals/, and exits 1 naming a file whose block no group names.
# key -> (holder, short name, scope: "src" or an externals component, regex on the file's header, licence source, where from)
# A licence source is a file under core/licences/ (fetched; URL and commit in the last field) or the (path under
# externals/, first line, last line) of the licence a file's own header carries.
LICENCES_DIR = Path(__file__).resolve().parent.parent / "core" / "licences"
THIRD_PARTY = {
    "amiitool": ("Marcos Del Sol Vives (socram8888), javiMaD and Michael Armbruster (amiitool)", "MIT", "src",
                 r"socram8888/amiitool", "amiitool-LICENSE",
                 "https://github.com/socram8888/amiitool, file LICENSE at commit 4fe80a1de5ae19e1a1a6a7faeca645dafd0189c3"),
    "bimg": ("Branimir Karadzic (bimg: parts of dds-ktx.h)", "BSD-2-Clause", "dds-ktx", r"bkaradzic/bimg", "bimg-LICENSE",
             "https://github.com/bkaradzic/bimg, file LICENSE at commit 8ac8ecf85671fb4923bf8e4ca53c1af38563298a"),
    "glslang-c-interface": ("Viktor Latypov (the glslang C interface)", "BSD-2-Clause", "glslang",
                            r"glslang_c_interface implementation by Viktor Latypov",
                            ("glslang/glslang/Include/glslang_c_interface.h", 6, 30),
                            "the licence in the header of glslang/Include/glslang_c_interface.h; the same text heads the "
                            "other glslang C-interface files"),
}
# Licence identities a compiled externals file's header may carry besides its component's own licence text: a header
# 'SPDX-License-Identifier:', a 'License:' line, or an 'MIT License' / 'BSD 2-Clause License' / Apache title. Any other one
# is a second header no group names (exit 1). Checked against the 2126.2 tree.
EXTERNAL_IDENTITIES = {
    "dynarmic": {"0BSD"}, "gamemode": {"BSD-3-Clause"}, "glslang": {"Apache License"}, "httplib": {"MIT"}, "json": {"MIT"}, "mcl": {"MIT"},
    "oaknut": {"MIT"}, "robin-map": {"MIT"}, "spirv-tools": {"Apache License"}, "vma": {"MIT"},
    "vulkan-headers": {"Apache-2.0", "Apache-2.0 OR MIT"}, "xxHash": {"BSD-2-Clause"},
    "dds-ktx": {"https://github.com/septag/dds-ktx#license-bsd-2-clause"},
}
IDENTITY_RE = re.compile(r"SPDX-License-Identifier:\s*([^\n*]*)|^\W*(MIT License|BSD [23]-Clause License)|License:\s*(\S+)|"
                         r"Licensed under the (Apache License)", re.I | re.M)
HEADER_LINES = 60
# COPYING.NEWLIB of newlib 4.6.0 (sourceware newlib-cygwin.git, tag newlib-4.6.0; equal to devkitPro/newlib at b14e2e7)
NEWLIB_SHA256 = "f3afe48e4bc6ed8466a42e9dacb6be1d8f9cbf5aac15cb8e474a5ccde8b40ef6"
OWN_RE = re.compile(r"(Citra|Azahar) Emulator Project")
FLAG_RE = re.compile(r"Copyright|SPDX-License-Identifier|Permission is hereby granted")
SYSTEM = ("/Applications/", "/Library/", "/usr/", "/System/", "/lib/", "/lib64/")
# static archives of a Linux system that may go into the core: parts of GCC and glibc (tail_linux names them)
LINUX_STATIC = re.compile(r"lib(gcc|gcc_eh|c_nonshared|dl|rt|pthread|util|stdc\+\+(fs|exp|_nonshared)?|atomic)\.a$")
# our own files that build-core-win64.sh writes and force-includes (GPLv3 like the rest of the repo; no third-party notice)
OWN_GENERATED = ("/build-core/win64-fstat.h",)


def die(msg: str) -> None:
    print(f"mknotices: {msg}", file=sys.stderr)
    raise SystemExit(1)


def read_kv(path: Path) -> dict[str, str]:
    out: dict[str, str] = {}
    for raw in path.read_text(errors="replace").splitlines():
        key, sep, val = raw.partition("=")
        if sep:
            out[key.strip()] = val.strip()
    return out


def ninja_dep_paths(log: Path) -> set[str]:
    """The paths of a `ninja -t deps` listing (indented under each object). A relative path that does not start with
    '..' lies inside the build folder (a generated file) and is left out."""
    paths = {line.strip() for line in log.read_text(errors="replace").splitlines() if line.startswith("    ")}
    return {path for path in paths if path.startswith(("/", ".."))}


def dep_paths(deps: Path) -> set[str]:
    if deps.is_file():
        return ninja_dep_paths(deps)
    paths: set[str] = set()
    for root, _dirs, files in os.walk(deps, followlinks=True):
        for name in files:
            if name.endswith((".o.d", ".obj.d")):  # .obj.d: the mingw (win64) objects
                text = (Path(root) / name).read_text(errors="replace").replace("\\\n", " ")
                words = [w.replace("\\ ", " ") for w in re.split(r"(?<!\\)\s+", text.strip())]  # a space in a path is "\ "
                paths.update(w for w in words[1:] if not w.endswith(":"))
    return paths


def classify(paths: set[str], tree_name: str, keg: str) -> tuple[set[str], set[str], bool, set[str]]:
    """Return (component names, src/ files, uses OpenSSL, externals/ files); exit 1 on anything unknown."""
    comps: set[str] = set()
    src: set[str] = set()
    ext: set[str] = set()
    missing: set[str] = set()
    unknown: list[str] = []
    ssl = False
    for raw in sorted(paths):
        path = raw.replace("/./", "/")
        found = re.search("/" + re.escape(tree_name) + "/(.*)$", path)
        if path.startswith(keg + "/"):
            ssl = True
        elif "/build-core/build/" in path or path.endswith(OWN_GENERATED):
            continue
        elif path.startswith(SYSTEM):
            if "-linux-gnu" in path and path.endswith(".a") and not LINUX_STATIC.fullmatch(path.rsplit("/", 1)[1]):
                unknown.append(raw)  # a library of the distribution inside the core: it needs its own notice
        elif found is None:
            unknown.append(raw)
        elif found.group(1).startswith("src/"):
            src.add(found.group(1))
        elif found.group(1).startswith("externals/"):
            name = external_name(found.group(1), raw)
            (comps if name in COMPONENTS else missing).add(name)
            ext.add(found.group(1))
        else:
            unknown.append(raw)
    if unknown:
        die(f"unclassified dependency path: {', '.join(unknown[:40])} ({len(unknown)} in all)")
    if missing:
        die(f"components missing from the table: {', '.join(sorted(missing))}")
    return comps, src, ssl, ext


def external_name(rel: str, raw: str) -> str:
    parts = rel.split("/")
    if parts[1] == "libressl":
        die(f"externals/libressl in the dependencies: {raw}")
    name = parts[3] if parts[1] == "dynarmic" and parts[2:3] == ["externals"] and len(parts) > 3 else parts[1]
    return name


# win64 link words that end in .a but are the core itself: CMake's archive of the target's own objects (mingw links
# through it) and the import library the link writes
OWN_LINK_WORD_RE = re.compile(r"(^|/)CMakeFiles/citra_libretro\.dir/objects\.a|-Wl,--out-implib,libazahar_libretro\.dll\.a")


def link_words(link: Path) -> list[str]:
    """The link line's words; a response file (mingw's linkLibs.rsp) may quote each path."""
    return [w.strip("\"'") for w in link.read_text(errors="replace").split()]


def link_libs(link: Path) -> set[str]:
    libs = set()
    for word in link_words(link):
        if word.endswith(".a") and not OWN_LINK_WORD_RE.fullmatch(word):
            libs.add(re.sub(r"^lib|\.a$", "", os.path.basename(word)))
    known = OWN_LIBS | OPENSSL_LIBS | {lib for c in COMPONENTS.values() for lib in c[3]}
    if libs - known:
        die(f"link line holds libraries missing from the table: {', '.join(sorted(libs - known))}")
    return libs


def comment_block(lines: list[str], idx: int) -> str:
    def is_comment(line: str) -> bool:
        text = line.lstrip()
        return text.startswith(("//", "/*", "*")) or re.match(r"#(\s|$)", text) is not None

    lo = hi = idx
    while lo > 0 and is_comment(lines[lo - 1]):
        lo -= 1
    while hi + 1 < len(lines) and is_comment(lines[hi + 1]):
        hi += 1
    return "\n".join(lines[lo:hi + 1])


def third_party_match(scope: str, header: str) -> str | None:
    """The THIRD_PARTY key whose scope and header regex fit this header, if any."""
    for key, (_holder, _short, where, pattern, _lic, _from) in THIRD_PARTY.items():
        if where == scope and re.search(pattern, header):
            return key
    return None


def scan_src(tree: Path, files: set[str], third: dict[str, set[str]]) -> dict[str, tuple[str, str, bool, set[str], set[str]]]:
    """Group the src/ notices: regex -> (holder, short, verbatim, files, distinct blocks).

    The first foreign block of a file picks its group. Every later foreign block (a second header) must fit a group of
    SRC_NOTICES or THIRD_PARTY too; the third-party files are added to `third`. Exit 1 naming the file otherwise."""
    for path in (tree / "src" / "video_core" / "host_shaders").rglob("*"):
        if path.is_file():
            files.add(str(path.relative_to(tree)))
    groups: dict[str, tuple[str, str, bool, set[str], set[str]]] = {}
    for rel in sorted(files):
        lines = (tree / rel).read_text(errors="replace").split("\n")[:40]
        hits = [i for i, ln in enumerate(lines) if FLAG_RE.search(ln) and not OWN_RE.search(ln)]
        if not hits:
            continue
        blocks = list(dict.fromkeys(comment_block(lines, i) for i in hits))
        for n, block in enumerate(blocks):
            key = third_party_match("src", block)
            if key is not None:
                third.setdefault(key, set()).add(rel)
                continue
            for pattern, holder, short, verbatim in SRC_NOTICES:
                if re.search(pattern, block):
                    if n == 0:
                        entry = groups.setdefault(pattern, (holder, short, verbatim, set(), set()))
                        entry[3].add(rel)
                        entry[4].add(block)
                    break
            else:
                die(f"src/ notice missing from the table: {rel}"
                    + (f" (a second header: block {n + 1} of {len(blocks)}, which no group names)" if n else ""))
    return groups


def scan_externals(tree: Path, files: set[str], third: dict[str, set[str]]) -> None:
    """Every compiled externals file's header: a licence identity beside the component's own, or a THIRD_PARTY credit, is
    a second header; one that no group names exits 1 naming the file."""
    for rel in sorted(files):
        comp = external_name(rel, rel)
        header = "\n".join((tree / rel).read_text(errors="replace").split("\n")[:HEADER_LINES])
        key = third_party_match(comp, header)
        if key is not None:
            third.setdefault(key, set()).add(os.path.normpath(rel))
            continue
        for found in IDENTITY_RE.findall(header):
            ident = next(g for g in found if g).strip()
            ident = "BSD-2-Clause" if ident.lower().startswith("bsd 2") else "MIT" if ident.lower().startswith("mit") else ident
            if ident not in EXTERNAL_IDENTITIES.get(comp, set()):
                die(f"externals/ second header missing from the table: {rel} carries licence {ident!r} that no group "
                    f"names (component {comp})")


def third_party_section(third: dict[str, set[str]], src: Path) -> str:
    out = ["## Other projects' code inside those files\n",
           "Files that carry a second header: the code of another project, under its own licence, inside a file whose "
           "first notice is a different project's. Each licence text is verbatim from the named source.\n"]
    for key in sorted(third, key=lambda k: THIRD_PARTY[k][0]):
        holder, short, _scope, _pattern, lic, origin = THIRD_PARTY[key]
        text = licence_text(src, lic) if not isinstance(lic, str) else (LICENCES_DIR / lic).read_text(errors="replace")
        files = sorted(third[key])
        out += [f"### {holder} ({short})\n", f"Source of the text: {origin}.\n",
                "Files:\n" + "\n".join(f"- `{f}`" for f in files) + "\n", fence(text)]
    return "\n".join(out)


def fence(text: str) -> str:
    return "```text\n" + text.rstrip("\n") + "\n```\n"


def licence_text(src: Path, spec: object) -> str:
    ext = src / "externals"
    if isinstance(spec, str):
        return (ext / spec).read_text(errors="replace")
    if spec[0] == "MIT-BODY":
        _tag, path, first, last = spec
        head = "\n".join((ext / path).read_text(errors="replace").split("\n")[first - 1:last])
        body = (ext / MIT_BODY_FROM).read_text(errors="replace").split("\n\n", 2)[-1]
        return head + "\n\n(MIT licence; the permission text is the same as in the robin-map licence file:)\n\n" + body
    path, first, last = spec
    return "\n".join((ext / path).read_text(errors="replace").split("\n")[first - 1:last])


def component_section(name: str, src: Path, libs: set[str], patch_names: list[str] = ()) -> str:
    folder, specs, short, own_libs, extra = COMPONENTS[name]
    use = "linked (static)" if libs & set(own_libs) else "headers only"
    out = [f"### {name}\n", f"Folder: `externals/{folder}`. Use: {use}. Licence: {short}.\n"]
    for spec in specs:
        out.append(fence(licence_text(src, spec)))
    if extra:
        out.append(extra + "\n")
    if name == "faad2":
        out.append("Copyright (C) 2003-2005 M. Bakker, Nero AG, http://www.nero.com\n")
    changes = component_changes(list(patch_names), folder) if patch_names else ""
    if changes:
        out.append(changes)
    return "\n".join(out)


def read_member(tar_path: Path, suffix: str) -> str | None:
    with tarfile.open(tar_path) as archive:
        for member in archive.getmembers():
            if member.isfile() and re.fullmatch(r"[^/]+/" + re.escape(suffix), member.name):
                return archive.extractfile(member).read().decode("utf-8", errors="replace")  # type: ignore[union-attr]
    return None


def openssl_section(ossl: Path, version: str, target: str = "mac") -> str:
    licence = read_member(ossl, "LICENSE.txt") or die("OpenSSL tarball has no LICENSE.txt") or ""
    readme = read_member(ossl, "README.md") or ""
    lines = [ln.strip() for ln in readme.split("\n") if ln.startswith("Copyright (c)")]
    if not any("The OpenSSL Project Authors" in ln for ln in lines):
        die("no OpenSSL Project Authors copyright line in the tarball's README.md")
    line = "\n".join(lines)
    notice = read_member(ossl, "NOTICE")
    how = ("Homebrew `openssl@3`" if target == "mac" else
           f"built from the release's `openssl-{version}.tar.gz` by `tools/build-core-{target}.sh`; recipe in `core/OPENSSL.md`")
    out = [f"### openssl\n", f"OpenSSL {version} ({how}, statically linked), Apache-2.0.\n",
           fence(line), fence(licence)]
    out.append(fence(notice) if notice else "OpenSSL's source tarball has no NOTICE file (checked).\n")
    return "\n".join(out)


def src_section(groups: dict) -> str:
    out = ["## Inside Azahar's tree\n",
           "Files of Azahar's own source that carry another project's notice (listed by holder; the MIT, BSD and "
           "Boost notices are quoted verbatim, the GPL-family ones are covered by the GPL text that travels with the "
           "binary).\n"]
    for _pattern, (holder, short, verbatim, files, blocks) in sorted(groups.items(), key=lambda kv: kv[1][0]):
        out.append(f"### {holder} ({short})\n")
        out.append("Files:\n" + "\n".join(f"- `{f}`" for f in sorted(files)) + "\n")
        if verbatim:
            out += [fence(b) for b in sorted(blocks)]
    return "\n".join(out)


def archives_section(tree: Path, snap: Path, ofl: Path | None, uni: Path | None) -> str:
    head = ["## open_source_archives\n",
            "Open-source replacement system archives generated by the Citra project's citra_system_archives "
            "(GPLv2 or later). Azahar's tarball has no licence file for them; the generator's snapshot is a release "
            "asset (`citra_system_archives-f470e0c.tar.gz`).\n"]
    inc = tree / "externals" / "open_source_archives" / "include"
    for header in sorted(inc.glob("*.h")):
        first = header.read_text(errors="replace").split("\n")[0]
        commit = re.search(r"Git Hash:\s*([0-9a-f]{7})", first)
        if commit is None:
            die(f"no generator commit in {header.name}")
        digest = hashlib.sha256(header.read_bytes()).hexdigest()
        head.append(f"- `externals/open_source_archives/include/{header.name}`: sha256 {digest}, generator commit "
                    f"{commit.group(1)}")
    head.append("\n47cdc93 cannot be found in citra_system_archives' history; its content matches 2d98119.\n")
    head.append("The font holds glyphs from Montserrat Regular 4.000 and GNU Unifont 10.0.05.\n")
    head.append(font_texts(snap, ofl, uni))
    return "\n".join(head)


FONTS_FROM: Path | None = None    # --fonts-from-notices: the macOS release's NOTICES.md


def fonts_from_notices(path: Path) -> tuple[str, str]:
    """The OFL text and the Unifont notice, read back out of the macOS NOTICES.md (font_texts wrote them verbatim)."""
    text = path.read_text(encoding="utf-8")
    ofl = re.search(r"The SIL Open Font License 1\.1 file of Montserrat v4\.001, verbatim:\n\n```text\n(.*?)\n```\n", text, re.S)
    uni = re.search(r"GNU Unifont 10\.0\.05: (.*?) GPLv2 or later with the GNU font embedding exception\.\n\n```text\n(.*?)\n```\n",
                    text, re.S)
    if ofl is None or uni is None:
        die(f"{path} holds no OFL text or no Unifont notice")
    return ofl.group(1) + "\n", uni.group(1) + "\n\n" + uni.group(2) + "\n"


def font_texts(snap: Path, ofl: Path | None, uni: Path | None) -> str:
    ofl_text = read_member_deep(snap, "OFL") or (ofl.read_text() if ofl else None)
    uni_text = read_member_deep(snap, "unifont-notice") or (uni.read_text() if uni else None)
    if (ofl_text is None or uni_text is None) and FONTS_FROM is not None:
        ofl_text, uni_text = fonts_from_notices(FONTS_FROM)
    if ofl_text is None or uni_text is None:
        die("no OFL text or no Unifont notice (snapshot has none; pass --ofl and --unifont)")
    uni_lines = uni_text.split("\n")
    return "\n".join([
        "Montserrat Regular 4.000: Copyright 2011 - 2016 The Montserrat Project Authors (the font's own name record). "
        "The SIL Open Font License 1.1 file of Montserrat v4.001, verbatim:\n",
        fence(ofl_text),
        f"GNU Unifont 10.0.05: {uni_lines[0]} GPLv2 or later with the GNU font embedding exception.\n",
        fence("\n".join(uni_lines[2:]))])


def read_member_deep(snap: Path, kind: str) -> str | None:
    """A licence text from the snapshot's members, when it holds one (it does not: the OFL and notice files are given)."""
    names = {"OFL": re.compile(r"(^|/)OFL[^/]*\.txt$", re.I), "unifont-notice": re.compile(r"unifont[^/]*(notice|licen)", re.I)}
    with tarfile.open(snap) as archive:
        for member in archive.getmembers():
            if member.isfile() and names[kind].search(member.name):
                return archive.extractfile(member).read().decode("utf-8", errors="replace")  # type: ignore[union-attr]
    return None


PATCH_DIR = Path(__file__).resolve().parent.parent / "core" / "patches"
OWN_NOTICE = "\n+// Modified by libazahar-py"
FILE_RE = re.compile(r"(?m)^\+\+\+ b/")
ADDED_NOTICE_RE = re.compile(r"(?m)^\+.*Modified by libazahar-py")


def patched_files(patch_names: list[str]) -> tuple[dict[str, list[str]], set[str]]:
    """Return (path -> the patches that change it, the paths some patch gives a 'Modified by' line)."""
    touched: dict[str, list[str]] = {}
    noticed: set[str] = set()
    for name in patch_names:
        path = PATCH_DIR / name
        if not path.is_file():
            die(f"patch {name} named in build.inputs is not in {PATCH_DIR}")
        for chunk in FILE_RE.split(path.read_text(encoding="utf-8"))[1:]:
            rel = chunk.split("\n", 1)[0].strip()
            touched.setdefault(rel, []).append(name[:4])
            if ADDED_NOTICE_RE.search(chunk):
                noticed.add(rel)
    return touched, noticed


def no_notice_clause(patch_names: list[str]) -> str:
    """'; patch 0020 also changes `a` and `b`, which carry no in-file notice yet' for files no patch gives a notice."""
    touched, noticed = patched_files(patch_names)
    bare: dict[str, list[str]] = {}
    for rel in sorted(set(touched) - noticed):
        bare.setdefault(touched[rel][-1], []).append(f"`{rel}`")
    out = []
    for patch, files in sorted(bare.items()):
        listed = files[0] if len(files) == 1 else ", ".join(files[:-1]) + " and " + files[-1]
        out.append(f"patch {patch} also changes {listed}, which carr{'ies' if len(files) == 1 else 'y'} no in-file "
                   "notice yet")
    return "".join("; " + part for part in out)


def component_changes(patch_names: list[str], folder: str) -> str:
    """'Changed by patch 0020 (7 files ...).' for the files under externals/<folder>/ (deepest component folder wins)."""
    touched, noticed = patched_files(patch_names)
    folders = sorted((c[0] for c in COMPONENTS.values()), key=len, reverse=True)
    counts: dict[str, int] = {}
    for rel, patches in touched.items():
        owner = next((f for f in folders if rel.startswith(f"externals/{f}/")), None)
        if owner == folder:
            for patch in sorted(set(patches)):
                counts[patch] = counts.get(patch, 0) + 1
    if not counts:
        return ""
    listed = ", ".join(f"patch {k} ({v} file{'s' if v > 1 else ''})" for k, v in sorted(counts.items()))
    return (f"Changed by {listed}; each changed file carries a 'Modified by libazahar-py' line, and the changes are "
            "under this component's licence.\n")


def notice_sentence(patch_names: list[str]) -> str:
    """The 'Modified by libazahar-py' sentence: patch 0000 adds the notice, and each later patch that adds its own
    (a line starting ``+// Modified by libazahar-py`` in ``core/patches/<name>``) is named. Exits 1 on a missing patch."""
    own = []
    for name in patch_names:
        if name.startswith("0000-"):
            continue
        path = PATCH_DIR / name
        if not path.is_file():
            die(f"patch {name} named in build.inputs is not in {PATCH_DIR}")
        if OWN_NOTICE in path.read_text(encoding="utf-8"):
            own.append(name[:4])
    tail = no_notice_clause(patch_names)
    if not own:
        return f"(patch 0000{tail})"
    if len(own) == 1:
        return f"(patch 0000; patch {own[0]} adds its own for the files it changes{tail})"
    return f"(patch 0000; patches {', '.join(own[:-1])} and {own[-1]} add their own for the files they change{tail})"


def header_section(inputs: dict[str, str], commit: str, target: str = "mac") -> str:
    names = [k[6:] for k in sorted(inputs) if k.startswith("patch ")]
    patches = [f"- `{name}` sha256 {inputs['patch ' + name]}" for name in names]
    return "\n".join([
        "# NOTICES\n",
        {"mac": "This file covers the core `azahar_lazpy_libretro.dylib` and the test app `testapp.3dsx`. The repository's ",
         "win64": "This file covers the Windows core `azahar_lazpy_libretro.dll` (x86-64). The repository's ",
         "linux": "This file covers the Linux core `azahar_lazpy_libretro.so` (x86-64). The repository's "}[target]
        + "own code is GPLv3 (`LICENSE`). The core binary is distributed under GPLv3 (Azahar's 'or any later version' "
        "grant permits it; the binary links Apache-2.0 code, which GPLv2 does not accept).\n",
        "## libazahar-py's changes to Azahar\n", "\n".join(patches) + "\n",
        f"Each changed file carries a 'Modified by libazahar-py' notice {notice_sentence(names)}. Removed before the "
        "build: three "
        "header files (`src/core/hw/default_keys.h` and the two `src/core/hle/service/http/ctr-common-1-*.h` "
        "headers; console key and certificate data, not used by this build) and `externals/libressl/`, the bundled "
        "LibreSSL, not used: this build links OpenSSL 3.\n",
        "## Azahar\n",
        f"Azahar 2126.2, commit {commit}, GPLv2 or later, by the Citra and Azahar teams. The GPL texts travel as "
        "`LICENSE` and `COPYING-azahar.txt` in the core zip.\n"])


def testapp_section(newlib: Path) -> str:
    text = ["## The test app\n",
            "`testapp.3dsx` is ours, GPLv3-or-later; its source is in this repository at the release tag. It is built "
            "with devkitPro's devkitARM, libctru, citro2d and citro3d (zlib licence; libctru's default icon is in its "
            "SMDH) and newlib's libc and libm (BSD-style notices).\n"]
    data = newlib.read_bytes()
    if hashlib.sha256(data).hexdigest() != NEWLIB_SHA256:
        die(f"{newlib} does not match the pinned sha256 of COPYING.NEWLIB 4.6.0")
    text.append("newlib 4.6.0 (the version devkitARM ships), COPYING.NEWLIB verbatim:\n")
    text.append(fence(data.decode("utf-8", errors="replace")))
    return "\n".join(text)


def tail_section() -> str:
    return "\n".join([
        "## Not included\n",
        "MoltenVK (Apache-2.0) is fetched by `tools/fetch.sh` from its upstream, never shipped. Azahar's original "
        "tarball also contains the bundled LibreSSL; we removed it with the three headers. No ROMs, console keys, "
        "Nintendo certificates, Nintendo system files or NAND data are included; the key blob, the default HTTP client certificate and "
        "key loading are removed.\n"])


def tail_linux() -> str:
    return "\n".join([
        "## Not included\n",
        "The core links the C++ library (libstdc++), libgcc_s and the C library (glibc) of the system it runs on: none of "
        "them is shipped. Code from their headers and start files is compiled into the core, as GCC's Runtime Library "
        "Exception and the LGPL of glibc allow. The Vulkan loader (`libvulkan.so.1`) and the driver come from the "
        "distribution and are not shipped. Azahar's original tarball also contains the bundled LibreSSL; we removed it "
        "with the three headers. No ROMs, console keys, Nintendo certificates, Nintendo system files or NAND data are "
        "included; the key blob, the default HTTP client certificate and key loading are removed.\n"])


# verbatim files the Windows notices must carry (taken from the D13 mingw-w64 source of the pinned image)
WIN_REQUIRED = ("winpthreads-COPYING", "COPYING.MinGW-w64-runtime.txt")


def runtime_section(items: list[str]) -> str:
    """The mingw-w64 runtime the Windows DLL links statically: each Ubuntu package's copyright file, verbatim."""
    out = ["## mingw-w64 runtime\n",
           "The Windows core links the GCC runtime libraries (libstdc++ and libgcc), winpthreads and the mingw-w64 C "
           "runtime statically. They come from Ubuntu's packages. Every text below is verbatim: the copyright files of "
           "those packages, and two files from the source of the mingw-w64 version that is linked (winpthreads' "
           "`COPYING` and `COPYING.MinGW-w64-runtime.txt`).\n"]
    for item in items:
        name, sep, path = item.partition("=")
        if not sep or not name or not Path(path).is_file():
            die(f"--runtime-copyright wants PKG=FILE with an existing file (got {item!r})")
        out += [f"### {name}\n", fence(Path(path).read_text(encoding="utf-8", errors="replace"))]
    return "\n".join(out)


def tail_win64() -> str:
    return "\n".join([
        "## Not included\n",
        "The Vulkan loader (`vulkan-1.dll`) comes with the GPU driver and is not shipped; no Vulkan loader, driver "
        "(ICD) or dzn library is part of this release. Azahar's original tarball also contains the bundled LibreSSL; "
        "we removed it with the three headers. No ROMs, console keys, Nintendo certificates, Nintendo system files or "
        "NAND data are included; the key blob, the default HTTP client certificate and key loading are removed.\n"])


def build(args: argparse.Namespace) -> str:
    global FONTS_FROM
    FONTS_FROM = Path(args.fonts_from_notices) if args.fonts_from_notices else None
    win = args.target == "win64"
    if win:
        labels = {item.partition("=")[0] for item in args.runtime_copyright}
        for need in WIN_REQUIRED:
            if need not in labels:
                die(f"--target win64 needs --runtime-copyright {need}=FILE (verbatim, from the linked version's source)")
    if args.target == "mac" and not args.newlib:
        die("--newlib is required for the macOS notices")
    inputs = read_kv(Path(args.inputs))
    keg = inputs.get("openssl_prefix") or die("build.inputs has no openssl_prefix") or ""
    keg = keg.replace("<repo>", str(Path(__file__).resolve().parents[1]))  # build-core-linux.sh writes it that way
    tree, src = Path(args.tree), Path(args.src)
    deps = dep_paths(Path(args.deps))
    comps, src_files, ssl, ext_files = classify(deps, tree.resolve().name, keg)
    libs = link_libs(Path(args.link))
    if not ssl or not OPENSSL_LIBS <= libs:
        raw = [w for w in Path(args.link).read_text(errors="replace").split() if "ssl" in w.lower() or "crypto" in w.lower()]
        die(f"OpenSSL is not both linked and included: headers under {keg}/: {'yes' if ssl else 'none'}; "
            f"linked: {sorted(OPENSSL_LIBS & libs)} of {sorted(OPENSSL_LIBS)}; libraries read: {len(libs)}; "
            f"raw link words naming ssl or crypto: {[repr(w) for w in raw[:6]]}")
    pin = read_kv(Path(__file__).resolve().parents[1] / "core" / "PIN")
    orphans = []
    for lib in sorted(libs):
        owner = next((n for n, c in COMPONENTS.items() if lib in c[3]), None)
        if owner is not None and owner not in comps:
            orphans.append(f"{lib} ({owner})")
    if orphans:
        die(f"linked libraries with no dependency path for their component: {', '.join(orphans)}")
    third: dict[str, set[str]] = {}
    groups = scan_src(tree, src_files, third)
    scan_externals(tree, ext_files, third)
    parts = [header_section(inputs, pin.get("AZAHAR_COMMIT", "?"), args.target), src_section(groups)]
    if third:
        parts.append(third_party_section(third, src))
    parts.append("## Components\n")
    for name in sorted(comps - {"open_source_archives"}):
        parts.append(component_section(name, src, libs, [k[6:] for k in sorted(inputs) if k.startswith("patch ")]))
    parts.append(openssl_section(Path(args.openssl), inputs.get("openssl_version", "?"), args.target))
    if "open_source_archives" in comps:
        parts.append(archives_section(tree, Path(args.sysarch), Path(args.ofl) if args.ofl else None,
                                      Path(args.unifont) if args.unifont else None))
    if win:
        parts += [runtime_section(args.runtime_copyright), tail_win64()]
    elif args.target == "linux":
        parts.append(tail_linux())
    else:
        parts += [testapp_section(Path(args.newlib)), tail_section()]
    return "\n".join(parts)


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    for flag in ("link", "deps", "tree", "src", "inputs", "openssl", "sysarch"):
        ap.add_argument("--" + flag, required=True)
    ap.add_argument("--newlib")
    ap.add_argument("--target", choices=("mac", "win64", "linux"), default="mac")
    ap.add_argument("--fonts-from-notices")
    ap.add_argument("--runtime-copyright", action="append", default=[])
    ap.add_argument("--ofl")
    ap.add_argument("--unifont")
    sys.stdout.write(build(ap.parse_args(argv)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
