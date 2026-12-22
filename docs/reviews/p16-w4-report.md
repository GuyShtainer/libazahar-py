# laz-1600 lane w4: the four fake-core C tests on Windows and Linux

**Verdict: PASS** on W1, W2, W3, M1 and L1. Linux is unproven (nothing compiled or run there). No change under host/.
Not pushed, not merged.

## Commits (branch p16-w4, on 8b79136)
- 6434ab9 tests: fake_compat.h (new, test-only), the four tests take FAKE_EXT and a temp place, and print a check count
- bedae0f Makefile: Windows part builds and runs all four; Linux part adds guestbind, netbind, netrun
- 83f320a fake_compat.h: our mkdtemp goes under its own name

## Found on the way
- First PC run, W1 rc 2: the PC's mingw-w64 (gcc 16.2.0) declares mkdtemp itself, so the header's own one did not
  compile. Fixed in 83f320a; the whole script (W1 to W3) was run again and the lines below are from the second run.

## Changed beyond the steps
- The four programs printed only "N failed". The gate compares counts, so they now print "N checks, M failed".
  On main they print no count; main's test-host prints 309651, the same as the lane on the Mac.
- (void)write(...) became a checked write in savedrain and netbind: Ubuntu's gcc can warn about an unused write
  result even with (void), which -Werror would turn into a failed Linux build (from knowledge of gcc, not tried).
- Mac Makefile lines: only tests/hostfake/fake_compat.h added as a prerequisite of the four test rules.
- win64 is unchanged. The Windows fake cores use -Wl,--export-all-symbols; fakecore_*.c are unchanged.

## Skipped or dropped checks
None in the four programs: Windows counts equal the Mac's (7, 63, 65, 80). The test-host difference is explained under W1.

## Open
1. Linux: unproven until the CI container builds it (make -n only).
2. Windows CI (test-windows.yml, an older MSYS2 with update: false) has not run this; the PC is the only Windows proof.
3. Trailer: the three commits say "Claude Opus 5.6" as the task asked, but this lane ran on Claude Sonnet 5.6.
4. docs/storage/in-use.tsv has rows for runs/p16/w4 and the worktree, none for this report file.
5. Runners and item text were not edited (docs/ left to the main loop).

PC: folder D:\lazpy\p16\w4 deleted, pc.lock free. Logs: <MAIN>/runs/p16/w4/ (gate.txt and pc-*.log).

## Gate lines, word for word (runs/p16/w4/gate.txt)

```
p16-w4 gate, head 83f320a, 2026-12-22 23:06

W1 (PC, MINGW64, gcc 16.2.0): make && make test-version && make test-host
W1 rc 0
W1 warning lines: 0
test-host: 308441 checks, 0 failed
test-savedrain: 7 checks, 0 failed
test-guestbind: 63 checks, 0 failed
test-netbind: 65 checks, 0 failed
test-netrun: 80 checks, 0 failed
W1 counts: the four new programs equal the Mac's. test-host 308441 vs 309651 on the Mac (1210, not this lane's code):
  1204 = tests/host/test_sha256.c's CommonCrypto comparison, macOS only (301 lengths x 4)
  5 = tests/host/test_sdcopy.c: Mac plain-copy checks (15) for Windows hard-link checks (10)
  1 = the symlink case: 2 checks on the Mac, 1 on Windows (it ran: no SKIP line)

W2 (PC, planted faults in the PC copy only)
test-guestbind: rc 1, RED
FAIL 3 of 5 exports bind to -1 (last error: )
test-guestbind: 63 checks, 1 failed
test-guestbind: 63 checks, 1 failed
test-guestbind: host/guestdev.c restored
test-netbind: rc 1, RED
FAIL 3 of 4 exports bind to -1 (last error: )
test-netbind: 65 checks, 1 failed
test-netbind: 65 checks, 1 failed
test-netbind: host/net.c restored
test-netrun: rc 1, RED
FAIL three frames, two packets each (last error: )
FAIL each packet with its frame, in order (last error: )
FAIL each packet with its frame, in order (last error: )
test-netrun: 80 checks, 6 failed
test-netrun: host/net.c restored
test-savedrain: rc 1, RED
FAIL a raw save drains once (retro_serialize_size called exactly once)
FAIL k is the vblanks the one drain moved, and the frame counter follows it
test-savedrain: 7 checks, 2 failed
test-savedrain: 7 checks, 2 failed
test-savedrain: host/state.c restored
after the faults, test-host rc 0
test-host: 308441 checks, 0 failed
test-savedrain: 7 checks, 0 failed
test-guestbind: 63 checks, 0 failed
test-netbind: 65 checks, 0 failed
test-netrun: 80 checks, 0 failed
tmp entries after the faults: 0

W3 (PC)
tmp entries after run 1: 0
W3 second run rc 0
test-host: 308441 checks, 0 failed
test-savedrain: 7 checks, 0 failed
test-guestbind: 63 checks, 0 failed
test-netbind: 65 checks, 0 failed
test-netrun: 80 checks, 0 failed
tmp entries after run 2: 0
control (TMP at a missing folder) rc 1: FAIL cannot make a temp app file
make clean rc 0
files left that the build added: 0
lock released 23:05:33

M1 (Mac)
make && make test-host rc 0
test-host: 309651 checks, 0 failed
test-savedrain: 7 checks, 0 failed
test-guestbind: 63 checks, 0 failed
test-netbind: 65 checks, 0 failed
test-netrun: 80 checks, 0 failed
check_darwin_make rc 0: check_darwin_make: same as v1.5.0
make check rc 0

L1: make -n -B HOST_OS=Linux test-host rc 0; programs run:
build/test-host
build/test-savedrain
build/test-guestbind
build/test-netbind
build/test-netrun
lines naming .dylib: 0
Linux is unproven: nothing was compiled or run on Linux.
```
