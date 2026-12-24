# laz-2600: fixes of the p26 as-built review (branch p26-fix, on 636e0da4)

All findings fixed. Imports checked: pytest in the worktree loads its own python/libazahar.

| Id | Commit | Change | Test | Red before | Green after |
|---|---|---|---|---|---|
| B1 | f27dfad2 | `_settings.check(now=True)` reads a freeze's range before anything is applied; `_set` catches GuestMemoryError (exit 2) | test_b1_* | `assert (13 == 2)`, end reason crashed | verbs + settings: 46 passed |
| S1 | 87829e88 | a carried freeze adds a header caveat | test_s1_* | `assert False` (no caveat) | verbs: 23 passed |
| S2 | a11a68df | a HostError in a `do` with a film on and a live emulator: film dropped, frames counted, exit 13 (`_film_failed`); new fake stop `host_error` | test_s2_* | `KeyError: 'frames'` (session ended) | verbs: 24 passed |
| S3 | 553ad5d1 | stems not refused: one comment (drain line, else `stems ran at frame N, no drain frames`) and one SD caveat per segment | test_s3_* (drain 0) | the comment line is absent | verbs: 25 passed |
| S4 | e566ba71 | `_paths.write_whole` (temporary name, os.replace), used by write_wav and the PNG writer | test_s4_* | `('mix.wav', b'RIFF') != ('mix.wav', b'older')` | stems + textures + verbs: 52 passed |
| N1 | a0e56374 | `--flag=value` when the value starts with `-` | test_n1_* | `'--username=-Ash' in [...]` fails | verbs + recipe: 49 passed |
| N2 | a0e56374 | the recipe is split at newlines only | test_n2_* | exit 13, `invalid literal for int()` | same run |
| N3 | c09e6dd6 | one sentence in USING 2b | none (docs) | - | docs_check passes |
| N4 | cd6b30f2 | mute is one `voice_mask` request | two existing rows updated | `(7,'voice_mask',(0,)) != (..,(9,))` | verbs + settings: 51 passed |
| N5 | cd6b30f2 | `LiveSession.set` joins a tuple or list; empty is `none` | test_u7_set passes a tuple | `a number 0..23 is needed, not '(0'` | same run |
| item 7 | c09e6dd6 | test_v3_film sums the film's frame delays and compares with frames_recorded (60) | live file not run; the function passed on a made animated PNG | - | - |

Final run: 201 passed (p26 verbs, settings, stems, textures, live recipe, session, cli, wav blocks, p20 record).
tools/docs_check.py rc 0, 8 PASS, 0 FAIL. status_check --strict-handoff OK, map_check OK.
Not run: real core, PC, full suite.

Left / to know:
- `run --set` does not read a freeze's range at boot: a later frame may have it mapped. Only `live set` checks it first.
- S2: with --rewind, a point that drains after the last part of the failed run would be counted as run frames (untested).
- Commit trailer is Claude Sonnet 5.6 (the model that wrote them), not the Opus line in the brief.
- Not done here: the storage-map row for this report file, the hours row, the item file.
- The worktree has the two ignored links vendor and dl to the main checkout.
