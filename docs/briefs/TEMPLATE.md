# <ITEM-ID>: <what it does> (lane <lane>, worktree .claude/worktrees/<lane>, branch <lane> from main <sha>)
<!-- Fill-in brief. Copy it, fill the <...>, delete what does not apply. Do not read old briefs. -->

Standing rules: `docs/map/rules.md` (read it first: privacy, what never leaves the repo, identity). Before editing,
read the golden rules for the language you touch (C and/or Python).
Commands: `docs/map/runners.md` (Mac and Windows PC sections). Plan: `<docs/plans/phase-N.md:line>`.
Item: `docs/status/lazpy/1-in-progress/<order>-*.md`. Review it answers: `<path, or none>`.
Stop rule: if the code contradicts an anchor below, stop and report. Never commit on main; commit in the lane per
step, always before the gate. The main checkout is read-only: every path you edit is under the worktree.
Machines: <Mac: one job at a time under the Mac lock | PC: one job at a time under the PC lock, scripts shipped by
tar, never inline bash through PowerShell>. Never kill another session's processes.
Disk: `df -h /System/Volumes/Data` before each build; stop and report below 8 GB free. All run output in ONE folder
<MAIN>/runs/<phase>/<lane>/; delete test SD images, unpacked cores and stage copies when done; never copy a save-state
library (load it by absolute path from the main checkout). Storage map: docs/storage/README.md (Guy 2026-12-14).
Setup: <"worktree exists" | `git worktree add -b <lane> .claude/worktrees/<lane> main`>.

## Steps (<file> unless named)
1. **<id>.** <change, with file:~line anchors>. Pin it in <test> with a planted fault that goes RED (a planted crash: no popup, rule 5).
2. ...
N. **Gate**, once: `<exact command>`. Expect `<the summary line>`. Full output to a log; read it only on failure.

## Hand-back
Write the full report to `/tmp/libazahar-py-<lane>-report.md`: commits, the gate lines word for word, every planted
fault RED or SURVIVED, what stays unproven (an emulator run is never a hardware pass). Reply in about 15 lines:
verdict, the gate lines, findings or open items one line each, the report path. <Reviews: SHIP / SHIP WITH CHANGES /
BLOCK, findings with severity and file:line, one line each.>
