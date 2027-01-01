# Roadmap 7: what to add after 1.20.0 and the pad release (laz-6300)

Written 2027-01-01 by the planner (opus). `P/` = `python/libazahar/`. Marks: [M] measured or counted, [C] read in code
or records with its place, [I] inferred, [mem] from memory and not checked. Already in work and not listed here: pad
profile and console recordings (laz-6100), measuring on consoles (laz-5600), the pip package (laz-4300).

Base of the checks: branch `61-w2` (live protocol 19). Every "not there" below comes from a search of `P/*.py` on
2027-01-01, unless another place is named.

## The candidates

| | What you can do with it | Who needs it | Kind | Size | Main risk |
|---|---|---|---|---|---|
| A | **Read and write your app's variables by their C names:** `emu.vars["g_player.pos.x"]`, arrays, structs, enums, pointers | Our own guide has to count bytes by hand: `emu.memory.u32("g_uds+36")` (`docs/USING.md:1922`, `:1943`). The newcomer test ranked symbols 3rd of 10 (`runs/p53/facts/newcomer.md`); names were built since (`live symbols`), fields and types not | library | middle | wrong offsets, or slow on a large app |
| B | **Wait until something is true:** a variable has a value, or the screen looks like a picture; no more guessed `wait 400` | The console tool compared in `runs/p53/facts/parity.md` has both waits as tools of their own, and had to build the picture one itself on `screens()` | library | small | a picture that never matches on another graphics card |
| C | **Test an app with pytest without writing the set-up:** a ready emulator, saved states, a stored picture to compare with, pictures and log kept when a test fails | The guide gives a fixture to copy (`docs/USING.md:2799`); candidate 4 of `runs/p58/after-1.18.md`; stored pictures with a tolerance are in the "should" list of `docs/research/p8/03-testing-and-ci.md:38-40` | library | small to middle | pictures differ a little between graphics cards |
| D | **Be told about a 64-bit atomic at a badly aligned address** (laz-6200): a real console stops there, the emulator goes on | A user's port crashed on a real Old 3DS and not here (`docs/status/lazpy/1-in-progress/6200-aligned-atomics.md`) | core | small to middle | the check must cost nothing when off |
| E | **Stop at a chosen service request or system call**, with registers and call stack | The guide lists it as missing (`docs/USING.md`, 12u "Not there"); candidate 7 | core | small to middle | a stop inside a system call must be able to go on |
| F | **A coverage file** (lcov) for editors and GitHub tools | Candidate 6 | core for lines, library for functions only | small | see "Why F waits for a core" |
| G | **Check the sound:** silence, clipping, gaps and clicks as numbers with a limit, the sister of `smooth` | my idea; the sound is captured already (`run(audio=True)`) but nothing judges it | library | small to middle | telling a click from a drum |
| H | **Watch free memory** over time and be warned when it only falls | Candidate 9 | library | middle | reads libctru's own lists: a new libctru can break it |
| I | **Local wireless and several consoles** from the command line and the live session | The guide says it has no command line form yet (`docs/USING.md:151`); candidate 10 | library | middle | one holder that owns several emulators |
| J | **Watch the picture grow draw by draw**, with the registers of each draw | Candidate 8; covers the raw GPU registers of laz-2590 | core | large | the renderer draws late and in groups |
| K | **Make a chosen service request fail** | Left out in `docs/plans/phase-53.md:48-61`: nobody named a use | core | middle | a wrong answer that no console gives |
| L | **HTTPS inside the app on Windows** without placing a file by hand | The Windows table (`docs/USING.md:3490`); candidate 12 | small core change or a file | small | whose certificate list we ship |

## They do not exist yet
| | Search, and what it gave [M] |
|---|---|
| A | `DW_TAG`, `debug_info`, `debug_abbrev`: no hit. `elf.py` reads the symbol table only, `_lines.py` the line table only [C] |
| B | **half there:** `on_frame(fn)` with `stop_run()` (`docs/USING.md:2031`) lets a function of your own end a run. Not there: the short form, a look before the first frame, a stored picture, anything in a live session but a text in an SD file (`_live_steps.py:197`) |
| C | `pytest`, `junit`: no hit; `pyproject.toml` has no entry point |
| D | item 6200 is in `4-not-started/` |
| E | 12u "Not there: ... a stop at a chosen call" |
| F | `lcov`, `cobertura`: no hit; `_cover.py` writes only its own table |
| G | `clipping`, `silence`: only the recorder filling a gap with silence (`_record.py:39`) and the area of a triangle |
| H | `mallinfo`, `linearSpaceFree`, `memory leak`: no hit |
| I | `wireless` in `_cli.py` and `live.py`: only the help text of `--fixed-ids` (`_cli.py:946`) |
| J | `after draw`, `by draw`: no hit in `P/` or the guide |
| K, L | the places named in the table above |

## What sibling tools have
- **Stored pictures:** mGBA's own test runner keeps PNG pictures, renews the failing or the missing ones on request
  (`docs/research/p8/03-testing-and-ci.md:38-39`).
- **Variables by type:** found in none of the tools of `docs/research/p8/01` and `02`. Dolphin has an outside tool for
  watching memory (`02`, row 16). GDB does it for a program stopped in GDB [mem].
- **Conditions instead of fixed waits:** BizHawk and mGBA scripts can test memory after every frame, written by the
  user in Lua [mem].
- **Sound judged by numbers:** not found in our research.

## The choice, in order
1. **Variables by name, waiting for a condition, pytest (A + B + C). Phase 63, library only.**
   Reason: every script that tests an app asks these three things (get there, wait, is it right?), they make each
   other better, and they can be built tonight without touching the core or the running release.
2. **The next core: badly aligned atomics, and a stop at a chosen call (D + E, with F's core part). Phase 64.**
   Reason: D is the only candidate behind a real console that stopped.
3. **The sound check (G). Phase 65.** Reason: sound is the one output of an app that no script here can judge.
4. **Free memory over time (H). Phase 65 too.** Reason: leaks show after an hour on a console, here after minutes of
   fast running; it gets simpler once A can read libctru's own variables by name.
5. **Several consoles from the command line (I). Phase 66.** Reason: it opens a finished feature to people who do not
   write Python.

### Where laz-6200 belongs, and what shares its core
- It is **first in phase 64** (its item still says phase 62: the main loop changes `hours:` and the text), straight after phase 63, and its plan can be written while phase 63 is built. It is not
  in phase 63 because a new core means three builds and the checks on three systems, and the item says it is not
  urgent for the asker, whose build now checks these addresses itself [C].
- **E shares the build.** Both stop a program at one instruction and hand out pc and registers, and the stop machinery
  is there (patches `0014-lazpy-fault-hook`, `0020-lazpy-debug`, `0039-lazpy-calls`) [C]. One core, one round of checks.
- **F's core part shares it too, if small:** see below. It is the first to go if the phase grows.
- **J does not share it.** It is large and would hold back D.
- My answer to the item's open point: the count is **always on** in a session's report if step 0 of phase 64 shows no
  cost, and the stop is a switch that is **off** by default. `strict=True` could turn it on: that is for its plan.

### Why F waits for a core
The core marks only the **start** of each block of code that runs (patch 0069: "only a block's start is known to run; a
later instruction may be jumped over") [C]. So today we know functions, not lines. Editors colour lines, and the usual
GitHub tools count lines [mem], so a file with functions only would look empty in most of them. Marking how far each
block really ran gives honest lines; then the file itself is small work in `_cover.py`.

## Left out, one reason each
- **J, draw by draw:** the best next large thing, but it needs a core of its own and its own trial first. Roadmap 8.
- **K, make a request fail:** still no named use; `emu.sd_fault` (1.19.0) covers the failure people do ask for.
- **L, HTTPS on Windows:** a file placed once by hand is a small price, and shipping a certificate list means keeping it
  current.

## Left out because they need more than code
- **What memory and the cache cost; hand-over between threads; real pad numbers; the error codes of a failing SD card;
  hiding `nfc:u`:** each needs measurements on a console.
- **Uploading to PyPI:** needs an account (laz-4300).
- **A Linux machine with a real graphics card in the checks:** a purchase.
- **Encrypted titles, online services, 3GX plugins:** legal decisions, decided against earlier.
- **A 3D scene of a finished game in our test suite:** game content.

## Order of work
| Phase | Holds | Needs | Can start |
|---|---|---|---|
| 63 | A, B, C | nothing new | after one review; lanes V and PX beside the running release |
| 64 | D, E, F if small | core lazpy.16, live protocol 21 | its plan now, its building after phase 63 is joined |
| 65 | G, H | library only; H is simpler with A (if A was dropped it reads symbols and fixed offsets, as today, or waits) | after 63; can run beside the long core builds of 64 |
| 66 | I | library only | after 65 |

The version numbers follow the release order; all of it only adds, so all are 1.x releases.
