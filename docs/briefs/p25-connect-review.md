# laz-2510: as-built and notice review of core patch 0041, the repeated connect (read-only)

Standing rules: `docs/map/rules.md`. Read `docs/status/lazpy/1-in-progress/2510-windows-repeated-connect.md`, the report `docs/reviews/p25-connect-report.md`, and on branch `p26` (worktree `.claude/worktrees/p26`, tip 45254201)
`core/patches/0041-lazpy-connect.patch`, `testapp-connect/`, `tests/python/test_p25_connect_live.py`, the Makefile and `core/README.md` rows, and the Network lines of `docs/release-notes/v1.8.0.md`.
The patched source to read around it: `.claude/worktrees/core-180/dl/azahar-src/build-src/azahar-unified-source-2126.2/src/core/hle/service/soc/` (without 0041 yet). Never open the key headers under `dl/azahar-src`.
Read only: change nothing but your report; no build, no emulator, nothing on the PC, no agents. `gzip`-style small checks and plain host sockets (Python, 127.0.0.1) are fine.

Ask: is this safe to put into the release core that is built right after your verdict? A finding that needs a patch change is cheap now and costs a new core and all its gates later. In particular:
1. **Behaviour.** Every way through `SOC_U::Connect`: blocking sockets, UDP connect, a socket made non-blocking after the first call, a connect after a failed one (a new attempt on the same socket), close while pending, a second thread on the same socket,
   a state saved or loaded while pending. Does the mark ever stay set when it must not, or eat an SO_ERROR that the app reads itself through getsockopt or poll? Does reading SO_ERROR first change anything for an app that already did it right?
2. **Hosts.** Winsock, macOS and Linux: is each claimed answer right by its documentation? Linux was never run: reason from connect(2) and socket(7) and say what is inference. Threads: is the lambda's capture of the holder safe in the async part?
3. **The two open edges in the report** (a refusal between the read and `::connect`; WSAEALREADY from Winsock itself): fix now, or leave and say so? Give the exact lines if fix.
4. **The test**: can each row pass on the broken core? Is the closed port row free of a race? Does it skip or fail, with a clear reason, where the app is not built (GitHub's live jobs, `tools/clone_check.sh` with its allowed skips)? Where must it be listed: `docs/plans/phase-27.md` lines 12, 50, 131,
   `runs/p27/clone-mac.sh`, the workflows? Name only places where it proves something new.
5. **Legal look**, the same checks as `docs/reviews/p25-patches-legal.md`: a truthful dated change notice in each changed file, our own code, no keys, no title id, the app's own files under our headers, no compared-with-a-console claim that was not measured.
6. **Texts**: do README row, notes and comments promise exactly what was measured?

Write `docs/reviews/p25-connect-review.md` (main checkout, uncommitted): BLOCKER / SHOULD / NIT, each with file:line and the exact change; then one line "core may be built: yes/no". Reply in about 12 lines: that verdict, one line per finding.
