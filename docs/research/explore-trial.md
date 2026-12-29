# Does an explorer reach more screens than random play? (gate G1 of phase 41, 2026-12-29)

**No. There will be no explorer.** `hunt --map` takes its place (`docs/plans/phase-41.md` section 9).

Two arms with the same moves and the same 43,200 guest frames, seed 1, on two apps. Plain: 12 sessions from the start state. Explorer: short
bursts, each from a saved state of the least used screen. A screen is new when more than 10 % of its still cells differ from every known one.

| | first app, plain / explorer | port, plain / explorer | bar |
|---|---|---|---|
| first try (favoured the explorer: its last looks could count, plain's could not) | 57 / 64 = 1.12 | 29 / 32 = 1.10 | 1.5 |
| the fair count | 61 / 64 = 1.05 | 30 / 32 = 1.07 | 1.5 |

- **The count is weak too.** Of 20 "new" screens set beside their nearest known one, the main loop called 11 really different (bar 16). The rest
  are the same room from another spot. No threshold splits "walked a few steps" from "opened a menu": both change 14-30 % of the picture.
- **Last try, rules fixed beforehand:** two screens are the same when their frames use the same set of texture sizes and formats. It agreed with
  the judgement on 12 of 20 pairs (bar 16). Stopped there.
- No idle false alarm in 3,600 frames on either app. Seeds 2 and 3 were not run: from 1.05 and 1.07 nobody reaches 1.5.
- **By the way:** both arms met the same guest fault in the port (a 2-byte load from address 0, same pc, two different ways there). It came back by replay both times.

Emulator only. Two apps, one seed.
