"""Watch cost re-measure (phase 13 E step 8): C2b's 4 hot words vs an S2-like set (4 words on the pages the app hits
most: its stack page and two data pages), exact_watch on and off, 3 interleaved reps x 600 frames, ratios against
the 0-watch run with the same exact_watch setting. One run = one subprocess. Prints the 1-minute load with each line.
Usage: p13_watch_cost.py --core C --app A --out O [--reps 3]"""
import argparse, json, os, statistics, subprocess, sys, time
from pathlib import Path
REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "python")); sys.path.insert(0, str(REPO / "tests"))
HOT_OFF = 0xEE0       # unused words on the page of g_cheat_word, which the app writes every frame (C2b); the page moves with the test app


def load1():
    try:
        return os.getloadavg()[0]
    except (AttributeError, OSError):
        return 0.0


def sets(sp, cheat):
    HOT_BASE = cheat + HOT_OFF
    return {"0": [], "c2b": [(HOT_BASE + 4 * i, 4, "rw") for i in range(4)],
            "s2like": [(((sp - 0x800) & ~3), 4, "rw"), (HOT_BASE, 4, "rw"), (cheat - 0x10, 4, "rw"), (cheat + 0xF00, 4, "rw")]}


def one(a):
    import testapp_log
    from libazahar import Emulator, elf as _elf
    w = Path(a.work); seed = w / "seed"; testapp_log.write_control(seed, bp=1)
    app = Path(a.app)
    with Emulator(app, w / "run", sd_seed=seed, core=Path(a.core), elf=app.with_suffix(".elf"), exact_watch=(a.exact == "on")) as emu:
        emu.breakpoints.add("bp_target")
        for _ in range(40):
            r = emu.run(10)
            if r.stop is not None:
                break
        else:
            raise SystemExit("no bp stop")
        sp = emu.regs().r[13]
        emu.breakpoints.clear()
        emu.run(5)
        ws = sets(sp, _elf.symbols(app.with_suffix(".elf"))["g_cheat_word"].addr)[a.set]
        for ad, ln, kd in ws:
            emu.watchpoints.add(ad, ln, kd)
        done = stops = 0
        t0 = time.perf_counter()
        while done < 600:
            r = emu.run(600 - done); done += r.frames; stops += r.stop is not None
        wall = time.perf_counter() - t0
        print("RESULT " + json.dumps({"wall": wall, "stops": stops, "sp": sp, "set": [hex(x[0]) for x in ws], "load": load1()}))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--core"); ap.add_argument("--app"); ap.add_argument("--out"); ap.add_argument("--reps", type=int, default=3)
    ap.add_argument("--one"); ap.add_argument("--exact"); ap.add_argument("--set"); ap.add_argument("--work")
    a = ap.parse_args()
    if a.one:
        return one(a)
    cfgs = [(e, s) for e in ("on", "off") for s in ("0", "c2b", "s2like")]
    walls = {c: [] for c in cfgs}; loads = {c: [] for c in cfgs}; stops = {c: 0 for c in cfgs}; info = {}
    for rep in range(a.reps):
        for c in (cfgs if rep % 2 == 0 else cfgs[::-1]):
            p = subprocess.run([sys.executable, "-I", str(Path(__file__).resolve()), "--one", "1", "--core", a.core, "--app", a.app,
                                "--exact", c[0], "--set", c[1], "--work", str(Path(a.out) / f"{c[0]}-{c[1]}-{rep}")],
                               capture_output=True, text=True, timeout=900)
            line = [x for x in p.stdout.splitlines() if x.startswith("RESULT ")]
            if not line:
                print("FAILED", c, p.stdout[-600:], p.stderr[-600:]); continue
            r = json.loads(line[-1][7:]); walls[c].append(r["wall"]); loads[c].append(r["load"]); stops[c] += r["stops"]; info[c] = r["set"]
            print(f"  rep {rep} exact_watch={c[0]} set={c[1]}: {r['wall']:.3f} s, stops {r['stops']}, load1 {r['load']:.0f}", flush=True)
    for e in ("on", "off"):
        base = statistics.median(walls[(e, "0")])
        for s in ("c2b", "s2like"):
            c = (e, s); m = statistics.median(walls[c])
            print(f"WATCHCOST exact_watch={e} set={s}: median {m:.3f} s vs 0 watches {base:.3f} s = ratio {m / base:.2f}; reps {[round(x, 3) for x in walls[c]]} vs {[round(x, 3) for x in walls[(e, '0')]]}; stops {stops[c]}; load1 range {min(loads[c] + loads[(e, '0')]):.0f}-{max(loads[c] + loads[(e, '0')]):.0f}; addrs {info.get(c)}")
main()
