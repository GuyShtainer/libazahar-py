# Roadmap 5: version 1.12.0, a library of saved states, and fuller live sessions

A test that needs a menu or a map should load a saved state, not walk there. When the app is rebuilt its states are old and must be made again. 1.12.0 keeps that
list in one file, says which states are old and why, and makes those again with one command. Live sessions get the two options of 1.11.0 they lack. Reading the
source moved one more item here: start-up arguments need **no** core change. Core lazpy.8 and host ABI 13 stay; the live protocol goes from 10 to 11.

| Rev | Date | By | What |
|---|---|---|---|
| 0 | 2026-12-26 | opus planner | first version, from reading only; nothing was run |
| 1 | 2026-12-26 20:16 | opus planner | after the review (4 blockers, 16 should, 10 nits); answers in section 10. `--jobs` and `env=` are cut. Still nothing was run |

**[M]** measured, **[R]** read, **[A]** assumed: a lane checks each [A] of its part first. Paths without a project name are in this repo, the code of 1.11.0; `py/` is
`python/libazahar/`. `BW2-3DS/`, `Gen3D/`, `3DPlatinum/` and `3DS-MCP/` are the sibling projects. `core source` is the unpacked source of the pinned Azahar version.
Hours are agent working time, summed as in `docs/hours.tsv`; they are not clock time.

## 1. The whole list and its order

| # | Item | Answer | Why |
|---|---|---|---|
| 1 | State library | **Build now**, part 1 | asked for; no core |
| 2 | Fixed ids and left-out files in live sessions | **Build now**, part 2 | asked for; protocol 11 |
| 5 | Arguments and environment for the app | **Arguments: build now if the first check (4.4) passes**, part 3. Environment: waits | Python only [R]; beside parts 1 and 2 it costs no release of its own. `env=` needs `elf=`, a second write and a second way to fail, and nobody asked for more than one of the two |
| 8 | 1.11.0 and 1.12.0 on Linux with an emulator | After the release, one run, not a gate | section 6 |
| 7b | Code writes that act at once | **Done since 1.8.0** | `docs/USING.md:972-973`, host call `host/api.c:802-803` [R]. Item 2590 still lists it: correct that text |
| 6 | Repeatable random bytes | Waits; goes first into the next core | small, but no known run needs it (section 7) |
| 4 | Infrared between copies | Waits; decides when the next core is made | nobody has an app with infrared to test (section 7) |
| 7a | Raw GPU registers | Waits | they describe only the last draw; nobody asked (section 7) |
| 3 | Room check for batch runs, jobs on a remote PC | The library gets the check of `live start`; the rest waits | one project has the need, with its own limits (section 7) |

## 2. The phases

| Phase | Item | What | Touches | PC | Hours | Basis |
|---|---|---|---|---|---|---|
| 36 | 3600 | Parts 1, 2, 3 and the guide | Python, guide | one short job | 1.2-2.3 | phase 34, same kind and size: 0.82 in all [M], of it lanes 0.11, 0.18 and 0.06, review and re-check 0.16, joins and fixes 0.31. Doubled at the top: part 1 is larger |
| 37 | 3700 | Release 1.12.0 with the cores of 1.10.0 | release files | one full run | 2.0-3.0 | phase 24, a release with a carried core: 2.87 [M]; phase 32, with a new core: 3.74 [M]. The tools for carrying exist since phase 35 |

Together 3.2 to 5.3 hours. By part: library 0.4-0.8, live 0.2-0.4, arguments 0.1-0.2, guide 0.1-0.2, PC job, join, review and fixes 0.4-0.7.
If time runs short part 3 goes; nothing else depends on it.

## 3. Rules
1. The 1.x promise holds: only additions, off by default, standard library only, Python 3.10 (so INI, not TOML: `tomllib` came with 3.11).
2. Nothing in `core/` or `host/` changes. A lane that needs it stops and reports.
3. `main` gets phase 36 in one merge, after the as-built review and its fixes, and not before 1.11.0 is published.
4. The review of this file is the plan review. One opus reads the result once. At most one opus and three sonnets at once; no file has two writers.
5. An old state is deleted only after the new one is complete and has been loaded once.
6. Sibling projects are not edited. The guide tells each what it can drop.

## 4. Phase 36 (item 3600)

### 4.1 Lanes and order
| Lane | Work | Files it owns (nobody else writes them) | Hours |
|---|---|---|---|
| A (sonnet) | Part 1 | new `py/library.py`, `py/_library_cli.py`, `examples/states.ini`, `tests/python/test_p36_library.py`, `test_p36_library_live.py`; `py/__init__.py` (one name); `py/_cli.py` (the command, and `states` in the hand-written list at `:851`); `tests/python/test_api.py` (`PUBLIC_NAMES`, `:113`) | 0.4-0.8 |
| B (sonnet) | Part 2 | `py/live.py`, `py/_live_holder.py`, `py/_live_recipe.py`, `py/_live_proto.py`; `tests/python/fakeemu.py`, `fakeholder.py`; the number in `test_p16_live.py:73`, `test_p26_live_verbs.py:37,64`, `test_p30_verbs_live.py:33,92`; new `test_p36_live.py`, `test_p36_live_live.py` | 0.2-0.4 |
| C (sonnet) | Part 3 | new `py/_args.py`, `tests/python/test_p36_args.py`, `test_p36_args_live.py`; `py/emulator.py` | 0.1-0.2 |
| D (sonnet) | The guide | `docs/USING.md` 2a, 2b, 10, 10a, 18a, 20; `README.md` | 0.1-0.2 |
| main | first check, joins, PC job | `tests/data/allowed-skips/*.txt`, `docs/map/`, `docs/status/`, `docs/hours.tsv` | 0.2-0.3 |
| opus | as-built review once | its report; each fix goes to the lane that owns the file | 0.2-0.4 |

**Order.** 0. Main runs the first check of 4.4: it decides whether lane C starts. 1. A, B and C at the same time; A and B do not wait for step 0. Each hands main the skip lines of its new tests in its report.
2. Main joins them and writes the skip lists and the map. 3. D. 4. Review, then fixes. 5. The fast tests of the phase and the PC job, once, on that final tree. 6. One merge to `main`.
A needs nothing from B or C: `fixed_ids=`, `sd_links=` and `leave_links_out=` are in 1.11.0. The Mac's emulator runs take turns through `tools/maclock.sh`.

### 4.2 Part 1: the state library

**What you get.** One text file per set of features: it is the map (what each state shows) and the recipe. `states list` says what is old and why, `states make` makes only that again.

```ini
# examples/states.ini. Comments stand on their own line.
[library]
app = ../build/app.3dsx
folder = states
seed = seeds/plain
links =
    owned/game.bin=app/game.bin
fixed_ids = yes

[title]
shows = title screen, no menu
steps =
    wait 300; until app/log.txt READY 1800
    press START 10; wait 120

[menu]
parent = title
shows = main menu, first line chosen
steps = press START 10; wait 150
```

| Key in `[library]` | Meaning | Default |
|---|---|---|
| `app` | the app file; `--app` or `app=` wins | needed from one of them |
| `folder` | where the states are kept; `--folder` or `folder=` wins | the file's name without its ending, beside it |
| `seed` | the SD folder a state without a parent starts with | an empty card |
| `links` | one `SOURCE=SD/PLACE` per line: `sd_links=`, and every state leaves them out | none |
| `fixed_ids` | `yes` or `no`: `Emulator(fixed_ids=)` for states without a parent | `yes` |
| `stop_on_fault` | `yes` or `no`: a bad memory access of the app fails the state (as `live start --fault`) | `yes` |

| Key of a state | Meaning |
|---|---|
| `shows` (needed) | one line, for people |
| `steps` (needed) | the step language of `emu.do`; each line of the value is one `do`, so each line may end in one `until` |
| `parent` | the state it starts from |
| `seed` | another SD folder for this state; not together with `parent` |

`fixed_ids` is on here by default: a new call breaks no promise, and a state that comes out differently each time is of no use. Paths count from the INI file; `/` works on Windows.

**Reading the file** (`configparser`; `interpolation=None`, `delimiters=("=",)`, `comment_prefixes=("#",)`, no inline comments because `;` parts the steps,
`default_section` set to a name nobody can write, `empty_lines_in_values=False`, `utf-8-sig`). All refusals come before an emulator starts, as `ArgumentError`, exit 2, with file and section:
unknown key; section or key twice; a name outside `[A-Za-z0-9_-]{1,40}` (longer ones could pass the path limit of Windows), one Windows reserves, or two that differ only in case; unknown parent; parents in a circle; `seed` with `parent`;
missing `shows` or `steps`; a bad step (`compile_steps(line, auto_shot=False)`, `py/_live_steps.py:307`); `home`, `motion` or `shot` steps ("not possible in a library"); a source or seed that is not there (`make` only; `list` gives it as the reason);
the library folder being or lying in a seed, or the app, a seed or a source lying in the library folder (`_links.within`): each making would change the seed, or a clean-up take the file.

**Command line and Python**

```
python -m libazahar states list FILE [--app APP] [--folder DIR] [--json]
python -m libazahar states make FILE [NAME ...] [--app APP] [--folder DIR] [--force] [--json]
python -m libazahar states path FILE NAME [--app APP] [--folder DIR]
```
```python
lib = StateLibrary("tests/menu.ini", app=None, folder=None)
lib.app                                                          # the resolved Path
lib.status()                                                     # tuple of StateStatus, in file order
lib.make(names=None, *, force=False, report=None)                # tuple of MadeState
lib.path("menu", make=False)                                     # Path for Emulator(state=) or live start --state
```
- Only `StateLibrary` is exported; the two others live in `libazahar.library`. `StateStatus`: `name, shows, parent, fresh, why, path, picture, made`. `MadeState`: `name, result, why, seconds, picture_changed`; `result` is `made`, `fresh`, `failed` or `skipped`. `report` is called with each `MadeState`.
- `make` without names: every state that is not fresh. With names: those and the parents they need. `--force` makes the named ones although they are fresh.
- `path(name)` raises `StateError` when the state is not fresh: `state menu is old: the app was rebuilt. Make it: python -m libazahar states make tests/menu.ini menu`.
- `path(name, make=True)` makes it first, with the parents it needs. **When another process or thread is making states in that folder it waits**, then looks again what is old and makes only that, so the second of two tests
  finds the state fresh and makes nothing. A failed remake raises `StateError` with the reason. So a test needs one line: `Emulator(lib.app, workdir, state=lib.path("menu", make=True))`. The guide says: call it before
  you open emulators of your own. The maker needs a slot of the cap, and a test that holds the last slot while it waits for the maker stops both until the time runs out.
- Exit codes: `list` 0 whatever it finds, 2 for a bad file. `make` 0 when every state asked for is fresh at the end, 1 when one failed or was skipped (1 means "the test failed" in the table of `docs/USING.md:500-520` [R]), 2 bad file or name, 13 no room, or the wait for another maker ran out. `path` 0, or 1 when old.
- `list` prints one line per state, no emulator, nothing written: `menu  old  the app was rebuilt  main menu, first line chosen`. A folder whose section is gone is listed as `not in the file`; it is never deleted for you.

**On disk.** One copy per state, never one per build: `<folder>/<name>/` holds `state`, `state.sd/`, `state.meta` or `state.links`, `state.png` (`thumbnail=True`) and `record.json`, written last.
`record.json` (version 1): `name`, `id` (new for each making), `made`, `app_sha256`, `recipe` (the text compared), `seed_sha256`, `links` (place to sha256), `parent_id`, `core_sha256`, `core_version`, `system`, `libazahar`, `state_size`, `frame_total`.

**When is a state old?** The first that applies is the reason shown. "Fresh" must mean that `Emulator(lib.app, w, state=path)` loads it and that its recipe would start from the same bytes.

| Checked | Reason shown | How |
|---|---|---|
| folder, `record.json` or a part missing, or `state` has another size | `missing`, `damaged: state.sd is not there` | no hash of the state: they are large, and the guide already says states are not checked for changed bytes |
| system | `made on macos` | states do not cross systems (`docs/USING.md` 15a) |
| app file | `the app was rebuilt` | sha256 |
| core file | `the core changed (it was 2126.2-lazpy.8)` | sha256, so no boot is needed |
| recipe: `steps` with its line breaks and single spaces inside a line, `parent`, `fixed_ids`, `stop_on_fault` | `the recipe changed` | text. `shows` does not count; the line breaks do, because each line is its own `do` |
| seed folder | `the seed changed` | an own sum in `library.py` over what `copytree(symlinks=False)` (`emulator.py:809`) puts on the card: places, empty folders, hidden files, and the files and folders behind symlinks. Only `_SYSTEM_FILES` (`.DS_Store` and the like) are left out. A folder link that leads back into itself is refused. Not `folder_digest`: it skips hidden files and symlinks (`_live_proto.py:43-52`), and `mods` recipes hold its sums |
| linked files, as the INI names them | `app/game.bin changed`; `the linked files changed` when a place came or went | sha256 per source |
| linked files, as the state's own `.links` names them | `app/game.bin moved` | a load takes the file from the full path written there (`_links.py:253-263`), so that file must still be there with that sum; else the state is made again, which writes the new path |
| parent | `its parent title is old` or `its parent title was made again` | `parent_id` against the parent's `id` |

The libazahar version is written down but does not make a state old: every version reads the states of earlier ones. A new core does: it can change what the app does, and making costs minutes.
Option profile and `LAZ_*` variables are not compared; the guide says so.

**Reading each file once.** Sums are kept for the life of the process, by path, and worked out again only when size or time changed (as `_links.Store.sha`, `:172`), so a test run with 200 `path` calls reads a large game file once. They are not
trusted from `record.json`: a build that sets fixed file times could give another app the same size and time, and it would be called fresh.

**Making one state.** 0. The sums of app, core, seed and sources are taken **before** the boot. 1. A fresh emulator in `<folder>/.work/<name>` with the seed, links and ids; or `state=` the parent's, with `sd_links=` too, so the paths of the INI win over the parent's.
2. Each line of `steps` through `do(line, stop_on_fault=)`. Before a line with `until` the maker reads that file on the card: `do` searches the whole file (`emulator.py:1083`), and a child's card carries its parent's log. When the word is there already
the state fails: `steps line 1: READY is already in app/log.txt: name a word that comes later`. 3. `save_state` into `<folder>/.new-<name>/state`, with `leave_links_out` when files are linked.
4. Size and time of app, core, seed files and sources are looked at again: `the app changed while the state was made` fails the state, else a state of the old app would carry the new sum. 5. **Proof:** load that state in the same emulator and run 60 frames.
6. The emulator is closed, so none of our own files is open. 7. `record.json`. 8. Swap: the old folder is renamed to `.old-<name>`, `.new-<name>` to `<name>`, then `.old-<name>` is deleted. The names inside a state do not hold its own path [R `host/state.c`], so it can be renamed.

A save straight over the old state would not do: the host removes `.meta` first [R `host/state.c`], so a save that stops halfway loses both.

**When it fails.** The old state stays, still marked old. `failed` reasons: `steps line 1: READY did not come in app/log.txt` (an `until` that ran out), `steps line 2: the app stopped (guest_error)`, a boot, save or load error in its own words. For a file that
cannot be left out the text of `_check_saved` (`_links.py:319`: deleted, source changed, or written to) is passed on, and for "the app wrote to it" one sentence more: `keep what the app writes in another file`. The guide names the seed only as the costly way out: every state then holds the whole file.
Children of a failed state are `skipped: its parent title failed`; other states go on. `.new-<name>` is deleted **at once** on every failure, because the refusal above comes after a whole save, game file included. `.work/<name>` keeps `host.log` and the last picture, not the SD card.

**After a kill.** Under the lock, before anything else, `make` looks at each `.old-<name>`: is `<name>` there with a `record.json`, `.old-<name>` is deleted; is it not, `.old-<name>` is renamed back. Without the first half the next swap could not rename onto it, and that state could never be made again.
Left `.new-*` and `.work` folders go too.

**The right state?** A rebuilt app can lead the same steps to another screen, and no program can see that by itself. Two helps: an `until` line that names a word in the app's log fails the
remake, and `make` compares the new picture with the old: `menu made (picture changed: look at <path>)`. The first is proof, the second a hint.

**One after another.** Parents come before children, one emulator at a time, which takes one slot of the machine-wide cap (`LAZ_MAX_INSTANCES`, 4). On Windows each start first runs the check of `live start` (`_live_win.check_ram(0)`: 2.9 GB of free memory, 3.4 GB of free commit); no room ends
the command with 13, and what was made stays. **One maker per folder:** `make` holds the lock file `<folder>/.lock` (`_slots.try_lock`; it also parts two threads of one process, because each opens the file itself). The next one asks again every 0.1 seconds, for as long as `LAZ_SLOT_TIMEOUT` allows (3600 s), and only then looks what is old.
The command prints `waiting for another process that makes states in <folder>` once. Only when the time is up: `HostError`, `waited 3600 s for another process that makes states in <folder>`. `list` and a `path` that finds its state fresh take no lock.

**Mac and Windows.** The INI file is shared; the folder is not, because states do not cross. A project that tests on the PC runs `states make` there, in its own job. On Windows a folder with an open file in it cannot be
renamed: five seconds of tries, then the remake fails with `<folder> is in use`, the old state stays and `.new-<name>` is deleted. The maker's own emulator is closed by then (step 6). Another person's emulator that has loaded the state
does not keep it open [A]; if it does, that remake fails as said and nothing is lost.

**Cut:** several states at once (`--jobs`: two threads can both pass the memory check before either has taken its memory; it can be added later without breaking anything); a function as a step (section 9); options of the core, cheats, `mods` and cameras per library; a state per build; a generated map page; deleting; a check of the picture's content; a helper that opens the emulator (one line without it).

**Would a second project take it?** `BW2-3DS/tools/state_remake.py`: yes. 14 of its 15 rows fit, and the 15th is skipped today because its result changed from run to run, which `fixed_ids` may cure [A].
`3DS-MCP/recipes/testapp/states.toml`: both rows are "wait N frames" and fit, but its code around them picks states inside its own PC jobs, so it would drop part of it at most. `Gen3D` and `3DPlatinum` keep theirs: states taken in mid-run with extra data. So **one sure user, one possible**; the owner's rule that every reached screen gets a kept state makes each later project a user.

### 4.3 Part 2: live sessions

| New | Meaning |
|---|---|
| `live start NAME APP --fixed-ids`, `live.start(..., fixed_ids=False)` | the same console ids in every new session. With `--state`: exit 2, `--fixed-ids does not go with --state: the state has its own ids` |
| `live start ... --leave-links-out`, `live.start(..., leave_links_out=False)` | the `--sd-link` files are placed as `Emulator(sd_links=)` does, so never your own file, and **every** `save-state` of the session leaves them out |

- **One switch at the start, none at the save.** A flag per save can be forgotten once, and that one state is then large. `LiveSession.save_state(path)` keeps its form. The reply gains `left_out`, a list of SD places;
  it is `[]` when nothing is linked, for example after `load-state` of a whole state, and then the save is a plain one.
- Refused before anything starts, exit 2: the switch without `--sd-link` and without `--state`; one place in both `--sd-file` and `--sd-link` (the rules of `_cli.py:422-433`); with `--rewind` on Windows (`Emulator` refuses that too). With a `--state` that left no file out and no `--sd-link`: as `_cli.py:476`.
- **A session without the switch saves exactly what it saves in 1.11.0.** It can hold left-out files too (started with a `--state` that left some out, `_live_holder.py:342-349`, or after `load-state` of one), and 1.11.0 saves those whole. So `_save_state` (`:1466`) passes
  `leave_links_out=bool(cfg.get("leave_links_out")) and bool(self.emu._links)`: the switch must be on **and** a file must be linked.
- With the switch, `_live_holder._boot` (`:327`) puts all `sd_links` into `own`, not to `populate`. `live.start` writes `link_min = sys.maxsize` into `session.json` (`live.py:302`) only when `default_mode() == "link"` (then also over a `--link-min` you gave), the whole condition of `_cli.py:480`: on the Mac a large seed file stays a free clone.
  An app that wrote to a linked file: the `StateError` of 1.11.0, and the state is saved whole.
- `--fixed-ids` goes to the emulator, which boots twice in a new folder. The SD card is filled before that and is kept, because only a card that was empty is emptied again [R `emulator.py:652-677`].
- **Recipe:** the header gains `# fixed-ids: on`, and the replay `--fixed-ids` beside `--username` (`_live_recipe.py:161-163`): in **every** segment whose state is `none`, so also after `live reset`, which replays as a boot in a new folder. The segment after a `load-state` has no such flag.
  With the switch the holder writes the linked files as `# sd-file:` lines, which replay as copies (`run --leave-links-out` needs `--save`); those a `--state` left out stay `# sd-link:`. So the client needs no rule for it, and an older client never prints your own file as `--sd-link` for this.

**The protocol number goes to 11.** Both are new keys of `session.json`, and a holder of older code ignores a key it does not know: the session would run with random ids and nobody would be told. Every earlier start key raised the number for that reason (4, 5, 6, 8, 9).

| Pair | What happens |
|---|---|
| 1.12.0 client, session of 1.11.0 still running | all verbs work: the check is per verb, never "equal" [R `_live_proto.py`] |
| 1.12.0 client, holder of older code, new flag | the start is refused, `--fixed-ids needs live protocol 11: restart the session: it runs older code`, and stopped (`old_keys`, `live.py:331-345`). With `--no-wait` that check does not run, as for every earlier flag: the guide says to look at `protocol` in `live status` |
| 1.11.0 client, session of 1.12.0 | all its verbs work; it sees one more key in a reply. Its `live recipe` does not know `# fixed-ids:`, so the replay it prints has random ids; the release notes say so |
| recipe of 1.12.0 replayed by 1.11.0 | works; unknown header lines are skipped, so without fixed ids |

### 4.4 Part 3: arguments, without a new core
`Emulator(app, workdir, args=["--level", "3"])`. The core has no way to pass them: "argv" does not occur in it [R]. The host does not need one:

- Every libctru app starts with a small table at `0x100004`, marked `_prm`; its word at `0x100018` is the address of the argument list: a count, then strings ending in zero. The start code copies the list if the address is not zero, and keeps count and strings in `__system_argc` and `__system_argv` [R: `__system_initArgv` taken apart in the built test app].
- The core loads the app inside the boot call, before the first frame [R `host/api.c:463`], and guest memory can be written from then on [R `host/api.c:774-805`]. `_place_boot_devices` (`emulator.py:857`) already acts at that moment.
- The strings go behind the end of the read-only part. The loader fills it up to a full page with zeros [R core source `core/loader/3dsx.cpp:114-125`]. In the seven `.3dsx` test apps 824 to 2120 bytes are free there [R].

**The first check, 15 minutes, before lane C starts [A].** It needs no change to any app: `testapp.elf` names the two variables. Main writes this as `runs/p36/args_check.py`:

```python
import struct, sys, tempfile
from libazahar import Emulator
app, elf, give = sys.argv[1], sys.argv[2], sys.argv[3] == "give"
code, rodata = struct.unpack_from("<II", open(app, "rb").read(32), 16)
at = (0x100000 + ((code + 4095) & ~4095) + rodata + 3) & ~3      # behind the read-only part
args = [b"sdmc:/testapp.3dsx", b"--level", b"3"]
blob = struct.pack("<I", len(args)) + b"".join(a + b"\0" for a in args)
with Emulator(app, tempfile.mkdtemp(), elf=elf) as emu:
    mem = emu.memory
    word = lambda where: struct.unpack("<I", mem.read(where, 4))[0]
    assert mem.read(0x100004, 4) == b"_prm" and word(0x100018) == 0 and not any(mem.read(at, len(blob)))
    if give:
        mem.write(at, blob)
        mem.write_u32(0x100018, at)
    emu.run(60)
    count, table = word("__system_argc"), word("__system_argv")
    print(count, [mem.read(word(table + 4 * i), 32).split(b"\0")[0] for i in range(count)])
```
Command, in the main folder, with the host, core and apps that are there: `sh tools/maclock.sh wait args; for w in give none; do PYTHONPATH=python python3 <worktree>/runs/p36/args_check.py build/testapp.3dsx build/testapp.elf $w; done; sh tools/maclock.sh release args`.
**Pass:** the first line is `3 [b'sdmc:/testapp.3dsx', b'--level', b'3']`, the second `0 []`. **Fail** (an assert, a refused write, or a count of 0 in the first): lane C, rows A1 and A2 and the guide's part on `args=` are dropped, item 5 goes to the core list of section 7, and nothing else changes.

Refused, `ArgumentError` before the first frame: `state=` (the app has started already); a zero byte in an argument; no `_prm` mark; more text than fits (`args need 1300 bytes, the app has room for 1084`); a file that does not begin with `3DSX`, so also the core's compressed form.
The header is read from the file that is booted (`_booted`, `emulator.py:614`), which with `patch=` is not the one given. A `.cia` made with libctru has the same start code: refusing it is a choice, because nobody asked, and not a limit.
Our core only. `args[0]` in the app is `sdmc:/<app file name>`. After `reset()` they are written again. libctru cuts off a last argument of exactly 17 characters that ends in its network loader mark: one line in the guide. No flag for `run`, `live` or the library: nobody asked.

### 4.5 Test plan
Fast rows use a stand-in for `Emulator` given as `StateLibrary._factory`, as `Pool(factory=)` does [R `py/pool.py`]; its `save_state` calls the real `_links.Store.finish_save`, so its `.links` files are real ones. Live rows use the project's own test apps. "Red" is the planted fault that must fail the row.

| # | Behaviour | Input | Tool | Pass | Red |
|---|---|---|---|---|---|
| L1 | the guide's file is read; each refusal names file and section | `examples/states.ini`; one bad file per refusal, made in the test, with the folder inside its seed as one | `test_p36_library.py` | 5 keys and 2 states as written, the 6th at its default; `ArgumentError`, no emulator made | unknown keys allowed |
| L2 | each cause of age gives its reason, and only the right states (B1, B2) | a made library `a`, child `b`, `c` with stand-in states; one change per row of the table in 4.2. Seed: a hidden file changed, then the file behind a symlink. Link: the INI and the file moved to a new folder | same | the reason of each row; `c` stays fresh when `a` ages; new `shows`: still fresh. After `moved` and a `make`, `.links` holds the new path | `folder_digest` for the seed; `.links` not looked at |
| L3 | parents first, failed parent skips children, others go on | the same three, `a` fails; then `a` gives another picture | same | order `a`, `b`, `c`; `failed`, `skipped`, `made`; exit 1; then `picture changed` | children of a failed one made |
| L4 | the old state survives a failed remake, and nothing is left behind (S1, S2, S6) | the stand-in raises in the save after writing; raises in the proof; the app file is rewritten during the steps; the `until` word is on the card before the line | same | each time: every byte of the old folder equal, its reason, no `.new-*`, not fresh | save straight to `<name>`; sums taken after the save |
| L5 | a kill is repaired (S7) | folders laid out by hand: `.old-a` without `a`; `.old-a` beside a whole `a` | same | `a` is back before the making starts; `.old-a` is gone and `a` can be made | either half left out |
| L6 | two makers at once (B4) | two threads call `path("b", make=True)`, the stand-in holds the first in its steps until the second has asked for the lock; then a lock held by the test and `LAZ_SLOT_TIMEOUT=0.3` | same | `a` and `b` made once each, both calls return the path; then `HostError` with the text of 4.2, 13, nothing written | no second look after the wait |
| L7 | too little room on Windows | `check_ram` replaced by one that refuses | same, any system | 13, its text, old state kept | check left out |
| L8 | a library made, used and made again after a rebuild; an `until` that does not come | `testapp.3dsx`, a seed with its `control.txt`, a 2 MB made file as link, `title` and child `menu`. Then `menu` gets a line that waits 60 frames for a word the app never writes; then that line goes and the app gets one other letter in its title, the "rebuild" | `test_p36_library_live.py`, Mac and PC | both made; `menu` loaded by `Emulator` and by `live start`; the file is not in `state.sd`; `failed`, "did not come", the old `menu` still loads; after the rebuild both old, then both fresh; no `.old-*`, `.new-*` left | app sum not compared; `stopped_by` ignored |
| V1 | flags, refusals, recipe lines, what a save asks for (B3, S3, S4) | the stand-in holder; `_save_state` with a stand-in emulator that has a linked file, switch off and on; a recipe with a reset; `default_mode` as `clone` and as `link` | `test_p36_live.py` | exit 2 per refusal; switch off: saved whole, as in 1.11.0; on: left out, `left_out` names it; `--fixed-ids` in segments 1 and 2; `link_min` changed for `link` only | `bool(_links)` alone |
| V2 | holder of older code | the stand-in of `test_p30_verbs_live.py:20` with number 10 | same | refused with the sentence, no session left; old verbs work | not in `old_keys` |
| V3 | the ids are the same in two sessions, and a save leaves the file out | `testapp`, one linked file, two sessions one after the other | `test_p36_live_live.py`, Mac and PC | equal id blocks in both config files; file not in `.sd`; `load-state` works; while the session runs the source has a link count of 1 and is not the same file as the one on the card | flag not passed on; the file hard-linked |
| A1 | the list's bytes, room, refusals | headers of the built test apps, one with `patch=` | `test_p36_args.py` | bytes as in the first check; refusals of 4.4 | header of the file before the patch |
| A2 | the app gets them, also after a reset | `testapp.3dsx` with its `.elf`: `__system_argc` and `__system_argv` read as in the first check | `test_p36_args_live.py`, Mac and PC | the values before and after `reset()`; without the option a count of 0 | not written after a reset |

**Size.** Not too narrow: each part runs once from start to end on a real core on both systems, and L8 is the owner's daily case. Every blocker of the review has a row that fails on the old design. Not overkill: age, order, lock and repair are pure logic and run without an emulator; L8 holds the only library boots, and the failed `until` is a step in it, not
a row of its own. L4 to L6 are edge cases and stay, because losing an old state, or calling an old one fresh, is the harm this part can do. Left out: a chain of three (same code as two), every step kind (tested in 1.11.0), a real shortage of memory. V3 needs no app that prints its ids. Red runs: once each, by the lane, on the Mac.
**When.** A lane runs its own rows while it builds. After the fixes the fast rows and the **PC job** (L8, V3, A2) run once on the final tree, under the job lock, with 3 GB of memory and 3.4 GB of commit free. On the Mac a live row runs again only if a fix touched its code. The full suite does not run in this phase.

### 4.6 Risks
| Risk | Sign | Answer |
|---|---|---|
| A remade state shows the wrong screen | `picture changed` | `until` lines; the guide says to look once per rebuild |
| Every build has another sum although the code is the same (time or path built in) | all states old after each build | correct but slow; the guide names it |
| Each worktree makes its own states and fills the disk | sizes in `folder` | `folder=` may point to one shared place when the app is the same; one copy per state in any case |
| A test loads a state while someone forces it to be made again | a load error, or one state's file with the other's SD card | `path(make=True)` never makes a fresh state again, so only `--force` or a rebuild in mid-test does this. The guide: make first, then test. No lock for readers |
| `fixed_ids` does not make an app fully repeatable | the picture changes with an unchanged app | the reasons left are in `docs/USING.md` 10a |
| Two tests each hold emulators and wait for the maker, which waits for a slot | `HostError` after `LAZ_SLOT_TIMEOUT` | the guide: `path(make=True)` before you open your own |
| The app file with another letter in its title does not boot | L8 red at its last step | the title is data the start code does not read [A]; else a rebuild with another title |

## 5. Phase 37: release 1.12.0 (item 3700)
The route of phase 35, with its scripts: version, texts and notes; cores and `NOTICES.md` of 1.10.0 byte for byte; source audit; push once the checks are clean; staging; fresh installs, the PC's with **the one full suite** (5.6 GB of free memory, 7.5 GB of commit [M]);
audit of the files; **the owner's word**; publishing, installs from GitHub, records, clean-up.

| Behaviour | Input | Tool | Pass |
|---|---|---|---|
| The carried cores are 1.10.0's | the staged files | `release_check.py` | the sums of v1.10.0 |
| A state of 1.11.0 with a file left out loads | one state made with the published 1.11.0, each system | `test_release_fixture.py`, one more fixture | loads, 60 frames |
| The files install as a user gets them | fresh clone | `clone_check.sh` on both; full suite on the PC | quickstart ok; 0 failed, no unlisted skip |

Old against new: a script of 1.11.0 gives the same results (full suite); a library state is an ordinary state, so 1.11.0 loads it (same host and core, nothing to run); live pairs are in 4.3. 1.11.0 has no `states` command and says so.

## 6. Linux (item 8)
What was read: the emulator has run on Linux only at GitHub, the last time on 2026-12-25 with core lazpy.6 (1.8.0): 105 emulator tests passed, none failed, 14 stopped in their setup
because that job has no app built from source, so the job was red (`STATUS.md:79-82`). lazpy.7 and 8 never ran there. There is no Linux machine at hand, and a virtual one on the Mac would be ARM, while the Linux core is built for x86-64 only.

**So:** first bring the job's skip lists (`tests/data/allowed-skips/linux.txt`, `linuxlive.txt`) up to date [R]: the two test fixes item 2700 names are in the code (`test_p26_live.py:59`, `test_p22_live.py:39`), but `linuxlive.txt` still has no row for `test_p20_live.py`, and rows for later skips must be checked. Main adds the rows for the new tests at the join (4.1). Then, after 1.12.0 is out, start `test-linux` by hand once (one retry).
About 30 to 40 minutes of their time, 0.2-0.4 hours of ours. It proves fixed ids, `do`, L8 and V3, because they need only `testapp.3dsx`, which that job downloads. It does **not** prove A2 or the rows with `testapp-sdopen` or the probe app: the job has no symbol file and no compiler.
To cover those, more of our own test apps would have to be release files (about 0.2 h). Recommended: not now. If GitHub does not run it, the texts keep saying "not on Linux yet"; nothing waits for it.

## 7. Items that wait, and what starts them
**The next core, lazpy.9, is made when item 4 or 7a has a user, or when 6 is proven to be needed; then all that is ready goes into that one version.** A core release costs about 3.7 hours [M phase 32] before the first new line.

| Item | What reading showed | Would cost, without the release | Starts when |
|---|---|---|---|
| Random bytes | Both services end in one function, `Service::SSL::GenerateRandomData` [R core source `ssl_c.cpp:76`, `ps_ps.cpp:156`]. Bytes made from a seed and the guest's clock need no new field in a state [A]. Two test boots with equal ids already gave byte-identical screens [M step 0 of phase 34] | 0.3-0.6: a patch of about 30 lines, one option, one test app row | an app still differs with `fixed_ids`, and the call log (`calls=True`, since 1.9.0) shows one of these two calls before the difference. That check needs nothing new |
| Infrared | `ir:USER` talks only to the Circle Pad Pro stand-in; `WaitConnection`, `AutoConnection`, `GetConnectionStatus`, `GetConnectionRole` are empty (`ir_user.cpp:437-455`), and `ir:u` has nothing but empty entries [R]. The packet path of local wireless can carry it | 4-8: local wireless took 7.5 [M], and part of it is there now | an app that uses infrared runs by itself. The interested project has none yet |
| Environment for the app (`env=`) | `getenv` reads `environ`, which is linked only into apps that call it and is found only with `elf=` | 0.1-0.2, no core | someone has an app that reads one, and part 3 is in |
| GPU registers | only the state of the last draw, no usable depth; the draw list (since 1.9.0) and the depth picture (since 1.8.0) answer the usual questions | 0.3-0.6 | someone names a register the draw list does not show |
| Room check for batch runs | the limits in the one project's tool are rules for one machine (3 copies, 8 GB). Ours are for one more copy | 0.2: `check_ram` in `Pool` and `run`, off by default | a second project writes its own check, or a batch run fails for memory with 1.12.0 |
| Remote jobs from Python | `tools/live_remote.py` answers in JSON; five tools of one project wrap it in 12 lines each | 0.3-0.5 | a second project wraps it |

## 8. What only the owner can decide
1. **Publishing 1.12.0.** Asked at the end of phase 37, not now. Recommended: yes, when installs and audit are clean.
2. **Part 3 in this version?** Recommended: yes, if the check passes: it costs 15 minutes and the release is paid anyway. The other choice: leave it out and save up to 0.2 hours.
3. **One Linux run at GitHub after the release?** Recommended: yes, once, never a gate.

Building waits for none of them.

## 9. Not in this plan
- **A function as a step** in the library. One row of one project needs it (walk until something random happens). It would make the file no longer readable by itself and shut the command line out. Starts when `fixed_ids` turns out not to cure that row.
- **States for several builds at the same time:** libraries with a folder per build grew to 26 GB elsewhere. Two folders do it for the rare case.
- **Moving states between systems:** the core's file format differs between macOS and Windows.
- **Several states at once, a lock for readers, deleting states, a map page, a picture check:** see 4.2.
- **Fixed ids or arguments for wireless groups:** each copy has its own ids already.

Before this file moves to `docs/plans/` it has to pass the push check.

## 10. Answers to the review
Each claim was looked up in the code first; all four blockers hold.

| Finding | Answer | Why | Section |
|---|---|---|---|
| B1 moved linked file | taken | a load goes by the path in `.links` | 4.2 table; L2 |
| B2 changed seed | taken | own sum over what the copy places; `folder_digest` stays as it is | 4.2 table; L2 |
| B3 live save without being asked | taken | the switch must be on and a file linked | 4.3; V1 |
| B4 two makers | taken | the second waits, looks again, makes only what is still old | 4.2 "One after another"; L6 |
| S1 time of the sums | taken | before the boot, looked at again after the save | 4.2 steps 0, 4; L4 |
| S2 `until` met by old text | taken | the maker looks before the line; `do` itself stays | 4.2 step 2; L4 |
| S3 ids lost after a reset | taken | beside `--username`, in every segment that boots | 4.3; V1 |
| S4 `link_min` on the Mac | taken | the whole condition, set in `live.start` | 4.3; V1 |
| S5 "put it into the seed" | taken | text of `_check_saved`, and advice for a written file only | 4.2 |
| S6 whole copy left | taken | deleted at once | 4.2; L4 |
| S7 both folders there | taken | also the case of a `<name>` without `record.json` | 4.2 "After a kill"; L5 |
| S8 close before the swap | taken | step 6 | 4.2 |
| S9 files read each time | changed | sums kept per process, not per library object, and not trusted from the record: equal size and time do not prove equal bytes | 4.2 |
| S10 folder inside the seed | taken | the app inside the folder is refused too | 4.2; L1 |
| S11 `--jobs` | taken | cut | 4.2 |
| S12 shared files | taken | skip lists to main; `examples/states.ini` moved from D to A, because L1 reads it | 4.1 |
| S13a `--no-wait` | taken | said in the table | 4.3 |
| S13b older client's `live recipe` | changed | no caveat line: newer clients would show it too, where it is wrong. The holder writes the files as `# sd-file:`, so only the ids are missing there, and the notes say so | 4.3 |
| S14 arguments | taken | `env=` cut; booted file, compressed form and `.cia` settled. The check reads libctru's own variables, so no app is changed | 4.4, 7 |
| S15 tests | taken | cases in L2, L3, L4, L6; L9 is a step of L8; L7 needs no PC; V3 looks at the link count | 4.5 |
| S16 way out of `stop_on_fault` | taken | one key, part of the recipe | 4.2 |
| N1, N2, N3, N5, N7, N8 | taken | names, help list, 40 characters, reason text, line breaks, line number | 4.1-4.3 |
| N4, N6 | taken | one line each in the guide | 4.4, 4.2 |
| N9 | taken | 2.0-3.0 | 2 |
| N10 | taken | machine facts out; the push check has the last word on names | 6 |
