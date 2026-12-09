#!/usr/bin/env python3
"""Where is RustSys faster than LiveHD? Re-run the worst-gap tests under LiveHD variants.

Picks the N tests with the lowest LiveHD/RustSys frequency ratio from a four-way run,
runs each under the given variants (name=settings) and writes a table:
  gap.py --run <id> --pair usyn --n 15 --variant d1="synth.delay=1" --variant flat="synth.flatten=true"
Rows go to the ledger like every run; results are cached in var/gap/<pair>.json.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tools"))
from lhdtrack.ledger import Ledger  # noqa: E402
from lhdtrack.report.rustsys import analyze  # noqa: E402
from rustsys_followup import FLOW_OF, run_variant  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--host", default=os.uname().nodename.split(".")[0])
    ap.add_argument("--run", required=True)
    ap.add_argument("--pair", choices=("usyn", "abc"), required=True)
    ap.add_argument("--n", type=int, default=15)
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--variant", action="append", default=[], help="name=settings ('retarget' = rustsys period)")
    ap.add_argument("--tests", help="comma list of tests instead of the worst N")
    args = ap.parse_args()
    report = analyze(Ledger(ROOT).load(args.host), args.host, args.run)
    key = f"{args.pair}/rustsys"
    rows = sorted(((p["ratios"][key]["freq"], p) for p in report["pairs"]
                   if p.get("ratios", {}).get(key, {}).get("freq")), key=lambda x: x[0])
    sel = [p for _, p in rows][: args.n]
    if args.tests:
        want = set(args.tests.split(","))
        sel = [p for p in report["pairs"] if p["test"] in want]
    cache = ROOT / "var/gap" / f"{args.pair}.json"
    cache.parent.mkdir(exist_ok=True)
    data = json.loads(cache.read_text()) if cache.exists() else {}
    tasks = []
    for p in sel:
        for v in args.variant:
            name, _, settings = v.partition("=")
            if name == "retarget":
                settings = f"synth.delay={p['m']['rustsys']['period']:.6g}"
            if f"{p['test']}/{name}" not in data:
                tasks.append((p["test"], name, settings))
    with ThreadPoolExecutor(args.jobs) as pool:
        for (test, name, settings), res in zip(tasks, pool.map(
                lambda t: run_variant(t[0], FLOW_OF[args.pair], t[2]), tasks)):
            data[f"{test}/{name}"] = res
            print(test, name, (res or {}).get("period"), (res or {}).get("area"), flush=True)
            cache.write_text(json.dumps(data, indent=1))
    names = [v.partition("=")[0] for v in args.variant]
    print(f"{'test':44s} {'rs':>7s} {'base':>7s} " + " ".join(f"{n:>9s}" for n in names))
    for p in sel:
        m = p["m"]
        cells = [(data.get(f"{p['test']}/{n}") or {}).get("period") for n in names]
        print(f"{p['test'][:44]:44s} {m['rustsys']['period']:7.1f} {m[args.pair]['period']:7.1f} "
              + " ".join(f"{c:9.1f}" if c else f"{'-':>9s}" for c in cells))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
