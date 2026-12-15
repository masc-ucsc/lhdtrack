"""LiveHD mapper comparison: yosys+abc and LiveHD abc, usyn+native_tmap, usyn+bsyn, bsyn.

`make bsyn` measures six LiveHD configurations (flows/lib/lhd_compare.py) under two
timing profiles, the yosys+abc baseline, and an exact-netlist LEC of every usyn and
bsyn leg, on each staged technology. This page renders the latest complete run per
technology. Every ratio is reference / leg, so above 1 the leg is better:

    frequency   ref period / leg period
    area        ref area   / leg area
    cells       ref cells  / leg cells
    time        ref synthesis seconds / leg synthesis seconds

The physical-proxy profile is judged with LiveHD's fast STA (the timer the
mappers optimize, with the technology wire model). The ideal-wire profile is
judged with OpenSTA, the same judge yosys+abc gets, so yosys+abc frequency
ratios are reported against the ideal-wire legs only. Area, cells and time
compare against yosys+abc in both profiles.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

from ..ledger import Ledger, slug
from .rustsys import METRICS, OUTLIER, _ratio_cell, _svg_plot, geomean, synth_ms

TECHS = ("asap7", "sky130")
YOSYS = "syn_yosys_abc"
# key -> (label, letter, diagnostic); mirrors flows/lib/lhd_compare.py CONFIGS.
CONFIGS = {
    "abc": ("livehd+abc", "A", False),
    "usyn": ("livehd+usyn+native_tmap", "B", False),
    "usyn_bsyn": ("livehd+usyn+bsyn", "C", False),
    "bsyn": ("livehd+bsyn", "D", False),
    "usyn_bsyn_nopeep": ("livehd+usyn+bsyn_nopeephole", "E", True),
    "bsyn_clean": ("livehd+bsyn_clean", "F", True),
}
LEC_CONFIGS = ("usyn", "usyn_bsyn", "bsyn")
PROFILES = {
    "phys": ("Physical proxy (primary)", "LiveHD fast STA"),
    "ideal": ("Ideal wires (OpenSTA comparison)", "OpenSTA"),
}
# (leg, reference, note): Y is yosys+abc.
COMPARISONS = (
    ("usyn", "yosys", ""), ("usyn_bsyn", "yosys", ""), ("bsyn", "yosys", ""), ("abc", "yosys", ""),
    ("usyn", "abc", ""), ("usyn_bsyn", "abc", ""), ("bsyn", "abc", ""),
    ("usyn_bsyn", "usyn", "backward synthesis on top of USYN"),
    ("bsyn", "usyn_bsyn", "BSYN without USYN"),
    ("usyn_bsyn_nopeep", "abc", "diagnostic"), ("bsyn_clean", "abc", "diagnostic"),
    ("usyn_bsyn_nopeep", "usyn_bsyn", "diagnostic"), ("bsyn_clean", "bsyn", "diagnostic"),
)
KEY_COMPARISONS = (("usyn_bsyn", "usyn"), ("bsyn", "usyn_bsyn"), ("usyn", "abc"),
                   ("usyn_bsyn", "abc"), ("bsyn", "abc"), ("abc", "yosys"), ("usyn", "yosys"),
                   ("usyn_bsyn", "yosys"), ("bsyn", "yosys"))
PLOTS = (("usyn", "yosys"), ("usyn_bsyn", "yosys"), ("bsyn", "yosys"),
         ("usyn", "abc"), ("usyn_bsyn", "abc"), ("bsyn", "abc"), ("usyn_bsyn", "usyn"))
TABLE_RATIOS = (("abc", "yosys"), ("usyn", "yosys"), ("usyn_bsyn", "yosys"), ("bsyn", "yosys"),
                ("usyn", "abc"), ("usyn_bsyn", "usyn"), ("bsyn", "usyn_bsyn"))


def flow(config: str, profile: str) -> str:
    return f"syn_lhdcmp_{config}_{profile}"


def lec_flow(config: str, profile: str) -> str:
    return f"lec_lhdcmp_{config}_{profile}"


def letter(key: str) -> str:
    return "Y" if key == "yosys" else CONFIGS[key][1]


def label(key: str) -> str:
    return "yosys+abc" if key == "yosys" else CONFIGS[key][0]


def _opensta_ps(row: dict) -> float | None:
    sta = row.get("sta", {})
    v = sta.get("opensta_ns")
    if not isinstance(v, (int, float)) or v <= 0:
        return None
    return float(v) * (1000.0 if sta.get("time_unit", "ps") == "ns" else 1.0)


def measurement(row: dict | None, judge: str) -> dict:
    """judge: 'lhd' (LiveHD fast STA achieved period) or 'opensta'."""
    if not row:
        return {"status": "missing", "usable": False}
    q = row.get("qor", {})
    ms = synth_ms(row)
    if judge == "lhd":
        period = (q.get("lhd_sta") or {}).get("achieved_ps")
        wns = (q.get("lhd_sta") or {}).get("slack_ps")
    else:
        period = _opensta_ps(row)
        wns = row.get("sta", {}).get("wns_ns")
    out = {"status": row.get("status", "missing"), "note": (row.get("note") or "")[:200],
           "period": period, "wns": wns, "area": q.get("area_um2"), "cells": q.get("cells"),
           "synth_s": ms / 1000 if ms is not None else None,
           "settings": (q.get("lhdcmp") or {}).get("settings"),
           "policy": q.get("synth_policy")}
    out["usable"] = (out["status"] == "ok" and isinstance(period, (int, float)) and period > 0
                     and bool(out["cells"]) and bool(out["area"]))
    # Area, cells and time stay comparable without a timing judge.
    out["sized"] = out["status"] == "ok" and bool(out["cells"]) and bool(out["area"])
    return out


def ratios(m: dict, ref: dict, freq: bool = True) -> dict:
    out: dict[str, float] = {}
    if freq and m.get("usable") and ref.get("usable"):
        out["freq"] = ref["period"] / m["period"]
    if m.get("sized") and ref.get("sized"):
        out["area"] = ref["area"] / m["area"]
        out["cells"] = ref["cells"] / m["cells"]
        if m.get("synth_s") and ref.get("synth_s"):
            out["time"] = ref["synth_s"] / m["synth_s"]
    return out


def latest_run(history: list[dict], host: str, tech: str) -> str | None:
    """The newest run that measured every main leg of both profiles on this technology."""
    wanted = {flow(c, p) for c, (_l, _x, diag) in CONFIGS.items() if not diag for p in PROFILES}
    runs: dict[str, set] = {}
    for r in history:
        if r.get("host") == host and r.get("tech") == tech and r.get("flow", "").startswith("syn_lhdcmp_"):
            runs.setdefault(r["run_id"], set()).add(r["flow"])
    complete = [k for k, v in runs.items() if wanted <= v]
    return max(complete) if complete else None


def _lec_verdicts(row: dict | None) -> dict:
    if not row:
        return {"native": "not run", "oracle": "not run"}
    if row.get("status") not in ("ok", None) and not row.get("lec_verilog_result"):
        return {"native": row.get("status", "error"), "oracle": row.get("status", "error")}
    return {"native": (row.get("lec_verilog_result") or {}).get("verdict", "none"),
            "oracle": (row.get("lec_aux_result") or {}).get("verdict", "none")}


def analyze(history: list[dict], host: str, tech: str, run: str) -> dict:
    slots: dict[tuple[str, str], dict[str, dict]] = {}
    versions: dict[str, str] = {}
    for r in history:
        if r.get("host") != host or r.get("run_id") != run or r.get("tech") != tech:
            continue
        if r.get("suite") == "xls" or r.get("test", "").startswith("xls_"):
            continue  # XLS-generated RTL has its own page (report/xls.py)
        name = r.get("flow", "")
        if name == YOSYS or name.startswith(("syn_lhdcmp_", "lec_lhdcmp_")):
            slots.setdefault((r["test"], r.get("config", "default")), {})[name] = r
            if name.startswith("syn_lhdcmp_"):
                versions.update(r.get("versions", {}))
    # yosys+abc is a cached baseline: a run reuses it, but it is also recorded in the run.
    pairs = []
    for (test, config), rows in sorted(slots.items()):
        entry = {"test": test, "config": config, "profiles": {}, "lec": {}}
        for profile in PROFILES:
            judge = "lhd" if profile == "phys" else "opensta"
            m = {c: measurement(rows.get(flow(c, profile)), judge) for c in CONFIGS}
            m["yosys"] = measurement(rows.get(YOSYS), "opensta")
            rat = {}
            for a, b, _n in COMPARISONS:
                # yosys+abc frequency is an OpenSTA number: compare it with OpenSTA legs only.
                rat[f"{a}/{b}"] = ratios(m[a], m[b], freq=not (b == "yosys" and profile == "phys"))
            entry["profiles"][profile] = {"m": m, "ratios": rat}
            for c in LEC_CONFIGS:
                entry["lec"][f"{c}_{profile}"] = _lec_verdicts(rows.get(lec_flow(c, profile)))
        pairs.append(entry)
    stats: dict = {}
    outliers: dict = {}
    for profile in PROFILES:
        stats[profile] = {}
        outliers[profile] = {}
        for a, b, _n in COMPARISONS:
            name = f"{a}/{b}"
            stats[profile][name] = {}
            for metric in METRICS:
                values = [p["profiles"][profile]["ratios"][name][metric] for p in pairs
                          if metric in p["profiles"][profile]["ratios"][name]]
                stats[profile][name][metric] = {
                    "n": len(values), "geomean": geomean(values),
                    "better_5pct": sum(v >= 1.05 for v in values),
                    "worse_5pct": sum(v <= 1 / 1.05 for v in values),
                    "slower_20pct": sum(v <= 1 / 1.2 for v in values)}
            outliers[profile][name] = sorted(
                [p for p in pairs if p["profiles"][profile]["ratios"][name].get("freq", 1.0) < OUTLIER],
                key=lambda p: p["profiles"][profile]["ratios"][name]["freq"])
    coverage = {profile: {key: {"ok": sum(1 for p in pairs if p["profiles"][profile]["m"][key]["usable"]),
                                "other": sum(1 for p in pairs if not p["profiles"][profile]["m"][key]["usable"])}
                          for key in [*CONFIGS, "yosys"]} for profile in PROFILES}
    lec = {}
    for key in (f"{c}_{p}" for c in LEC_CONFIGS for p in PROFILES):
        for checker in ("native", "oracle"):
            counts: dict[str, int] = {}
            for p in pairs:
                v = p["lec"][key][checker]
                counts[v] = counts.get(v, 0) + 1
            lec[f"{key}/{checker}"] = counts
    settings = {}
    for profile in PROFILES:
        for c in CONFIGS:
            for p in pairs:
                s = p["profiles"][profile]["m"][c].get("settings")
                if s:
                    settings[f"{c}_{profile}"] = s
                    break
    return {"host": host, "tech": tech, "run_id": run, "slots": len(pairs),
            "versions": {k: versions.get(k, "") for k in ("lhd", "yosys", "yosys_slang", "abc", "sta")},
            "coverage": coverage, "lec": lec, "settings": settings, "statistics": stats,
            "pairs": pairs,
            "outliers": {pr: {k: [(p["test"], p["config"], p["profiles"][pr]["ratios"][k]["freq"]) for p in v]
                              for k, v in d.items()} for pr, d in outliers.items()}}


# ------------------------------------------------------------------ page ----
def _f(v, digits=1):
    return "—" if v is None else f"{v:,.{digits}f}"


def _cmp_name(a: str, b: str) -> str:
    return f"{letter(a)}/{letter(b)}: {label(a)} vs {label(b)}"


def _key_table(report: dict) -> str:
    from .html import _e

    head = "".join(f'<th class="g" colspan="4">{_e(PROFILES[p][0])} · {_e(PROFILES[p][1])}</th>'
                   for p in PROFILES)
    sub = "<th>frequency</th><th>area</th><th>cells</th><th>time</th>" * len(PROFILES)
    rows = []
    for a, b in KEY_COMPARISONS:
        cells = []
        for profile in PROFILES:
            st = report["statistics"][profile][f"{a}/{b}"]
            cells += [_ratio_cell(st[m]["geomean"]) for m in METRICS]
        rows.append(f'<tr><td class="l">{_e(_cmp_name(a, b))}</td>{"".join(cells)}</tr>')
    return ('<div class="scroll"><table><thead><tr><th class="l" rowspan="2">comparison</th>'
            f'{head}</tr><tr>{sub}</tr></thead><tbody>{"".join(rows)}</tbody></table></div>')


def _profile_section(report: dict, profile: str) -> str:
    from .html import _e

    title, judge = PROFILES[profile]
    stats = report["statistics"][profile]
    out = [f'<h3>{_e(title)}: timed with {_e(judge)}</h3>']
    if profile == "phys":
        out.append('<p class="sub">Period = the achieved period LiveHD fast STA reports for the '
                   'timing target, with the technology wire model. yosys+abc has no LiveHD timing, '
                   'so its frequency column appears only in the ideal-wire profile.</p>')
    else:
        out.append('<p class="sub">Period = the OpenSTA SDC minimum period with ideal wires, '
                   'the same judge as yosys+abc.</p>')
    rows = []
    for a, b, note in COMPARISONS:
        st = stats[f"{a}/{b}"]
        if not st["area"]["n"]:
            continue
        name = _cmp_name(a, b) + (f" ({note})" if note else "")
        f = st["freq"]
        rows.append(f'<tr><td class="l">{_e(name)}</td><td>{st["area"]["n"]}</td>'
                    + _ratio_cell(f["geomean"])
                    + (f'<td>{f["better_5pct"]} / {f["worse_5pct"]}</td>' if f["n"] else '<td class="muted">—</td>')
                    + _ratio_cell(st["area"]["geomean"]) + _ratio_cell(st["cells"]["geomean"])
                    + _ratio_cell(st["time"]["geomean"])
                    + f'<td>{st["time"]["slower_20pct"]}</td></tr>')
    out.append('<div class="scroll"><table class="sortable"><thead><tr><th class="l">comparison</th>'
               '<th>tests</th><th>frequency</th><th>freq: leg better / worse (±5%)</th><th>area</th>'
               '<th>cells</th><th>synthesis time</th><th>≥20% slower than ref</th></tr></thead><tbody>'
               + "".join(rows) + '</tbody></table></div>')
    # Plots.
    out.append('<h4>Normalized plots</h4><p class="sub">Each dot is a test; the polyline is '
               'frequency. Above the black line the leg is better than the reference.</p>')
    for a, b in PLOTS:
        name = f"{a}/{b}"
        items = [{"test": p["test"], "ratios": {name: p["profiles"][profile]["ratios"][name]}}
                 for p in report["pairs"]]
        if not any(i["ratios"][name].get("freq") for i in items):
            continue
        out.append(_svg_plot(_cmp_name(a, b), items, name))
    # Outliers.
    out.append(f'<h4>Frequency outliers (more than {round((1 - OUTLIER) * 100)}% below the reference)</h4>')
    for a, b in (("usyn", "abc"), ("usyn_bsyn", "abc"), ("bsyn", "abc"),
                 ("usyn", "yosys"), ("usyn_bsyn", "yosys"), ("bsyn", "yosys")):
        name = f"{a}/{b}"
        bad = [p for p in report["pairs"] if p["profiles"][profile]["ratios"][name].get("freq", 1.0) < OUTLIER]
        if not stats[name]["freq"]["n"]:
            continue
        bad.sort(key=lambda p: p["profiles"][profile]["ratios"][name]["freq"])
        out.append(f'<p><b>{_e(_cmp_name(a, b))}</b>: {len(bad)}</p>')
        if not bad:
            continue
        rows = []
        for p in bad:
            m = p["profiles"][profile]["m"]
            r = p["profiles"][profile]["ratios"][name]
            wns = m[a].get("wns")
            sdc = "misses SDC" if isinstance(wns, (int, float)) and wns < 0 else "meets SDC"
            rows.append(f'<tr><td class="l">{_e(p["test"])}</td>{_ratio_cell(r.get("freq"))}'
                        f'{_ratio_cell(r.get("area"))}<td>{_f(m[a]["period"])}</td>'
                        f'<td>{_f(m[b]["period"])}</td><td class="l">{sdc}</td></tr>')
        out.append('<div class="scroll"><table class="sortable"><thead><tr><th class="l">test</th>'
                   f'<th>freq ratio</th><th>area ratio</th><th>period ps {letter(a)}</th>'
                   f'<th>period ps {letter(b)}</th><th class="l">SDC</th></tr></thead><tbody>'
                   + "".join(rows) + '</tbody></table></div>')
    # All tests.
    keys = ["yosys", *CONFIGS]
    head1 = "".join(f'<th class="g" colspan="4">{letter(k)} {_e(label(k))}</th>' for k in keys)
    head1 += "".join(f'<th class="g" colspan="2">{letter(a)}/{letter(b)}</th>' for a, b in TABLE_RATIOS)
    head1 += '<th class="g" colspan="3">LEC (cvc5 / yosys)</th>'
    head2 = "<th>period</th><th>area</th><th>cells</th><th>synth s</th>" * len(keys)
    head2 += "<th>freq</th><th>time</th>" * len(TABLE_RATIOS)
    head2 += "".join(f"<th>{letter(c)}</th>" for c in LEC_CONFIGS)
    body = []
    for p in report["pairs"]:
        m = p["profiles"][profile]["m"]
        cells = [f'<td class="l">{_e(p["test"] if p["config"] == "default" else p["test"] + "/" + p["config"])}</td>']
        for k in keys:
            x = m[k]
            if not x.get("sized"):
                cells.append(f'<td class="g muted" colspan="4" title="{_e(x.get("note", ""))}">{_e(x["status"])}</td>')
                continue
            period = x["period"] if (k != "yosys" or profile == "ideal") else None
            cells.append(f'<td class="g">{_f(period)}</td><td>{_f(x["area"], 2)}</td>'
                         f'<td>{_f(x["cells"], 0)}</td><td>{_f(x["synth_s"], 2)}</td>')
        for a, b in TABLE_RATIOS:
            r = p["profiles"][profile]["ratios"][f"{a}/{b}"]
            cells.append(_ratio_cell(r.get("freq")))
            cells.append(_ratio_cell(r.get("time")))
        for c in LEC_CONFIGS:
            v = p["lec"][f"{c}_{profile}"]
            ok = v["native"] == "proven" and v["oracle"] == "proven"
            refuted = "refuted" in (v["native"], v["oracle"])
            cls = "good" if ok else ("bad" if refuted else "warn")
            cells.append(f'<td class="{cls}">{_e(v["native"])} / {_e(v["oracle"])}</td>')
        body.append("<tr>" + "".join(cells) + "</tr>")
    out.append(f'<h4>All tests ({_e(judge)})</h4><p class="sub">period ps (frequency = 1/period); '
               'sub-columns: area µm², cells, synthesis seconds. E and F are diagnostics.</p>'
               '<div class="scroll"><table class="sortable"><thead><tr><th class="l" rowspan="2">test</th>'
               f'{head1}</tr><tr>{head2}</tr></thead><tbody>{"".join(body)}</tbody></table></div>')
    return "".join(out)


def _lec_table(report: dict) -> str:
    from .html import _e

    verdicts = sorted({v for counts in report["lec"].values() for v in counts})
    rows = []
    for c in LEC_CONFIGS:
        for p in PROFILES:
            for checker, name in (("native", "lhd lec (cvc5)"), ("oracle", "lgcheck (yosys)")):
                counts = report["lec"][f"{c}_{p}/{checker}"]
                rows.append(f'<tr><td class="l">{letter(c)} {_e(label(c))}</td><td class="l">{p}</td>'
                            f'<td class="l">{name}</td>'
                            + "".join(f'<td class="{"good" if v == "proven" and counts.get(v) else "bad" if v == "refuted" and counts.get(v) else ""}">'
                                      f'{counts.get(v, 0)}</td>' for v in verdicts) + '</tr>')
    return ('<div class="scroll"><table><thead><tr><th class="l">leg</th><th class="l">profile</th>'
            '<th class="l">checker</th>' + "".join(f'<th>{_e(v)}</th>' for v in verdicts)
            + '</tr></thead><tbody>' + "".join(rows) + '</tbody></table></div>')


def render(reports: list[dict]) -> str:
    from .html import _e, _page, _results_nav

    host = reports[0]["host"]
    body = [_results_nav(host, "synth"),
            '<h1>LiveHD mappers vs yosys+abc: usyn+native_tmap, usyn+bsyn, bsyn, livehd+abc</h1>'
            '<p class="sub">One run per technology: the same tests, Liberty, SDC and SDC-derived '
            '<code>synth.delay</code> for every configuration. Every ratio is <b>reference ÷ leg</b>, '
            'so above 1 the leg is better. Synthesis time is the wall time of the synthesis process '
            'from parallel jobs on one host; treat differences under ~20% as noise. Y is yosys+abc '
            '(stock <code>synth -flatten</code> + <code>abc -D</code>, timed by OpenSTA); A–D are the '
            'regular LiveHD comparison; E and F are diagnostics. LEC proves the exact emitted netlist of '
            'every B, C and D leg against the original RTL with two independent checkers.</p>']
    body.append('<nav class="meta">' + "".join(f'<a class="chip" href="#{r["tech"]}">{r["tech"]}</a>'
                                               for r in reports) + '</nav>')
    for r in reports:
        meta = {"run": r["run_id"], "tests": r["slots"], "versions": r["versions"],
                "common": "lhd synth --reader slang --set lhd.incremental=false --set synth.liberty=<tech> "
                          "--set synth.sdc=<test SDC> --set synth.delay=<SDC period> --set pass.satopt=true",
                "configurations": {f"{letter(c)} {label(c)}": " ".join(r["settings"].get(f"{c}_phys", []))
                                   for c in CONFIGS},
                "profiles": {PROFILES[p][0]: " ".join(
                    s for s in r["settings"].get(f"abc_{p}", []) if not s.startswith(("lhd.", "pass.usyn")))
                    + f"; judged with {PROFILES[p][1]}" for p in PROFILES},
                "coverage": r["coverage"]}
        body.append(f'<h2 id="{r["tech"]}">{r["tech"].upper()} — run {_e(r["run_id"])}, '
                    f'{r["slots"]} test/configs</h2>'
                    f'<details><summary>Tools, options and coverage</summary><pre>'
                    f'{_e(json.dumps(meta, indent=1))}</pre></details>'
                    '<h3>Key comparisons (geomean)</h3><p class="sub">C/B measures what backward '
                    'synthesis adds on top of USYN + the native mapper; D/C how far BSYN alone still is '
                    'from replacing USYN; */Y places each LiveHD mapper against yosys+abc.</p>'
                    + _key_table(r)
                    + '<h3>Correctness: exact-netlist LEC</h3><p class="sub">Each usyn/bsyn netlist '
                    'that was measured is proven against the original RTL with <code>lhd lec</code> '
                    '(cvc5) and independently with lgcheck (yosys). Any refutation is a bug.</p>'
                    + _lec_table(r)
                    + "".join(_profile_section(r, p) for p in PROFILES))
    return _page("LiveHD mappers vs yosys+abc", "".join(body))


def write(root: Path, host: str, runs: dict[str, str] | None = None):
    history = Ledger(root).load(host)
    reports = []
    for tech in TECHS:
        run = (runs or {}).get(tech) or latest_run(history, host, tech)
        if run:
            reports.append(analyze(history, host, tech, run))
    if not reports:
        raise ValueError("no run holds the LiveHD mapper comparison flows")
    target = root / "target"
    target.mkdir(exist_ok=True)
    html = target / f"results-syn-bsyn-{slug(host)}.html"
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
    ap.add_argument("--run", action="append", default=[], help="TECH=RUN_ID")
    args = ap.parse_args()
    print(*write(args.root, args.host, dict(r.split("=", 1) for r in args.run)), sep="\n")
