#!/usr/bin/env python3
"""Frequency campaign: named full-suite (or subset) runs of one synthesis flow, and their comparison.

  campaign.py run NAME --flow syn_lhd_verilog_usyn [--set "synth.delay=1 ..."] [--tests a,b] [-j N]
  campaign.py run NAME --flow syn_rustsys [--rustsys-period-ps 50] [--rustsys-args "--effort high"]
  campaign.py cmp REF NAME [NAME ...] [--worst N] [--tests a,b]
Runs are ordinary ledger runs; var/campaign/index.json maps a name to its run id and settings.
In `cmp` every ratio is REF / NAME for period (above 1: NAME is faster) and NAME / REF for area and time.
"""
from __future__ import annotations

import argparse
import fcntl
import json
import math
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from lhdtrack.report import rustsys as R  # noqa: E402

INDEX = ROOT / "var/campaign/index.json"


def index() -> dict:
    return json.loads(INDEX.read_text()) if INDEX.exists() else {}


def load(name: str) -> dict:
    entry = index().get(name)
    out = {}
    if entry is None:  # not started yet: an empty column
        return out
    for line in (ROOT / "var/runs" / entry["run_id"] / "partial.jsonl").read_text().splitlines():
        row = json.loads(line)
        if row["flow"] == entry["flow"] and row["status"] == "ok":
            m = R.measurement(row)
            if m["usable"]:
                out[(row["test"], row["config"])] = m
    return out


def run(a) -> int:
    env = {**os.environ, "PYTHONPATH": str(ROOT / "src"), "PYTHONUNBUFFERED": "1",
           "LHDTRACK_EXTRA_FLOWS": "syn_lhd_verilog_usyn,syn_rustsys"}
    env["LHDTRACK_LHD_SET"] = a.set or ""
    if a.rustsys_period_ps:
        env["LHDTRACK_RUSTSYS_PERIOD_PS"] = a.rustsys_period_ps
    if a.rustsys_args:
        env["LHDTRACK_RUSTSYS_ARGS"] = a.rustsys_args
    if a.lhd_sdc_period_ps:
        env["LHDTRACK_LHD_SDC_PERIOD_PS"] = a.lhd_sdc_period_ps
    cmd = [sys.executable, "-m", "lhdtrack.cli", "-C", str(ROOT), "run", "--tech", "asap7", "--flow", a.flow,
           "--no-report", "--no-cache", "-j", str(a.jobs)]
    for test in (a.tests.split(",") if a.tests else []):
        cmd += ["--test", test]
    proc = subprocess.Popen(cmd, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    run_id = None
    for line in proc.stdout:
        if line.startswith("run ") and run_id is None:
            run_id = line.split()[1]
            INDEX.parent.mkdir(exist_ok=True)
            with open(INDEX.with_suffix(".lock"), "w") as lock:  # campaigns run side by side
                fcntl.flock(lock, fcntl.LOCK_EX)
                data = index()
                data[a.name] = {"run_id": run_id, "flow": a.flow, "set": a.set or "",
                                "lhd_sdc_period_ps": a.lhd_sdc_period_ps or "",
                                "rustsys_period_ps": a.rustsys_period_ps or "", "rustsys_args": a.rustsys_args or ""}
                INDEX.write_text(json.dumps(data, indent=1) + "\n")
            print(a.name, run_id, flush=True)
    return proc.wait()


def gm(values):
    values = [v for v in values if v and v > 0]
    return math.exp(sum(math.log(v) for v in values) / len(values)) if values else float("nan")


def cmp(a) -> int:
    ref = load(a.ref)
    want = set(a.tests.split(",")) if a.tests else None
    print(f"reference {a.ref}: {len(ref)} tests")
    for name in a.names:
        cur = load(name)
        keys = [k for k in ref if k in cur and (want is None or k[0] in want)]
        freq = {k: ref[k]["period"] / cur[k]["period"] for k in keys}
        area = gm(cur[k]["area"] / ref[k]["area"] for k in keys)
        time = gm((cur[k]["synth_s"] or 0) / ref[k]["synth_s"] for k in keys if ref[k]["synth_s"])
        behind = sum(1 for v in freq.values() if v < 0.8)
        print(f"{name:28s} n={len(keys):3d} freq x{gm(freq.values()):.3f} area x{area:.3f} time x{time:.2f} "
              f">20% slower: {behind}")
        if a.worst:
            for k in sorted(keys, key=lambda k: freq[k])[: a.worst]:
                print(f"    {k[0]:58s} {ref[k]['period']:8.1f} vs {cur[k]['period']:8.1f} ps  x{freq[k]:.3f}  "
                      f"area x{cur[k]['area'] / ref[k]['area']:.2f}")
    return 0


def tab(a) -> int:
    """Period (ps) / area of every named campaign, one row per test."""
    runs = {name: load(name) for name in a.names}
    want = set(a.tests.split(",")) if a.tests else None
    keys = sorted({k for run in runs.values() for k in run if want is None or k[0] in want})
    print(f"{'test':34s}" + "".join(f"{name[-14:]:>15s}" for name in a.names))
    for k in keys:
        cells = (f"{runs[n][k]['period']:8.0f}/{runs[n][k]['area']:<6.0f}" if k in runs[n] else f"{'-':>15s}" for n in a.names)
        print(f"{k[0][:33]:34s}" + "".join(cells))
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("name")
    r.add_argument("--flow", required=True)
    r.add_argument("--set")
    r.add_argument("--rustsys-period-ps")
    r.add_argument("--rustsys-args")
    r.add_argument("--lhd-sdc-period-ps")
    r.add_argument("--tests")
    r.add_argument("-j", "--jobs", type=int, default=24)
    c = sub.add_parser("cmp")
    c.add_argument("ref")
    c.add_argument("names", nargs="+")
    c.add_argument("--worst", type=int, default=0)
    c.add_argument("--tests")
    t = sub.add_parser("tab")
    t.add_argument("names", nargs="+")
    t.add_argument("--tests")
    a = ap.parse_args()
    return {"run": run, "cmp": cmp, "tab": tab}[a.cmd](a)


if __name__ == "__main__":
    raise SystemExit(main())
