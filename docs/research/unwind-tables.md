# laz-1900 phase 19: which functions have unwind entries (2026-12-24)

[M] = measured (command output or disassembly read), [I] = inferred. Nothing was run on an emulator.

## Answer
- **Our own C and C++ code:** `.debug_frame` is enough [M]. The exception is hand-written `__asm__` blocks in our C files with no
  `.cfi` lines: `bp_thumb`, `bp_thumb_leaf` (testapp/source/hooks.c) and `w2_thumb_blk` (w2.c).
- **The whole call stack: no.** newlib's C code and libstdc++ have no `.debug_frame` entry [M]. `.ARM.exidx` does not fix this: newlib
  has none, and most libstdc++ entries are `cantunwind` [M].
- **libctru svc stubs have an entry that is wrong** (no rules, although they push) [M].
- So the pass line of the phase 19 row ("every C function has an entry") **fails for newlib**, but its "else" branch (read `.ARM.exidx`)
  would buy little: 29 of 228 entry-less functions in the exceptions build, all C++ runtime [M]. [I] Better use of the effort in phase 22:
  a fallback that reads the function's prologue (`push`/`vpush`/`sub sp` before pc) to find the CFA and saved lr. It would cover both
  newlib and the svc stubs. `lr` alone is wrong for most entry-less functions, because they store lr on the stack (counts below).

## Counts [M]
FUNC symbols = unique addresses of FUNC symbols in executable sections (`.text` only). "With entry" = a live FDE contains the entry address.

| ELF | FUNC | FDEs in file | live FDEs | FDEs at address 0 | with entry | without | of those, store lr on the stack | .ARM.exidx | .ARM.extab | .debug_frame |
|---|---|---|---|---|---|---|---|---|---|---|
| testapp | 562 | 853 | 435 | 418 | 437 | 125 | 103 | 0 (no section) | 0 | 24952 |
| testapp-tone | 376 | 693 | 241 | 452 | 240 | 136 | 113 | 0 | 0 | 19200 |
| cxx, -fno-exceptions | 478 | 630 | 257 | 373 | 256 | 222 | 170 | 472 | 236 | 17372 |
| cxx, -fexceptions | 487 | 633 | 260 | 373 | 259 | 228 | 175 | 536 | 324 | 17452 |

Code bytes of the entry-less functions (by symbol size): 54556, 60672, 63340, 63756. For testapp that is about 40 % of `.text` (135180).

With / without entry, by origin:

| origin | testapp | tone | cxx noexc | cxx exc |
|---|---|---|---|---|
| our code | 63 / 3 | 2 / 0 | 5 / 0 | 8 / 0 |
| libctru + citro, C | 330 / 0 | 207 / 0 | 186 / 0 | 186 / 0 |
| libctru + citro, asm | 31 / 0 | 27 / 0 | 27 / 0 | 27 / 0 |
| newlib, libgcc, libsysbase, C | 1 / 114 | 1 / 128 | 35 / 120 | 35 / 122 |
| newlib, libgcc, asm | 12 / 4 | 3 / 4 | 3 / 20 | 3 / 20 |
| libstdc++ | - | - | 0 / 78 | 0 / 82 |
| toolchain startup (crti, crtbegin) | 0 / 4 | 0 / 4 | 0 / 4 | 0 / 4 |

**How origin and kind were decided** (analyze.py): the linker map gives the object file for each address; the archive name gives the origin.
Kind: the member is extracted with `ar p`; it is C/C++ if a FILE symbol ends in `.c/.cpp/.cc` or it has `.comment`, else assembly.
newlib ships without debug info and without `.comment`, so `.comment` alone was wrong there. [I] "C" for newlib therefore includes C files
that are mostly inline asm (strlen).

Exidx by function, cxx exc, entry-less only: newlib/libgcc C+asm 122 cantunwind + 20 before the table; libstdc++ 53 cantunwind,
17 inline, 12 extab; startup 4 with none. In exc, our functions are covered by `.debug_frame` 8/8; their exidx is extab/inline for
`main`, `try_it`, `guarded`, `may_throw`, `total`, and cantunwind for the three `Square` methods.

## Things a Python reader must handle

### CIE and file facts [M]
- 81 CIEs (testapp), 51, 50, 50: one per object, not one shared. Follow each FDE's CIE pointer.
- All: version 1, augmentation `""`, return address register 14, data alignment -4. Code alignment is **2** (compiler objects) or
  **1** (2 CIEs per ELF, assembler objects). Read it per CIE.
- Every CIE's initial instructions are one `DW_CFA_def_cfa` (r13, 0).
- **About half of the FDEs (49-65 %) start at address 0** (functions removed by `--gc-sections`). Skip FDEs outside `.text`.
- Empty FDEs exist (no instructions at all).
- The ELF keeps `.rel.debug_frame` (and other `.rel.*`); the values are already linked, so do not apply them again [I].
- No `.eh_frame` content (size 0).

### CFA opcodes, all FDEs including the dead ones [M]
| opcode | testapp | tone | cxx noexc | cxx exc |
|---|---|---|---|---|
| advance_loc | 1456 | 1039 | 958 | 965 |
| advance_loc1 | 113 | 75 | 74 | 74 |
| advance_loc2 | 8 | 3 | 2 | 2 |
| def_cfa | 2 | 2 | 2 | 2 |
| def_cfa_offset | 1334 | 981 | 888 | 894 |
| offset | 1909 | 1446 | 1279 | 1283 |
| offset_extended | 38 | 16 | 0 | 0 |
| restore | 428 | 323 | 254 | 254 |
| restore_extended | 42 | 16 | 0 | 0 |
| remember_state | 222 | 118 | 128 | 129 |
| restore_state | 222 | 118 | 128 | 129 |
| nop | 724 | 597 | 524 | 527 |

Not seen: def_cfa_register, any expression, any `_sf` form, set_loc, advance_loc4, same_value, undefined, register.
- `def_cfa` in an FDE appears only in `archive_rename` (libctru, a variable-size stack): CFA becomes **r11**+4, later r13+32. So the
  walker must carry r4-r11 from frame to frame, not only sp and lr.
- `offset_extended` / `restore_extended` name registers 80-93 (old VFP S-register numbers, s16-s29). They can be ignored but must be parsed.
- `restore_state` follows the usual early-return pattern; it restores the CFA rule too (seen in app_init's table).
- Thumb: 3 Thumb functions in testapp (all ours); clear bit 0 before lookup.
- One function with a partial range: `strcmp` FUNC is at 0x1007a8, its FDE starts at 0x1007bc (the first 20 bytes move no stack).

## Faulty entries: libctru svc stubs [M]
These have an FDE with no rules although they push before `svc`: svcControlMemory, svcQueryMemory, svcCreateThread,
svcGetThreadPriority, svcCreateEvent, svcCreateMemoryBlock, svcCreateAddressArbiter, svcWaitSynchronizationN, svcDuplicateHandle,
svcConnectToPort, svcGetResourceLimit (11 in testapp, 9 in the others).
Example `svcWaitSynchronizationN`: `push {r5}; push {r4}; ...; svc 0x25`. At the `svc` the true CFA is sp+8, the table says sp+0.
[I] lr is still right (the svc does not change the user lr), so frame 1's pc is right and **frame 2 onward can be garbage**. A thread
blocked in this call is a common thing to look at. svcSleepThread, svcWaitSynchronization and svcSendSyncRequest push nothing and are fine.
The search only finds entries with **no** rules; an entry with some rules that is incomplete (inline asm that pushes) would not be found.

## Check of 5 functions of testapp.elf (unwind5.out) [M, by reading; not run]
`ra` = saved lr. Each table matches the prologue and epilogue.

| function | why | address checked | rule in table | disassembly |
|---|---|---|---|---|
| bp_loop | leaf | 0x101a1c | CFA r13+0, ra in lr | no push, no sp write, `bx lr` |
| app_init | biggest frame | 0x101fac | r13+1480, ra at c-4 | push 5 regs (20) + sub 1456 + sub 4 = 1480; lr is the highest pushed |
| hooks_frame | big frame | 0x101d00 | r13+552, c-4 | push 5 (20) + sub 532 |
| main | 9 registers | 0x1025b4 | r13+312, c-4 | push 9 (36) + sub 276 |
| C2D_Init | libctru/citro | 0x1049ac | r13+552, c-4 | push 3 (12) + sub 540 |

## The C++ app
`cxxapp/noexc/` and `cxxapp/exc/`: the devkitPro application template Makefile, same `main.cpp` (virtual call, std::vector,
throw/catch behind `#ifdef __cpp_exceptions`). noexc is the template's `-g -O2 -fno-rtti -fno-exceptions`; exc differs in one flag
(`-fexceptions`, still `-fno-rtti`). Both built without warnings; devkitARM gcc 16.1.0. The default flags do **not** allow throw/catch,
so the noexc build has none. Surprise: noexc still has a filled `.ARM.exidx` and the whole libstdc++ unwinder, because std::vector's
length check pulls in `__throw_length_error` [I for the cause].

## Limits
- `build/testapp.elf` is dated 2026-12-17 (tone: 2026-12-22); it was not rebuilt, so it may lag the sources.
- Static reading only. No stack was walked on a running app.
- Roadmap 3.4 says "853 entries": that counts dead FDEs; 435 are live [M].

## Commands
From the repo root; `B=/opt/devkitpro/devkitARM/bin/arm-none-eabi-`.
```
df -h /System/Volumes/Data                              # 121 GB free before, 122 GB after
${B}readelf -SW <elf>                                   # sections
${B}readelf -sW <elf>                                   # FUNC symbols
${B}readelf --debug-dump=frames <elf>                   # CIEs, FDEs, opcodes
${B}readelf --debug-dump=frames-interp build/testapp.elf
${B}objdump -d --no-show-raw-insn [--disassemble=NAME] <elf>
${B}nm -S / nm -n <elf>
${B}ar p <lib.a> <member.o> ; ${B}readelf -SW / -sW <member.o>
grep -n -i "exidx\|extab\|debug_frame" /opt/devkitpro/devkitARM/arm-none-eabi/lib/3dsx.ld
# build of each C++ variant, in runs/p19/elf/cxxapp/<noexc|exc>
export DEVKITPRO=/opt/devkitpro DEVKITARM=/opt/devkitpro/devkitARM PATH=/opt/devkitpro/devkitARM/bin:/opt/devkitpro/tools/bin:$PATH
cp /opt/devkitpro/examples/3ds/templates/application/Makefile Makefile
sed -i '' 's/-fno-rtti -fno-exceptions -std=gnu++11/-fno-rtti -fexceptions -std=gnu++11/' ../exc/Makefile
make V=1 > make.log 2>&1
# analysis
python3 -I runs/p19/elf/analyze.py > runs/p19/elf/analyze.out     # all counts and lists
python3 -I runs/p19/elf/probe.py                                  # svc stubs, frame sizes, special rules
bash runs/p19/elf/unwind5.sh > runs/p19/elf/unwind5.out           # the 5 functions
```

## Entry-less functions, full list
In `analyze.out` (grouped) and `*.functions.json` (per function: address, size, object, origin, fde, saves_lr, exidx).
