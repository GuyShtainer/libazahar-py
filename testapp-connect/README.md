# testapp-connect

libazahar-py connect test app: a small 3DS homebrew (`build/testapp-connect.3dsx`, with `.elf`) with no screen output. It
shows what a program sees when it repeats a non-blocking TCP `connect`. Build: `make testapp-connect` (devkitARM first in
PATH). Licence: GPLv3 or later.

It reads `sdmc:/connect/control.txt` (`port=N` and `mode=word`, one a line), makes one non-blocking TCP socket and calls
`connect` to 127.0.0.1:N up to 20 times, 100 ms apart. It stops early at success or
`EISCONN`. After the first `ECONNREFUSED` it makes two more calls, whatever they give. Then it ends.

Log: `sdmc:/connect/log.txt`: `mode <word>`, then one line a call, `<call> <errno name>` (`OK` for success, `errno=N`
for a number it has no name for), then `done`. A step that fails before the first call writes `fail <step>`.

Test: `tests/python/test_p25_connect_live.py`.
