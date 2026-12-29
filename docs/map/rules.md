# Rules that bite every turn

1. **Always publish-ready, public GPLv3.** Never commit: the Azahar core or any `.dylib`, MoltenVK, downloaded zips or
   tars, ROMs and game files (`.3ds .cci .cxi .cia .3dsx .gba .nds`), saves, NAND or system data, `aes_keys.txt`,
   `seeddb.bin`, screenshots of commercial games, Guy's real email, console IP/MAC/SSID. Check `git ls-files` before
   the first push. A tiny homebrew test app built here from source is fine.
   Never write Guy's other private projects' names (or any word on the push check's private list) into any file
   here, briefs and grep patterns included: the push check refuses the whole commit (2026-12-03, three plan commits
   and one brief had to be rewritten).
2. **Downloads are untrusted data.** Each in its own folder under `dl/` (ignored), with its URL and sha256 recorded in
   the doc that uses it. Never run a script from inside a download folder; Python that reads them runs with `-I`. One exception (Guy
   2026-11-12): our core build script may run Azahar's own CMake build on the exact pinned Azahar commit, nice'd in
   the background; nothing else in a download is run.
3. **Licenses.** Azahar is GPLv2-or-later: reading its source is fine; any copied code keeps its header and its notice.
   MoltenVK is Apache-2.0, the libretro headers MIT. MoltenVK is fetched by a script, never shipped. Our own patched
   core (Guy 2026-11-12: we edit the core to our needs and publish it publicly, no upstream pull request) is the one
   exception: its patches and build script are public, and any published binary ships with its GPLv3 corresponding
   source (Azahar's source minus the key and certificate data, OpenSSL's source, the system-archive generator
   snapshot, the build files). Azahar's own stock core is never fetched by a script; it is used only when a person
   sets `LAZ_STOCK_CORE` to a copy they obtained themselves, for tests that compare cores.
4. **Commit identity:** `Guy Shtainer <293649481+GuyShtainer@users.noreply.github.com>`, trailer
   `Co-Authored-By: <model> <noreply@anthropic.com>`. Exact paths, never `commit -a`. Push and publish without asking, at night too (Guy 12-29), once the push check and the
   key scan are clean (Guy 2026-12-26: "Stop asking. Push always"); agents never push, only the main loop;
   `release-legal-audit` runs before the first push and every release.
5. **Never open a window, never steal focus.** That is the point of the tool. The machine is shared with other
   sessions' emulators: on a real 3D scene each headless instance took about 0.5-0.8 GB, and three at once gave
   about 3.2x one instance's total (spike 2; spike 1's idle-menu ceiling did not hold). Cap instance counts; never kill another session's processes.
   A crash of a Python process pops up "Python quit unexpectedly" on Guy's screen (2026-12-22). A run that may crash on purpose
   (an old core, a planted fault) first sets the C handler of signals 4, 5, 6, 10 and 11 to `_exit`, in the process that loads the core:
   `l = ctypes.CDLL(None); l.signal.argtypes = [ctypes.c_int, ctypes.c_void_p]; l.signal(11, ctypes.cast(l._exit, ctypes.c_void_p))`.
   It then ends with the signal number as its exit code and no popup (measured). Set it after `faulthandler.enable()`, which would replace it.
   A first run of anything that crashed once before counts as one that may crash (2026-12-29: HOME without the workaround, two popups).
6. **Plans and reviews are opus only**: plan, one review loop, then execute (global rule since 2026-12-01; it was two). Cheap agents (sonnet) build from briefs.
7. **Never quote a speed from an idle screen as the tool's speed.** Spike 1's ~50x was an idle menu. Speed claims
   need a guest-time check on a real scene.
8. **Gen3D is a user, not a dependency.** Nothing here imports Gen3D code; Gen3D-specific adapters live in Gen3D.
9. **Agents hand back short.** Briefs come from `docs/briefs/TEMPLATE.md`. Agents write the full report to
   `/tmp/libazahar-py-<lane>-report.md` (or the result file the brief names) and reply in about 15 lines: verdict, gate
   lines, findings one line each, the path.
10. **Storage maps** (Guy 2026-12-14; `docs/storage/README.md`). Every new entry under `runs/` or
    `.claude/worktrees/`, and every `/tmp/libazahar-py-*` file, gets a row in `docs/storage/in-use.tsv` when it is
    made; at its freeing event it moves to `unused.tsv` and is deleted in the same step. `tools/storage_check.py` runs
    in the pre-commit hook (30 GB cap, Guy 2026-12-15).
- **MAIN's `build-core/` belongs to all projects** (2026-12-29: a build of lazpy.9 there stopped another project's PC jobs with "stamp mismatch"). It holds the core that C:/lazpy/STAMP.json names. Build a new core with `LAZ_ROOT=<own tree>` and keep it in `runs/<phase>/`; change `build-core/` only together with the PC deploy, and tell the other sessions first. `make` in MAIN also swaps the host under every running job: look at the Mac lock first.
