"""``emu.keyboard``: answers for the app's software keyboard, written ahead, and what the app asked (docs/USING.md 14a).

The answers wait in a line in the core; the core hands the next one over when the app opens the keyboard.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Callable, Optional, Tuple

from . import _abi
from .errors import ArgumentError

if TYPE_CHECKING:
    from .emulator import Emulator

__all__ = ["Keyboard", "Asked"]

BUTTONS = {"ok": _abi.AZH_KEY_OK, "cancel": _abi.AZH_KEY_CANCEL, "middle": _abi.AZH_KEY_MIDDLE}
_BUTTON_NAMES = {code: name for name, code in BUTTONS.items()}
_MUST = ("anything", "not empty", "not empty, not blank", "not blank", "fixed length")
_PASSWORD = ("no", "hide", "hide_delay")
_KIND = ("normal", "qwerty", "numpad", "western")
_FORBIDDEN = ("digits", "@", "%", "backslash", "profanity", "app check")      # by bit of filter_flags
_SLOTS = {1: (2,), 2: (0, 2), 3: (0, 1, 2)}           # the places of the buttons shown, left to right
_NO_FRAME = 2 ** 64 - 1
_MAX_BYTES = _abi.AZH_KEY_TEXT_BYTES - 1


@dataclass(frozen=True)
class Asked:
    """One opening of the keyboard. ``buttons`` are the texts shown, left to right, and ``submits`` says for each
    whether it hands the text over. ``button`` is the one pressed ("ok", "cancel" or "middle"), None when the answer
    was not given. ``scripted`` says whether a script's answer was used. ``refused`` says that the answer did not fit
    or that the app turned it down; ``app_said`` is what the app said then. ``text`` and ``initial`` of a password
    keyboard are one ``*`` for each character."""

    frame: Optional[int]
    hint: str
    buttons: Tuple[str, ...]
    submits: Tuple[bool, ...]
    max_length: int
    max_digits: int
    must: str
    forbidden: Tuple[str, ...]
    password: str
    kind: str
    multiline: bool
    initial: str
    text: str
    button: Optional[str]
    scripted: bool
    refused: bool
    app_said: str


def _text(raw: bytes) -> str:
    return raw.decode("utf-8", "replace")


def _named(names: Tuple[str, ...], code: int) -> str:
    return names[code] if code < len(names) else str(code)


def _shown(raw: bytes, password: int) -> str:
    """The text of a row: of a password keyboard only its length, as stars."""
    text = _text(raw)
    return "*" * len(text) if password else text


def asked_from(raw: bytes) -> Asked:
    """The :class:`Asked` of one azh_keyboard_row."""
    row = _abi.KeyboardRow.from_buffer_copy(raw)
    slots = _SLOTS.get(row.buttons, ())
    return Asked(
        frame=None if row.frame == _NO_FRAME else row.frame,
        hint=_text(row.hint),
        buttons=tuple(_text(row.button_text[slot].value) for slot in slots),
        submits=tuple(bool(row.submits >> slot & 1) for slot in slots),
        max_length=row.max_length,
        max_digits=row.max_digits,
        must=_named(_MUST, row.valid_input),
        forbidden=tuple(name for bit, name in enumerate(_FORBIDDEN) if row.filter_flags >> bit & 1),
        password=_named(_PASSWORD, row.password_mode),
        kind=_named(_KIND, row.type),
        multiline=bool(row.multiline),
        initial=_shown(row.initial, row.password_mode),
        text=_shown(row.text, row.password_mode),
        button=_BUTTON_NAMES.get(row.button) if row.flags & _abi.AZH_KEY_GIVEN else None,
        scripted=bool(row.flags & _abi.AZH_KEY_SCRIPTED),
        refused=bool(row.flags & _abi.AZH_KEY_REFUSED),
        app_said=_text(row.app_said))


def encoded(text: str, button: str) -> Tuple[bytes, int]:
    """``text`` and ``button`` as the core takes them. ArgumentError for what it cannot take."""
    if button not in BUTTONS:
        raise ArgumentError(f"button must be one of {', '.join(BUTTONS)}, got {button!r}")
    if not isinstance(text, str):
        raise ArgumentError(f"the keyboard answer must be a str, got {type(text).__name__}")
    try:
        data = text.encode("utf-8")
    except UnicodeEncodeError as exc:
        raise ArgumentError("the keyboard answer is not text that can be written as UTF-8") from exc
    if b"\0" in data or len(data) > _MAX_BYTES:
        raise ArgumentError(f"the keyboard answer must be at most {_MAX_BYTES} bytes of UTF-8 and hold no NUL")
    return data, BUTTONS[button]


class Keyboard:
    """``emu.keyboard``. Needs core lazpy.15. StateError in a Wireless link; allowed inside a callback."""

    def __init__(self, emu: "Emulator") -> None:
        self._emu = emu

    def answer(self, text: str = "", *, button: str = "ok") -> None:
        """Queue an answer for the next time the keyboard opens (or for the one that waits after a refusal): ``text``,
        then ``button``. At most 64 answers wait."""
        args = encoded(text, button)
        self._change("keyboard_answer", args)

    def clear(self) -> None:
        """Forget the waiting answers and the record: the keyboard answers as it does with no script."""
        self._change("keyboard_clear", ())

    @property
    def asked(self) -> Tuple[Asked, ...]:
        """The last 64 openings, oldest first."""
        return tuple(asked_from(raw) for raw in self._rows()[0])

    @property
    def missed(self) -> int:
        """How many older openings are no longer in :attr:`asked`."""
        return self._rows()[1]

    def _rows(self) -> Any:
        return self._emu._control_alone("keyboard_rows")

    def _change(self, op: str, args: tuple) -> None:
        changed: Callable[[str, tuple], None] = self._emu._part_of_controls()
        self._emu._control(op, *args)
        self._emu._used_keyboard = True
        changed(op, args)
