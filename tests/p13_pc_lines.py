"""PC lines 2b, 5 cost, 11 (phase 13 E part 2). Driver: t7.py 2b|5|11 --core-new X [--core-old Y] --app A --out O
One measurement = one subprocess (`one ...`) so each core DLL loads alone."""
import argparse, json, os, statistics, subprocess, sys, time
from pathlib import Path
REPO = Path(__file__).resolve().parents[1]
for sub in ("python", "tests"):
    sys.path.insert(0, str(REPO / sub))
HOT_BASE, COLD_BASE = 0x124ee0, 0x128000


def mk(app, core, work, ctl, **kw):
    import testapp_log
    from libazahar import Emulator, elf
    seed = work / "seed"
    testapp_log.write_control(seed, **ctl)
    e = Path(app).with_suffix(".elf")
    return Emulator(Path(app), work / "run", sd_seed=seed, core=Path(core), elf=e, **kw)


def addrs16(emu):
    return [f"bp_target+{4 * i}" for i in range(8)] + [f"bp_core1+{4 * i}" for i in range(8)]


def one(a):
    work = Path(a.work); work.mkdir(parents=True, exist_ok=True)
    emu = mk(a.app, a.core, work, {"bp": 0}, **({"exact_watch": True} if a.mode == "11" else {}))
    with emu:
        emu.run(60)
        if a.mode == "5":
            for s in addrs16(emu)[: a.n]:
                emu.breakpoints.add(s)
            n_set = len(emu.breakpoints)
        chunks = []
        t0 = time.perf_counter()
        for _ in range(60):
            t = time.perf_counter(); emu.run(10); chunks.append((time.perf_counter() - t) / 10)
        wall = time.perf_counter() - t0
        if a.mode == "11":
            return rss(emu, a)
        print("RESULT " + json.dumps({"median_frame": statistics.median(chunks), "wall": wall,
                                       "bps": len(emu.breakpoints) if a.mode == "5" else 0}))


def rss(emu, a):
    base = emu.stats().peak_rss
    peak = base
    frames = 0
    wl = [(COLD_BASE, 4, "r"), (COLD_BASE + 0x2000, 8, "rw"), (COLD_BASE + 0x4000, 4, "w"), (HOT_BASE, 4, "rw")]
    for k in range(30):
        emu.breakpoints.clear(); emu.watchpoints.clear()
        sites = addrs16(emu)
        for s in (sites if k % 2 == 0 else sites[8:] + sites[:8]):
            emu.breakpoints.add(s)
        for ad, ln, kd in wl:
            emu.watchpoints.add(ad, ln, kd)
        r = emu.run(100)
        frames += r.frames
        if r.stop is not None:
            raise SystemExit(f"unexpected stop at chunk {k}: {r.stop}")
        peak = max(peak, emu.stats().peak_rss)
    print("RESULT " + json.dumps({"base": base, "end": emu.stats().peak_rss, "peak": peak, "frames": frames,
                                   "lists": [len(emu.breakpoints), len(emu.watchpoints)]}))


def run_one(a, core, tag, extra=()):
    cmd = [sys.executable, "-I", str(Path(__file__).resolve()), "one", a.mode, "--app", a.app, "--core", str(core),
           "--work", str(Path(a.out) / tag), *extra]
    return subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)


def res(p):
    out = p.communicate(timeout=1500)[0]
    for line in out.splitlines():
        if line.startswith("RESULT "):
            return json.loads(line[7:])
    raise SystemExit("no RESULT:\n" + out[-2000:])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["2b", "5", "11", "one"])
    ap.add_argument("sub", nargs="?")
    ap.add_argument("--core"); ap.add_argument("--core-new"); ap.add_argument("--core-old")
    ap.add_argument("--app", required=True); ap.add_argument("--out"); ap.add_argument("--work"); ap.add_argument("--n", type=int, default=0)
    a = ap.parse_args()
    if a.mode == "one":
        a.mode = a.sub
        return one(a)
    Path(a.out).mkdir(parents=True, exist_ok=True)
    if a.mode == "2b":
        w = {"old": [], "new": []}; med = {"old": [], "new": []}
        for rep in range(3):
            for k in (("old", "new") if rep % 2 == 0 else ("new", "old")):
                r = res(run_one(a, a.core_old if k == "old" else a.core_new, f"{k}{rep}"))
                w[k].append(r["wall"]); med[k].append(r["median_frame"])
        mo, mn = statistics.median(med["old"]), statistics.median(med["new"])
        wo, wn = statistics.median(w["old"]), statistics.median(w["new"])
        ratio = mn / mo
        print(f"2b: median frame time lazpy.4 {mn*1000:.3f} ms vs lazpy.3 {mo*1000:.3f} ms, ratio {ratio:.4f} (limit 1.02); 600-frame wall {wn:.3f} s vs {wo:.3f} s ratio {wn/wo:.4f}; per-run medians new {[round(x*1000,3) for x in med['new']]} old {[round(x*1000,3) for x in med['old']]}")
        print("2b: " + ("PASS" if ratio <= 1.02 else "FAIL"))
    elif a.mode == "5":
        w = {0: [], 16: []}
        for rep in range(3):
            for n in ((0, 16) if rep % 2 == 0 else (16, 0)):
                r = res(run_one(a, a.core_new, f"n{n}_{rep}", ["--n", str(n)]))
                assert r["bps"] == n, r
                w[n].append(r["median_frame"])
        m0, m16 = statistics.median(w[0]), statistics.median(w[16])
        ratio = m16 / m0
        print(f"5: median frame time 16 bps {m16*1000:.3f} ms vs 0 bps {m0*1000:.3f} ms, ratio {ratio:.4f} (limit 1.05); runs 0 {[round(x*1000,3) for x in w[0]]} 16 {[round(x*1000,3) for x in w[16]]}")
        print("5: " + ("PASS" if ratio <= 1.05 else "FAIL"))
    else:
        ps = [run_one(a, a.core_new, f"c{i}") for i in range(2)]
        rs = [res(p) for p in ps]
        ok = True
        for i, r in enumerate(rs):
            g = (r["end"] - r["base"]) / 1e6
            ok &= g <= 50 and r["frames"] == 3000 and r["lists"] == [16, 4]
            print(f"11: copy {i}: {r['frames']} frames, peak RSS base {r['base']/1e6:.1f} MB end {r['end']/1e6:.1f} MB peak {r['peak']/1e6:.1f} MB, growth {g:.1f} MB (limit 50), lists {r['lists']}")
        print("11: " + ("PASS" if ok else "FAIL"))


main()
