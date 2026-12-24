# p27 lane D report

Commit: 3538fdca on p27-d. File: .claude/worktrees/p27-d/docs/release-notes/v1.8.0.md. No push.

## Test lines (python3 -I, release_check imported; STATUS, README, USING, OPENSSL of p27-d)
    notes: []
    all: [('FAIL', "STATUS.md lacks 'No Windows speed figures except the cost of pictures.'"), ('FAIL', "SOURCE.md lacks 'macOS 15 or later'")]
No FAIL names the release notes. The SOURCE.md FAIL is because the test gave no SOURCE.md text. The STATUS.md FAIL is
not from this lane (see below). docs_check.py rc=0 (all PASS); status_check.py --strict-handoff "OK", rc=0.

## Planted fault: "Windows 11 and AMD and Intel GPUs are untested." taken out in memory
RED: notes: [('FAIL', "release notes lacks 'Windows 11 and AMD and Intel GPUs are untested.'")]
Green again without the plant (the first run above); the file was never changed.

## Gaps in the notes
- [figure: step 4]: macOS core and gates; v1.6.0 state on lazpy.6 (Mac); licence credit changes since 1.7.0
- [figure: step 7]: Linux; attestation of the Windows core and both host zips
- [figure: step 8]: Windows core, first PC run (twice: Tested and Windows)
- [figure: step 11]: fresh installs, Mac and PC (twice: Tested and Windows)

## For main
- p27-d's STATUS.md lacks the WIN_PIECES sentence "No Windows speed figures except the cost of pictures."; main's
  STATUS.md has it. It should arrive with the merge of 1.7.0's texts; else step 2 adds it.
- "Code writes" (USING 12a, "take effect at once", tested on the Mac) is NOT in the notes: the brief lists code writes
  among the parts that may not be promised. Plan section 10 means the cut ones; check whether 12a's is one of them.
- "States saved with 1.6.0 and 1.7.0 load" is written as the brief says; it is proven only by steps 4 and 11.
- The notes assume host-bin builds the Mac host zip. If it is built by hand, add the sentence about the missing
  attestation of that zip and drop "both host zips".
- The "Homebrew only" text keeps "keys" (crypto keys, as in v1.7.0); no button is called a key.
- The 1.7.0 tag is not in this repo, so "only gained names" was checked against the commit before ABI 12.

## Unproven
Everything behind the gaps; the upgrade and go-back commands were not run; sleeping state on 1.7.0 (said so in notes).
