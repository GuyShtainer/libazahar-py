"""The live protocol number (phase 11 L4). A holder runs the code it started with, so a session that outlives an upgrade
answers only the ops it knew; ``session.json`` and the ``status`` reply carry the number, and a client that needs a newer
op than the session has says so instead of letting the holder answer "unknown op".

Protocol 1: the phase 10 ops. Protocol 2: ``do`` steps ``until`` and ``drag``, ``do`` with ``audio``, the ``threads`` op.
Protocol 3: the ``domains``, ``search`` and ``reset`` ops (and the ``title`` in ``session.json``).
Protocol 4: the ``motion`` step, and the ``motion``, ``cheats`` and ``keyboard_text`` keys of ``session.json``.
Protocol 5: the ``stereo`` and ``mic`` keys of ``session.json`` (``live start --stereo --mic``), the ``right`` key of a
shot reply, and ``stereo`` and ``mic`` in the ``status`` reply.
Protocol 6: the regs, step, break, watch and continue ops, the ``home`` step, the ``home`` and ``exact_watch`` keys of
session.json, ``stopped`` in ``status``.
Protocol 7: the ``combo`` step.
Protocol 8: the ``camera`` and ``nfc`` ops, the ``camera`` key of session.json (``live start --camera``), and ``camera``
and ``nfc`` in ``status``.
"""
from __future__ import annotations

import hashlib
from typing import Any, Dict

from .errors import ArgumentError

__all__ = ["LIVE_PROTOCOL", "SEARCH_SHOW", "session_protocol", "require", "restart_message", "CAMERA_DIR", "NFC_DIR",
           "copy_name"]

LIVE_PROTOCOL = 8
SEARCH_SHOW = 200            # the addresses a ``search`` reply lists; the holder keeps them all for ``narrow``
CAMERA_DIR, NFC_DIR = "camera", "nfc"      # the session folder's copies of pictures and tag files; the recipe names them


def copy_name(data: bytes, suffix: str) -> str:
    """The name of a session's copy of a picture or tag file: the first 12 hex digits of its sha256, then ``suffix``."""
    return hashlib.sha256(data).hexdigest()[:12] + suffix


def session_protocol(config: Dict[str, Any]) -> int:
    """The protocol a session runs: the ``protocol`` of its ``session.json`` (a session of the first version has none: 1)."""
    value = config.get("protocol", 1)
    return value if isinstance(value, int) and not isinstance(value, bool) else 1


def restart_message(what: str, needed: int = 2) -> str:
    """The refusal text: ``what`` needs live protocol ``needed`` (the protocol that first had it)."""
    return f"{what} needs live protocol {needed}: restart the session: it runs older code"


def require(config: Dict[str, Any], what: str, needed: int = 2) -> None:
    """Raise ArgumentError (exit 2) when the session's protocol is below ``needed``."""
    if session_protocol(config) < needed:
        raise ArgumentError(restart_message(what, needed))

LAST_FAILED_MARK = "last.json.failed"      # in the session folder while the holder's latest write of last.json has failed
LAST_REFUSED = ("last.json could not be written after the latest call, so the file may show an older reply: "
                "last is refused until a later call writes it; an ended session's last reply is lost (see holder.log)")
