# laz-909: fix9's new live tests on the PC dev DLL (no lane branch; PC lane D:\lazpy\p9\904\, main HEAD at dispatch)

Standing rules: `docs/map/rules.md` (read it first). Commands: `docs/map/runners.md` (Windows PC section; the helper
`runs/p8/bin/pc <dir> <step> <script>` ships a folder by tar over ssh and runs its script in MSYS2 `bash -l`).
Item: `docs/status/lazpy/1-in-progress/909-merge-the-lanes-review-freeze-the-core-b.md`. Review it answers:
`docs/reviews/p9-as-built.md` (S1, S4: their PC half). Previous PC lane report: `/tmp/libazahar-py-host9pc-report.md`.
Read-only on the Mac: edit and commit nothing in the repo. Machines: PC only, one job at a time under the PC lock
D:/lazpy/p8/pc.lock; never inline bash through PowerShell. Never kill another session's processes.

## Steps
1. Bring the PC lane D:\lazpy\p9\904\ to main HEAD (ship the tree as part B did; keep its `.venv` and `cenv.sh`);
   `make && make test-host` there (expect "308016 checks, 0 failed").
2. Run, with `LAZ_REQUIRE_EMULATOR=1`, `LAZ_CORE=D:\lazpy\p9\908\build-dev-r3\azahar_lazpy_dev.dll` and
   `LAZ_CORE_OLD` = the v1.3.0 lazpy.2 DLL part B used: `tests/python/test_state_cores_live.py`,
   `tests/python/test_exact_inputs_live.py`, `tests/python/test_fault_live.py`, and
   `tests/python/test_release_fixture.py` (the old-state fixture). Full output to D:\lazpy\p9\904\pcfix.log.
3. Note: this DLL predates fix9's patch comment edits and 0014's deinit reset (N3); a failure that only N3 explains
   is reported as such, not fixed. The attested CI DLL repeats this in 909b.

## Hand-back
Full report to `/tmp/libazahar-py-pcfix-report.md`: the pytest summary line word for word, each test file's result,
any failure with its first error line. Reply in about 10 lines: verdict, the lines, findings, the report path.
