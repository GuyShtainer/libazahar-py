# laz-2700: the lanes of phase 27 (N, T1, S, T2, D)
**Goal:** the tools, scripts and texts for release 1.8.0, ready before phases 25 and 26 are merged.
Standing rules: `docs/map/rules.md` (read it first). Commands: `docs/map/runners.md`. Read `~/.claude/python-golden-rules.md` before Python, `~/.claude/shell-golden-rules.md` before shell.
**The plan is `docs/plans/phase-27.md` (rev 1); its text wins over this page.** Read the parts your section names, no more.

| Lane | Start | Size | Waits for |
|---|---|---|---|
| N licence sweep | **now, first** | about 15 calls | nothing |
| T1 staging and release check | **now** | about 50 calls | nothing |
| S release scripts | **now** | about 90 calls | nothing; a second short look at `MAIN/runs/p24/` when 1.7.0 is out |
| T2 clone check | **now** (`p25-i` is merged, 80c8fe32) | about 60 calls | nothing; see its note on `test_p25_live.py` |
| D release notes | **not yet** | about 40 calls | phase 26's texts (USING 12p and 14a) merged into `p26` |

**Main session, before the lanes:** commit the plan and this page on main. Worktrees from the tip of `p25`: `.claude/worktrees/p27-t1`, `p27-t2`; for D from the tip of `p26`; branches of the same names, `vendor` and `dl` linked as for other lanes. N and S need none: they write only to `MAIN/runs/p27/`, which git ignores. No two lanes share a file.
Merge T1 and T2 into `p25`, D into `p26`, all **before** those branches' history is rewritten. If 1.7.0's staging needs a fix in `mkrelease.sh` or `release_check.py` on main, or its last texts change `docs/CI.md`, merge main into `p25` then: T1 and T2 change the same places.

**All lanes**
- `MAIN` = the main checkout, read-only for you except `MAIN/runs/p27/<lane>/` (N and S: the files your section names in `MAIN/runs/p27/`). T1, T2 and D work in their worktree by absolute paths, touch only the files the section lists, commit there per step with exact paths, never `commit -a`. No push, no `git stash`, no agents.
- Sonnet. Line numbers are of p25 80c8fe32; go by the quoted text if they moved. If the code contradicts an anchor, stop and report.
- **Tests: each one is necessary, the set is minimal, from the quickest state.** Build the cases listed here, no others. No emulator, no core build, no PC, nothing from or to GitHub.
- Run only your own files: `PYTHONPATH=$PWD/python:$PWD/tests/python nice -n 10 python3 -m pytest -q -rs tests/python/<file>`. Never the whole suite.
- Each planted fault: seen RED for the expected reason, undone, green again. Quote both lines. If one SURVIVES, say so and make the check stronger, not the fault weaker. No planted fault stays in a file.
- No home path, private word or other project's name in a tracked file or commit message. Never open the key headers under `dl/azahar-src/`; never print core bytes.
- T1, T2 and D, before the last commit: `python3 -I tools/docs_check.py` and `python3 -I tools/status_check.py --strict-handoff`, both rc 0. The status files, handoff, maps and `docs/storage/in-use.tsv` are main's; put what they need in your report.
- Report: `/tmp/libazahar-py-p27-<lane>-report.md` (`n`, `t1`, `s`, `t2`, `d`): commits or files, test lines word for word, each fault RED or SURVIVED, what stays unproven. Hand back in about 15 lines.

## N: the licence lines of all patches (about 15 calls), now and first
**Why first:** a licence line added after a release core is built changes a patch sum and voids that core.
**What is known:** the planner ran the script below at p25 80c8fe32: "36 patches, 23 files made, 65 changed, 0 gaps". **No patch lacks a licence line or a dated notice, and every patch stands in `core/README.md`.** So there is nothing to repair; the lane keeps the check so that it can run again at the commit the release core is built from.
**Files:** `MAIN/runs/p27/licence-sweep.py` (new, git-ignored). **Read:** plan section 2 (the request), section 7 (first two points), `tools/mknotices.py:93` (the pattern it looks for).

1. Save this as the file, unchanged:
```python
"""licence-sweep.py <ref> [--plant]: the licence lines and dated notices of core/patches at <ref>. --plant takes one line away in memory."""
import re, subprocess, sys
ref, plant = sys.argv[1], "--plant" in sys.argv
def git(*a): return subprocess.run(["git", *a], capture_output=True, text=True, check=True).stdout
names = git("ls-tree", "--name-only", ref, "core/patches/").split()
readme = git("show", f"{ref}:core/README.md")
made, changed, noticed, gaps = {}, {}, set(), []
for path in names:
    number, cur, old, new = path.split("/")[-1][:4], "", "", False
    text = git("show", f"{ref}:{path}")
    if plant and "+// Copyright 2026 libazahar-py" in text:
        text, plant = text.replace("+// Copyright 2026 libazahar-py", "+// planted", 1), False
    for line in text.split("\n"):
        if line.startswith("--- "): old = line[4:].split("\t")[0]
        elif line.startswith("+++ "):
            cur, new = re.sub(r"^b/", "", line[4:].split("\t")[0]), old == "/dev/null"
            changed.setdefault(cur, number)
        elif line.startswith("@@ -0,0 "): new = True
        if new and cur: made.setdefault(cur, [number, ""])
        if cur and line.startswith("+"):
            if cur in made: made[cur][1] += line[1:] + "\n"
            if re.search(r"libazahar-py", line) and re.search(r"20\d\d", line): noticed.add(cur)
for f, (number, text) in made.items():
    if not re.search(r"Copyright 20\d\d libazahar-py", text): gaps.append(f"{number} {f}: no 'Copyright 20xx libazahar-py'")
    if "GPLv2 or any later version" not in text: gaps.append(f"{number} {f}: no 'GPLv2 or any later version'")
gaps += [f"{number} {f}: changed, no dated notice" for f, number in changed.items() if f not in made and f not in noticed]
gaps += [f"{p}: not in core/README.md" for p in names if p.split("/")[-1][:4] not in readme]
print(*gaps, sep="\n", end="\n" if gaps else "")
print(f"{len(names)} patches, {len(made)} files made, {len(changed) - len([f for f in changed if f in made])} changed, {len(gaps)} gaps")
sys.exit(1 if gaps else 0)
```
2. From `MAIN`: `python3 -I runs/p27/licence-sweep.py p25`: rc 0, 0 gaps. A gap: do not repair it, report patch and file at once.
3. **Read what the script cannot judge**, only in patches 0026 to 0040, only the added comment lines: is each notice of a changed Azahar file dated and true ("Modified by libazahar-py, 2026" or the like); does the texture decoder (0030) say it comes from Azahar's source, and does nothing call it "clean room"; no "rip". Quote what looks wrong.
   One known stale word, no gap: the notice for `environment.cpp` in patch 0000 still says "-lazpy.3". It has been published so and stays: a change there would change a patch sum for nothing.
**Planted fault:** `--plant` takes one copyright line away in memory. Expected: rc 1 and `0020 src/citra_libretro/lazpy_debug.h: no 'Copyright 20xx libazahar-py'`.
**Done when:** both lines are quoted. Main runs step 2 again on the commit the release core is built from.

## T1: staging a new core with a Mac host zip built here (about 50 calls), now
**Files:** `tools/mkrelease.sh`, `tools/release_check.py`. **Read:** plan section 3 ("GitHub's machines") and section 4.
**Why:** if GitHub's Mac runner does not start, the Mac host zip is built on the maintainer's Mac. In inherit mode (`--inherit v1.0.0`, both cores new) `mkrelease.sh` refuses the option for that, and without it SOURCE.md would claim an attestation that is not there.
**Rule:** plain mode, carry mode (`--inherit v1.6.0`) and inherit mode without the option print what they print today.

1. **`mkrelease.sh`:** `:73` `[ -n "$WINART" ] && [ "$MAC_LOCAL" -eq 0 ] || usage` refuses the option. Allow it when `--host-artifact-mac` is given too; without that folder it stays a usage error. Add it to the usage text (`:52-54`) and the head comment (`:13-25`). `host_source_md` (`:305`) already writes the right sentence and is called in this mode (`:364`): no change there.
2. **The commit maps:** `:394` lists "translate older SHAs with `docs/commit-map-g13.tsv`, then ...". Put `docs/commit-map-g24.tsv` first; the same in the NOTE of `release_check.py:300`. That file is made by phase 24's rewrite and is not there yet: if `docs_check.py` complains about it, say so and leave the text.
3. **`release_check.py`, inherit mode:** `source_md_v14_findings(text, names)` (`:1037`, called at `:1322`) gets the release notes as a third argument (`texts.get("release notes", "")`, through `norm_ws`). New rule, both ways: SOURCE.md contains `has no attestation` (`NO_ATTESTATION`, `:1355`) exactly when the notes contain `macOS host zip has no attestation`. The longer sentence is needed because the notes may also say that the macOS **core** has none, and that must not count. Carry mode (`:1418`) stays as it is.
4. **`--self-test`** (`:2072-2078` are the cases of this function; add the new argument there): one green case (both have the sentence) and two red ones: (a) SOURCE.md has it, the notes speak only of the macOS core; (b) the notes have it, SOURCE.md does not.
5. **The option itself**, in seconds and without staging: `sh -n tools/mkrelease.sh`; then once with `--host-mac-local` and no `--host-artifact-mac` (usage, rc 2), and once with both folders empty: it must get past the usage check and stop at a later, named refusal. Quote both lines.
**Planted fault:** in step 3 look for the short `has no attestation` in the notes again: the self-test must then fail on case (a), because the fault is no longer found. Undo it.
**Done when:** `python3 -I tools/release_check.py --self-test` passes with old and new cases.

## S: the release scripts (about 90 calls), now
**Files:** new files in `MAIN/runs/p27/` only (git-ignored, no commit). **Read:** plan sections 3, 4 (points 1 and 2), 8 and 9; the models in `MAIN/runs/p17/`: `stage.sh`, `pins.py`, `pre.sh`, `push.sh`, `publish.sh`, `p3.py`, `main/gates5.sh`, `clone/mac.sh`, `pc13/clone.sh`, `build-wait.sh`, `ci-wait.sh`. Copy and change; do not write them new.
**Common:** `vars.sh` holds the version (`V=v1.8.0`), the previous one, the branch `release-1.8.0`, core text `lazpy.6`, ABI 12, protocol 9 and the folders; every script reads it, and none has a version of its own. With `DRY=1` each command that writes to GitHub (`git push`, `git tag`, `gh release create|edit`) is printed, not run; `P27_ROOT=<folder>` (a stand-in checkout) is accepted only together with `DRY=1`. The files `word-push` and `word-publish` are written by the main session after the owner's own word: **never create them in `MAIN/runs/p27/`**, only in a stand-in.

1. **`source-check.sh <mac build.inputs> <dll build.inputs> <ref> [--read tools/untar_checked.py]`** (`-` for a file that does not exist yet). For each core: `head=` is an ancestor of the ref; `clean=yes`; `git diff --name-only <head> <ref>` over its list in plan section 4 is empty; its `patch` lines are as many as the files in `core/patches/` at the ref, and each sum equals the sha256 of that file there (`git show`); the `patch` lines of both cores are equal; `tarball=` equals the source file's line in `SHA256SUMS` of `runs/release/v1.6.0`. One line per check, PASS or FAIL, rc 1 on a FAIL. `--read` accepts a difference in that one file, no other, and prints it as `READ`.
   **Quickest input, and it is real:** `unzip -p` the `build.inputs` out of the two core zips of `MAIN/runs/release/v1.6.0/`, ref `v1.6.0`. Without `--read`: exactly one FAIL, the Mac core and `tools/untar_checked.py` (that file did change after v1.6.0's Mac build). With `--read tools/untar_checked.py`: rc 0, 25 patches.
   **Planted, on copies of those files:** `head=` replaced by a commit that is no ancestor of v1.6.0 (the tip of `p25`) → RED; one digit of one patch sum changed in both files → RED at the comparison with the ref.
2. **`gates-mac.sh`** (from `main/gates5.sh`): the four things of plan step 4 only: gate_f2, e2e, the full suite in parallel parts, `mkfixture.py`. It exports `LAZ_CORE`, `LAZ_HOST`, `LAZ_STOCK_CORE`, `LAZ_CORE_OLD`, `LAZ_CORE_OLD4` and `LAZ_CORE_OLD5=runs/p25/core-lazpy5/azahar_lazpy_libretro.dylib`; the first line of its log and of the suite's log is the core's sha256. After mkfixture: `core_sha256` in `fixture.json` equals that sha, `core_version` ends in `-lazpy.6`, else rc 1. Check only with `bash -n` and the fixture test on `MAIN/runs/release-fixtures/v1.6.0/fixture.json`: RED, "lazpy.5".
3. **`stage.sh <out>`:** clean tree; the last part of `<out>` is `$V`; the command of plan step 9a; when a first staging exists, a `diff` of the two `SHA256SUMS` that allows only the line of `libazahar-py-core-build-$V.tar.gz`; writes `staged.at`.
4. **`pins.py [--check]`:** reads `runs/p27/stage1/v1.8.0/SHA256SUMS`; the edits of plan section 5, `tools/fetch.sh` row, each with its counted match; `REL_TAG_PREV` becomes `v1.0.0`. Run `--check` (it writes nothing) in the `p25` worktree and quote its line. Texts that 1.7.0's release still changes: name them, they are your second look.
5. **`pre.sh`:** the bundle holds HEAD's branch **and** the tag v1.7.0 (`git bundle create ... main v1.7.0`); links the kept `build-core` folder and `dl`; runs `source-check.sh` first, then release_check with `--inherit v1.0.0 --gate-f2 runs/p27/win/gate_f2.txt --pre-push`, the private words on stdin from `runs/p16/bin/needles.txt` (never print them); writes `pre.ok` with HEAD's id only when every line passes, apart from check 12's hits when they are exactly the ones in `check12.accepted` (main fills that file after 1.7.0; missing = none accepted).
6. **`push.sh p1|p2|main|p3`:** key scan and pushcheck as in the model, then the push. `p1`, `p2`: `HEAD:refs/heads/release-1.8.0`; `p1` needs `word-push`, the others `word-publish`. `main`: `HEAD:refs/heads/main`, only if HEAD is the tag's commit and `published.ok` exists. `p3`: `main`, then deletes the branch on GitHub.
   Before each: clean tree, no-reply identity, the marks of plan section 9 (`AZH_ABI_VERSION 12`, `LAZPY_REV=6`, `LIVE_PROTOCOL = 9`, version 1.8.0, v1.7.0 and `origin/main` are ancestors of HEAD).
7. **`publish.sh draft|go`:** as the model, but the pushed commit is compared with `origin/release-1.8.0`, not `origin/main`; needs `word-publish` and `pre.ok`, `install.ok`, `audit.ok`, all with HEAD's id (`install.ok` has one line per machine, `mac <id>` and `pc <id>`). `go` also needs `draft.ok` and `origin/main` as an ancestor; it writes `published.ok`.
8. **The clone wrappers** `clone-mac.sh` and `clone-pc.sh` from the two models: the commands of plan section 8, with `--old5-core`; the Mac one ends with the way back, the refused core and the restore commit in a scratch clone. `p3.py`: the counted replacements of plan section 5, "P3" rows. `bash -n` and `python3 -m py_compile` only.
**Test (one script, `test-dry.sh`, seconds):** a stand-in checkout with a bare `origin`, the marks' files, the tag v1.7.0 and stand-in ok files; `DRY=1`; key scan and pushcheck replaced by a stand-in only here. Green: `p1`, `draft`, `go`, `main` each print their push command. Each of these is refused with its own words: no `word-push`; no `word-publish`; one ok file missing; one ok file of another HEAD; `origin/main` not an ancestor; an unknown argument; `P27_ROOT` without `DRY=1`.
**Planted fault:** take the `origin/main` ancestor test out of `push.sh`: the case must turn RED.
**Done when:** `test-dry.sh` is green, step 1's four runs are quoted, and the report names every line that must be read again against `MAIN/runs/p24/` once 1.7.0 is out.

## T2: a clone check that knows the lazpy.5 core (about 60 calls), now
**Files:** `tools/clone_check.sh`, `tests/python/test_clone_check.py`, `docs/CI.md`, `.github/workflows/macos-live.yml`, `test-linux.yml`, `test-windows-live.yml`, `tests/data/allowed-skips/winlive.txt`, `linuxlive.txt`, `fast.txt`, `tests/python/test_p25_live.py` (the function `_app` only). **Read:** `tests/python/conftest.py:26-72` and `:245-262`.
**Why:** `test_state_cores_live.py` now needs the lazpy.5 core. Under `LAZ_REQUIRE_EMULATOR=1` a missing input **fails** unless `LAZ_OPTIONAL_INPUTS` names it, so today every fresh clone and every live workflow would be red.
**Note:** phase 25's fault runs still use `test_p25_live.py` in worktree `p25-i`. Change only the lines named in step 4, in a commit of its own.

1. **`--old5-core PATH`** sets `LAZ_CORE_OLD5`, in each place `--old4-core` has: `:5` and `:57` usage, `:25` head comment ("the kept lazpy.5 core the state-crossing test loads"), `:56`, `:69`, `:101` (absolute path, cygpath), `:114` (not a file: exit 2), `:173` (the clean environment), `:230` (the note).
2. **`--p16-apps` takes ten files:** add `testapp-tone.elf` to `P16_FILES` (`:115`); `:28-31` and "All nine files" follow. `test_p25_live.py` takes an app only with its `.elf` beside it.
3. **Optional inputs:** `old5_core` after `old4_core` in `macos-live.yml:52`, `test-linux.yml:143`, `test-windows-live.yml:80`, and in `docs/CI.md:53`, where `files_app` is missing too; its sentence below then says "a lazpy.2, a lazpy.4 and a lazpy.5 core". Leave `docs/CI.md:57` (v1.6.0) alone. The same list in the head comments of `linuxlive.txt:2` and `winlive.txt:2`.
4. **Allowed skips.** `winlive.txt:17` and `linuxlive.txt:20` allow `test_state_cores_live.py` to skip by the lazpy.2 core; it now skips by the lazpy.5 one. Replace each by
   `test_state_cores_live.py::* => ^needs_core: .*is missing \(set LAZ_CORE_OLD5 to the kept lazpy\.5 core\).*LAZ_OPTIONAL_INPUTS names old5_core`
   The `test_exact_inputs_live.py` lines above them stay.
   `test_p25_live.py` `_app()` (`:93-100`) reports a missing app with the fixture name `"lazpy_core"`, which no workflow lists: on a runner it **fails**. Give `_missing` the reason `"the source-built test app: run make testapp testapp-tone (needs devkitARM)"` and the name `"source_app"`. Both lists already allow that reason for every file (`*::* => ... (the source-built test app|...`), so they need no new line.
5. **`test_clone_check.py`:** `P16_FILES` (`:78-79`) gets the tenth file and `..._copies_the_nine_files_...` becomes `ten` (also in `fast.txt:43`). The four `old4` tests (`:116-140`, and the option list at `:150`) become parametrised over `("--old4-core", "LAZ_CORE_OLD4")` and `("--old5-core", "LAZ_CORE_OLD5")`; if their names change, `fast.txt:45-46` follow. No new test functions.
6. **One proof of step 4 without an emulator:** `LAZ_REQUIRE_EMULATOR=1`, `LAZ_OPTIONAL_INPUTS` as in the workflow, `LAZ_P25_APPS=<empty folder>`: call `_app("testapp")` in one `python3 -c`, and match the skip text with the pattern of `winlive.txt:39`. Quote it.
**Planted fault:** leave `LAZ_CORE_OLD5` out of the clean environment (`:173`): the "reaches the clean environment" case must turn RED.
**Done when:** `test_clone_check.py` is green, `python3 -I tools/skips_check.py --self-test` passes, the three workflows parse as YAML.

## D: the release notes of 1.8.0 (about 40 calls), waits for phase 26's texts
**Files:** `docs/release-notes/v1.8.0.md` (new). **Read:** `docs/release-notes/v1.7.0.md` (the model) and `v1.6.0.md` (a release with new cores: its Assets, Licence and Windows parts); `docs/USING.md` 12a, 12o, 12p, 14a; `docs/plans/phase-26.md` section 6; plan sections 4 (test app), 5 (gate), 6, 7, 8 (the way back) and 10 (parts that were cut may not be named).
1. Title with "(not yet released)". Order of the model: what it is, the 1.0 promise, "Unofficial", What is new, Upgrading, Tested, Windows, macOS, Assets, Licence and source, Homebrew only, Install.
2. **What is new**, for a user, one line each, every one with its section in USING: the controls of phase 25, the live and picture tools of phase 26. An example that needs `sys=`, `cube=1` or `view=1` says that it needs the test app built from source.
3. **Upgrading:** core lazpy.6 and host ABI 12 go together: fetch both; a live session from an older version is stopped first, a new verb on it says "needs live protocol 9: restart the session: it runs older code"; states of 1.6.0 and 1.7.0 load; a state saved asleep loads in 1.7.0 but does not wake. Going back: the command of plan section 8.
4. **Tested:** no figure from memory. Each gap is written `[figure: step N]`, N = the step of the plan that gives it. The word "attestation": the DLL and the host zips have one, the macOS **core** has none; do not write "macOS host zip has no attestation" (that sentence is only for a host zip built by hand).
5. **Assets:** fourteen files, both cores new; the build archive is `libazahar-py-core-build-v1.8.0.tar.gz`; source, OpenSSL, system archives and test app are v1.0.0's.
6. **Sentences that must stand word for word:** `WIN_PIECES` in `tools/release_check.py:926`, "macOS 15 or later", and from phase 26 "The pictures belong to the app's author. Save them from your own app." Say "button", never "key"; no "rip", no "clean room", no promise about the parts that are out (GPU registers, code writes, lighter states, the service log).
**Test:** one `python3 -I -c` that imports `tools/release_check.py` and gives `windows_wording_findings` and `wording_findings` your text (read their arguments first): no FAIL that names the release notes. Then `docs_check.py`.
**Planted fault:** take one `WIN_PIECES` sentence out: that check must name it.
**Done when:** both are quoted, and the report lists every `[figure: ...]` gap.
