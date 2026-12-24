# p27 T1: staging with a Mac host zip built here
Branch p27-t1, commits (newest first):
- a1428e14 release: a Mac host zip built here can be staged with a new core
- 9b46f90a release_check self-test: the carry case takes a revision that is not the release's

## Done
- tools/mkrelease.sh: inherit mode takes --host-mac-local only with --host-artifact-mac (usage otherwise); usage text, head comment; SOURCE.md commit-map list starts with docs/commit-map-g24.tsv.
- tools/release_check.py: source_md_v14_findings(text, names, notes); both-way rule "has no attestation" (SOURCE.md) <=> "macOS host zip has no attestation" (notes, norm_ws); g24 in the NOTE; 3 new self-test cases (1 green, 2 red).
- Outside the section: carry self-test case (e) was already RED on the unchanged base ("FAIL carry: (e) LAZPY_REV=6 goes RED (got [])", "87 of 88 cases passed"; RELEASE_REV is "6"). It now uses RELEASE_REV+1. Own commit.

## Proof
- Green: "release_check self-test: 91 of 91 cases passed" (rc 0).
- Planted fault (short "has no attestation" looked for in the notes): RED, "FAIL 9 source (the notes speak only of the macOS core) goes RED", "90 of 91 cases passed" (rc 1). Undone: 91 of 91.
- sh -n tools/mkrelease.sh: rc 0. shellcheck -s sh: 15 lines of findings before and after, identical (none new).
- --host-mac-local without --host-artifact-mac: the usage text, rc 2.
- Both folders empty (LAZ_INHERIT_BASE=file://<empty>, so no network either way): "mkrelease: missing input build-core/azahar_lazpy_libretro.dylib", rc 1.
- docs_check.py rc 0 (it does not complain about the missing commit-map-g24.tsv); status_check.py --strict-handoff rc 0.

## Unproven / for main
- No staging was run: that SOURCE.md carries the "it has no attestation" sentence in inherit mode rests on the unchanged host_source_md.
- docs/commit-map-g24.tsv does not exist yet (phase 24's rewrite makes it); the text names it already.
- The SOURCE.md inside a locally built host zip must not say "GitHub-hosted runner" (plan section 3); not checked by these tools.
- The commit-map line changes SOURCE.md text in plain and inherit mode, as the section asks. Carry mode unchanged.
- Main: docs/storage/in-use.tsv needs a row for this report, /tmp/libazahar-py-p27-t1-report.md (rule 10); no other new file under runs/ or /tmp. No status or map change.
