"""``python -m libazahar sound``: silence, clipping and gaps of a WAV file (docs/plans/phase-65.md section 5)."""
from __future__ import annotations

import argparse
import json
import sys
from typing import Any

from . import _cli, _sound
from .errors import LibAzaharError

__all__ = ["add_parser", "command_sound"]

LISTED = 1000       # places of one kind in the JSON; ``clipped_count`` and ``gaps_count`` give them all


def add_parser(sub: Any) -> None:
    """Add ``sound`` to ``sub`` (the subparsers action of ``_cli.build_parser``)."""
    parser = sub.add_parser(
        "sound", help="silence, clipping and gaps in a WAV file",
        description=f"{_sound.SENTENCE}\n{_sound.CLICKS}\n\nReads a WAV file, 8 or 16 bit, mono or stereo. "
                    "Without limits only a file that is silent from end to end fails.",
        formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("file", metavar="FILE.wav", help="the sound, for one the WAV that live do --audio saves")
    parser.add_argument("--silence", type=float, metavar="S", help="fail on a silence longer than S seconds")
    parser.add_argument("--clipped", type=int, metavar="N", help="fail on more than N clipped places")
    parser.add_argument("--gaps", type=int, metavar="N", help="fail on more than N gaps (rests look like gaps)")
    parser.add_argument("--json", action="store_true", help="print one JSON object, with up to 1,000 places of each kind and the full counts")


def command_sound(args: argparse.Namespace) -> int:
    """Run ``sound``; returns 0 on pass, 1 on fail or cannot tell, or the CLI's codes of an error."""
    try:
        result = _sound.sound_of_file(args.file)
        check = result.check(args.silence, args.clipped, args.gaps)
    except (LibAzaharError, OSError) as exc:
        return _cli._report_failure(args, exc, None)
    except KeyboardInterrupt:
        print("interrupted", file=sys.stderr)
        return 130
    code = _cli.EXIT_OK if check.answer == "pass" else _cli.EXIT_FAILED
    if args.json:
        body = result.to_dict()
        for name in ("clipped", "gaps"):
            body[f"{name}_count"], body[name] = len(body[name]), body[name][:LISTED]
        print(json.dumps({"ok": check.answer == "pass", "exit_code": code, **body,
                          "check": {"answer": check.answer, "reasons": list(check.reasons)}}))
    else:
        print("\n".join(_sound.lines(result, check)))
    return code
