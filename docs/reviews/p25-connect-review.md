# laz-2510: review of core patch 0041 (repeated connect), before the release core

Read at `p26` 45254201, 2026-12-25. Read only: no build, no emulator, nothing on the PC.
Measured here: plain host sockets on this Mac (127.0.0.1). Windows: Microsoft's pages. Linux: kernel source, so inference.
`P` = `core/patches/0041-lazpy-connect.patch`; `S` = the pinned `src/core/hle/service/soc/soc_u.cpp`, without 0041.

## BLOCKER

**B1. On a Mac a refused connect can still read as connected.** P:26-58. Two ways, both on plain sockets:
- *The refusal lands between the SO_ERROR read and `::connect`* (the report's first open edge). The patch's logic, repeated
  without a pause: false EISCONN in 2169 of 3000 refused connects. An emulated app is slower between calls, so its rate will
  differ (not measured). An app that repeats without a sleep can hit it.
- *A new attempt on the same socket.* After the refusal was told once, every later connect gives EISCONN with SO_ERROR 0
  (4 of 4), also when a listener is up by then. So the app sees ECONNREFUSED, then "connected". A blocking socket does the
  same: ECONNREFUSED, EISCONN, EISCONN; there the mark is never set, so 0041 does not help at all.

The fix needs no mark on a Mac: EISCONN from a socket without a peer is not a connection. `getpeername` then fails (EINVAL).
Checked in a small C++ program with the lines below: 80,000 refused connects without a pause gave ECONNREFUSED, then ECONNABORTED,
except 4 (3 of them looked at: a socket that got the target port as its own, a loopback effect, not the patch). 3000 connects to a
listener ended in EISCONN, and a connection closed by its peer stays EISCONN.

**B2. The async part writes to a holder that may be freed.** P:26 (`SocketHolder& pending_holder`), writes at P:33 and P:45-58. `Close` erases
the holder (S:1101-1126) while a second guest thread may wait in a blocking connect. That is the usual way to end one.
On this Mac the waiting connect returned at the moment of the close (ECONNABORTED), just as the holder goes. The
async part then writes `connect_pending` into freed memory. `ShutdownSockets` erases holders the same way. Azahar's own Connect
reads the holder only before `::connect` and writes nothing, so the write is new with 0041. RunAsync uses a real thread by default
(`deterministic_async_operations` is off). Fix: copies in, and the mark is written in the result part, on the emulator
thread, only if the socket still exists (`Accept` captures `this` the same way).

## SHOULD

**S1. Linux gets worse (inference, not run).** P:27-38 runs on Linux, whose own answers were already right. In
`__inet_stream_connect` (net/ipv4/af_inet.c) a failed attempt is ended by the repeated connect itself: `err = sock_error(sk) ? : -ECONNABORTED`,
then the socket is unconnected again. 0041 reads SO_ERROR away and skips that call, so the next attempt on the same socket gives
one ECONNABORTED that Azahar alone does not give. Fix: no code for Linux (below).

**S2. WSAEALREADY from Winsock clears the mark** (the second open edge). P:48-52. Fix now, it is one condition. Microsoft's
connect page names WSAEALREADY as the answer while an attempt is under way and says WSAEINVAL and WSAEWOULDBLOCK must be expected too.

**S3. One PC check before the build: does Winsock's SO_ERROR stay after it is read?** Microsoft says only "Returns the last error
code on this socket", nothing about clearing, and allows a new connect on the same socket after a refusal. If it
stays, then after one ECONNREFUSED every repeat of the next attempt finds the old 10061 and reports a refusal, also when the server is up.
No run covers this: the test app stops at the first refusal. Plain Python on the PC, about 10 s:

```python
import socket, time, select
def so(s): return s.getsockopt(socket.SOL_SOCKET, socket.SO_ERROR)
def ex(s): return bool(select.select([], [], [s], 0)[2])
b = socket.socket(); b.bind(("127.0.0.1", 0)); a = b.getsockname(); b.close()
s = socket.socket(); s.setblocking(False)
print("first", s.connect_ex(a)); time.sleep(4)
print("refused: ex, so, so", ex(s), so(s), so(s))
print("new attempt", s.connect_ex(a), "at once: ex, so", ex(s), so(s)); time.sleep(4)
print("refused again: ex, so", ex(s), so(s))
l = socket.socket(); l.bind(a); l.listen(1)
print("listener up", s.connect_ex(a)); time.sleep(1); print("ex, so, repeat", ex(s), so(s), s.connect_ex(a))
```
Pass: "at once" shows so 0, and the last line so 0 and 10056. If so is 10061 there but ex is False, read SO_ERROR only when `select` reports the socket
in exceptfds (Microsoft: a failed connect is reported there). If both stay set, stop and think again.

**S4. The test cannot see B1's second way, nor S3.** `testapp-connect/source/main.c:60` stops at the first ECONNREFUSED. Change: after
ECONNREFUSED make two more calls, `GAP_NS` apart, and log them; add `case ECONNABORTED: return "ECONNABORTED";` to `name_of`; correct
`testapp-connect/README.md` ("stops early at"). In `test_p25_connect_live.py:27`:
`REFUSED = r"EINPROGRESS( EALREADY)* ECONNREFUSED (ECONNABORTED ECONNABORTED|EINPROGRESS (EALREADY|ECONNREFUSED))"`, and on
win32 also assert `words[-1] == "EALREADY"` (a refusal takes about 2 s there, so ECONNREFUSED at once is the old error). No extra boot. On a Mac this row is
red on the present 0041 every time. The gap itself stays proven by plain sockets only; say so in the item.

**S5. The PC clone will fail on the new test.** `clone-pc.sh` runs the whole suite with `LAZ_REQUIRE_EMULATOR=1` and without `source_app` as
optional, and `clone_check.sh:120` does not copy the new app. Change: add `testapp-connect.3dsx testapp-connect.elf` to `P16_FILES` there
and in `tests/python/test_clone_check.py:79`; "All ten files" (`clone_check.sh:33`) becomes twelve and :30-33 names the app; add
`testapp-connect` to the make line of `docs/plans/phase-27.md:44`.

**S6. Texts promise more than was measured.** With the patch below:
- `core/README.md:54`: "a repeated non-blocking TCP connect: on a Windows host EINPROGRESS, EALREADY, then EISCONN or the reason it failed (before: EAGAIN and EINVAL);
  on a Mac host a failed connect no longer reads as EISCONN: the reason once, then ECONNABORTED; Linux hosts are left as they are; no new export; the state format is unchanged".
- `docs/release-notes/v1.8.0.md:34-36`: keep, and add: "On a Mac a socket whose connect failed cannot connect again (ECONNABORTED): open a new one. Linux is unchanged."
- P:1-6, the patch's own text: the same facts instead of "Now, on every host, ...".

## The patch change for B1, B2, S1, S2 (exact lines)

`soc_u.h`: keep the field; its comment becomes: `a non-blocking connect is under way (kept on a Windows host only); only Connect uses it. Not in serialize: a load closes the host sockets, and the state format stays.`

`soc_u.cpp`, `SOC_U::Connect`. In `AsyncData` replace `SocketHolder* fd_info;` with:
```cpp
        SocketHolder::SOCKET socket_fd;
        bool connect_pending;
```
Replace `async_data->fd_info = &holder;` with:
```cpp
    // libazahar-py (patch 0041): copies, because another thread may close the socket while connect waits.
    async_data->socket_fd = holder.socket_fd;
    async_data->connect_pending = holder.connect_pending;
```
The async part:
```cpp
        [async_data](Kernel::HLERequestContext& ctx) {
#ifdef _WIN32
            // libazahar-py (patch 0041): Winsock tells a failed non-blocking connect only through SO_ERROR; a repeat would
            // start a new attempt. A failure found there is the result, and connect is not called.
            if (async_data->connect_pending) {
                int so_error = 0;
                socklen_t so_error_len = sizeof(so_error);
                if (::getsockopt(async_data->socket_fd, SOL_SOCKET, SO_ERROR,
                                 reinterpret_cast<char*>(&so_error), &so_error_len) == 0 &&
                    so_error != 0) {
                    async_data->connect_pending = false;
                    async_data->ret = SOCKET_ERROR_VALUE;
                    async_data->connect_error = so_error;
                    return 0;
                }
            }
#endif // _WIN32
            async_data->ret = ::connect(async_data->socket_fd,
                                        reinterpret_cast<sockaddr*>(&async_data->input_addr.first),
                                        async_data->input_addr.second);
            async_data->connect_error = (async_data->ret == SOCKET_ERROR_VALUE) ? GET_ERRNO : 0;
#ifdef _WIN32
            // libazahar-py (patch 0041): Winsock's words for a connect under way become the POSIX ones.
            if (async_data->connect_error == WSAEWOULDBLOCK) {
                async_data->connect_error = WSAEINPROGRESS;
                async_data->connect_pending = true;
            } else if (async_data->connect_error == WSAEALREADY ||
                       (async_data->connect_error == WSAEINVAL && async_data->connect_pending)) {
                async_data->connect_error = WSAEALREADY;
                async_data->connect_pending = true;
            } else {
                async_data->connect_pending = false;
            }
#elif defined(__APPLE__)
            // libazahar-py (patch 0041): macOS answers EISCONN also after a failed connect. Without a peer it is no
            // connection: give the reason, or ECONNABORTED when the reason was read before.
            if (async_data->connect_error == EISCONN) {
                sockaddr_storage peer;
                socklen_t peer_len = sizeof(peer);
                if (::getpeername(async_data->socket_fd, reinterpret_cast<sockaddr*>(&peer),
                                  &peer_len) != 0) {
                    int so_error = 0;
                    socklen_t so_error_len = sizeof(so_error);
                    ::getsockopt(async_data->socket_fd, SOL_SOCKET, SO_ERROR, &so_error,
                                 &so_error_len);
                    async_data->connect_error = so_error != 0 ? so_error : ECONNABORTED;
                }
            }
#endif
            return 0;
        },
```
The result part captures `[this, async_data]` and starts with:
```cpp
            // libazahar-py (patch 0041): the socket may have been closed while connect waited.
            if (const auto it = created_sockets.find(async_data->socket_handle);
                it != created_sockets.end()) {
                it->second.connect_pending = async_data->connect_pending;
            }
```
The Mac lines ran in a small host program; the whole was not compiled. Gates again: fuzz 0, licence sweep, the test on both machines.

## NIT

- **N1.** `tests/python/test_p25_live.py`, `_app`: the missing-app reason says "run make testapp testapp-tone" for every app. Use `f"the source-built test app: run make {name} (needs devkitARM)"`.
- **N2.** `docs/plans/phase-27.md:50` (step 8): add `test_p25_connect_live.py`. New there: Winsock through the CI-built DLL, another compiler. Its app must be in that payload.
- **N3.** Subject of 0024be91 says "a 3DS's words", which was not compared. Leave the history; no file repeats it.
- **N4.** Item 2510's exit gate still says the unchanged Mac core gives the same words. Correct it.
- **N5.** The closed port can be taken by another program, or be picked as the app's own port (seen here about once in 20,000). Accept.

## Outside this patch (a new item)

`GetSockOpt` gives the app the host's SO_ERROR number untranslated (S:1885-1933, `TranslateSockOptDataFromPlatform`): 61 on a Mac and 10061 on
Windows, not the 3DS's 14 for ECONNREFUSED. The workaround told to the app's session (poll, then SO_ERROR) works only as "is it 0".

## Checked and fine

- Blocking connect that succeeds, UDP connect (OK, 3 of 3), non-blocking set after a finished call: the mark stays off.
- App that polls and reads SO_ERROR itself and does not repeat connect: untouched. If it repeats, the reason comes from connect and a later
  SO_ERROR reads 0, as on Linux. A mark left on after such an app connected is harmless: the next connect clears it.
- Windows, refusal between the read and `::connect`: a new attempt starts and the app sees EINPROGRESS again; it is told at the next refusal. Leave, keep it in the report.
- States: a save waits for async work (at most 5 s, then it fails), and a load shuts the system down, which closes the host sockets. An unsaved mark is right.
- Test on the core before 0041: the closed row was red on both machines; the listener row was red on the PC only and proves nothing new on a Mac. No app: skip with
  `source_app` in GitHub's three live jobs (the Windows and Linux lists already allow that reason; the Mac job checks no list), a failure under `LAZ_REQUIRE_EMULATOR=1` elsewhere. Workflows need no change.
  `phase-27.md:12` and `:131` and `clone-mac.sh` need no entry: the full suite on the Mac's release core already runs it.
- Legal: dated, true notices in both changed files; our own code; no keys, no title id; the app's files carry our GPLv3 lines; README and notes claim no console comparison.

core may be built: no (B1 and B2 change the patch; do S1 and S2 in the same edit, and S3's PC check first)

## Re-check of 7c108610

Read 2026-12-25 02:58: `git diff 45254201 7c108610`, the lane's logs in `runs/p25/connect/`, the pinned source. The patch applies at fuzz 0 to a scratch
copy of the two pinned files (no other patch touches them). `P` is now the new 0041. No build, no emulator, nothing on the PC.

**Closed as written**
- **B1**, P:83-97. `mac2-red.log`: ECONNREFUSED, EISCONN, EISCONN on the old patch; `mac2-green.log`: ECONNREFUSED, ECONNABORTED, ECONNABORTED. The no-pause gap is proven
  by plain sockets only, with the same lines.
- **B2**, by reading. The waiting part touches only `async_data`; no holder pointer is left (P:22-24, 33-35). The mark is written on the emulator thread after
  `created_sockets.find` (P:103-107). `socket_handle` is set before RunAsync, and handles are not reused in a session.
- **S1.** Nothing of ours runs in the waiting part on Linux; the mark stays false there. By reading, not compiled.
- **S2**, P:76-79. By reading: no run made Winsock itself say WSAEALREADY.
- **S4.** Both closed rows red on the old patch, green on the new one, for the right reason (PC: `ECONNREFUSED EINPROGRESS ECONNREFUSED`, then `... EINPROGRESS EALREADY`).
- **S5.** The app is in `clone_check.sh`, its text and its test; `phase-27.md` lines 44 and 50 have it too.
- **S6.** Patch text, README row and notes say Windows and Mac only, Linux as it was. N1 is done as well.

**The select gate (P:49-65) is right**
- It matches the PC check: exceptfds True after a refusal, False at once in the next attempt although SO_ERROR is still 10061. `pc-green.log` shows it through the emulator.
- Exceptfds also reports out-of-band data on a connected socket. SO_ERROR was 0 after a success in the PC check, so `so_error != 0` lets connect answer EISCONN. Keep that condition.
- *Closed meanwhile* (reasoning): select fails (-1, not 1), connect gives WSAENOTSOCK, which `error_map` knows, and the result part finds no holder and writes nothing.
  If Windows gave the same host handle to a new socket in that instant, connect would act on it; Azahar without 0041 has that race too.
- *Made blocking in between* (reasoning): select does not depend on the mode. A failure not told yet is told; an attempt still under way gives EALREADY at once, not a wait;
  after a told refusal the mark is off, so it is a plain blocking connect. A refusal between select and connect becomes a blocking new attempt with its own answer.

**New from the rewrite:** nothing that needs a change. One thing to know: two guest threads that repeat connect on the same socket at the same moment can overwrite each
other's mark, so one Windows answer may be the old EINVAL. Rare, no memory risk, no false "connected": leave.

**Still not proven on an emulator:** closing during a waiting connect, blocking in between, a state saved during a pending connect, any Linux run. None of them holds the build.

core may be built: yes
