#!/usr/bin/env python3
"""Re-run LiveHD on the frequency outliers of the four-way ASAP7 comparison.

For every test where livehd-abc or livehd-usyn is more than 20% below yosys+abc or
rustsys in frequency, re-synthesize that test with LiveHD under three variants and
record what each one does to the OpenSTA minimum period and area:

  retarget  synth.delay = the reference's own minimum period. LiveHD maps to the SDC
            period as a budget and trades remaining slack for area, so a loose SDC is
            not a failure by itself; this asks whether it can reach the reference.
  boundary  synth.boundary=true: size every region against the real loads beyond
            its partition boundary.
  flat      synth.flatten=true: map the design as one region (no region boundaries).

Rows go to the ledger like every run; the summary is written to
target/results-syn-rustsys-followup-<host>.json for the comparison page.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from lhdtrack.report.rustsys import PLOTS, analyze, verdict  # noqa: E402
from lhdtrack.ledger import Ledger, slug  # noqa: E402

_START = threading.Lock()
FLOW_OF = {"abc": "syn_lhd_verilog", "usyn": "syn_lhd_verilog_usyn"}


def run_variant(test: str, flow: str, settings: str) -> dict | None:
    env = {**os.environ, "LHDTRACK_EXTRA_FLOWS": "syn_lhd_verilog_usyn",
           "LHDTRACK_LHD_SET": settings, "PYTHONPATH": str(ROOT / "src")}
    cmd = [sys.executable, "-m", "lhdtrack.cli", "-C", str(ROOT), "run", "--test", test,
           "--tech", "asap7", "--flow", flow, "--no-report"]
    with _START:  # run ids have one-second resolution: never start two runs in the same second
        proc = subprocess.Popen(cmd, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        time.sleep(2.5)
    out, _ = proc.communicate()
    proc = subprocess.CompletedProcess(cmd, proc.returncode, out, "")
    run_id = next((ln.split()[1] for ln in proc.stdout.splitlines() if ln.startswith("run ")), None)
    if not run_id:
        return None
    partial = ROOT / "var/runs" / run_id / "partial.jsonl"
    for line in partial.read_text().splitlines():
        row = json.loads(line)
        if row.get("flow") == flow and row.get("test") == test:
            q, s = row.get("qor", {}), row.get("sta", {})
            return {"status": row.get("status"), "period": s.get("opensta_ns"),
                    "wns": s.get("wns_ns"), "area": q.get("area_um2"), "cells": q.get("cells"),
                    "run_id": run_id, "settings": settings}
    return None


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--host", default=os.uname().nodename.split(".")[0])
    ap.add_argument("--run", required=True, help="run id of the four-way comparison")
    ap.add_argument("--jobs", type=int, default=3)
    ap.add_argument("--limit", type=int, default=0, help="only the first N flagged tests")
    args = ap.parse_args()
    history = Ledger(ROOT).load(args.host)
    report = analyze(history, args.host, args.run)
    by = {(p["test"], p["config"]): p for p in report["pairs"]}
    tasks: list[tuple[str, str, str, str, str]] = []  # test, lhd key, variant, settings, ref
    structural = set()
    for a, b in PLOTS:
        for test, config, _f in report["outliers"][f"{a}/{b}"]:
            p = by[(test, config)]
            kind = verdict(p, a, b)
            # Pure area-for-frequency trades against rustsys are not LiveHD defects.
            if kind == "meets SDC, smaller area" or (b == "rustsys" and kind != "misses SDC"):
                continue
            tasks.append((test, a, f"retarget:{b}", f"synth.delay={p['m'][b]['period']:.6g}", b))
            if kind == "misses SDC":
                structural.add((test, a))
    for test, a in sorted(structural):
        tasks.append((test, a, "boundary", "synth.boundary=true", ""))
        tasks.append((test, a, "flat", "synth.flatten=true", ""))
    if args.limit:
        keep = sorted({t for t, *_ in tasks})[: args.limit]
        tasks = [t for t in tasks if t[0] in keep]
    out: dict[str, dict] = {}

    def one(task):
        test, key, variant, settings, _ref = task
        return task, run_variant(test, FLOW_OF[key], settings)

    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        for (test, key, variant, settings, _ref), result in pool.map(one, tasks):
            out.setdefault(f"{key}/{test}", {})[variant] = result
            print(f"{key:5s} {test:40s} {variant:16s} "
                  f"{(result or {}).get('period')} {(result or {}).get('area')}", flush=True)
    target = ROOT / "target" / f"results-syn-rustsys-followup-{slug(args.host)}.json"
    target.write_text(json.dumps({"run_id": args.run, "variants": out}, indent=1) + "\n")
    print(target)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
