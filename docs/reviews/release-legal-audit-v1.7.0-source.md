# Release legal audit: v1.7.0, source, before the push (laz-2400)

Date 2026-12-25. Auditor: release-legal-audit agent. I am not a lawyer; unusual cases go to counsel.
Judged: `v1.6.0..29648474c993fe6bfc4b57da96d30b9dd5cdd943` (276 commits, 270 of them not yet public) and the tree there; then
the one docs-only commit after it, up to `46b9a17dfa6c61742923fe613d9dd9d1fb339969`, read in full. Read-only: no build, no test.

## Verdict: SHIPPABLE (push of main), with one gate
0 BLOCKER, 0 RISK-ACCEPT, 5 NOTE. This does not clear the release files; they get their own audit (`runs/p24/audit-assets.md`).

Gate, for the main loop because I could not run it: the key-bytes history scan (release_check check 13) at the commit being
pushed, with a line that says 0 hits. pushcheck prints it as MANUAL, not FAIL. `runs/p24/push.sh` refuses to push without it,
so push with that script only.
A commit added after 46b9a17d is not judged here; push.sh runs pushcheck on it.

## Layers
| Layer | Result |
|---|---|
| 1 Tracked files | CLEAN. No binary, ROM, save, tag, key file, screenshot or `.cia`; nothing tracked that `.gitignore` excludes |
| 2 History | CLEAN by my scan, gate open. 277/277 commits have the no-reply identity. 1098 blob versions (320 paths): 0 binary, 0 strings of 32 hex digits, 0 tokens, 0 embedded pictures. pushcheck with the 8 private words: 0 findings. Home-path and mail patterns only inside `tools/release_check.py`'s own patterns and made-up test plants |
| 3 Release surface | Source part CLEAN. `core/`, `NOTICES.md`, `LICENSE`, `docs/HOST-API.md` and `testapp/` are v1.6.0's, byte for byte. Release text has no admission wording. Files not judged |
| 4 Circumvention | CLEAN, NOTE 1. No key, cipher or decryption. Only files marked unencrypted pass; the ticket is stepped over by its length |
| 5 Docs and claims | NOTES 2, 3, 4 |
| 6 Naming, trademarks | CLEAN. Non-affiliation and trademark lines present; no online service, no money hook |
| 7 Licences | CLEAN, NOTE 5 |

## The brief's list
- **Files.** The refusal is word for word as required and stands in one place in the code; notes and USING quote it. The
  Python layer swaps the core's own text for it, and the live start checks first. `azhost run` does not (NOTE 1). STATUS has
  its `.cia` line. Code heads say "Written from public format descriptions"; the RomFS and LZSS parts that come from Azahar
  carry its notice. Test files are built in memory with a made-up title id; `testapp-files/` is our own app, no pack committed.
- **Debugger.** capstone is an optional extra, not shipped. The GDB server binds 127.0.0.1 only. `gdb-next.txt` holds no path.
- **Recording, rewind.** ffmpeg is the user's own (`ffmpeg=`, `LAZ_FFMPEG` or PATH), never fetched. Rewind points stay in
  `<workdir>/rewind`.
- **Claims against records.** 1893 passed and 34 skipped (1890 plus the 3 microphone tests, which the notes explain), 1608
  and 62, and the four picture rates equal items 1903 and 2400. What was not run is said.
- **Other projects' names.** The names that occur are all in v1.6.0's public tree already. No new one is added.

## Findings, in order
- BLOCKER: none. RISK-ACCEPT: none.
- **NOTE 1.** `host/api.c`, `boot_game`: `azhost run` and `host.log` still pass on the core's own sentence that a file "must be
  decrypted". So "never reaches a user" is not met for the C tool. v1.6.0 did the same, and nothing is decrypted. Remedy:
  swap the text there, or keep it with the core's rewording in item 2500 (planned there). It need not hold the push.
- **NOTE 2.** `docs/release-notes/v1.7.0.md` lines 44-47 and `STATUS.md` line 52 give frames a second for pictures on Windows.
  They are measured, dated and tied to one PC, but the brief says "no speed claims". Remedy: write "taking a picture on
  Windows was slow and is fixed", or let Guy keep the figures. Not a legal matter.
- **NOTE 3.** "Game patches" stands in `docs/status/README.md`, `docs/progress.html`, item 1800, six briefs, reviews and
  research files, and in the title of merge 0d1a458a. Section 6 avoids "game" for `patch=`. Remedy: "patched files" in the
  status page from the next record on. The commit title is not worth a second rewrite.
- **NOTE 4.** `docs/plans/phase-24.md` (lines 70-80) says that an old commit held a home path and a private word, and that
  `refs/backup/` keeps it. The word is not shown and that commit was never public. Remedy: never push with `--all` or
  `--mirror`; delete the backup ref once the push is confirmed.
- **NOTE 5.** `host/memtype.c` (new) and several older scripts in `tools/` have no licence line. `LICENSE` covers them.
  Remedy: one SPDX line each, at leisure.

## Not checked
- The key-bytes history scan (needs the key headers, which are off limits to me).
- pushcheck parts 5 and 6 (status check; `make check` and the fast tests).
- The release files and host zips, and whether the texts' behaviour claims hold when run.
- Other local branches and `refs/backup/` (outside the range).
