"""tools/mknotices.py exits 1, naming the file, when a compiled file carries a second header that no group names (laz-1660).

Each case runs the real script on a tiny planted Azahar tree: one source file in a fake build, a one-line link file with
the two OpenSSL libraries and a dependency file that lists the file plus an OpenSSL header. The script reads the files'
headers before it touches any licence tarball, so a clean tree stops later, at the missing OpenSSL tarball, with
something other than a "second header" message.
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
SCRIPT = REPO / "tools" / "mknotices.py"
YUZU = "// Copyright 2022 yuzu Emulator Project\n// Licensed under GPLv2 or any later version\n"


def run_script(tmp: Path, rel: str, text: str) -> subprocess.CompletedProcess[str]:
    tree = tmp / "azahar-src"
    (tree / rel).parent.mkdir(parents=True)
    (tree / rel).write_text(text)
    build = tmp / "build"
    build.mkdir()
    source = (tree / rel).as_posix().replace(" ", "\\ ")          # as the compiler writes it
    (build / "a.o.d").write_text(f"a.o: {source} \\\n /opt/ossl/include/openssl/ssl.h\n")
    link = tmp / "link.txt"
    link.write_text("c++ libssl.a libcrypto.a\n")
    inputs = tmp / "build.inputs"
    inputs.write_text("openssl_prefix=/opt/ossl\nopenssl_version=3.6.5\n")
    cmd = [sys.executable, "-I", str(SCRIPT), "--link", str(link), "--deps", str(build), "--tree", str(tree), "--src", str(tree),
           "--inputs", str(inputs), "--openssl", str(tmp / "none.tar.gz"), "--sysarch", str(tmp / "none"), "--newlib", "x"]
    return subprocess.run(cmd, capture_output=True, text=True, cwd=tmp)


def test_second_src_header_no_group_names_fails(tmp_path):
    done = run_script(tmp_path, "src/core/new_file.cpp", YUZU + "\n// Copyright 2017 someone/otherproject\n// Licensed under MIT\n")
    assert done.returncode == 1
    assert "src/core/new_file.cpp" in done.stderr and "second header" in done.stderr


def test_second_src_header_a_group_names_passes_the_scan(tmp_path):
    done = run_script(tmp_path, "src/core/ok_file.cpp", YUZU + "\n// Copyright 2017 socram8888/amiitool\n// Licensed under MIT\n")
    assert "second header" not in done.stderr and "missing from the table" not in done.stderr


def test_one_known_header_passes_the_scan(tmp_path):
    done = run_script(tmp_path, "src/core/one.cpp", YUZU)
    assert "second header" not in done.stderr and "missing from the table" not in done.stderr


def test_a_folder_with_a_space_is_one_path(tmp_path):
    folder = tmp_path / "two words"
    folder.mkdir()
    done = run_script(folder, "src/core/one.cpp", YUZU + "\n// Copyright 2017 someone/otherproject\n// Licensed under MIT\n")
    assert "src/core/one.cpp" in done.stderr and "second header" in done.stderr


def test_unnamed_externals_licence_fails(tmp_path):
    done = run_script(tmp_path, "externals/dds-ktx/x.h",
                      "// Copyright 2018 Sepehr Taghdisian\n// License: https://github.com/septag/dds-ktx#license-bsd-2-clause\n"
                      "// Taken from Other\n// License: https://example.org/other#license-mit\n")
    assert done.returncode == 1
    assert "externals/dds-ktx/x.h" in done.stderr and "second header" in done.stderr


def test_linux_reads_ninjas_dependency_listing(tmp_path):
    """The Linux build has no .d files: --deps is the `ninja -t deps` listing. A second header in a file it lists is
    refused, so the listing was read; a generated file named relative to the build folder is left out."""
    tree = tmp_path / "azahar-src"
    (tree / "src" / "core").mkdir(parents=True)
    bad = tree / "src" / "core" / "new_file.cpp"
    bad.write_text(YUZU + "\n// Copyright 2017 someone/otherproject\n// Licensed under MIT\n")
    log = tmp_path / "deps.txt"
    log.write_text("a.o: #deps 3, deps mtime 1 (VALID)\n    /w/azahar-src/src/core/new_file.cpp\n    src/common/scm_rev.h\n"
                   "    /usr/include/stdio.h\n\n")
    sys.path.insert(0, str(REPO / "tools"))
    import mknotices
    assert mknotices.dep_paths(log) == {"/w/azahar-src/src/core/new_file.cpp", "/usr/include/stdio.h"}
    link = tmp_path / "link.txt"
    link.write_text("  LINK_LIBRARIES = externals/gamemode/libgamemode.a  /w/lib/libssl.a  /w/lib/libcrypto.a\n")
    assert mknotices.link_libs(link) == {"gamemode", "ssl", "crypto"}
    with pytest.raises(SystemExit):
        mknotices.scan_src(tree, {"src/core/new_file.cpp"}, {})


def test_linux_system_files_pass_and_a_foreign_static_library_does_not(capsys):
    """The Linux link lists glibc's and GCC's own files, some under /lib; any other static library of the system would be
    inside the core without a notice. Every unknown path is named, not only the first."""
    sys.path.insert(0, str(REPO / "tools"))
    import mknotices
    gcc = "/usr/lib/gcc/x86_64-linux-gnu/12/"
    fine = {"/lib/x86_64-linux-gnu/libc.so.6", "/lib64/ld-linux-x86-64.so.2", gcc + "libgcc.a", gcc + "crtbeginS.o",
            gcc + "../../../x86_64-linux-gnu/libc_nonshared.a", "/usr/lib/x86_64-linux-gnu/libdl.a",
            "/usr/include/stdio.h"}
    assert mknotices.classify(fine, "azahar-src", "/keg") == (set(), set(), False, set())
    with pytest.raises(SystemExit):
        mknotices.classify(fine | {"/usr/lib/x86_64-linux-gnu/libz.a", "/opt/x.h"}, "azahar-src", "/keg")
    said = capsys.readouterr().err
    assert "libz.a" in said and "/opt/x.h" in said and "(2 in all)" in said


def test_amiitool_group_matches_its_header():
    sys.path.insert(0, str(REPO / "tools"))
    import mknotices
    assert mknotices.third_party_match("src", "// Copyright 2017 socram8888/amiitool\n// Licensed under MIT\n") == "amiitool"
