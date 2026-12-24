# laz-2300: fresh adversarial review of the phase 23 plan (read-only)
Standing rules: `docs/map/rules.md`. Read `docs/plans/phase-23.md` (Rev 1), its report `docs/reviews/p23-plan-report.md`, `docs/research/legal-phase-23-26.md` (binding), `docs/research/cxi-boot.md`,
`docs/plans/roadmap-2.md` sections 1 and 2 and the phase 23 entry. Then read the real code each step calls: ours, and the core's source under `dl/azahar-src/unpacked/`.
Read only: change nothing but your report, no builds, no emulator, nothing on the PC, no agents. Never open a game file, a save, a key or a NAND backup; no code from ctrtool, pyctr, ninfs, custom-install or GodMode9.
Ask: which step fails, or passes and proves nothing? In particular:
1. The main decision: Python writes a changed copy instead of using the core's mods folder (no ABI 12). Check each of its four reasons in the source. Does the core really take a `.cxi` whose sections were appended and whose hashes are stale? Is the plan's writer smaller and safer than the host call?
2. The file formats (IPS, BPS, NCCH, CIA, title metadata, ExeFS compression, RomFS hash tables): each offset, size, border and byte order against the core's source.
3. Legal: does each condition hold in the plan? Settle "a fixed-key file counts as encrypted": the plan refuses when bit 0x04 is clear and lets makerom's own plain 0x07 pass. Is a file with 0x01 and 0x04 both set plain to the core in every path? Can any encrypted form get through?
4. Untrusted input: sizes, loops, memory, paths that leave the folder, symlinks, names that differ only in case, a file changed between the check and the read.
5. Each file:line and signature against today's code and branch `p20` (now 8fb6a357 or later). Does the wiring clash with phase 20 or 22? Does anything break a 1.x promise?
6. Each pass rule: can it pass on a broken feature? Does each planted fault turn its row red? Do the helpers that make the test files share a mistake with the reader they test?
7. Size: Guy's rule is that each test is necessary, the set minimal, and each starts from the quickest state. Name every test to cut and any missing one.
8. Lanes: do two lanes touch one file? Can A, B and D really start now?
Write `docs/reviews/p23-review.md` (main checkout, leave it uncommitted): findings BLOCKER / SHOULD / NIT, each with file:line and the exact change to the plan.
Reply in about 15 lines: go, go with changes or stop; one line per finding.
