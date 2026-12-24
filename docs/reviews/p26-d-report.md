# Lane D (phase 26): decoder, depth, sheet. Done, committed, not pushed.

Branch p26-d (from a9d95c22):
- 13c6a252 _textures.py
- 355ff13f _sheet.py, tests/python/test_p26_textures.py

## Tests (python3 -m pytest -q tests/python/test_p26_textures.py)
.....................                                                    [100%]
21 passed in 0.80s
Python 3.9.6 (/usr/bin/python3, no pytest there): 3.9.6 21 cases passed (stand-in runner, no pytest for this interpreter)
docs_check: all PASS; status_check --strict-handoff OK; map_check OK.

## Planted faults (all RED, all undone and green; full lines in runs/p26/d/faults.txt, script faults.sh)
== ETC1 halves swapped (planted)
FAILED tests/python/test_p26_textures.py::test_u1_etc1 - assert [(47, 115, 25...
FAILED tests/python/test_p26_textures.py::test_u1_etc1a4 - assert [(47, 115, ...
2 failed, 13 passed, 6 deselected in 0.64s
== ETC1 halves swapped (undone)
15 passed, 6 deselected in 0.52s
== I4 nibbles swapped (planted)
FAILED tests/python/test_p26_textures.py::test_u1_nibble_formats[I4] - assert...
FAILED tests/python/test_p26_textures.py::test_u1_nibble_formats[A4] - assert...
2 failed, 13 passed, 6 deselected in 0.57s
== I4 nibbles swapped (undone)
15 passed, 6 deselected in 0.49s
== D24 high byte first (planted)
FAILED tests/python/test_p26_textures.py::test_u3_depth_values[D24] - Asserti...
FAILED tests/python/test_p26_textures.py::test_u3_depth_values[D24S8] - Asser...
2 failed, 2 passed, 17 deselected in 0.47s
== D24 high byte first (undone)
4 passed, 17 deselected in 0.41s
== a skipped texture stops the sheet (planted)
FAILED tests/python/test_p26_textures.py::test_u2_a_bad_texture_does_not_stop_the_sheet
1 failed, 1 passed, 19 deselected in 0.51s
== a skipped texture stops the sheet (undone)
2 passed, 19 deselected in 0.28s

## Times, one 256x256 picture of random bytes (runs/p26/d/extra.txt), Mac loaded
3.14: RGBA8 1 ms, RGB565 144 ms first (builds the table) then 7 ms, ETC1 107-124 ms
3.9:  RGBA8 2 ms, RGB565 144 ms first then 47 ms, ETC1 200-250 ms

## For step 9 (main): what the thin calls need
- picture of a Texture/Target: n = _textures.size_of(w, h, stride, format, kind); rgba = _textures.decode(read(address, n), ...);
  a target 240 wide: _textures.upright(240, h, rgba, 4) and Picture(h, 240, ...); else Picture(w, h, rgba).
- sheet: _sheet.draw(textures, emu.gpu.read, path, limit=, alpha=, dropped=).
- depth: _textures.depth_values(...) -> upright(w, h, values, 4) when w == 240 (turn=None) ->
  _sheet.DepthImage(width, height, _textures.bits_of(format), values).
- NOT in lane D (no brief line asked for it): the choice of the depth target (most uses, first when equal), the
  "no depth target was used in the last frame that drew" error, and the turn= argument. They are step 9's.
- _sheet._fields(row) is the one place with phase 25's field names. Phase 25's lane G was not there to read: check that
  its format names are RGBA8 RGB8 RGB5A1 RGB565 RGBA4 IA8 RG8 I8 A8 IA4 I4 A4 ETC1 ETC1A4 / D16 D24 D24S8, that
  kind and face are numbers (0..4, 0..6), and that read raises ValueError (or ArgumentError/GuestMemoryError) for bad
  memory: only those are turned into a skipped row, any other error ends the sheet.

## Choices I made where the plan says nothing
- Sheet number (label #N and drawn[i][0]) is the row's index in the list given, from 0.
- limit counts textures drawn; unreadable or unknown ones do not use it up, nor the budget.
- A depth target or shadow texture as a picture is grey = top 8 bits of the depth.
- Stride must be a multiple of 8 and at least the width (else ArgumentError).
- Font: the brief's letters plus '/', which the reduction label "1/2" needs.
- DepthImage.save: dark grey is 64; one single non-zero value is white.

## Unproven
- Nothing was compared with Azahar or an emulator: layout is from the source and hand sums only (V1 is the judge).
- The upright turn's direction is the plan's [I] (V1 target).
- No test row (looked at once by runs/p26/d/extra.py, run from the worktree): reduction of a side over 512, cube-face
  label, alpha=True, DepthImage.save greys, Picture.save, colour-target kind 3, ETC1 with a second differential base
  outside 0..31 (follows Azahar's u8 cast, hardware undefined). The font was looked at once as a picture.
- PC not touched; whole suite not run.

## Text for the docs
- "The pictures are of memory at the end of the frame. An app may have overwritten a texture or cleared a target after
  using it. The pictures belong to the app's author. Save them from your own app."
- Sheet: textures in order of first use, numbered from 0; label: number, size, format, address, uses, cube face,
  1/2-1/8 when shown smaller; drawn opaque unless alpha=True; at most limit textures and 4,194,304 texels, the rest
  listed in skipped with the reason. After a load or reset the list is empty until frames have run (the list is one
  frame behind).
- Depth: 0 is black, smallest to largest other value dark grey to white, larger is brighter.
- docs/map: add _textures.py, _sheet.py if the map lists modules (map_check passes as is).
