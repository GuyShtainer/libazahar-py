# laz-2000: the build lanes of phase 20 (S0, L1 to L6, LV)
Standing rules: `docs/map/rules.md` (read it first). Commands: `docs/map/runners.md`. Python: read `~/.claude/python-golden-rules.md` before you write any.
**The plan is `docs/plans/phase-20.md` (Rev 2); its text wins over this page.** Read sections 1 and 2 in full, your steps in 3, your line in 4, your rows in 5. Item: laz-2000.

**All lanes**
- `MAIN` = the main checkout, read-only for you except your folder `MAIN/runs/p20/<lane>/`. Your worktree is `.claude/worktrees/p20-<lane>`, branch `p20-<lane>`, made from `p20` (S0 works in `.claude/worktrees/p20` on `p20` itself).
  It exists, with `vendor` and `dl` linked. Touch only the files of your line in section 4. Commit there per step, exact paths, identity and trailer by rule 4. Never commit on main, never push, start no agents.
- The interface in section 2 is final. If the code makes it impossible, or contradicts an anchor, stop and report; do not change a signature.
- Host and core, when a test needs them: `LAZ_HOST=MAIN/runs/p19/mac/v1.6.0/libazahar-py-host-1.6.0-macos-arm64/libazhost.dylib` and
  `MAIN/runs/p19/mac/v1.6.0/azahar_lazpy_libretro-2126.2-lazpy.5-macos-arm64/azahar_lazpy_libretro.dylib`; test apps are in `MAIN/build/`. Set `PYTHONPATH=$PWD/python:$PWD/tests/python`, `nice -n 10`.
- **Guy's rule for tests (2026-12-24): each one is necessary, the set is minimal, and it starts from the quickest state.** Build your rows of section 5, no others. Run them, plus the old **fast** tests that name a file you
  touched (`-m "not slow"`, only those files). Never the whole suite: it runs once, on merged `p20`.
- Only L1 (V1) and LV boot an emulator: `sh tools/maclock.sh wait p20-<lane>` first, `trap 'sh tools/maclock.sh release p20-<lane>' EXIT` only after it returned 0, one emulator at a time.
- Each planted fault of your steps: seen RED in its row, undone, the row green again. Quote both lines. A planted fault never stays in a commit.
- The Mac is loaded: a test run may take minutes. Give the command `timeout: 600000` and wait for it in the foreground. Do not hand back, or end your turn, while a run of yours is still going.
- No local path, game name or other project's name in a tracked file or commit message. Delete work folders and copied SD folders when done; keep logs.
- `python3 -I tools/docs_check.py` and `python3 -I tools/status_check.py --strict-handoff` before the last commit. New docs text is not yours: put the sentences USING needs in your report.
- Report: `/tmp/libazahar-py-p20-<lane>-report.md` (commits, test lines word for word, each planted fault RED or SURVIVED, what stays unproven, text for the docs). Reply in about 15 lines.

**S0 (shared base).** The S0 paragraph of section 3 and all of section 2 except `run` and `audio_count`. First, before you edit anything, write down the request that today's `Emulator.run` sends for row U5 (every argument set) and
keep it as test data: `git diff v1.6.0 -- python/libazahar/emulator.py python/libazahar/_client.py` must show that the run path is unchanged since v1.6.0; if not, take it from the tag. The methods that import late raise `ImportError`
until their lane lands: that is fine, and no stub modules for them. U5 and the fast tests that name `emulator`, `_client`, `wireless` or `live` must pass. Everybody waits for this step: no extras.

**L1 (splitter).** Steps 1.1 to 1.7, rows U1 to U4 and V1. The hardest lane: take the steps in order and commit each. If V1 shows a difference in a field, do not loosen the comparison: report the field and both values and stop.

**L2 (recording).** Steps 2.1 to 2.3, rows U6 to U9. The default of `every` waits for a measurement: put it in one constant, `DEFAULT_EVERY = 1`. ffmpeg on this Mac: find it on `PATH`; download nothing. U7 also runs on the PC (below).

**L3 (freeze and keys).** Steps 3.1 and 3.2, row U10.

**L4 (profile and thumbnail).** Steps 4.1 to 4.3, row U11. `emulator.py` is shared with L1: stay inside the functions named in your line.

**What S0 left for you** (all lanes): `docs/reviews/p20-s0-report.md` and the notes at the end of item laz-2000 (a guest exit calls `self.close()` inside `_run_reply`; `_split._stop_request` is "" while a part loop runs and None otherwise).
`build` is linked too, so the test apps are there; never run `make` through that link.

**L5 (doctor), and laz-1902.** Lane D is in `p20` now. L5 also owns `live.py`: fix laz-1902 there first (`docs/status/lazpy/1-in-progress/1902-live-call-can-hang.md`: a client with no time limit must notice that its session's process died and
end with exit code 13; one unit test with the fake holder, red without the fix; do not change the wait of a live, busy session). Then step 5.1, row U12. Starts only when phase 19's lane D is in `p20`. The proof is on the PC (below).

**L6 (callbacks).** Step 6.1, row U13.

**LV (live rows).** Step 7.1, rows V2, V3 and V4, once L1, L2, L3, L4 and L6 are merged. The Mac only; the main session runs the PC gate. V4 needs a load under 10 and no other timing job: if the Mac is busier, hand V2 and V3 back
and say that V4 was not run.

**The PC (L2 and L5 only; no emulator boot).** `MAIN/runs/p8/bin/pc <dir> <step> <script>` ships a folder by tar and runs the script in MSYS2 bash; never inline bash through PowerShell. Model with the shared lock, the room check and the
guard: `MAIN/runs/p19/pc/` (read `report.md`, "Next agent"). Work only under `D:/lazpy/p8/p20/<lane>` and delete it when done. The shared lock `D:/lazpy/p8/pc.lock` is held by one job at a time: wait for it, never remove another job's.
Never touch `D:/lazpy/tools`, the PC's shared install, WSL or another project's programs; no restart. PC off or lock busy for over 20 minutes: hand back with the Mac results and say that the PC part is open.
