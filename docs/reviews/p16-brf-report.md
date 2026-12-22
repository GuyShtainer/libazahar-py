# Phase 16: remaining briefs matched to the host review and lane hf

Checked by reading only (code, reports, plans, briefs). Nothing was built or run. Edited: nine briefs in `runs/p16/brf/`; `p16-c2.md` needed no change.

## How the review's facts change after lane hf
- Fact 3: a load or reset that worked drops the event list; a refused one keeps list, packets and switch; a load that fails later drops both. Python sends `azh_events` right before `azh_run`, so nothing depends on it.
- Fact 8: after any refused or failed `azh_run`, `azh_net_take` gives 0 bytes, never old packets.
- Facts 11 and 12: a load that worked and a reset both switch wireless off; to go on, `azh_net_enable(mac)` again. In Python a member of a group refuses both, so no brief re-enables anything.

## The known point on N10 is different from the order
`flood=1` cannot overflow through the host at **any** step, 4 included. The host empties the core's outbox after every finished frame (`azh__net_after_frame`), and the app sends at most 272 packets in one frame (limit 512). W2's run R5 overflows at step 4 only because its throwaway driver takes once per step.
So N10 is now a positive live row (`step=4`, no error, `missing` 0) and the `HostError` is one fast test with a fake copy. The overflow in C is proven by hf's `test_netrun` and by R5. Not measured yet: the 600-packet burst delivered at `step=4`; the brief says to report a loss, not to change the row.

## Per brief
- **p16-p**: base also holds W3 and hf; buffers are byte pointers with lengths; `frame N: ` errors of both classes (StateError, ArgumentError) set `_held` from frame N; a refusal where nothing ran keeps `_held` and puts `_stop` back (`run` clears it before the request, so a stopped copy would forget its stop); events after an early stop are dropped; `nfc_wait_searching` reports the state read before a debug stop. One test part added (`_stop` kept).
- **p16-ql**: base also holds hf; 12e and 12f get two sentences (changes after an early stop, a change refused at frame N).
- **p16-w5a**: 40 exports (was 39); hf's report wins over W3's; a failed put is never repeated and the batch is not run; a failed run has no take, its packets are lost; the 8 MiB take buffer always fits; `_client.py` `_died` must treat `net_run` as `run` (today a guest exit is "exited" for op `run` only, and N6 would get a HostError); load and reset switch wireless off, members refuse both; `AZH_E_IO` and `AZH_E_CORE` stay HostError.
- **p16-w5b**: host's real texts for the limits; a failed `net_run` ends the group and is not retried; `_held` after a limit error; lowest index raised when two fail; where packets go that were sent while the user stepped a stopped copy; N10 and one fast test as above.
- **p16-w2**: R5 says why only its driver overflows; the driver keeps W1's old host and never calls `azh_net_enable`, else the host empties the outbox before the driver can take.
- **p16-stepb**: hf added to both "merged first" lists. It has no count of `azh_` exports to change.
- **p16-e**: the tag's write date comes from the guest's fixed clock (2000-01-01) in the local time zone, not from today's date; the old line named the wrong source.
- **p16-w6**: members also refuse load and reset; a failed step ends the group.
- **p16-r**: `azh_run_batch_ev` does not exist, now `azh_events` with `azh_run`; date text as in E; reads the host review; N10's live row shows no overflow.

## Decisions (each is a sentence in its brief)
1. No re-enable code after a load or reset; copies that loaded a state before the join are fine.
2. No Python check for "a second place without a remove": only the host knows if a tag is on.
3. Events behind an early stop are not kept; the caller passes them again.
4. The limit text is "sent more than 512 packets or 1 MiB in frame N", because the host does not say which limit it was.
5. Any failed `net_run` ends the group; the copies stay open and run alone after `close()`.

## For the main loop
- Order: merge hf **before** P is dispatched (both edit `_host.py`), and before W5a.
- File the reports that briefs point to: `runs/p16/hrev/report.md` as `docs/reviews/p16-hrev-report.md` (hf, R), and at their merges `p16-hf-report.md` and `p16-w1-report.md` (W5b; W2 and W5b).
- W5a reads its reports from `/tmp`: keep `/tmp/libazahar-py-p16-{w1,w2,w3,hf,p}-report.md` until it has run.
- `docs/plans/phase-16-b.md` 3.2 (line 172) and row N10 still have the old overflow text; the briefs differ on purpose.

## For the user
Nothing.
