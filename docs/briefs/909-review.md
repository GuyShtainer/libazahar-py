# laz-909: opus as-built review of phase 9 (read-only, on main after host9 merges)
<!-- Filled from docs/briefs/TEMPLATE.md. Main sha f12f93b (904 part B, PC-only test fixes if any, lands after and is checked by the main loop). -->

Standing rules: `docs/map/rules.md` (read it first: privacy, what never leaves the repo, identity). Read
`~/.claude/c-golden-rules.md` and `~/.claude/python-golden-rules.md` before judging code.
Commands: `docs/map/runners.md`. Plan: `docs/plans/phase-9.md` (section 3 freeze, the 909 row in section 5).
Design it answers: `docs/research/p9-design.md`, `docs/research/p9-api.md`. Item:
`docs/status/lazpy/1-in-progress/909-*.md` (if absent, the main loop moves it before dispatch).
Read-only: edit nothing, commit nothing, run no emulator and no machine job (no Mac or PC lock taken).
Diff under review: `git diff v1.3.0..f12f93b`.

## What to review, in this order
1. **The patches first:** `core/patches/0012`-`0015` and the changed 0000/0005, against p9-design.md item 1:
   - the source archive is untouched (patches only; PIN and PIN-nokeys hashes unchanged apart from LAZPY_REV=3);
   - the host ABI is 6 (host/, `_abi.py`, HOST-API.md agree); AZH_STATE_META_ABI stays 3; old states still load (states written by v1.3.0);
   - the six exports' names and signatures match the promise in USING and `tools/release_check.py` EXPORT_EXTRA;
   - 0012: the pad, touch and IR_RST writes sit at the top of the VBlank callback, before PDC0, only while
     `lazpy_exact_inputs` is on; off means v1.3.0 behaviour byte for byte;
   - 0013: guarded to `_WIN32` + libstdc++; the SRW class meets every VMA_RW_MUTEX use (shared and exclusive);
   - 0014/0015: the fault hook and svc 0x11 cannot fire when unused and touch no guest state.
2. **Host and Python:** host/, python/libazahar/ (elf.py, images.py, the CLI's --elf/--watch/--watch-every), the
   exact-inputs and fault API, and the new public names against USING (they freeze at v1.4.0).
3. **Tools and CI:** `tools/release_check.py`, `tools/mkrelease.sh`, `tools/build-core-win64.sh`, the
   `core-win64.yml` change, `tools/leak_baseline.py`, `tools/restore_probe.py`, `tools/pc-leak906.sh`.
4. **Known finding to weigh:** a state with its bytes flipped mid-file can load silently (no zstd frame or checksum
   in the Mac fixture state; only the flip at offset 209948 is refused). It predates phase 9; judge whether 1.4.0
   must fix it, document it, or leave it.

## Hand-back
Write the full review to `/tmp/libazahar-py-909-review.md` (the main loop moves it to `docs/reviews/`). Verdict SHIP / SHIP WITH CHANGES / BLOCK; each finding with severity
(blocker / should / nit) and file:line, one line each; what stays unproven (an emulator run is never a hardware
pass). Reply in about 15 lines: verdict, the counts by severity, the blockers one line each, the report path.
