libazahar-py UDS local wireless test app: a small 3DS homebrew (`build/testapp-uds.3dsx`, with `.elf`) that opens the console's
local wireless (`nwm::UDS`) through libctru, as host or as joiner, and sends counters that a test can check byte by byte
(our own network id `0x4C5A5544`, data channel 1). Build: `make testapp-uds` (devkitARM first in PATH). Licence: GPLv3 or later.
No name, text or id of a commercial game is in it.

Nothing of the wireless service is touched before a press, so a state saved in the lobby can be given to a host and to a joiner.
Buttons: **A** (closed) reads `sdmc:/uds/role.txt` now, calls `udsInit` and starts the role; **B** (open) leaves cleanly (destroy or
disconnect, unbind, `udsExit`) and A works again; **START** leaves, then ends.
`role.txt`: first word `host` or `join`, then, separated by spaces or line ends, any of `quit_after=N` (host destroys its
network N turns after the first joiner came), `eject_at=N` (host ejects node 2 once, N turns after the first joiner),
`flood=1` (60 turns after linking, one turn sends 600 packets), `bad=1` (60 turns after linking, a second `udsBind` on the
same channel; Azahar stops the emulator there, on purpose), `id=N` (1 to 255: the host marks its network with it, the joiner
joins only a network with it; without it the first one found), `seats=N` (host: a network for 2 or 3 nodes, 3 without it),
`spec=1` (joiner: joins as a spectator, which only listens; its node id is 0), `to=N` with `to_at=N` (once, `to_at` turns after
linking: one packet to node `to` alone, 1 to 3, and a turn later one to node 1; a log line `to node= counter= rc=` for each, and
only a send that worked uses up its counter), `big=1` (pulls with room for the largest packet, 1478 bytes, instead of 256).
An unknown word, a value out of range or no file: `rc_init = 0xFFFFFFFF`, stays closed.
Joiner: scans each turn until it finds a network, connects, and scans again when its status turns to 3.
While two or more nodes are linked, each side sends 32 bytes every 6 loop turns by broadcast (`u32 magic, u32 node_id,
u32 counter`, then 20 bytes, byte i = `(counter*7 + node_id*31 + i) & 0xFF`) and pulls until the queue is empty (bounded at 64),
with no wait on the data event: it fires once for several packets.
Log: `sdmc:/uds/log.txt`, opened once; first line `start state=0x<address> size=<n>`, then a line when stage, status or
node count change and every 60 turns. Global `g_uds` (ELF symbol, layout frozen in `docs/briefs/p16-w1.md`): magic
`0x4C5A5531`, size, frame, role, stage (0 closed .. 4 data), connection status and reason, node mask, joins, sent, bad,
pull_max, the turns of link, first data and loss, return codes, and per peer (index = node id - 1) first, last, count,
missing and a CRC-32 over all packets in order.
