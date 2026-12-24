"""Callbacks of a run (docs/plans/phase-20.md sections 1 and 2): the :class:`Hook` that every registration returns.

The callbacks themselves (``on_frame``, ``on_stop``, ``on_log``, ``on_save_written``, ``stop_run``) come with lane L6.
"""
from __future__ import annotations

from typing import Callable, Optional

__all__ = ["Hook"]


class Hook:
    """One registration (a callback or a freeze): :meth:`remove` takes it away; also a context manager."""

    def __init__(self, remove: Callable[[], None]) -> None:
        self._remove: Optional[Callable[[], None]] = remove

    def remove(self) -> None:
        """Take the registration away. Safe to call twice."""
        remove, self._remove = self._remove, None
        if remove is not None:
            remove()

    def __enter__(self) -> "Hook":
        return self

    def __exit__(self, *exc_info: object) -> None:
        self.remove()
