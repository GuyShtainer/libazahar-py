"""``run``'s replay flags (--exact-inputs, --stop-on-fault, --sd-file, --sd-link) against a fake Emulator: fast."""
import json
import os
from pathlib import Path
from typing import Any, Dict

import pytest

from libazahar import _cli
from libazahar.emulator import sd_folder

from fakeemu import FakeEmu as BaseEmu


class Recording(BaseEmu):
    """The shared fake that records its ``run`` keywords and what the SD folder held when it was built."""

    last: "Recording"

    def __init__(self, app: Any, workdir: Any, **kwargs: Any) -> None:
        Recording.last = self
        self.kwargs = kwargs
        self.model = kwargs.get("model")
        sd = sd_folder(workdir)
        self.sd_at_start: Dict[str, bytes] = {p.relative_to(sd).as_posix(): p.read_bytes()
                                              for p in sd.rglob("*") if p.is_file()} if sd.is_dir() else {}
        Path(workdir).mkdir(parents=True, exist_ok=True)
        super().__init__(app, workdir, **kwargs)

    def __enter__(self) -> "Recording":
        return self

    def __exit__(self, *exc: Any) -> None:
        self.close()

    def run(self, frames: int, **kwargs: Any) -> Any:
        self.run_kwargs = kwargs
        return super().run(frames, **kwargs)


@pytest.fixture(autouse=True)
def fake(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(_cli, "Emulator", Recording)
    monkeypatch.delenv("LAZ_FAKE_STOP", raising=False)


def go(capsys: Any, *argv: Any):
    code = _cli.main([str(a) for a in argv])
    return code, capsys.readouterr()


def test_fault_is_exit_11_with_the_flag_and_0_without(tmp_path, capsys, monkeypatch) -> None:
    monkeypatch.setenv("LAZ_FAKE_STOP", "fault")
    code, out = go(capsys, "run", "a.3dsx", "--frames", 5, "--stop-on-fault", "--json", "--workdir", tmp_path / "w")
    body = json.loads(out.out)
    assert code == 11 and body["exit_code"] == 11 and body["ok"] is False and body["fault"]["addr"] == 4
    assert Recording.last.run_kwargs["stop_on_fault"] is True
    code, out = go(capsys, "run", "a.3dsx", "--frames", 5, "--stop-on-fault", "--workdir", tmp_path / "w2")
    assert code == 11 and "fault load addr=0x4 pc=0x100000 size=4 frame=1 count=1" in out.out
    code, out = go(capsys, "run", "a.3dsx", "--frames", 5, "--json", "--model", "old", "--workdir", tmp_path / "w3")
    body = json.loads(out.out)
    assert Recording.last.kwargs["model"] == "old" == body["model"]
    assert code == 0 and body["fault"] is None and Recording.last.run_kwargs["stop_on_fault"] is False


def test_sd_file_wins_over_the_seed_and_exists_before_boot(tmp_path, capsys) -> None:
    seed = tmp_path / "seed"
    (seed / "d").mkdir(parents=True)
    (seed / "d" / "f.bin").write_bytes(b"seed")
    (seed / "keep.txt").write_bytes(b"kept")
    src = tmp_path / "src.bin"
    src.write_bytes(b"file")
    code, _ = go(capsys, "run", "a.3dsx", "--frames", 2, "--sd-seed", seed, "--sd-file", f"{src}=d/f.bin",
                 "--workdir", tmp_path / "w")
    assert code == 0
    assert (sd_folder(tmp_path / "w") / "d" / "f.bin").read_bytes() == b"file"
    assert Recording.last.sd_at_start == {"d/f.bin": b"file", "keep.txt": b"kept"}
    assert Recording.last.kwargs["sd_seed"] is None


def test_sd_link_places_equal_bytes_and_leaves_the_source(tmp_path, capsys) -> None:
    src = tmp_path / "big.bin"
    src.write_bytes(os.urandom(4096))
    before = src.stat()
    code, _ = go(capsys, "run", "a.3dsx", "--frames", 2, "--sd-link", f"{src}=g/big.bin", "--workdir", tmp_path / "w")
    assert code == 0
    assert (sd_folder(tmp_path / "w") / "g" / "big.bin").read_bytes() == src.read_bytes()
    assert src.exists() and src.stat().st_size == before.st_size and src.stat().st_mtime_ns == before.st_mtime_ns


def test_exact_inputs_reaches_run(tmp_path, capsys) -> None:
    go(capsys, "run", "a.3dsx", "--frames", 2, "--exact-inputs", "--workdir", tmp_path / "w")
    assert Recording.last.run_kwargs["exact_inputs"] is True
    go(capsys, "run", "a.3dsx", "--frames", 2, "--workdir", tmp_path / "w2")
    assert Recording.last.run_kwargs["exact_inputs"] is False


def test_with_a_state_the_files_are_placed_after_construction(tmp_path, capsys) -> None:
    state = tmp_path / "st"
    state.write_text("7")
    src = tmp_path / "src.bin"
    src.write_bytes(b"file")
    code, _ = go(capsys, "run", "a.3dsx", "--frames", 2, "--state", state, "--sd-file", f"{src}=x.bin",
                 "--workdir", tmp_path / "w")
    assert code == 0
    assert Recording.last.sd_at_start == {}
    assert (sd_folder(tmp_path / "w") / "x.bin").read_bytes() == b"file"


@pytest.mark.parametrize("flag", ["--sd-file", "--sd-link"])
def test_a_bad_pair_is_exit_2_and_no_workdir(tmp_path, capsys, flag) -> None:
    code, out = go(capsys, "run", "a.3dsx", "--frames", 2, flag, "nopair", "--workdir", tmp_path / "w")
    assert code == 2 and "must be SRC=REL" in out.err
    assert not (tmp_path / "w").exists()


def test_record_makes_the_film_and_json_names_save_dir(tmp_path, capsys) -> None:
    work, film = tmp_path / "w", tmp_path / "film.png"
    code, out = go(capsys, "run", "a.3dsx", "--frames", 5, "--record", film, "--json", "--workdir", work)
    body = json.loads(out.out)
    assert code == 0 and body["save_dir"] == str(work / "save"), body
    assert [row for row in Recording.last.calls if row[0].startswith("record")] == \
        [["record", str(film), {}], ["record_stop", str(film)]]
