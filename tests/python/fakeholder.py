"""The holder with a ``FakeEmu`` (the tests point ``LAZ_LIVE_HOLDER_SNIPPET`` here)."""
from __future__ import annotations

import sys

from fakeemu import FakeEmu
from libazahar._live_holder import main as _main


def main(session_dir: str) -> int:
    """Serve ``session_dir`` with the fake emulator."""
    return _main(session_dir, FakeEmu)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
