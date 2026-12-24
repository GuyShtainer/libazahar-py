# p24 lane T1 (laz-2400): staging and checking a carried-over release

Verdict: built and passing. Branch p24-t1, not pushed.

## Commits
- f15fc597 tools/mkrelease.sh: carry mode (`carry_release`, `--host-mac-local`, `host_source_md` shared with win_release)
- 85fe0782 tools/release_check.py: carry mode, 13 new self-test cases, new WIN_PIECES speed sentence
- bc08cc77 .github/workflows/host-bin.yml: attest-win needs [build-win], attest-mac needs [build-mac]

## Test lines
- before: `release_check self-test: 73 of 73 cases passed`
- after:  `release_check self-test: 86 of 86 cases passed`
- `sh -n tools/mkrelease.sh` clean. shellcheck: info notes only (SC2012, SC2016, SC2086), the kinds the file already had.
- host-bin.yml parses (ruby YAML); each job reads only outputs of a job it needs.
- docs_check all PASS, status_check --strict-handoff OK.

## Faults (self-test cases, each on its own reason)
(a) sums byte (and the "not run" line is then no PASS), (b) core zip byte, (c) missing + extra file, (d) build archive v1.7.0,
(e) LAZPY_REV=6, (f) test app tag v1.7.0, (g) "new in this release", (h) changed file under core/, (i) host zip missing,
(j) "no attestation" not in notes: all RED. None survived.

## Step 5: offline dry run (clone of main 64bcba3e, which already has lane D's first half)
mkrelease rc 0, 14 files. release_check without --pre-push, rc 1, every FAIL:
    FAIL 1c host zips: ...windows-x64.zip: host/ or the Makefile changed between the build commit c97d5047b5e9 and HEAD: build the host again
    FAIL 1c host zips: ...macos-arm64.zip: (the same)
    FAIL 11 pins: fetch.sh REL_TAG is v1.6.0, expected v1.7.0
    FAIL 11 pins: fetch.sh REL_TAG_PREV is v1.0.0, expected v1.6.0
    FAIL 16 windows: STATUS.md lacks 'No Windows speed figures except the cost of pictures.'
SKIP: 7 private and 12 repo (LAZ_PRIVATE_NEEDLES unset), 13 history-bytes (dl not linked on purpose).
All other rows PASS. Notes and README raise no wording FAIL (lane D is on main); STATUS.md is D's second half.
With --pre-push the three SKIPs turn into FAILs, plus `15 pre-push: git status is not clean` (only my vendor symlink).

Two FAILs seen on the first try, caused by how the clone was made, gone on the second:
- `12 repo: a ref other than refs/heads or refs/tags` (a plain clone has refs/remotes; `git remote remove origin` cures it)
- `16 macos: minos 27.3` (plain `make`; `MACOSX_DEPLOYMENT_TARGET=15.0 make` cures it)
pre.sh of step 8 needs both, as runs/p17/pre.sh already has, and the tag v1.6.0 in its bundle.

Also run once by hand (no test file): `--host-mac-local` stages and writes the "has no attestation" sentence for the Mac zip;
usage (rc 2) for --win-artifact in carry mode, one host folder only, and --host-mac-local with v1.0.0.

## For main
- With --host-mac-local, the Mac host zip's own SOURCE.md is written by the workflow's steps and says "on a GitHub-hosted
  runner": whoever builds it here must change that sentence.
- --no-runtime-source is refused in carry mode (the ten files are fixed).
- STATUS.md must get the sentence "No Windows speed figures except the cost of pictures." (lane D part 2).
- in-use.tsv: nothing to add. MAIN/runs/p24/t1 was made and deleted in this lane.

## Unproven
- A real run against the live v1.6.0 page; real 1.7.0 host zips; the pin and commit rows passing.
- mkrelease's refusals for a changed source or a wrong download were not exercised.
- host-bin.yml has not run on GitHub.
- Plain and --inherit v1.0.0 modes: only the self-test; no staging run in either. win_release's host sections now go through
  host_source_md (same text by reading, not by a run).
- Carry mode on the PC (the macOS string checks need a Mac's nm, otool, strings).
