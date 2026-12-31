"""tools/mkrelease.sh and the Linux files: which flags each mode takes and, for new cores, that SOURCE.md names the files.
No release is staged here: that needs the assets of a published release and built cores."""
import os
import re
import subprocess
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[2] / "tools" / "mkrelease.sh"
BOTH = ("--core-artifact-linux", "lin", "--host-artifact-linux", "hlin")


def run_full(tmp_path: Path, *extra: str) -> subprocess.CompletedProcess:
    """Full mode on an empty root: it stops at the first missing input."""
    return subprocess.run(["sh", str(SCRIPT), "--inherit", "v1.0.0", "--win-artifact", "w", "--out", "v9.9.9", *extra],
                          env={**os.environ, "LAZ_ROOT": str(tmp_path)}, capture_output=True, text=True, timeout=60)


def test_full_mode_takes_both_linux_flags(tmp_path: Path) -> None:
    done = run_full(tmp_path, *BOTH)
    assert done.returncode != 2 and "usage:" not in done.stderr, done.stderr


def test_one_linux_flag_alone_is_refused(tmp_path: Path) -> None:
    for pair in (BOTH[:2], BOTH[2:]):
        assert run_full(tmp_path, *pair).returncode == 2, pair


def test_source_md_of_new_cores_has_the_linux_section() -> None:
    """top_source_md as the script writes it, with stand-in names."""
    functions = "".join(re.findall(r"^(?:top_source_md|linux_source_md)\(\) \{\n.*?^\}\n", SCRIPT.read_text(), re.M | re.S))
    names = dict(TAG="v9.9.9", INHERIT="v1.0.0", NO_RT="1", APP_SRC_TAG="v1.0.0", MAC_ZIP="m.zip", WIN_ZIP="w.zip",
                 LINUX_ZIP="l.zip", LINUX_BUILD="lb.tar.gz", NEW_BUILD="nb.tar.gz", SRC_ASSET="src", OSSL_ASSET="ssl",
                 SNAP_ASSET="snap", RT="rt", LINART="lin")

    def written(linart: str) -> str:
        return subprocess.run(["sh", "-c", f"set -eu\nhost_source_md() {{ :; }}\n{functions}top_source_md"],
                              env={**os.environ, **names, "LINART": linart}, capture_output=True, text=True, check=True).stdout

    text = written("lin")
    section = text.split("## `l.zip` (Linux, x64, glibc 2.39 or newer)")[1].split("\n## ")[0]
    for piece in ("Built by the `core-linux` workflow and attested there", "`lb.tar.gz`", "`NOTICES-linux-x64.md`", "`src`"):
        assert piece in section, piece
    assert "inherited" not in section
    assert "Linux" not in written("")


def test_carry_mode_takes_the_linux_host_and_no_new_linux_core(tmp_path: Path) -> None:
    """The carried release has its Linux core: --host-artifact-linux is required, --core-artifact-linux refused."""
    carry_tag = re.search(r"^CARRY_TAG=(\S+)$", SCRIPT.read_text(), re.M).group(1)
    base = ["sh", str(SCRIPT), "--inherit", carry_tag, "--out", "v9.9.9", "--host-artifact-win", "w", "--host-artifact-mac", "m"]

    def code(*extra: str) -> int:
        return subprocess.run([*base, *extra], env={**os.environ, "LAZ_ROOT": str(tmp_path)}, capture_output=True,
                              timeout=60).returncode

    assert code("--host-artifact-linux", "h") not in (0, 2)  # taken; it stops at the empty root
    assert code() == 2
    assert code(*BOTH) == 2
