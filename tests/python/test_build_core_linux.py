"""tools/build-core-linux.sh run end to end in a small fake checkout, with stub compiler, cmake, ninja and binutils.

No compiler runs: the stubs print the text the real tools would print. What is proven is the script itself, one good
build and one refusal per check on the finished core. The Linux rows of tools/fetch.sh are here too.
"""

from __future__ import annotations

import hashlib
import io
import os
import shutil
import subprocess
import sys
import tarfile
from pathlib import Path

import gate_f2_pe
import pytest

pytestmark = pytest.mark.skipif(sys.platform == "win32", reason="POSIX sh scripts: the Linux build is not run on Windows")

REPO = Path(__file__).resolve().parents[2]
SSL = "3.6.5"
TOP = "src-top"
CORE = "build-core/azahar_lazpy_libretro.so"
RETRO = [f"retro_f{n}" for n in range(25)]
LAZPY = [line.split()[1] for line in (REPO / "core/EXPORTS").read_text(encoding="ascii").splitlines()
         if line.strip() and not line.startswith("#")]
NEEDED = ["libstdc++.so.6", "libm.so.6", "libmvec.so.1", "libgcc_s.so.1", "libc.so.6", "ld-linux-x86-64.so.2"]
GOOD_DEPS = [f"obj/a{n}.o: #deps 1, deps mtime 1 (VALID)\n    ../src/a{n}.h\n\n" for n in range(1000)]
GOOD_CORE = ["\x7fELF stub", "2126.2", "-lazpy.6", f"OpenSSL {SSL} 1 Jan 2026", "/usr/lib/ssl"]

STUBS = {
    "id": 'echo "${STUB_UID:-1000}"',
    "nproc": "echo 2",
    "gcc-12": "exit 0",
    "g++-12": "exit 0",
    "strip": "exit 0",
    "curl": "exit 22",
    "git": 'case "$*" in *rev-parse*) echo 0123456789abcdef ;; esac',
    "dpkg-query": "echo 12.3.0",
    "nm": 'cat "$STUB/nm.txt"',
    "readelf": 'cat "$STUB/readelf.txt"',
    "strings": 'for a; do f="$a"; done\ncase "$f" in *libcrypto.a) echo "OpenSSL 3.6.5 x" ;; *) cat "$f" ;; esac',
    "ninja": 'cat "$STUB/deps.txt"',
    # OpenSSL: the stub Configure wrote the prefix; install_dev puts the four files the script looks for there
    "make": """case "$*" in
*install_dev*)
  p="$(cat prefix.txt)"
  mkdir -p "$p/lib/pkgconfig" "$p/include/openssl"
  : >"$p/lib/libssl.a"; : >"$p/lib/libcrypto.a"; : >"$p/lib/pkgconfig/libcrypto.pc"
  echo '# define OPENSSL_VERSION_STR "3.6.5"' >"$p/include/openssl/opensslv.h" ;;
esac""",
    "cmake": """if [ "$1" = --build ]; then
  d="$2"
  mkdir -p "$d/src/common" "$d/bin/Release"
  echo '#define BUILD_FULLNAME "2126.2"' >"$d/src/common/scm_rev.cpp"
  p="$(cat "$STUB/prefix.txt")"
  echo "  LINK_LIBRARIES = a.a $p/lib/libssl.a $p/lib/libcrypto.a -ldl" >"$d/build.ninja"
  cp "$STUB/core.so" "$d/bin/Release/azahar_libretro.so"
  exit 0
fi
for a; do
  case "$a" in
    -DOPENSSL_ROOT_DIR=*) root="${a#*=}" ;;
  esac
done
mkdir -p build-core/build
echo "$root" >"$STUB/prefix.txt"
echo "PKG_CONFIG_PATH=$PKG_CONFIG_PATH CI=${CI:-unset} $*" >"$STUB/configure-call.txt"
printf '%s\\n' 'ENABLE_BUILTIN_KEYBLOB:BOOL=OFF' 'USE_SYSTEM_OPENSSL:BOOL=ON' \\
  "OPENSSL_SSL_LIBRARY:FILEPATH=$root/lib/libssl.a" "OPENSSL_CRYPTO_LIBRARY:FILEPATH=$root/lib/libcrypto.a" \\
  'FIND_PACKAGE_MESSAGE_DETAILS_OpenSSL:INTERNAL=[found][v3.6.5()]' >build-core/build/CMakeCache.txt
echo '-- SSE4.2 enabled'
echo '-- Enabling SSE2 for xxHash'""",
}


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _tar(path: Path, mode: str, files: dict[str, str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with tarfile.open(path, mode) as archive:
        for name, text in files.items():
            info = tarfile.TarInfo(name)
            info.size = len(text.encode())
            info.mode = 0o755
            archive.addfile(info, io.BytesIO(text.encode()))


class Fake:
    """A fake checkout with just what the script reads, and the text its stub tools print."""

    def __init__(self, base: Path) -> None:
        self.root = base / "root"
        self.stub = base / "stub"
        for folder in ("tools", "tests", "core/patches"):
            (self.root / folder).mkdir(parents=True)
        self.stub.mkdir()
        for name in ("tools/untar_checked.py", "tools/core_exports.py", "core/EXPORTS", "tests/gate_f2_pe.py",
                     "tests/gate_f2.py"):
            shutil.copy(REPO / name, self.root / name)
        _tar(self.root / "dl/src.tar.xz", "w:xz", {f"{TOP}/a.txt": "old\n", f"{TOP}/REMOVED.txt": "keys\n"})
        ossl = self.root / f"dl/openssl-src/openssl-{SSL}.tar.gz"
        configure = '#!/bin/sh\nfor a; do case "$a" in --prefix=*) echo "${a#*=}" >prefix.txt ;; esac; done\n'
        _tar(ossl, "w:gz", {f"openssl-{SSL}/Configure": configure})
        (self.root / "core/OPENSSL.md").write_text(f"- Source: openssl-{SSL}.tar.gz\n  sha256 {_sha(ossl)}\n")
        (self.root / "core/patches/0005-lazpy-version.patch").write_text(
            '--- a/a.txt\n+++ b/a.txt\n@@ -1 +1 @@\n-old\n+"-lazpy.6";\n'
        )
        tar = self.root / "dl/src.tar.xz"
        pin = {
            "AZAHAR_TAG": "2126.2", "AZAHAR_COMMIT": "c0ffee", "SRC_URL": "file:///nonexistent",
            "SRC_SHA256": _sha(tar), "SRC_SIZE": tar.stat().st_size, "SRC_FILE": "dl/src.tar.xz", "SRC_TOP": TOP,
            "LAZ_CORE_DROP": "REMOVED.txt", "OPENSSL_VERSION": SSL, "LAZPY_REV": "6",
        }
        (self.root / "core/PIN-nokeys").write_text("".join(f"{k}={v}\n" for k, v in pin.items()))
        self.bin = self.stub / "bin"
        self.bin.mkdir()
        for name, body in {**STUBS, "python3": f'exec "{sys.executable}" "$@"'}.items():
            path = self.bin / name
            path.write_text(f"#!/bin/sh\n{body}\n")
            path.chmod(0o755)
        self.exports = RETRO + LAZPY
        self.needed = list(NEEDED)
        self.dynamic: list[str] = []
        self.deps = list(GOOD_DEPS)
        self.core = list(GOOD_CORE)

    def build(self, mode: str = "--build", **env: str) -> subprocess.CompletedProcess[str]:
        """Write the stubs' text and run the script on this checkout."""
        (self.stub / "nm.txt").write_text("".join(f"000 T {name}\n" for name in self.exports))
        rows = [f" 0x1 (NEEDED)  Shared library: [{name}]\n" for name in self.needed]
        (self.stub / "readelf.txt").write_text("".join(rows + self.dynamic))
        (self.stub / "deps.txt").write_text("".join(self.deps))
        (self.stub / "core.so").write_text("".join(f"{line}\n" for line in self.core), encoding="latin-1")
        (self.root / "build-core").mkdir(exist_ok=True)
        (self.root / CORE).write_text("a core of an earlier build\n")
        environ = {"PATH": f"{self.bin}{os.pathsep}/usr/bin{os.pathsep}/bin", "STUB": str(self.stub),
                   "LAZ_ROOT": str(self.root), "HOME": str(self.stub), "CI": "true", **env}
        return subprocess.run(
            ["sh", str(REPO / "tools/build-core-linux.sh"), mode], env=environ, capture_output=True, text=True,
            errors="replace", timeout=300, check=False,
        )


@pytest.fixture
def fake(tmp_path: Path) -> Fake:
    return Fake(tmp_path.resolve())


def test_a_good_build_leaves_the_core_and_its_inputs(fake: Fake) -> None:
    done = fake.build()
    assert done.returncode == 0, done.stdout + done.stderr
    assert f"built build-core/azahar_lazpy_libretro.so (25 retro_ and {len(LAZPY)} lazpy_ exports" in done.stdout
    assert (fake.root / CORE).read_text(encoding="latin-1").startswith("\x7fELF stub")
    assert (fake.root / "build-core/build.exit").read_text() == "0\n"
    call = (fake.stub / "configure-call.txt").read_text()
    prefix = f"{fake.root}/build-core/openssl-{SSL}-linux"
    assert f"PKG_CONFIG_PATH={prefix}/lib/pkgconfig CI=unset " in call
    assert "-G Ninja" in call and "-DENABLE_LTO=OFF" in call and f"-ffile-prefix-map={fake.root}/=" in call
    inputs = (fake.root / "build-core/build.inputs").read_text()
    assert "target=linux-x86_64" in inputs and "linux_pkg gcc-12=12.3.0" in inputs
    assert str(fake.root) not in inputs


def test_configure_only_stops_before_the_compile(fake: Fake) -> None:
    done = fake.build("--configure-only")
    assert done.returncode == 0, done.stdout + done.stderr
    assert "configure done" in done.stdout and "applied 1 patches, 0 rejects" in done.stdout
    assert not (fake.root / "build-core/build/bin").exists()


def test_root_is_refused(fake: Fake) -> None:
    done = fake.build(STUB_UID="0")
    assert done.returncode == 1
    assert "build-core-linux: refusing to run as root" in done.stderr


REFUSALS = [
    ("exports", "exports", RETRO[1:] + LAZPY, f"exports: 24 retro_ (want 25) and {len(LAZPY)} lazpy_ (want {len(LAZPY)}); found: retro_f"),
    ("missing-name", "exports", RETRO + LAZPY[1:], f"missing: {LAZPY[0]}; found: retro_f"),
    ("needed", "needed", NEEDED + ["libssl.so.3"], "needed: the core needs libssl.so.3 "),
    ("runpath", "dynamic", [" 0x1d (RUNPATH)  Library runpath: [$ORIGIN]\n"],
     "rpath: the core has 0x1d (RUNPATH) Library runpath: [$ORIGIN]"),
    ("key-header", "deps", GOOD_DEPS + ["x.o: #deps 1, deps mtime 1 (VALID)\n    /s/default_keys.h\n"],
     "key data: an object of the build reads /s/default_keys.h"),
    ("dropped-file", "deps", GOOD_DEPS + ["x.o: #deps 1, deps mtime 1 (VALID)\n    ../REMOVED.txt\n"],
     "key data: an object of the build reads ../REMOVED.txt"),
    ("no-deps", "deps", GOOD_DEPS[:999], "key data: 999 dependency lists, want at least 1000"),
    ("key-text", "core", GOOD_CORE + ["x default_keys_enc x"], "key data: the core holds the text 'default_keys_enc'"),
    ("build-path", "core", GOOD_CORE + ["/home/someone/a.cpp"], "strings: a build path (/home/) is in the core: "),
    ("libressl", "core", GOOD_CORE + ["LibreSSL 4.0"], "strings: libressl is in the core: LibreSSL 4.0"),
    ("version", "core", [x.replace("-lazpy.6", "-lazpy.4") for x in GOOD_CORE],
     "strings: the version is not 2126.2-lazpy.6 (suffixes in the core: -lazpy.4)"),
]


@pytest.mark.parametrize(("name", "field", "value", "line"), REFUSALS, ids=[r[0] for r in REFUSALS])
def test_a_bad_core_is_refused_with_its_own_line(
    fake: Fake, name: str, field: str, value: list[str], line: str
) -> None:
    setattr(fake, field, value)
    done = fake.build()
    refusals = [x for x in (done.stdout + done.stderr).splitlines() if "REFUSED" in x]
    assert done.returncode == 1, done.stdout + done.stderr
    assert len(refusals) == 1 and line in refusals[0], f"{name}: {refusals}"
    assert not (fake.root / CORE).exists() and not (fake.root / f"{CORE}.tmp").exists()
    assert (fake.root / "build-core/build.exit").read_text() == "1\n"


@pytest.mark.parametrize(("text", "good"), [("-lazpy.10", True), ("-lazpy.1", True), ("-lazpy.9", False), ("-lazpy.12", False)])
def test_a_two_digit_version_passes_whole_or_split_by_gcc(fake: Fake, text: str, good: bool) -> None:
    """GCC -O3 keeps "-lazpy.10" as 8 bytes and 1 byte in the code (seen on GitHub, 2026-12-30: only -lazpy.1 was found)."""
    for path in [p for p in fake.root.rglob("*") if p.is_file()]:
        old = path.read_bytes()
        path.write_bytes(old.replace(b"-lazpy.6", b"-lazpy.10").replace(b"LAZPY_REV=6", b"LAZPY_REV=10"))
    fake.core = [x.replace("-lazpy.6", text) for x in GOOD_CORE]
    done = fake.build()
    assert (done.returncode == 0) == good, done.stdout + done.stderr
    if not good:
        assert f"the version is not 2126.2-lazpy.10 (suffixes in the core: {text})" in done.stdout + done.stderr


@pytest.mark.parametrize(("says", "good"), [(b"2126.2-lazpy.10", True), (b"2126.2-lazpy.1", False), (b"2126.2-lazpy.11", False), (None, False)])
def test_the_loaded_core_must_say_the_exact_version(tmp_path: Path, says: bytes | None, good: bool) -> None:
    (tmp_path / "core").mkdir()
    (tmp_path / "core/PIN").write_text("AZAHAR_TAG=2126.2\nLAZPY_REV=10\n")

    class Lib:
        @staticmethod
        def retro_get_system_info(ref) -> None:
            ref._obj.version = says

    found = gate_f2_pe.version_findings(Lib, tmp_path)
    assert (found == []) == good, found


def test_the_two_variables_of_our_patches_are_not_counted_as_exports(fake: Fake) -> None:
    """Linux shows them (seen on GitHub, 2026-12-23: 23 names); any other extra name is still refused."""
    fake.exports = RETRO + LAZPY + ["lazpy_home_on", "lazpy_exact_inputs_flag"]
    assert fake.build().returncode == 0
    fake.exports = [*fake.exports, "lazpy_other"]
    done = fake.build()
    want = f"25 retro_ (want 25) and {len(LAZPY) + 1} lazpy_ (want {len(LAZPY)}); extra: lazpy_other; found"
    assert done.returncode == 1 and want in done.stdout + done.stderr


def test_one_build_names_every_refusal(fake: Fake) -> None:
    for name, field, value, _ in REFUSALS:
        if name in ("exports", "runpath"):
            setattr(fake, field, value)
    done = fake.build()
    refusals = [x for x in (done.stdout + done.stderr).splitlines() if "REFUSED" in x]
    assert done.returncode == 1 and len(refusals) == 2, refusals
    assert not list((fake.root / "build-core").glob("*.so*"))


def _fetch(root: Path, *flags: str) -> subprocess.CompletedProcess[str]:
    environ = {"PATH": f"/usr/bin{os.pathsep}/bin", "LAZ_FETCH_OS": "Linux", "LAZ_FETCH_ARCH": "aarch64", "LAZ_ROOT": str(root),
               "LAZ_RELEASE_BASE": "file:///nonexistent", "HOME": str(root)}
    return subprocess.run(
        ["sh", str(REPO / "tools/fetch.sh"), *flags], env=environ, capture_output=True, text=True, timeout=120,
        check=False,
    )


@pytest.mark.parametrize("flags", [("--lazpy-core",), ("--host",), ("--headers", "--lazpy-core")])
def test_fetch_on_another_linux_cpu_offers_no_released_core_or_host(tmp_path: Path, flags: tuple[str, ...]) -> None:
    done = _fetch(tmp_path, *flags)
    assert done.returncode == 1
    assert "Linux files are released for x86-64 only: run tools/build-core-linux.sh / make" in done.stderr
    assert not list(tmp_path.iterdir()), "nothing is fetched before the refusal"


def test_fetch_on_linux_skips_moltenvk(tmp_path: Path) -> None:
    done = _fetch(tmp_path, "--moltenvk")
    assert done.returncode == 0, done.stdout + done.stderr
    assert done.stdout.splitlines()[0] == "skip   MoltenVK (macOS only)"
    assert not (tmp_path / "vendor/moltenvk").exists()
