# laz-2300: legal consult for phases 23 and 26 (read-only, opus, ip-legal)
Read `docs/map/rules.md`, `docs/plans/roadmap-2.md` (the entries of phases 23 and 26, sections 2 to 7 where they name patches, `mods=`, `.cia`, saves, textures), `docs/reviews/release-ip-legal.md`, `docs/research/cxi-boot.md`,
and `STATUS.md`'s known limits. The repo is public, GPLv3, a headless host for a 3DS emulator core, for people who test their own homebrew. We hold no console keys, never decrypt and never help with keys.
Then answer, for a public repo and its releases, with sources (law, licence text, case, or a platform's own policy), what is settled and what is only likely:
1. **Game patching:** applying a user's own IPS or BPS file to the user's own app at boot, and replacing files of its read-only file system (`mods=`). Is the feature fine? What may examples, help and error texts say and not say?
2. **Unencrypted homebrew `.cia`:** unpacking its first program in Python. Must we refuse an encrypted one, and in what words, so that the text neither names a way round nor invites one? May our code read ticket or title-metadata
   fields to tell that a file is encrypted? Does unpacking an unencrypted file raise anything under anti-circumvention rules?
3. **Title saves** outside the SD folder: showing a user where their app's save lies.
4. **Texture viewer and dump (phase 26):** pictures of the textures an app used in a frame, Azahar's own texture dump and custom textures. Our sample pictures come only from our own test app: is that enough?
5. **File formats and code:** may we write an IPS, BPS and CIA reader from public descriptions; which sources are safe to read and which are not (licences of the usual tools)?
6. The name of each feature in public text: which words to avoid.
Sort the outcome: **build as planned / build with this change / leave out / Guy must decide** (the last only when the owner truly has to choose; give a recommendation).
Write it to `docs/research/legal-phase-23-26.md` (main checkout, uncommitted, at most 150 lines, date and sources with links; say that it is research, not a lawyer's advice). No key bytes, no offsets of protected data, no game named as an example, no local paths, no
other project's name. Change nothing else, in this repo or another. In searches, never name this project or its owner. No agents.
Reply in about 15 lines: the sorted outcome, one line each, and what is uncertain.
