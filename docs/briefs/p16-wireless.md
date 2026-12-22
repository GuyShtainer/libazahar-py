# laz-1620: local wireless between copies, feasibility and design (Opus, read-only)

Common rules: the first part of `docs/briefs/p16-facts.md`. Item: `docs/status/lazpy/1-in-progress/1620-local-wireless.md`. AZ is the
Azahar source named there. Report: `/tmp/libazahar-py-p16-wl-report.md`.
Goal: a script runs two or more copies on one machine; the guest apps find each other over UDS local wireless, connect and exchange data.
The main users test link play of a dual-screen homebrew and network code of their own apps. Runs should repeat as exactly as possible.
Answer, with file:line for each fact:
1. What AZ has: `src/network` (rooms, ENet), `core/hle/service/nwm` (UDS), what is real and what is a stub; is it compiled into a libretro
   build and is anything needed to start it; does the libretro front end offer netpacket or room calls today.
2. Which UDS calls a libctru app uses (`uds` in libctru, the 3ds-examples network/uds example) and whether each works in AZ.
3. The routes: (a) AZ's own room server on loopback, one per script; (b) a new in-process or pipe transport owned by our host, carrying
   the same packets; (c) the libretro netpacket interface. For each: patch size, licence, ports and firewall prompts on Windows and
   macOS (a prompt is a window: not allowed), many groups at once on one machine, privacy (nothing leaves the machine), failure modes.
4. Time: each copy runs as fast as it can and in batches. What happens when copy A runs 60 frames while B stands still (beacon and
   timeout lengths, in guest time or host time)? Design how copies are stepped together (lockstep every N frames, packets delivered on
   a frame edge) and say how close to repeatable that gets. What a savestate of a connected copy does.
5. Interaction with what exists: exact inputs, `state=`, live sessions, the copy limits, the fault and exit watch.
6. Recommend one route, name its riskiest unknown and the cheapest spike that settles it (hours, machine, pass or fail). List the pieces
   to build, each small enough for a Sonnet lane, and the tests with a planted fault for each.
Facts first and design second; keep the two apart. Do not build. Under 400 lines.
