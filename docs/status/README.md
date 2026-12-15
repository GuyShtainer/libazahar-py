---
asof: 2026-12-03 10:51
---
# libazahar-py status: read this first

A headless, scriptable host for the Azahar 3DS emulator's libretro core, plus a Python layer. Public GPLv3, always
publish-ready. What to do this hour: `docs/status/lazpy/1-in-progress/HANDOFF.md`.

## Now
- v1.4.0 (exact-frame inputs, the guest fault record, ELF symbols and image stats, the Windows state-load leak fix,
  a fresh macOS core) was published 2026-12-03 10:14. Its files matched their checksums on GitHub; after publishing,
  the no-compiler route passed on the PC (fresh clone from GitHub) and on a hosted macOS runner, and the Windows
  emulator CI passed on the published core. Phase 9 is nearly closed.
- Nothing runs (SlowStop done 2026-12-03 10:51).

## Next
- One quiet Mac rerun (state boot alone, and the Mac fresh clone), then phase 9 closes; the PC redeploy for v1.4.0
  after telling the other projects. See the handoff.

## Where each item is
<!-- generated:begin (python3 -I tools/mkprogress.py; do not edit by hand) -->
### libazahar-py (`docs/status/lazpy/`)
- in-progress: `docs/status/lazpy/1-in-progress/500-phase-5-user-asks.md`
- in-progress: `docs/status/lazpy/1-in-progress/900-phase-9-plan.md`
- in-progress: `docs/status/lazpy/1-in-progress/909-merge-the-lanes-review-freeze-the-core-b.md`
- in-progress: `docs/status/lazpy/1-in-progress/911-stage-release-v1-4-0-up-to-the-audited-c.md`
- in-progress: `docs/status/lazpy/1-in-progress/1000-phase-10-live-session.md`
- in-progress: `docs/status/lazpy/1-in-progress/1006-opus-as-built-review-and-fixes.md`
- in-progress: `docs/status/lazpy/1-in-progress/1100-phase-11-feature-parity.md`
- in-progress: `docs/status/lazpy/1-in-progress/1101-memory-domains.md`
- in-progress: `docs/status/lazpy/1-in-progress/1102-memory-search.md`
- in-progress: `docs/status/lazpy/1-in-progress/1103-reset.md`
- in-progress: `docs/status/lazpy/1-in-progress/1104-state-in-memory.md`
- in-progress: `docs/status/lazpy/1-in-progress/1106-cheat-file.md`
- in-progress: `docs/status/lazpy/1-in-progress/1107-swkbd-text.md`
- in-progress: `docs/status/lazpy/1-in-progress/1109-title-info.md`
- in-progress: `docs/status/lazpy/1-in-progress/1110-live-batch-parity.md`
- waiting on Guy: `docs/status/lazpy/3-waiting-on-guy/845-audit-follow-ups.md`
- files: 1 in `3-waiting-on-guy/`, 7 in `4-not-started/`, 95 in `5-done/`, 1 in `6-parked/`
<!-- generated:end -->

## How to change a status (one step)
`git mv` the item file to its new state folder, fill its Evidence, then run
`python3 -I tools/mkprogress.py && python3 -I tools/status_check.py --strict-handoff && python3 -I tools/map_check.py`
and republish `docs/progress.html` with `~/.claude/bin/republish.sh --apply docs/progress.html https://claude.ai/artifact/TFaGBKNbr5pDFZGDCNJUgH`
(only inside the progress command or when Guy asks).
The Now and Next lines above are written by hand; they are the page's Now block, and Guy says when they change.

## Where everything else is
- `docs/map/README.md`: the map index (code, tools, plans, rules, runners).
- `docs/status/lazpy/<state>/`: one file per phase, step or ask. Open one only when you work on it; its last
  section holds the lessons and notes.
- `docs/status/templates/`: the format (from 3DPlatinum's design, via Gen3D).
- `docs/progress.html` is generated for Guy. Never read it to orient, never edit it.
