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
Protocol 9: the ``username``, ``birthday``, ``patch``, ``mods`` and ``mods_sha256`` keys of session.json (``live start
--username --birthday --patch --mods``), the ``set``, ``record`` and ``backtrace`` ops, and the values of now,
``cycles`` and ``save_dir`` in ``status``; the ``rewind`` key of session.json (``live start --rewind``) and the
``back`` op, and the ``textures``, ``depth`` and ``stems`` ops.
Protocol 10: the ``calls`` and ``draws`` ops, and the ``calls`` and ``draws`` keys of ``set``.
Protocol 11: the ``fixed_ids`` and ``leave_links_out`` keys of session.json (``live start --fixed-ids
--leave-links-out``).
Protocol 12: the ``model`` key of session.json (``live start --model``), and ``model`` in ``status``.
Protocol 13: the ``symbols``, ``where``, ``poke``, ``inject`` and ``reboot`` ops, and the ``keep_alive`` and
``installed`` keys of session.json (``live start --keep --installed``).
Protocol 14: the ``speedup``, ``strict`` and ``times`` keys of session.json (``live start --speedup --strict
--times``).
Protocol 15: the ``past`` key of session.json (``live start --past``) and the ``past`` op.
Protocol 17: the ``answer:TEXT``, ``keyboard`` and ``sd-fault`` keys of ``set``, the ``keyboard`` op, and ``last``,
``cont`` and ``step`` of the ``past`` op (16 is taken).
Protocol 18: the ``path`` step and the ``smooth`` op.
Protocol 19: the ``thumb`` op.
Protocol 20: the ``var`` and ``wait_until`` ops.
Protocol 21: the ``align_stop`` key of session.json (``live start --align-stop``), ``break`` with ``call`` and
``list``, and ``call_stops`` and ``atomics`` in ``status`` and ``break`` replies.
"""
from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Any, Dict

from ._appfile import _SYSTEM_FILES
from ._model import TIMES, times_key
from .errors import ArgumentError

__all__ = ["LIVE_PROTOCOL", "SEARCH_SHOW", "session_protocol", "require", "restart_message", "CAMERA_DIR", "NFC_DIR",
           "copy_name", "folder_digest"]

LIVE_PROTOCOL = 21
SEARCH_SHOW = 200            # the addresses a ``search`` reply lists; the holder keeps them all for ``narrow``
CAMERA_DIR, NFC_DIR = "camera", "nfc"      # the session folder's copies of pictures and tag files; the recipe names them


def core_flags(text: str) -> str:
    """An old-core refusal of something a flag asked for, in the command line's words; any other text unchanged."""
    for word, flag in (("value 'hold'", "--home hold"), ("citra_lazpy_stay", "--stay"), ("citra_lazpy_net", "--net"),
                       ("citra_lazpy_3dsx_memory", "--app-memory")):
        if word in text:                    # the core refused the option itself, before the program booted
            return f"{flag} needs core lazpy.10 or newer"
    for word, flag in (("citra_lazpy_strict", "--strict"), (times_key("sd"), "--times sd")):
        if word in text:
            return f"{flag} needs core lazpy.11 or newer"
    if "citra_lazpy_align_stop" in text:
        return "--align-stop needs core lazpy.16 or newer"
    for name in TIMES:
        if times_key(name) in text:
            return f"--times {name} needs core lazpy.{14 if name == 'draw' else 12} or newer"
    for word, flag in (("home='hold'", "--home hold"), ("after_end='stay'", "--stay"), ("net=", "--net"),
                       ("app_memory=", "--app-memory")):
        text = text.replace(word, flag)
    return text


def copy_name(data: bytes, suffix: str) -> str:
    """The name of a session's copy of a picture or tag file: the first 12 hex digits of its sha256, then ``suffix``."""
    return hashlib.sha256(data).hexdigest()[:12] + suffix


def folder_digest(folder: Path) -> str:
    """The sha256 over the names, sizes and contents of the files of a ``mods`` folder, in name order. Hidden files,
    those Windows makes by itself and symlinks are not counted."""
    files = {path.relative_to(folder).as_posix(): path for path in folder.rglob("*")
             if path.is_file() and not path.is_symlink()}
    digest = hashlib.sha256()
    for name in sorted(files):
        if any(part.startswith(".") for part in name.split("/")) or files[name].name.casefold() in _SYSTEM_FILES:
            continue
        digest.update(f"{name}\0{files[name].stat().st_size}\0".encode("utf-8", "surrogateescape"))
        with files[name].open("rb") as handle:
            for block in iter(lambda: handle.read(1 << 20), b""):
                digest.update(block)
    return digest.hexdigest()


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
