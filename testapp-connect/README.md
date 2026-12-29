# testapp-connect

libazahar-py connect test app: a small 3DS homebrew (`build/testapp-connect.3dsx`, with `.elf`) with no screen output. It
shows what a program sees when it repeats a non-blocking TCP `connect`. Build: `make testapp-connect` (devkitARM first in
PATH). Licence: GPLv3 or later.

It reads `sdmc:/connect/control.txt` (`port=N` and `mode=word`, one a line), makes one non-blocking TCP socket and calls
`connect` to 127.0.0.1:N up to 20 times, 100 ms apart. It stops early at success or
`EISCONN`. After the first `ECONNREFUSED` it makes two more calls, whatever they give. Then it ends.

Log: `sdmc:/connect/log.txt`: `mode <word>`, then one line a call, `<call> <errno name>` (`OK` for success, `errno=N`
for a number it has no name for), then `done`. A step that fails before the first call writes `fail <step>`.

## Another address, and repeating
Three more keys, all optional:
- `addr=a.b.c.d`: connect to this address instead of 127.0.0.1.
- `name=host`: the name that `every=` looks up (default `localhost`).
- `every=N`: instead of the one run above, the app stays on and every N frames does one TCP connect to `addr:port`, one `getaddrinfo` of `name` and one httpc GET of `http://addr:port/`. Each round is one line `net f=<frame> connect=<word> lookup=<word> http=<word>`: an errno name, `OK` or `gai=N`, and the HTTP status or `rc=XXXXXXXX` (3 s timeout). A round blocks the app's loop while it lasts.

A key the app does not know is ignored; a bad value ends it with `fail control`.

Test: `tests/python/test_p25_connect_live.py`.
