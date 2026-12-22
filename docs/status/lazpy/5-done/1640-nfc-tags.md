---
id: laz-1640
title: lazpy
order: 1640
kind: step
parent: laz-1600
page: NFC tags from a file on the emulated reader
hours: -
---
# NFC tags

## What it is
The script puts an NFC tag file on the reader and takes it off. No keys and no tag dumps in this repo, ever.

## Exit gate
Set by the plan and the legal consult.

## Evidence
- 2026-12-22 11:46 the plan is approved and lane N is building from b95c58c (brief `docs/briefs/p16-n.md`).
- 2026-12-22 11:48 lane N merged: `python/libazahar/nfc.py` makes a made-up plain tag and refuses an encrypted one by its layout; 32 tests, a planted wrong check byte turns 3 red. No emulator has read the tag yet (lane C2).
- 2026-12-22 15:07 lane C2, core patch 0022, is building from 07385ab (brief `docs/briefs/p16-c2.md`).
- 2026-12-22 15:40 lane C2 (core patch 0022) merged: gate_p16_c 13 passed 0 failed and gate_f2 0 FAIL on a build from fresh source with 0000-0022 and 0025; five planted faults red. F5 yes: a tag may be placed before the first frame. F3 yes: a mounted tag stays on, same bytes, 400 frames after a state load in a new process. Not proven: the filler bytes that are now zeros, a second tag after a removal, Windows. Kept state: runs/p16/c2/gate/t10 (docs/reviews/p16-c2-report.md).
- 2026-12-22 15:44 the Python calls for tags are being built (lane P, brief `docs/briefs/p16-p.md`).
- 2026-12-22 16:24 Python side merged (docs/reviews/p16-p-report.md): `nfc_place`, `nfc_remove`, `nfc_read`, `nfc_state`, `nfc_wait_searching`, `nfc=` at boot and per frame; fast suite 1271 passed, live 29 passed on the Mac dev core, five plants red. Open: the rebuild lazpy.5, the PC run, the live commands (lane QL); a second tag after a removal is not proven.
- 2026-12-22 23:11 Closed against plan part A section 1, points 2 to 6, on core lazpy.5: T7 to T11 on the Mac (camera and tags "20 passed", item 1600 at 20:00) and the PC ("8 passed, 1 skipped": T18 needs Python 3.14 there, end to end check 37 covers it), tag recipe replay equal on both. No key file route exists. Not proven: a real tag or console. Not in a release yet.

## Pointers
- Plan section: `docs/plans/phase-16-a.md` 2.2, 4.2
- Brief: `docs/briefs/p16-facts.md`
- Review: none yet
- Facts: `docs/reviews/p16-nfc-report.md`; legal consult: `docs/reviews/p16-ip-report.md`

## Lessons and notes
Read this part only when you work on this item. Blockers, numbers and Guy's words go here verbatim.
- 2026-12-22 facts lane (source read, nothing run): it works with no key file for a tag in the plain layout, which Python can generate, and the guest can write
  such a tag back to the file. A real encrypted dump loads only through a fallback that invents its data and is write-protected; decoding one needs the user's
  own keys, which our core does not load.
- Core patch of about 20 to 40 lines: put a tag on, take it off, and ask whether the guest is searching. A tag put on before the guest searches is refused.
- The tag drops off about 3 guest seconds after the guest stops talking to it. Not checked: whether a .3dsx may open the service, and that timer after a state load.
- 2026-12-22 11:03 legal consult: fine with conditions for a synthetic tag or the user's own plain-layout file; do NOT build any route that takes a key file.
  Name it `nfc` everywhere. Ship a generator, no tag files, no table of real figures. The core must refuse files that are not plain layout.
- 2026-12-22 11:16 plan part A written, not reviewed. Its open facts F1 (state load during a capture) and F2 (one app opens both services) are being measured by lane p16-a, brief `docs/briefs/p16-a.md`.
- 2026-12-22 11:27 answered by lane p16-a: a .3dsx may open nfc:u (init result 0), alone and beside cam:u. The app's tag paths are built but have never run, since no
  tag can be put on yet. Still not checked: the 3 second timer after a state load.
