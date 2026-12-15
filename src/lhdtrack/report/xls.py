"""XLS designs: xlsynth's own gates vs yosys+abc and LiveHD on xlsynth's generated RTL.

The `xls` suite (tools/import_xls.py) holds DSLX designs from the xlsynth repository.
xlsynth cannot read Verilog, so the comparison is anchored the other way round:

    X  xlsynth          DSLX -> g8r -> Liberty cells (syn_xlsynth)
    Y  yosys+abc        the RTL xlsynth generated from the same DSLX (syn_yosys_abc)
    A  livehd+abc       same RTL, LiveHD mapper legs with ideal wires (syn_lhdcmp_*_ideal)
    B  livehd+usyn+native_tmap
    C  livehd+usyn+bsyn
    D  livehd+bsyn

Every leg lands on the same OpenSTA endpoint with ideal wires (xlsynth and yosys have
no wire model). Ratios are reference / leg, so above 1 the leg is better. The netlist
of every xlsynth, usyn and bsyn leg is proven against the generated RTL.
"""
from __future__ import annotations

import json
from pathlib import Path

from ..ledger import Ledger, slug
from .bsyn import _f, _lec_verdicts, measurement, ratios
from .rustsys import METRICS, OUTLIER, _ratio_cell, _svg_plot, geomean

TECHS = ("asap7", "sky130")
LEGS = {  # key -> (flow, label, letter)
    "xlsynth": ("syn_xlsynth", "xlsynth", "X"),
    "yosys": ("syn_yosys_abc", "yosys+abc", "Y"),
    "abc": ("syn_lhdcmp_abc_ideal", "livehd+abc", "A"),
    "usyn": ("syn_lhdcmp_usyn_ideal", "livehd+usyn+native_tmap", "B"),
    "usyn_bsyn": ("syn_lhdcmp_usyn_bsyn_ideal", "livehd+usyn+bsyn", "C"),
    "bsyn": ("syn_lhdcmp_bsyn_ideal", "livehd+bsyn", "D"),
}
LEC = {"xlsynth": "lec_xlsynth", "usyn": "lec_lhdcmp_usyn_ideal",
       "usyn_bsyn": "lec_lhdcmp_usyn_bsyn_ideal", "bsyn": "lec_lhdcmp_bsyn_ideal"}
COMPARISONS = (("usyn", "xlsynth"), ("usyn_bsyn", "xlsynth"), ("bsyn", "xlsynth"), ("abc", "xlsynth"),
               ("yosys", "xlsynth"), ("usyn", "yosys"), ("usyn_bsyn", "yosys"), ("bsyn", "yosys"))


def _name(a: str, b: str) -> str:
    return f"{LEGS[a][2]}/{LEGS[b][2]}: {LEGS[a][1]} vs {LEGS[b][1]}"


def latest_run(history: list[dict], host: str, tech: str) -> str | None:
    wanted = {flow for flow, _l, _x in LEGS.values()}
    runs: dict[str, set] = {}
    for r in history:
        if r.get("host") == host and r.get("tech") == tech and r.get("test", "").startswith("xls_"):
            runs.setdefault(r["run_id"], set()).add(r.get("flow"))
    complete = [k for k, v in runs.items() if wanted <= v]
    return max(complete) if complete else None


def analyze(history: list[dict], host: str, tech: str, run: str) -> dict:
    slots: dict[str, dict[str, dict]] = {}
    versions: dict[str, str] = {}
    for r in history:
        if (r.get("host") == host and r.get("run_id") == run and r.get("tech") == tech
                and r.get("test", "").startswith("xls_")):
            slots.setdefault(r["test"], {})[r["flow"]] = r
            versions.update(r.get("versions", {}))
    pairs = []
    for test, rows in sorted(slots.items()):
        m = {k: measurement(rows.get(flow), "opensta") for k, (flow, _l, _x) in LEGS.items()}
        pairs.append({"test": test, "m": m,
                      "ratios": {f"{a}/{b}": ratios(m[a], m[b]) for a, b in COMPARISONS},
                      "lec": {k: _lec_verdicts(rows.get(f)) for k, f in LEC.items()}})
    stats = {}
    for a, b in COMPARISONS:
        name = f"{a}/{b}"
        stats[name] = {}
        for metric in METRICS:
            values = [p["ratios"][name][metric] for p in pairs if metric in p["ratios"][name]]
            stats[name][metric] = {"n": len(values), "geomean": geomean(values),
                                   "better_5pct": sum(v >= 1.05 for v in values),
                                   "worse_5pct": sum(v <= 1 / 1.05 for v in values)}
    return {"host": host, "tech": tech, "run_id": run, "slots": len(pairs), "statistics": stats,
            "versions": {k: versions.get(k, "") for k in ("lhd", "xlsynth_driver", "yosys", "abc", "sta")},
            "pairs": pairs}


def render(reports: list[dict]) -> str:
    from .html import _e, _page, _results_nav

    host = reports[0]["host"]
    body = [_results_nav(host, "synth"),
            '<h1>XLS designs: xlsynth vs yosys+abc and the LiveHD mappers</h1>'
            '<p class="sub">DSLX designs from the xlsynth repository (<code>tools/import_xls.py</code>). '
            'xlsynth has no Verilog front end, so each design is lowered once to RTL by '
            '<code>xlsynth-driver dslx2pipeline</code> (one stage, flopped inputs and outputs). '
            'yosys+abc and LiveHD synthesize that RTL; xlsynth maps the same DSLX with its own '
            'gate flow (<code>dslx-stitch-g8r-pipeline</code> + <code>g8r2gv</code>). All legs '
            'are timed by OpenSTA with ideal wires. Every ratio is <b>reference ÷ leg</b>, so above '
            '1 the leg is better. Synthesis time: xlsynth counts DSLX→gates; the others count RTL→gates.'
            '</p>']
    body.append('<nav class="meta">' + "".join(f'<a class="chip" href="#{r["tech"]}">{r["tech"]}</a>'
                                               for r in reports) + '</nav>')
    for r in reports:
        st = r["statistics"]
        rows = []
        for a, b in COMPARISONS:
            s = st[f"{a}/{b}"]
            f = s["freq"]
            rows.append(f'<tr><td class="l">{_e(_name(a, b))}</td><td>{s["area"]["n"]}</td>'
                        + _ratio_cell(f["geomean"])
                        + f'<td>{f["better_5pct"]} / {f["worse_5pct"]}</td>'
                        + "".join(_ratio_cell(s[m]["geomean"]) for m in ("area", "cells", "time")) + '</tr>')
        body.append(f'<h2 id="{r["tech"]}">{r["tech"].upper()} — run {_e(r["run_id"])}, {r["slots"]} designs</h2>'
                    f'<details><summary>Tool versions</summary><pre>{_e(json.dumps(r["versions"], indent=1))}</pre></details>'
                    '<h3>Geomeans</h3><div class="scroll"><table class="sortable"><thead><tr>'
                    '<th class="l">comparison</th><th>designs</th><th>frequency</th>'
                    '<th>freq: leg better / worse (±5%)</th><th>area</th><th>cells</th>'
                    '<th>synthesis time</th></tr></thead><tbody>' + "".join(rows) + '</tbody></table></div>')
        for a, b in COMPARISONS[:3]:
            name = f"{a}/{b}"
            items = [{"test": p["test"], "ratios": {name: p["ratios"][name]}} for p in r["pairs"]]
            if any(i["ratios"][name].get("freq") for i in items):
                body.append(_svg_plot(_name(a, b), items, name))
        head1 = "".join(f'<th class="g" colspan="4">{x} {_e(lbl)}</th>' for _f2, lbl, x in LEGS.values())
        head1 += '<th class="g" colspan="4">LEC vs RTL (cvc5 / yosys)</th>'
        head2 = "<th>period ps</th><th>area</th><th>cells</th><th>synth s</th>" * len(LEGS)
        head2 += "".join(f"<th>{LEGS[k][2]}</th>" for k in LEC)
        trs = []
        for p in r["pairs"]:
            cells = [f'<td class="l">{_e(p["test"])}</td>']
            for k in LEGS:
                x = p["m"][k]
                if not x.get("sized"):
                    cells.append(f'<td class="g muted" colspan="4" title="{_e(x.get("note", ""))}">{_e(x["status"])}</td>')
                    continue
                cells.append(f'<td class="g">{_f(x["period"])}</td><td>{_f(x["area"], 2)}</td>'
                             f'<td>{_f(x["cells"], 0)}</td><td>{_f(x["synth_s"], 2)}</td>')
            for k in LEC:
                v = p["lec"][k]
                ok = v["native"] == "proven" and v["oracle"] == "proven"
                cls = "good" if ok else ("bad" if "refuted" in (v["native"], v["oracle"]) else "warn")
                cells.append(f'<td class="{cls}">{_e(v["native"])} / {_e(v["oracle"])}</td>')
            trs.append("<tr>" + "".join(cells) + "</tr>")
        body.append('<h3>All designs (OpenSTA, ideal wires)</h3><div class="scroll"><table class="sortable">'
                    f'<thead><tr><th class="l" rowspan="2">design</th>{head1}</tr><tr>{head2}</tr></thead>'
                    f'<tbody>{"".join(trs)}</tbody></table></div>')
        out = [p for p in r["pairs"] if p["ratios"]["usyn/xlsynth"].get("freq", 1) < OUTLIER]
        if out:
            body.append(f'<p class="sub">B/X frequency more than 20% below xlsynth: '
                        + ", ".join(_e(p["test"]) for p in out) + '</p>')
    return _page("XLS designs: xlsynth vs yosys+abc and LiveHD", "".join(body))


def write(root: Path, host: str):
    history = Ledger(root).load(host)
    reports = [analyze(history, host, t, run) for t in TECHS if (run := latest_run(history, host, t))]
    if not reports:
        raise ValueError("no run holds the XLS comparison flows")
    target = root / "target"
    target.mkdir(exist_ok=True)
    html = target / f"results-syn-xls-{slug(host)}.html"
    data = html.with_suffix(".json")
    data.write_text(json.dumps(reports, indent=1, allow_nan=False) + "\n")
    html.write_text(render(reports))
    return html, data


if __name__ == "__main__":
    import argparse
    import socket

    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[3])
    ap.add_argument("--host", default=socket.gethostname().split(".")[0])
    args = ap.parse_args()
    print(*write(args.root, args.host), sep="\n")
