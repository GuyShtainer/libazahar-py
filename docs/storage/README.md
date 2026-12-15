# libazahar-py storage maps (Guy 2026-12-14; set up by /shift step 9 on 2026-12-15)

Guy: "i demand that you take control over the volumes of storage you take. keep it clean all the time, as in make a
map of files which are being used currently but will not be used later, move their path to another map of unused
files. the 'goal' is to keep the map empty are dont let it pile up so much."

Budget: warn 25 GB, hard cap 30 GB. Guy 2026-12-15 03:21: "And you get 30GB srorage cap to keep stuff clean" (replaced the
night decision of 14 GB). Measured 10.58 GB at setup, about 9 GB of it old run output and phase-9 worktrees kept until
Guy says delete.

- in-use.tsv: every entry directly under runs/ and .claude/worktrees/, every /tmp/libazahar-py-* path, and the
  standing caches (dl/, build-core/, build/), each with its owner and the event that frees it. A lane's worktree and
  its runs/<phase>/<lane> folder are added when they are created (a row for a path not yet made fails the check).
- unused.tsv: at the freeing event (merge, report read, gate done) the row moves here
  (`python3 -I tools/storage_check.py --unuse <path> "<why>"`) and is deleted in the same step (git worktree remove,
  or ClearCache scan.py --apply --only); then `--drop <path>`. Goal: this map stays empty.
- `tools/storage_check.py` runs in the pre-commit hook on main: an unmapped entry, a missing in-use path or a project
  over 30 GB refuses the commit. `--list` prints sizes.
- Rows owned "older runs, kept pending Guy's word" and the phase-9 worktrees are old leftovers; delete only on his
  word (handoff "Waiting on Guy"). Auto mode refuses `git worktree remove --force` on unmerged branches anyway.

Lessons (measured 2026-12-15):
- A lane worktree may hold untracked `build` and `dl` symlinks into the main checkout; `git worktree remove` refuses
  ("contains modified or untracked files") until those links are deleted (`rm` the links only, never with a trailing
  slash). Then remove the worktree, `git branch -d`, `--drop`.
- The ClearCache scan with `--project libazahar-py` listed a game copy inside another project's worktree
  (`projects/.wt-*`) as this project's SAFE row. Scope it by path before applying anything; never apply a row
  outside this repo.
