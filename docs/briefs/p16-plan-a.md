# laz-1600: the phase 16 plan, part A (Opus planner): camera, NFC tags, small follow-ups, and the shared frame for part B

Read: `docs/map/rules.md`, items 1600, 1630, 1640, 1660 in `docs/status/lazpy/1-in-progress/`, `docs/reviews/p16-cam-report.md`,
`docs/reviews/p16-nfc-report.md`, `docs/reviews/p16-ip-report.md` (its conditions bind). Models to copy: `docs/plans/phase-13.md` (core
wave) and phase 12's microphone (core patch 0018, `host/mic.c`, its Python and live routes). Azahar source: `docs/briefs/p16-facts.md`.
Main checkout is READ-ONLY; write the plan to `/tmp/libazahar-py-p16-plan-a.md`. Do not build. Do not spawn agents.
Part B (local wireless, Linux, the SD fix after a restore, macOS audio) is planned by another agent later. You own the frame both share:
ONE host ABI bump (11), ONE live protocol bump (8), ONE core rebuild per platform (lazpy.5), so say which patch numbers, ABI entries and
protocol verbs part A takes and leave named slots for part B.
The plan holds:
1. What a caller writes: Python API, live verbs, CLI flags for the camera (picture file or frames, which camera, change mid-run) and NFC
   (`nfc_place`, `nfc_remove`, `make_test_tag`, wait until the guest searches). What happens on every misuse, and what a state load does.
2. First, the facts the reports left open, each as a cheap check with pass or fail: state load during a camera capture (possible crash);
   whether a .3dsx may open the camera and NFC services; the tag timer after a restore; libctru's real call names (read the headers).
   Say what changes in the plan if one fails.
3. The core patches (function-level, file:line), host, Python and live changes, docs, and the guest test app(s): the main test app's hash
   is pinned, so say whether to extend `testapp-probe` or add one.
4. Small follow-ups, each built or dropped with one reason: RAM_PER_COPY_GB (item 1510), an open frame reported in the host ABI (item 1500), the
   live CI run red on "NOT A PASS" (it is `continue-on-error` on purpose, see the header of `.github/workflows/test-windows-live.yml`).
5. The test plan: each behaviour, one line; the exact input; the tool that checks it and what a pass looks like; a planted fault that must
   go RED. Then one paragraph on size: too narrow, overkill, too edge-heavy? One input per code path. New live tests go in the CI
   allowed-skips lists in the same change.
6. Lanes: each a Sonnet brief (exact files and lines, gate command, under about 100 calls), which can run side by side (up to 12), which files
   two lanes share and who wires them, the order around the one core rebuild, hours per lane, and the merge order.
Under 450 lines, plain and exact. Hand back in about 15 lines: the shape, the open risks, any question only Guy can answer, the path.
