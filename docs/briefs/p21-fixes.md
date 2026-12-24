# laz-2100: the fix round of rewind, and `main` brought into `p21`

Worktree `.claude/worktrees/p21`, branch `p21`. The findings are in `docs/reviews/p21-asbuilt-review.md` (on `main`): every one is accepted, with the changes it proposes. No emulator, no build of the core, no PC: the main session runs the live rows afterwards.

1. **Merge `main` into `p21` first** (`--no-ff`, with `-m`). Six conflicts, S3 names them; the three Python ones keep both sides. Rewind's guide section becomes **12n** in every place S3 lists. Release notes: `main`'s text wins; put rewind's paragraph at `<!-- phase 21: rewind paragraph -->`, in the voice of that page, `Rewind` among the new names, and one line in "Tested". The word "key" for a button is not allowed there (`tools/release_check.py`, notes wording).
2. **S1**: `_settle(...)` as the review says, called in the `finally` before `_split.changed` and `_reapply_debug`; the error after it. Host rows for both ways it was seen.
3. **S2**: the refusal in `_gdb.py` (`GdbServer.__init__`; the second place in `serve` is one line, keep it), and the other way round if a server is open when rewind is attached. One host row, no port opened. Say it in both guide sections.
4. **S5**: the frame in the text of the error, and the sentence in docstring and guide. **S6**: the four corrections; for the start of the list, a read-only property `recorded_from` (the frame the first entry of `recorded_inputs()` belongs to; None when the list is empty), in the guide's API list and `test_api.py` if names are listed there.
5. **S4**: the two host rows the review tried (the parametrised table, and exact frames with `nfc_place`), with the `k=2` save for drained frames. No further rows.
6. **Nits**: N1, N2, N4 (say it), N5, N6, N7, N10 in code or docstring; N3, N8 one line each in the guide; N9 only if it is a changed constant.
7. V1d: remove its own memory compare, keep `reset()`, `run(5)`, `back(5) == 131`.
8. The guide says the cost is not measured and that `every=600, keep=20` are a first choice (S7). `tools/rewind_cost.py`: a point saved inside the last loop must not count in its column.

**Proof:** the host files of rewind, gdb and the api test, once each; for S1 and S2 one planted fault each, seen red, put back. For S4 plant four of the review's survivors (reset break, `nfc_place`, `exact_inputs`, drained frames) and give the red lines.
**Hand back:** `/tmp/libazahar-py-p21-fix-report.md`: what changed per finding, check lines, what the live rows must show, anything you did differently.
