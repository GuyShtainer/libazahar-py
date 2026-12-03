# Phase 9 public shapes (laz-902a)

Desk only, 2026-12-03. The exact names, signatures, defaults and errors that phase 9 adds to the 1.x promise
(`docs/USING.md:8-13`). The builders (extras, host9, core9) code to this page; the main loop checks every name below
against the promise before a brief uses it. Everything is **keyword-only and additive**: nothing is removed, renamed
or reordered, and each new field has a default. Section 7 lists every point where a shape touches the promise.

Anchors are to this tree (`python/libazahar/...`, `host/...`) at a00a031.

## 1. E4: where the ELF comes in, and the reader

**One choice: `Emulator(elf=...)`.** The ELF is named once, when the Emulator is made; `watch` entries and the
`memory` calls then accept a symbol name wherever they take an address today. The other two options lose:
- a `symbols=` mapping on every `run`/`memory` call repeats the same table on each call, and `Memory` has no place
  to take it (`memory.read(addr, length)` is positional, `memory.py:73`);
- a `(name, words)` watch entry still needs a table from somewhere, so it is not a source, only a use; it is the
  use this design adopts.
`elf=` also passes through `Pool(n, app, root, **emulator_kwargs)` unchanged, maps one-to-one to the CLI's `--elf`,
and matches what all three users do (one ELF per app).

### 1a. `libazahar.elf` (new submodule, stdlib only, not in `__all__`, like `libazahar.images`)

```python
def symbols(path: Union[str, Path]) -> Dict[str, Symbol]
@dataclass(frozen=True)
class Symbol:
    name: str
    addr: int      # st_value; for a FUNC with bit 0 set (Thumb) the bit is cleared here
    size: int      # st_size, bytes (0 when the ELF gives none)
    kind: str      # "func", "object" or "other" (STT_NOTYPE)
    thumb: bool    # True only for a FUNC whose st_value had bit 0 set
def resolve(table: Mapping[str, Symbol], spec: Union[int, str]) -> int
```
- Accepts ELF32, little-endian, `e_machine == 40` (ARM), any `e_type`. Reads `.symtab` (else `.dynsym`). Keeps
  defined symbols (`st_shndx != 0`) of type FUNC, OBJECT or NOTYPE with a non-empty name; drops section, file and
  ARM mapping symbols (`$a`, `$t`, `$d` and their `$x.n` forms).
- Duplicate names: a GLOBAL or WEAK definition wins over LOCAL ones; a name defined only as several LOCALs at
  different addresses is **left out** (ambiguous; `resolve` then says "unknown or ambiguous symbol").
- `resolve(table, spec)`: an `int` is returned as is (range-checked 0..0xFFFFFFFF); a `str` is `NAME` or
  `NAME+OFFSET` (OFFSET decimal or `0x` hex, 0..0xFFFFFFFF) and returns `addr + OFFSET`. A `str` that parses as a
  number (`"0x1F000000"`, `"4096"`) is an address, not a name; a name never starts with a digit.
- Errors: every malformed input is `ArgumentError` with the path and the reason ("not an ELF file", "not ELF32
  little-endian ARM", "no symbol table", "truncated at byte N", "unknown or ambiguous symbol NAME"); an unreadable
  path is `ArgumentError` too ("cannot read PATH: <strerror>"), so the CLI maps it to exit 2. The reader never
  executes or imports anything; bounds are checked before every slice (the file is untrusted input).

### 1b. `Emulator` and `Memory`

```python
Emulator(app, workdir, *, sd_seed=None, state=None, core=None, options=None, timeout=30.0,
         boot_timeout=300.0, fresh_sd=False, elf=None)
Emulator.symbols -> Mapping[str, Symbol]     # read-only; empty when no ELF
```
- `elf`: a path, or `None`. With `None` and an `app` whose suffix is `.elf` (any case), the app itself is read
  (Azahar boots an `.elf` directly, `_cli.py:354`); an `.elf` app with no symbol table then gives an empty table,
  not an error. An explicit `elf=` that cannot be read or parsed raises `ArgumentError` **before** the worker
  starts (no slot taken, no folder made).
- `watch=` entries become `(addr_or_name, words)`: `addr_or_name` is an `int` or a `str` for `resolve`. Names
  resolve in the parent before the batch; an unknown name is `ArgumentError` naming the entry (the current
  "must be an (addr, words) pair of integers" check, `emulator.py:445-447`, widens to accept a `str` first item).
- `Memory.read/write/u8..u64/s8..s64/write_u8..write_u64/raw_read/raw_write` accept `addr: Union[int, str]` the
  same way (`memory.py:58` range check runs on the resolved int). `Memory` gets the table from its Emulator; a
  name with no ELF is `ArgumentError("symbol NAME: no ELF given (Emulator(elf=...))")`.
- `RunResult.watch` rows are unchanged (`WatchRow`, `results.py:24`); they carry no names.

## 2. E5: `images.stats`

```python
def stats(picture: Union[str, Path, bytes, bytearray, memoryview, "ndarray"]) -> ImageStats
@dataclass(frozen=True)
class ImageStats:
    width: int
    height: int
    colours: int        # distinct RGB values (alpha ignored)
    mean_luma: float    # mean of 0.299 R + 0.587 G + 0.114 B over all pixels, 0.0..255.0
    digest: str         # SHA-256 hex of the RGBA bytes, rows top to bottom
```
- **Works with no numpy.** A `str`/`Path` is a PNG the host wrote, decoded by a new stdlib `_decode_png` split out of
  `_read_png` (`images.py:71`; same accepted layout: IHDR, one IDAT, IEND, 8-bit RGBA, filter 0 on every row; any
  other PNG or a bad CRC is `ArgumentError`). `_read_png` keeps its numpy return and calls `_decode_png` (m2).
- `bytes`/`bytearray`/`memoryview` is one screen as `screens()` gives it without numpy: 400×240×4 (top) or 320×240×4
  (bottom) bytes; any other length is `ArgumentError("a screen is 384000 or 307200 bytes, got N")`.
- An `(H, W, 4)` uint8 array is accepted when numpy is present (checked by duck type: `.shape`, `.dtype`); any other
  shape or dtype is `ArgumentError`. No numpy is imported for the other two forms.
- `digest` is of one picture, so it is **not** equal to `images.digest((top, bottom))` (two screens); USING says so.
- Name: `ImageStats`, not `Stats` (`Stats` is taken, `results.py:70`, and `Emulator.stats()` returns it). It lives
  in `libazahar.images` next to `CompareResult` and is not in `__all__`.
- `images.__all__` becomes `["digest", "compare", "CompareResult", "stats", "ImageStats"]`.

## 3. E6: `python -m libazahar run`

```
python -m libazahar run APP --frames N [...existing...] [--elf PATH] [--watch NAME_OR_ADDR:WORDS ...] [--watch-every N]
```
- `--elf PATH`: the symbol source, as `Emulator(elf=...)`; default: APP itself when it ends in `.elf`.
- `--watch SPEC`, repeatable, at most 32 (`AZH_MAX_WATCH`). SPEC is `TARGET:WORDS`, split at the **last** `:`.
  TARGET is `0x` hex or decimal (an address), or `NAME[+OFFSET]` (section 1a). WORDS is decimal 1..256
  (`AZH_WATCH_MAX_WORDS`).
- `--watch-every N` (1..100000, default 1). **Not in the plan**; needed because rows must fit the 4 MiB area
  (`AZH_WATCH_AREA_BYTES`) and a long `--frames` with one row per frame is refused by the host. Open for the main
  loop to accept or drop (section 8).
- All of it is checked in `_check_batch` before the working folder is made or anything boots (`USING.md:56-57`).
  Errors print `UsageError: --watch 'X': <reason>` and exit **2**: no `:`; WORDS not 1..256; more than 32; an
  address out of 0..0xFFFFFFFF; a name with no ELF (`--watch NAME needs --elf or an .elf APP`); an unknown or
  ambiguous name; an ELF that cannot be read or parsed (`--elf` errors also exit 2).
- Output, plain: after the summary line, the batch's **last** row only, one line:
  `watch frame=F status=S <TARGET>=<hex words> ...` (TARGET as typed). JSON: a new top-level key `watch`, present
  only when `--watch` was given: a list of `{"frame": F, "status": S, "data": ["<hex>", ...]}` (one hex string per
  entry, little-endian bytes as read). It is filled on success **and** after a guest exit (exit 10, where `result`
  stays `null`), which is how E3's exit row reaches CLI users. On an error it is `null`.
- `--watch` needs our core; on the stock core the run fails with `NeedsLazpyCore` (exit 13, the existing mapping
  of "any other library error", `_cli.py:125`).

## 4. X1 and X2: exact inputs and the C-stick

```python
Emulator.run(frames, *, ..., audio=False, exact_inputs=False, stop_on_fault=False) -> RunResult
Emulator.run_until(file, text, max_frames, *, ..., audio=False, exact_inputs=False, stop_on_fault=False)
Emulator.set_input(buttons=None, touch=None, circle=None, cstick=None)
@dataclass(frozen=True)
class CStick:          # libazahar.inputs, in __all__
    x: int             # -32767..32767, right positive
    y: int             # -32767..32767, up positive (as Circle)
```
- `exact_inputs: bool`: for this batch every guest read of HID or IR_RST (buttons, ZL/ZR, circle pad, C-stick,
  touch) between VBlank N and VBlank N+1 sees input record N, whatever the read time and the guest's IR_RST period
  (902b states the rule). Off again after the batch. A non-bool is `ArgumentError` (`True`/`False` only, like
  `audio`). On the stock core, or on our core before `lazpy.3`: `NeedsLazpyCore` before the batch is sent.
- `CStick(x, y)` is an `inputs` item like `Circle` and a `set_input(cstick=...)` value; range and type errors as
  `Circle` (`inputs.py:111`, `ArgumentError`). Works on **both** cores (the host answers libretro analog index 1,
  which both cores bind to the C-stick unless `citra_analog_function` is the touchscreen pointer). Caveat for USING:
  the stock core's default `c_stick_and_touchscreen` also moves its touch pointer with the right stick; our
  profile sets `c_stick` (`host/options-default.txt:29`).
- `run_frame()` takes no keywords and keeps stock timing.

## 5. E1: `stop_on_fault`, `RunResult.fault`, `MemoryFault`

```python
@dataclass(frozen=True)
class MemoryFault:     # libazahar.results, in __all__
    addr: int          # the guest virtual address of the access
    pc: int            # approximate: the JIT block's PC when the access ran, not the faulting instruction's
    kind: str          # "load" or "store"
    size: int          # access width in bytes: 1, 2, 4 or 8
    frame: int         # frames since boot of the frame that made the access (WatchRow.frame's numbering)
    count: int         # unmapped CPU loads and stores seen in the batch up to the stop (>= 1)
RunResult(..., audio_rate=0, fault=None)   # fault: Optional[MemoryFault], new last field
```
- `stop_on_fault=True`: the first unmapped CPU load or store ends the batch at the end of that frame;
  `stopped_by == "fault"` (a new value; USING already says callers must accept unknown ones) and `result.fault` is
  the **first** access. The access itself behaves as stock (a load returns 0, a store is dropped). With `False`
  (default) nothing is recorded and `fault` is `None`. Code fetches from unmapped pages and HLE block copies are not
  counted (902b section 4).
- Our core `lazpy.3` only; else `NeedsLazpyCore` before the batch. Not a `GuestError` and not an exception: the
  Emulator stays open and usable.

## 6. Errors

No new error class. `NeedsLazpyCore` (`errors.py`, exported, `AZH_E_NEEDS_LAZPY_CORE = -9`) is raised, with the
existing evidence fields, by `exact_inputs=True`, `stop_on_fault=True` and `watch=` (as today) on the stock core,
and by the first two on a `lazpy.1`/`lazpy.2` core ("needs our core lazpy.3 or later (core: <name> <version>)").
`ArgumentError` covers every shape error above. `GuestMemoryError` is unchanged.

## 7. The promise check (`docs/USING.md:8-13`): conflicts and near-conflicts

| # | Point | Status | Proposal |
|---|---|---|---|
| C1 | E5's result type: the plan says "its result type"; the obvious name `Stats` is taken (`results.py:70`, `__all__`, `Emulator.stats()`) | conflict avoided | `ImageStats`; the function `images.stats` shares a word with `Emulator.stats()` but not a namespace |
| C2 | `libazahar.images` and the new `libazahar.elf` are outside `__all__`; the promise names only `__all__`, yet USING section 20 documents `images` | unclear | USING states that the names listed under `libazahar.images` and `libazahar.elf` in section 20 are promised from 1.4.0 |
| C3 | `NeedsLazpyCore` is already public (since `threads()`); the plan lists it as a core-side name | no conflict | reuse; new raise sites only |
| C4 | CLI `--json` after a guest exit: `result` is filled with `stopped_by` `guest_exited` and `saved` is `null` (shipped behaviour, pinned by `test_guest_exit_is_code_10`; USING 2a said `null` by mistake and is fixed). E3 for CLI users needs the exit row | none | keep `result` as shipped; add the new key `watch` (adding a key is compatible) |
| C5 | Input-script format (section 4a) is 7 fields; the C-stick has none | open | 1.4.0 leaves the script at 7 fields (C-stick from Python only); a later minor may accept 9 |
| C6 | `azh_set_input(const int32_t rec[AZH_INPUT_INTS])` and `azh_run`'s records: `AZH_INPUT_INTS` grows 7 to 9 | allowed ("struct layouts may grow, C callers rebuild") | HOST-API.md says the record is 9 ints from ABI 6; azhost's script reader fills fields 7-8 with 0 |
| C7 | `RunResult` gains `fault`; `stopped_by` gains `"fault"` | compatible (new last field with a default; unknown stop values already allowed) | none |
| C8 | `watch` entry and `memory` address types widen from `int` to `int | str` | compatible (old calls unchanged) | none |
| C9 | `--watch-every` is a CLI flag the plan does not list | addition | main loop decides (section 8) |

## 8. Open points for the main loop

1. Accept `--watch-every` (section 3) or drop it and document the row limit for CLI users.
2. C2's wording in USING.
3. C5: confirm the script stays 7 fields in 1.4.0.
