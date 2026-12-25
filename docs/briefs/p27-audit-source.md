# Brief: source audit of 1.8.0 (laz-2700, plan step 5)

Read-only. No build, no test, no emulator, no push, no network write. Work in the main checkout on `main`; the audited
commit is the HEAD you find there: write its full id in the report. Never open the key headers under `dl/azahar-src/`,
NAND backups, key files or private game folders. Print no core bytes, no private word and no needle list.

## Question
May this commit go public on the branch `release-1.8.0`, and later as the tag v1.8.0? Verdict SHIPPABLE or NOT
SHIPPABLE, findings as BLOCKER, RISK-ACCEPT or NOTE, each with file:line and the exact change.

## Range
`v1.7.0..HEAD`: the files and every commit in between (messages, identities, blobs that were added and removed again).
What v1.7.0 already published was audited in `runs/reviews/release-legal-audit-v1.7.0.md`; do not repeat it.

## Read first
1. `docs/plans/phase-27.md` section 7 (what is new for the audit), then section 4.
2. `docs/research/legal-phase-23-26.md` sections 4 and 6 (the legal consult the features were built on).
3. `~/.claude/ip-publishing-policy.md`.

## Check
1. `core/patches/0026` to the last: licence and copyright lines of our own files, dated change notices in changed Azahar
   files, nothing copied from another project without credit. The texture decoder says that it is written from Azahar's
   source and is never called "clean room".
2. `python/`, `host/`, `testapp*/`, `tests/`, `tools/`, `examples/`: no ROM, key, certificate, system file, title id of a
   commercial game, cheat code list, or picture or sound that is not from our own test apps.
3. Texts (README, STATUS, `docs/USING.md` sections 2a, 2b, 12a, 12o to 12t, 14a, `docs/release-notes/v1.8.0.md`): no
   claim beyond its evidence, "what the app is told" and not console behaviour, no affiliation, no word that invites
   piracy, textures "from your own app". The notes hold `[figure: step N]` gaps on purpose; they are filled before the tag.
4. History of the range: only the no-reply identity, no personal mail address, no private path, name or game title in
   messages or blobs, no name of another session. 986afbdd must not be an ancestor of HEAD.
5. `git ls-files`: nothing that the publishing rules keep out.

## Report
Write `runs/p27/audit-source.md` (that folder is ignored by git). First lines: date, HEAD, verdict and counts. Answer in
at most 15 lines: verdict, HEAD, findings one line each, the path.
