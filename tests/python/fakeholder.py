"""The holder with a ``FakeEmu`` (the tests point ``LAZ_LIVE_HOLDER_SNIPPET`` here)."""
from __future__ import annotations

import sys

from fakeemu import FakeEmu
from libazahar import _abi
from libazahar._live_holder import main as _main


# Lane P widens the button mask to 0xDFFF (bit 12 = HOME) for an Emulator(home=True); this fake holder stands in for it
# until the merge, so the ``home`` step compiles (the holder itself refuses the step without --home).
_abi.AZH_BUTTONS_MASK = 0xDFFF


def main(session_dir: str) -> int:
    """Serve ``session_dir`` with the fake emulator."""
    return _main(session_dir, FakeEmu)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
