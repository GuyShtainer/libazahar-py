"""libazahar: a headless, scriptable Azahar (libretro core) for testing 3DS homebrew. See docs/USING.md."""
from .emulator import Emulator
from .errors import (ArgumentError, BootError, GuestError, GuestMemoryError, HostCrashed, HostError, HostTimeout, KeyboardError, LibAzaharError,
                     NeedsLazpyCore, SessionEnded, SessionNotFound, StateError, LoadWarning, SlotTimeout)
from ._controls import Battery, Cheat, Cheats, Gpu, Target, Texture, Voice, Voices
from ._disasm import Instruction
from ._gdb import GdbServer
from ._hooks import Hook
from ._record import Recording
from ._rewind import Rewind
from ._smooth import Check as SmoothCheck, Result as SmoothResult, Row as SmoothRow, Smoothing
from ._sheet import DepthImage, Picture, Sheet
from ._memuse import MemoryResult, MemoryUse
from ._sound import SoundResult, sound_of
from ._stems import Stems
from ._stick import stick_path
from ._thumb import Thumb
from ._atomics import BadAtomics
from ._card import CardGroup, CardWork
from ._starved import Starved
from ._callstop import CallFilter
from ._pictures import ScreenIs
from ._vars import VarPlace
from ._wait import Waited
from ._unwind import Frame
from .inputs import Buttons, Circle, CStick, Motion, Touch
from ._model import MODELS, state_model
from ._cover import Cover
from .library import StateLibrary
from .pool import Pool
from .memory import Domain, Memory, SearchResults
from .nfc import NfcState, check_tag, make_test_tag
from .title import TitleInfo, title_info
from .results import Change, PastFault, Place, MemoryFault, MicInfo, Registers, RunResult, SaveInfo, Shot, Stats, StopInfo, ThreadInfo, WatchRow
from .wireless import Wireless, WirelessResult

__version__ = "1.23.0"

__all__ = ["Change", "PastFault", "Place", "Emulator", "Buttons", "Touch", "Circle", "CStick", "Motion", "stick_path", "Thumb", "RunResult", "StopInfo", "Registers", "MemoryFault", "Shot", "WatchRow", "Memory", "Domain", "SearchResults", "GuestMemoryError",
           "SaveInfo", "MicInfo", "Stats", "ThreadInfo", "LibAzaharError", "ArgumentError", "BootError", "GuestError", "KeyboardError", "HostTimeout", "HostCrashed", "StateError",
           "NeedsLazpyCore", "SessionEnded", "SessionNotFound", "HostError", "Pool", "LoadWarning", "SlotTimeout", "TitleInfo", "title_info", "NfcState", "check_tag", "make_test_tag", "Wireless", "WirelessResult", "Hook",
           "Recording", "Smoothing", "SmoothResult", "SmoothRow", "SmoothCheck", "Instruction", "Frame", "GdbServer", "Rewind",
           "Battery", "Voice", "Texture", "Target", "Voices", "Gpu", "Cheats", "Cheat",
           "Picture", "Sheet", "DepthImage", "Stems", "StateLibrary", "Cover", "ScreenIs", "VarPlace", "BadAtomics", "CardGroup", "CardWork", "Starved", "MemoryUse", "MemoryResult", "SoundResult", "sound_of", "CallFilter", "Waited", "MODELS", "state_model", "__version__"]


def __getattr__(name: str):
    """``libazahar.live`` is imported on first use, so ``import libazahar`` costs what it did."""
    if name == "live":
        import importlib
        return importlib.import_module(".live", __name__)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
