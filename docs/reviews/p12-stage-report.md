# p12 restage of the PC live install
Verdict: DONE. "stage: ok sha=1b6337f589 host=9731d586 core=cf1319aa"
- Staged from throwaway worktree at 1b6337f (removed afterwards); test app = MAIN/build/testapp.3dsx (built 00:34, before 1b6337f; testapp/ sources unchanged since 1b6337f).
- Before: code 32f7ee4bc8, host 05b43d3157 (sha8 2a5b5bda), core C:\lazpy\deploy-py-0bc0268abc\dl\lazpy-core\azahar_lazpy_libretro.dll (cf1319aa).
- After: code D:\lazpy\live\code\1b6337f589, host D:\lazpy\live\host\1b6337f\libazhost.dll (9731d586, full sha verified by install), core unchanged (cf1319aa).
- Guard: live list showed every session ended, no libazahar/azhost/holder processes, PC lock free. Install ran under the lock (owner p12-stage), released.
- Smoke: live start p12stg testapp.3dsx -> ok, protocol 5, core 2126.2-lazpy.3, exact; live stop -> ok reason=stopped. (live has no `run` verb; no frames stepped.)
- Left on PC: ended session folder D:\lazpy\live\sessions\p12stg (live clean has no name filter, so not run); old code folders kept (sessions name them, prune kept them). Upload dir D:\lazpy\p8\p10-pc-stage removed. Lock released.
- Not committed; untracked live-remote-out/ in MAIN is not mine.
