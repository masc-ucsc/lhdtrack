#!/usr/bin/env python3
"""HTML for the RustSys-gap section of the four-way page, max-frequency profile.

For each LiveHD flow, the tests where RustSys is furthest ahead in the final run, with the LiveHD
period of the earlier builds measured on the same tests (tools/campaign.py names).
Writes data/rustsys-gap-<host>.json {"gap_html": ...}, which lhdtrack.report.rustsys embeds.
  rustsys_gap_maxfreq.py --run <final run> [--n 15]
"""
from __future__ import annotations

import argparse
import html
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tools"))
import campaign as C  # noqa: E402
from lhdtrack.report import rustsys as R  # noqa: E402

FLOWS = {"usyn": ("syn_lhd_verilog_usyn", "usyn_d1_m", "u_n2_mc100"), "abc": ("syn_lhd_verilog", "abc_d1_m", "a_n2_mc100")}


def load(run: str, flow: str) -> dict:
    out = {}
    for line in (ROOT / "var/runs" / run / "partial.jsonl").read_text().splitlines():
        row = json.loads(line)
        if row["flow"] == flow and row["status"] == "ok":
            m = R.measurement(row)
            if m["usable"]:
                out[(row["test"], row["config"])] = m
    return out


def cover_of(run: str, flow: str, key) -> str:
    """The cover the synthesis log says it kept."""
    log = ROOT / "var/work" / run / key[0] / key[1] / "asap7" / flow / "logs" / "synth.log"
    try:
        for line in log.read_text(errors="replace").splitlines():
            if "synth[stats]: covers:" in line:
                return line.split(" mapped and sized, ")[1].split(" kept")[0]
    except OSError:
        pass
    return ""


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    ap.add_argument("--n", type=int, default=15)
    a = ap.parse_args()
    rs = load(a.run, "syn_rustsys")
    parts = []
    for name, (flow, before, trees) in FLOWS.items():
        cur, old, mid = load(a.run, flow), C.load(before), C.load(trees)
        keys = sorted((k for k in cur if k in rs), key=lambda k: rs[k]["period"] / cur[k]["period"])[: a.n]
        rows = []
        for k in keys:
            def ps(table):
                return f"{table[k]['period']:.0f}" if k in table else ""
            rows.append(f"<tr><td>{html.escape(k[0])}</td><td>{rs[k]['period']:.0f}</td><td>{ps(old)}</td><td>{ps(mid)}</td>"
                        f"<td><b>{cur[k]['period']:.0f}</b></td><td>{rs[k]['period'] / cur[k]['period']:.2f}</td>"
                        f"<td>{cur[k]['area'] / rs[k]['area']:.2f}</td><td>{html.escape(cover_of(a.run, flow, k))}</td></tr>")
        parts.append(f"<h3>livehd-{name}: the {a.n} tests where RustSys is furthest ahead (minimum period, ps)</h3>"
                     "<table class='data'><thead><tr><th>test</th><th>RustSys ps</th><th>LiveHD, mapper trees</th>"
                     "<th>+ delay trees, design sizing</th><th>+ covers (this run)</th><th>frequency vs RustSys</th>"
                     "<th>area vs RustSys</th><th>cover kept</th></tr></thead><tbody>" + "".join(rows) + "</tbody></table>")
    host = __import__("socket").gethostname().split(".")[0]
    out = ROOT / "data" / f"rustsys-gap-{host}.json"
    out.write_text(json.dumps({"gap_html": "".join(parts)}) + "\n")
    print(out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
