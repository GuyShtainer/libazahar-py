"""The live-session launcher on the Windows PC: ``python -X utf8 -I live_pc.py live VERB ARGS...`` (docs/plans/phase-10.md D3).

It reads ``live.env.json`` beside itself (``code``: the staged code folder, ``env``: the ``LAZ_*`` variables), applies
``env``, puts ``<code>\\python`` first on ``sys.path`` and runs the package's command line. ``live_pc.py where`` prints
that JSON and exits 0. Standard library only.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import List


def main(argv: List[str]) -> int:
    """Run the command line ``argv`` (without the script name); returns its exit code."""
    here = Path(__file__).resolve().parent
    config = json.loads((here / "live.env.json").read_text(encoding="utf-8"))
    if argv[:1] == ["where"]:
        print(json.dumps(config))
        return 0
    os.environ.update(config["env"])
    sys.path.insert(0, str(Path(config["code"]) / "python"))
    from libazahar import _cli
    return _cli.main(argv)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
