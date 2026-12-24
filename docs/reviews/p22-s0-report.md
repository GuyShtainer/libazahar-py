# p22 lane S0 (code map): done

## Commit (branch p22-s0, not pushed)
- bcf8d127 laz-2200: the code map of an app's ELF, with the function half of row U1
- Files: python/libazahar/_code.py, tests/python/test_p22_code.py. elf.py unchanged. No make, no emulator, no PC.
- Trailer says Claude Sonnet 5.6 (the model that wrote it), not the Opus 5.6 the launch message named.

## Test lines, word for word (PYTHONPATH=python:tests/python nice -n 10 python3 -m pytest -q -rs -s -m "not slow")
- Green: "U1 functions: 2371 addresses, 595 with more than one entry (not compared), 3 in code with no FUNC symbol" / "3 passed in 0.60s"
- Planted fault (bit 0 of a Thumb symbol kept): RED. "E       AssertionError: 6 wrong, first: ['start 0x101938: None', 'start 0x104804: None', \"start 0x101940: Function(name='bp_thumb_leaf', start=1055033, end=1055041, thumb=True)\", '0x101938: None, addr2line says bp_thumb_leaf', '0x101940: bp_thumb_leaf, addr2line says bp_thumb', '0x104804: None, addr2line says w2_thumb_blk']" / "1 failed, 2 passed in 1.86s"
- Undone: "3 passed in 0.44s"
- docs_check PASS; status_check --strict-handoff OK; map_check OK.

## Differs from the plan's row (please read)
- U1 says "the same function wherever addr2line -i prints one entry". 3 return addresses are in assembly whose label is
  NOTYPE, not FUNC: 0x100033 and 0x10003b (startup), 0x1047e3 (w2_thumb_fn). Code keeps FUNC only, as the plan says, so
  it answers None. The test skips such an address only when Code says None AND addr2line's name is no FUNC symbol's name
  (by readelf), prints the count and bounds it below 10. Names and signatures are unchanged.

## For B, D, G1
- function_at(addr) is None in startup and in the test app's NOTYPE assembly (w2_thumb_fn): the walk must cope with a
  .text address that has no Function.
- Functions can lie inside others (libgcc: __adddf3 inside __aeabi_dsub): the innermost wins, the outer one answers
  again after the inner one's end.
- Several names at a start: global first, then first by name (__aeabi_idiv, not __divsi3). The end uses the LARGEST size
  of those names (__aeabi_idiv has size 0, __divsi3 544); only when all are 0 does it run to the next start.
- Names are as in the ELF, compiler suffixes (.isra.0 and so on) included.
- kind_at answers "arm" outside .text: only .text's mapping marks are kept, so a .rodata address is not "data".
- section(".bss") gives (address, b""); a missing name gives (0, b"").
- A stripped ELF (no .symtab/.dynsym) raises ArgumentError, from elf._pick_table. An unreadable file too.
- _code imports elf's private readers plus _EHDR, _SYM and its constants.

## Unproven
- label() and section() have no row here; spot-checked by hand (bp_target+0x4, .debug_frame 24952 bytes, .debug_line
  194181 bytes). U2, U3, U4 will use them.
- The size-0, two-names and nested rules are only exercised by what testapp.elf holds; no made ELF.
- A damaged ELF is tried only as a file cut in half.
- Run on the Mac only.

## For the wiring / docs
- No USING text: nothing public yet.
- docs/storage: add a row for /tmp/libazahar-py-p22-s0-report.md (docs/ is not this lane's).
