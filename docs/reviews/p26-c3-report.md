# p26 lane C3 report: textures, depth, stems in live sessions

## Built (branch p26-c2, not pushed)
- `live textures NAME [FILE]`, `live depth NAME [FILE]`, `live stems NAME DIR [--frames N]`; `session.textures()`, `.depth()`, `.stems()`; `live status NAME`.
- Protocol 9 text names the three ops. `_DRAIN`, `_SPAN` and the drain caveat of `_live_recipe.py` know `stems`.
- fakeemu: texture watch, a two-row texture list, physical reads, a stand-in for stems.

## Tests (word for word)
- test_p26_live_verbs.py, first run after the change: "21 passed in 24.69s"
- the five named files (test_live_recipe, test_live_cli, test_p16_live, test_run_replay_flags, test_p26_live_verbs): "79 passed in 110.89s (0:01:50)"
- after wrapping two long lines, test_p26_live_verbs.py + test_live_recipe.py: "42 passed in 54.45s"
- tools/docs_check.py: exit 0; tools/status_check.py --strict-handoff: "status_check: OK: 148 status files, 786 ledger rows each claimed once, entry file and page current"

## Planted fault (textures answers while not watched: the holder switches the watch on itself)
- RED: "E       AssertionError: {'ok': True, 'exit_code': 0, 'op': 'textures', 'session': 't', ...}" / "E       assert (0 == 2)" / "1 failed, 20 deselected in 1.23s"
- restored: "1 passed, 20 deselected in 1.09s"

## Choices beyond the plan
- `live status NAME` added: `live list` does not show the values of now.
- The watch-off refusal is made from the core's own refusal (a StateError with "not watched"), not from a flag in the holder, so it stays right after `back`, loads and resets. The text carries the session's name.
- Empty list and "no depth target": the library's text, exit 13; the session lives.
- `stems` with `--rewind`: exit 13, with the reason; nothing is written.
- `stems` writes its drain line also when a pass fails after the state save. A HostError (a file that cannot be written) is exit 13 and the session lives, as for `record`.
- After `stems` the reply says `stale: true` and the log offsets move past the passes' lines. No shot is taken: the picture on screen is from the last pass.
- Default files: `shots/textures-NNNN-fFFFFFF.png` and `shots/depth-NNNN-fFFFFFF.png`. `stems` is kept in `last.json`, as `save-state` is.
- `depth` gives `smallest` and `largest` over all values, 0 included.

## Findings
- Read from `_stems.py` `_check`, not run: it does not refuse armed breakpoints or watchpoints, which a session can have (`live break add`). A pass would likely stop at one and give short or wrong files. Lane S's file and the plan's error list; for main to decide.

## Stays unproven (fake emulator only)
- Real textures, depth values and voice files through a session; the core's refusal text while not watched (read in host/controls.c, the fake copies it); the frames a real raw save drains and the frame count after the passes.
- No test: empty list after a load, a failing pass (drain line, HostError), `stems` while recording or with a freeze.
- The `stems` words in `_SPAN` are not exercised: `back` needs `--rewind`, where `stems` is refused.

## Notes for lane V (live rows)
- Order: `set NAME textures=on`, `do` at least one frame, then `textures` / `depth`. After `load-state --no-show`, `reset` or `stems`, run a frame first.
- `textures` reply: `path`, `drawn` [{number, size [w,h], format, address, uses, box [x,y,w,h]}], `skipped` [{size, format, address, uses, reason}], `dropped`.
- `depth` reply: `path`, `size`, `bits`, `smallest`, `largest`.
- `stems` reply: `folder`, `mix`, `files` {voice id as text: path}, `frames`, `rate`, `rest`, `clipped`, `frame_total`, `stale`.
- Check on a real core that the recipe's drain line matches the frame count after `stems`.

## Text for the user guide (2b and the viewer sections)
- `live textures NAME [FILE]`: save the frame's textures as one PNG. `live depth NAME [FILE]`: the frame's depth target as a grey PNG. Both need `live set NAME textures=on` and then a frame. Without FILE the PNG goes beside the shots. The pictures belong to the app's author.
- `live stems NAME DIR [--frames N]` (default 600): `mix.wav` and one `voice-NN.wav` per voice heard. The app is back at the same moment afterwards, plus the few frames a state save drains; the recipe marks them, like `save-state`. Not in a session started with `--rewind`, not while a recording runs.
- `live status NAME`: frame, protocol, stop, and the small controls as they are now.
- Python: `session.textures(path=None)`, `session.depth(path=None)`, `session.stems(folder, frames=600)`; each returns the reply.
