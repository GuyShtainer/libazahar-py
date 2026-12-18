"""tools/mkfixture.py --app: the argument parsing only (no emulator, no fixture is made)."""
from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location("mkfixture", REPO / "tools" / "mkfixture.py")
mkfixture = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(mkfixture)


def test_the_default_app_is_the_built_test_app() -> None:
    assert mkfixture.parse_args(["v9.9.9"]) == ("v9.9.9", REPO / "build" / "testapp.3dsx")


def test_app_names_another_test_app() -> None:
    assert mkfixture.parse_args(["v9.9.9", "--app", "/x/testapp.3dsx"]) == ("v9.9.9", Path("/x/testapp.3dsx"))
    assert mkfixture.parse_args(["--app", "/x/a.3dsx", "v9.9.9"]) == ("v9.9.9", Path("/x/a.3dsx"))


@pytest.mark.parametrize("argv", [[], ["a", "b"], ["v1", "--app"]])
def test_a_bad_call_exits_2(argv: list) -> None:
    with pytest.raises(SystemExit) as raised:
        mkfixture.parse_args(argv)
    assert raised.value.code == 2
