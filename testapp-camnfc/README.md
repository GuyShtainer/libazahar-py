libazahar-py camera and NFC test app: a small 3DS homebrew (`build/testapp-camnfc.3dsx`, with `.elf`) that opens `cam:u` and
`nfc:u` through libctru, captures camera frames and reads and writes a tag's app area (our own app id `0x4C5A0001`).
Build: `make testapp-camnfc` (devkitARM first in PATH). Licence: GPLv3 or later. No tag data and no game id is in it.

Settings: `sdmc:/camnfc/control.txt`, `key=value` per line, read once: `mode=camera|nfc|both` (both = nfcInit, then the camera loop),
`cam=0|1|2`, `size=ctr|ds|qqvga`, `fmt=rgb565|yuv`, `ctx=a|b` (b: context A is set to QQVGA, B to the asked size, then
`CAMU_SwitchContext`), `flip=default|none`, `exit_at=N` (captures, or ends the NFC loop after the first tag step),
`write=0|1` (write 0xD8 pattern bytes to the app area), `again=1` (reset the scan state when the tag leaves).
Log: `sdmc:/camnfc/log.txt`, opened once and kept open. Global `g_camnfc` (ELF symbol): magic, version, init results, `waiting`
(1 while in the capture wait), `count`, `last_crc`, four corner words, NFC state, setup results in call order.
