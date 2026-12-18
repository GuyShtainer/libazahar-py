"""The route_a fixture skips, with the reason the skip lists name, where the job forbids breakaway. Platform-free."""
from __future__ import annotations

import pytest


@pytest.fixture
def _breakaway_ok() -> bool:
    """Override of conftest's session fixture: pretend the runner's job refuses breakaway."""
    return False


def test_route_a_skips_with_the_no_breakaway_reason(request: pytest.FixtureRequest) -> None:
    with pytest.raises(pytest.skip.Exception) as raised:
        request.getfixturevalue("route_a")
    assert str(raised.value).startswith("no breakaway:"), str(raised.value)
