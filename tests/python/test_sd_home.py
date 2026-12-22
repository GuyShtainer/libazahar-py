"""laz-530: a state remembers the SD folder of the instance that saved it; restoring elsewhere warns. No emulator."""
import warnings
from pathlib import Path

import pytest

from libazahar import emulator as em


def test_same_folder_is_quiet(tmp_path: Path) -> None:
    sd = tmp_path / "a" / "sdmc"
    sd.mkdir(parents=True)
    state = str(tmp_path / "s.state")
    em._write_sd_home(state, sd)
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        em._check_sd_home(state, sd)


def test_other_folder_warns(tmp_path: Path) -> None:
    a, b = tmp_path / "a" / "sdmc", tmp_path / "b" / "sdmc"
    a.mkdir(parents=True)
    b.mkdir(parents=True)
    state = str(tmp_path / "s.state")
    em._write_sd_home(state, a)
    with pytest.warns(RuntimeWarning, match="laz-530"):
        em._check_sd_home(state, b)


def test_no_sidecar_is_quiet(tmp_path: Path) -> None:
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        em._check_sd_home(str(tmp_path / "old.state"), tmp_path)
