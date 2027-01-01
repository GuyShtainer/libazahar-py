"""Which core a file is, told by what it holds and never by its name (shared by conftest.py and the live tests)."""
from __future__ import annotations

import mmap
from pathlib import Path
from typing import Union

MARK = b"lazpy_"  # every export of our patches starts so; Azahar's own core has none


def is_lazpy_core(core: Union[str, Path]) -> bool:
    """True when the file is our patched core; False for Azahar's own core, an empty file or no file."""
    path = Path(core)
    if not path.is_file() or path.stat().st_size == 0:
        return False
    with open(path, "rb") as handle, mmap.mmap(handle.fileno(), 0, access=mmap.ACCESS_READ) as blob:
        return blob.find(MARK) >= 0
