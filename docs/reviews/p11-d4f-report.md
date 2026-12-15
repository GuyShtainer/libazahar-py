# p11-d4f report (main 05b43d3157, PC)
Verdict: NOT fully green. Build, test-host, layout gate pass. Full suite on PC: 1 real failure (test_live_teardown.py::test_a_stopping_holder_and_its_child_are_killed, every run, passes on Mac), plus input gaps (probe app not shipped, lazpy.2 core).
test-host: 308097 checks, 0 failed (test-savedrain runs inside it; part of make test-host).
Layout: check_layout passed; host abi 8 python abi 8 n_fields 172.
DLL: D:\lazpy\live\host\05b43d3157\libazhost.dll sha256 2a5b5bda5e83f4d05bb32483b75a364884939eddb311e0daca0d4ce80749238d
Full suite: 1 failed, 955 passed, 34 skipped, 21 errors in 1485.54s (0:24:45). RSS gates ran (no skip).
 - 19 errors = testapp-probe.3dsx/.elf missing in the repo copy (brief shipped only testapp). Rerun with the probe app shipped: files using probe_app + teardown: 1 failed, 30 passed, 2 errors (2 left = LAZ_CORE_OLD lazpy.2 core missing at build-core, not supplied).
 - Failure: test_live_teardown.py:42 `assert holder.pid in signalled and set(kids) <= set(signalled)`: signalled has only the holder; descendants() returns one extra child pid (full run: 2 extra). Failed 4/4 on PC (full + 3 alone), passes on Mac (2 passed). Not a flake. Likely Windows venv launcher/child tree vs _reap_sessions kill list. Not fixed.
 - test_k_a_source_changed...: passed in the full run; alone x3 passed (load 3%, 13%, 4%).
Leftovers: after the suite one of my processes was left (python holder for session e4 from test_d_wait_timeout_is_exit_120, pid 24336): killed by me. So "zero fake holders left" is NOT met by the suite (one real-session holder leaked; not confirmed which test). Other-tool live python processes (live\sessions\wk3a2d, live\code) untouched.
Cleanup: D:\lazpy\p8\p11-d4f holds only logs; host folder kept; lock free. Local: runs/p11/d4f (job.log, job2.log, logs/pc-full-and-kill.txt with full pytest output, up/, up2/, q/ scripts). Not added to docs/storage in-use.tsv (told to change no tracked file).
