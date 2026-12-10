#!/usr/bin/env python3
"""HTML for the RustSys-gap section of the four-way page: the tests where RustSys beats LiveHD most.

Reads the ledger runs named below (the default run, the LiveHD variants measured on the same
tests) and writes data/rustsys-gap-<host>.json {"gap_html": ...}, which the report embeds.
  rustsys_gap_report.py --base <run> --pib <run> --eq <run> --flat <run> --d1 <run> [--n 15]
"""
from __future__ import annotations

import argparse
import html
import json
import math
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from lhdtrack.report import rustsys as R  # noqa: E402

FLOW = {"usyn": "syn_lhd_verilog_usyn", "abc": "syn_lhd_verilog"}


def load(run: str, flow: str) -> dict:
    out = {}
    for line in (ROOT / "var/runs" / run / "partial.jsonl").read_text().splitlines():
        row = json.loads(line)
        if row["flow"] == flow and row["status"] == "ok":
            m = R.measurement(row)
            if m["usable"]:
                out[(row["test"], row["config"])] = m
    return out


def cause(base, pib, eq, flat, d1, rs):
    """Name what closes the gap: the first fix that gets within 15% of RustSys, else the best one."""
    steps = [("primary-input buffer tree", pib), ("shared-prefix equality", eq),
             ("region boundary (flat)", flat), ("slack traded for area", d1)]
    best = (None, base)
    for name, p in steps:
        if p is not None and p < best[1] * 0.9:
            best = (name, p)
            if p <= rs * 1.15:
                return name
    return best[0] or "structure"


def section(pair: str, runs: dict, rs: dict, n: int) -> str:
    flow = FLOW[pair]
    base = load(runs["base"], flow)
    cols = {"pib": load(runs["pib"], flow)}
    if pair == "usyn":
        cols["eq"] = load(runs["eq"], flow)
        cols["flat"] = load(runs["flat"], flow)
    cols["d1"] = load(runs["d1"], flow)
    final = load(runs["final"], flow) if runs.get("final") else {}
    keys = [k for k in base if k in rs]
    keys.sort(key=lambda k: rs[k]["period"] / base[k]["period"])
    rows = []
    for k in keys[:n]:
        p = {c: (cols[c].get(k) or {}).get("period") for c in cols}
        why = cause(base[k]["period"], p["pib"], p.get("eq"), p.get("flat"), p["d1"], rs[k]["period"])
        fmt = lambda v: f"{v:.0f}" if v else "-"
        fin = (final.get(k) or {}).get("period")
        rows.append(f"<tr><td>{html.escape(k[0])}</td><td>{rs[k]['period']:.0f}</td><td>{base[k]['period']:.0f}</td>"
                    + "".join(f"<td>{fmt(p.get(c))}</td>" for c in ("pib", "eq", "flat", "d1") if c in cols)
                    + (f"<td><b>{fmt(fin)}</b></td>" if final else "")
                    + f"<td>{html.escape(why)}</td></tr>")
    head = ("<th>test</th><th>RustSys ps</th><th>LiveHD ps</th><th>+ input fix</th>"
            + ("<th>+ eq_balance</th><th>+ eq_balance + flat</th>" if pair == "usyn" else "") + "<th>min-delay target</th>" + ("<th>shipped build</th>" if final else "") + "<th>what closes the gap</th>")
    return (f"<h3>livehd-{pair}: the 15 tests where RustSys is furthest ahead (minimum period, ps)</h3>"
            f"<table class='data'><thead><tr>{head}</tr></thead><tbody>{''.join(rows)}</tbody></table>")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--host", default=os.uname().nodename.split(".")[0])
    for name in ("base", "pib", "eq", "flat", "d1"):
        ap.add_argument(f"--{name}", required=True)
    ap.add_argument("--final", help="run measured with the shipped build (input fix + eq_balance default)")
    ap.add_argument("--n", type=int, default=15)
    a = ap.parse_args()
    runs = vars(a)
    rs = load(a.base, "syn_rustsys")
    html_out = "".join(section(p, runs, rs, a.n) for p in ("usyn", "abc"))
    target = ROOT / "data" / f"rustsys-gap-{a.host}.json"
    target.write_text(json.dumps({"gap_html": html_out}, indent=1) + "\n")
    print(target)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
