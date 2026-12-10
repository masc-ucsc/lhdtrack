"""Four-way ASAP7 synthesis comparison: yosys+abc, LiveHD+abc, LiveHD+usyn, RustSys.

One run of the same tests, Liberty and SDC through every synthesis flow, all
landing on the same OpenSTA endpoint. LiveHD (abc and usyn) is normalized
against the yosys+abc baseline and against RustSys in four plots. Every ratio is
oriented so that ABOVE 1 means LiveHD is better:

    frequency   ref period / LiveHD period   (OpenSTA minimum period)
    area        ref area   / LiveHD area
    cells       ref cells  / LiveHD cells
    synthesis   ref seconds / LiveHD seconds (the synthesis process, not QoR)

A LiveHD result whose frequency is more than 20% below a reference is listed as
an outlier; the page records what was found for each one.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

from ..ledger import Ledger, slug

TECH = "asap7"
FLOWS = {  # key -> (flow name, label, colour)
    "yosys": ("syn_yosys_abc", "yosys+abc", "#6b7280"),
    "abc": ("syn_lhd_verilog", "livehd-abc", "#2563eb"),
    "usyn": ("syn_lhd_verilog_usyn", "livehd-usyn", "#059669"),
    "rustsys": ("syn_rustsys", "rustsys", "#c2410c"),
}
# Extra reference leg, measured in its own (later) run: RustSys without a clock target.
EXTRA = ("rustsys0", "syn_rustsys_default", "rustsys default", "#9a3412")
# (measured, reference): the four plots the page promises.
PLOTS = (("usyn", "yosys"), ("usyn", "rustsys"), ("abc", "yosys"), ("abc", "rustsys"))
METRICS = ("freq", "area", "cells", "time")
METRIC_LABEL = {"freq": "frequency", "area": "area", "cells": "cells", "time": "synthesis time"}
METRIC_COLOR = {"freq": "#1d4ed8", "area": "#d97706", "cells": "#7c3aed", "time": "#059669"}
OUTLIER = 0.80  # LiveHD frequency below 80% of the reference


def synth_ms(row: dict) -> float | None:
    """Wall time of the synthesis process: one number per tool, QoR collection excluded."""
    times = row.get("time_ms", {})
    invocation = row.get("qor", {}).get("timing_breakdown", {}).get("synthesis_invocation", {})
    if invocation.get("wall_ms"):
        return float(invocation["wall_ms"])
    if "synth" in times:
        return float(times["synth"])
    values = [times[k] for k in ("frontend", "compile", "color", "map") if k in times]
    return float(sum(values)) if values else None


def measurement(row: dict | None) -> dict:
    if not row:
        return {"status": "missing"}
    q, sta = row.get("qor", {}), row.get("sta", {})
    ms = synth_ms(row)
    out = {
        "status": row.get("status", "missing"), "note": (row.get("note") or "")[:200],
        "period": sta.get("opensta_ns"), "wns": sta.get("wns_ns"),
        "area": q.get("area_um2"), "cells": q.get("cells"), "flops": q.get("flops"),
        "depth": q.get("logic_depth"),
        "synth_s": ms / 1000 if ms is not None else None,
        "total_s": row.get("time_ms", {}).get("total", 0) / 1000,
        "netlist_sha256": q.get("netlist_sha256"),
    }
    out["usable"] = (out["status"] == "ok" and isinstance(out["period"], (int, float))
                     and out["period"] > 0 and bool(out["cells"]) and bool(out["area"]))
    return out


def ratios(measured: dict, ref: dict) -> dict:
    """Ref / measured on every metric (>1: measured is better)."""
    if not (measured.get("usable") and ref.get("usable")):
        return {}
    out = {"freq": ref["period"] / measured["period"], "area": ref["area"] / measured["area"],
           "cells": ref["cells"] / measured["cells"]}
    if measured.get("synth_s") and ref.get("synth_s"):
        out["time"] = ref["synth_s"] / measured["synth_s"]
    return out


def verdict(pair: dict, a: str, b: str) -> str:
    """Why a frequency outlier is one: the SDC verdict, then whether area paid for it."""
    wns = pair["m"][a].get("wns")
    area = pair["ratios"][f"{a}/{b}"].get("area")
    if wns is not None and wns < 0:
        return "misses SDC"
    return "meets SDC, smaller area" if area and area >= 1.05 else "meets SDC, area gain under 5%"


def geomean(values: list[float]) -> float | None:
    values = [v for v in values if v and v > 0 and math.isfinite(v)]
    return math.exp(math.fsum(map(math.log, values)) / len(values)) if values else None


def latest_run(history: list[dict], host: str, run: str | None) -> str | None:
    if run:
        return run
    wanted = {name for name, _l, _c in FLOWS.values()}
    runs: dict[str, set] = {}
    for r in history:
        if r.get("host") == host and r.get("tech") == TECH and r.get("flow") in wanted:
            runs.setdefault(r["run_id"], set()).add(r["flow"])
    complete = [k for k, v in runs.items() if v == wanted]
    return max(complete) if complete else None


def rustsys_proofs(history: list[dict], host: str, run: str) -> dict[tuple[str, str], str]:
    """Independent (yosys/lgcheck) LEC verdict of each RustSys netlist, from the latest proof run.

    The proof run re-synthesizes with the same command and proves that netlist. A verdict
    counts for this run's row only when the re-synthesis reproduced its cells, area and
    OpenSTA period exactly; otherwise it is reported as `rerun differs`."""
    proofs = [r for r in history if r.get("host") == host and r.get("tech") == TECH
              and r.get("flow") == "lec_netlist_rustsys" and r.get("status") == "ok"]
    if not proofs:
        return {}
    proof_run = max(r["run_id"] for r in proofs)
    base = {(r["test"], r.get("config", "default")): measurement(r) for r in history
            if r.get("host") == host and r.get("run_id") == run and r.get("tech") == TECH
            and r.get("flow") == FLOWS["rustsys"][0]}
    resyn = {(r["test"], r.get("config", "default")): measurement(r) for r in history
             if r.get("host") == host and r.get("run_id") == proof_run and r.get("tech") == TECH
             and r.get("flow") == FLOWS["rustsys"][0]}
    out = {}
    for r in proofs:
        if r["run_id"] != proof_run:
            continue
        slot = (r["test"], r.get("config", "default"))
        a, b = base.get(slot, {}), resyn.get(slot, {})
        same = all(a.get(k) is not None and a.get(k) == b.get(k) for k in ("cells", "area", "period"))
        verdict_ = (r.get("lec_aux_result") or {}).get("verdict", "none")
        out[slot] = verdict_ if same else f"rerun differs ({verdict_})"
    return out


def analyze(history: list[dict], host: str, run: str) -> dict:
    slots: dict[tuple[str, str], dict[str, dict]] = {}
    versions: dict[str, str] = {}
    for r in history:
        if (r.get("host") != host or r.get("run_id") != run or r.get("tech") != TECH):
            continue
        for key, (flow, _l, _c) in FLOWS.items():
            if r.get("flow") == flow:
                slots.setdefault((r["test"], r.get("config", "default")), {})[key] = r
                versions.update(r.get("versions", {}))
    pairs = []
    proofs = rustsys_proofs(history, host, run)
    extra_rows = [r for r in history if r.get("host") == host and r.get("tech") == TECH
                  and r.get("flow") == EXTRA[1]]
    extra_run = max((r["run_id"] for r in extra_rows), default=None)
    extra_by = {(r["test"], r.get("config", "default")): r for r in extra_rows
                if r["run_id"] == extra_run}
    for (test, config), rows in sorted(slots.items()):
        m = {key: measurement(rows.get(key)) for key in FLOWS}
        m[EXTRA[0]] = measurement(extra_by.get((test, config)))
        comparisons = {f"{a}/{b}": ratios(m[a], m[b]) for a, b in PLOTS}
        pairs.append({"test": test, "config": config, "m": m, "ratios": comparisons,
                      "rustsys_lec": proofs.get((test, config), "not checked")})
    stats = {}
    outliers = {}
    for a, b in PLOTS:
        name = f"{a}/{b}"
        stats[name] = {}
        for metric in METRICS:
            values = [p["ratios"][name][metric] for p in pairs if metric in p["ratios"][name]]
            stats[name][metric] = {
                "n": len(values), "geomean": geomean(values),
                "better_5pct": sum(v >= 1.05 for v in values),
                "worse_5pct": sum(v <= 1 / 1.05 for v in values),
            }
        outliers[name] = sorted(
            [p for p in pairs if p["ratios"][name].get("freq", 1.0) < OUTLIER],
            key=lambda p: p["ratios"][name]["freq"])
    for key in ("rustsys", EXTRA[0]):
        stats[f"{key}/yosys"] = {}
        for metric in METRICS:
            values = [ratios(p["m"][key], p["m"]["yosys"]).get(metric) for p in pairs]
            values = [v for v in values if v is not None]
            stats[f"{key}/yosys"][metric] = {
                "n": len(values), "geomean": geomean(values),
                "better_5pct": sum(v >= 1.05 for v in values),
                "worse_5pct": sum(v <= 1 / 1.05 for v in values)}
    coverage = {key: {"ok": sum(1 for p in pairs if p["m"][key].get("usable")),
                      "other": sum(1 for p in pairs if not p["m"][key].get("usable"))}
                for key in FLOWS}
    return {"host": host, "run_id": run, "tech": TECH, "slots": len(pairs),
            "versions": {k: versions.get(k, "") for k in ("lhd", "yosys", "yosys_slang", "abc",
                                                          "rustsys", "sta")},
            "coverage": coverage,
            "rustsys_lec": {v: sum(1 for p in pairs if p["rustsys_lec"] == v)
                            for v in sorted({p["rustsys_lec"] for p in pairs})},
            "statistics": stats, "pairs": pairs,
            "outliers": {k: [(p["test"], p["config"], p["ratios"][k]["freq"]) for p in v]
                         for k, v in outliers.items()}}


# ------------------------------------------------------------------ plots ---
def _svg_plot(title: str, items: list[dict], name: str, width=1040, height=360) -> str:
    """Per-test ratios, tests ordered by frequency ratio; log y, 1.0 is parity."""
    from .html import _e

    left, right, top, bottom = 56, 12, 30, 34
    ymin, ymax = 0.1, 10.0
    items = sorted((p for p in items if p["ratios"][name].get("freq")),
                   key=lambda p: p["ratios"][name]["freq"])
    n = max(len(items), 1)

    def x(i):
        return left + (width - left - right) * (i + 0.5) / n

    def y(v):
        v = min(max(v, ymin), ymax)
        return top + (height - top - bottom) * (1 - (math.log10(v) - math.log10(ymin))
                                                / (math.log10(ymax) - math.log10(ymin)))

    out = [f'<svg viewBox="0 0 {width} {height}" width="100%" role="img" '
           f'aria-label="{_e(title)}" style="max-width:{width}px;background:#fff;'
           f'border:1px solid #e5e7eb;border-radius:6px">',
           f'<text x="{left}" y="18" font-size="13" font-weight="600" fill="#111827">{_e(title)}'
           '</text>']
    for v in (0.1, 0.25, 0.5, 0.8, 1, 1.25, 2, 4, 10):
        strong = v == 1
        out.append(f'<line x1="{left}" x2="{width - right}" y1="{y(v):.1f}" y2="{y(v):.1f}" '
                   f'stroke="{"#111827" if strong else "#e5e7eb"}" '
                   f'stroke-width="{1.2 if strong else 1}"'
                   f'{"" if strong else " stroke-dasharray=\"3 3\""}/>')
        out.append(f'<text x="{left - 6}" y="{y(v) + 4:.1f}" font-size="10" text-anchor="end" '
                   f'fill="#6b7280">{v:g}×</text>')
    out.append(f'<rect x="{left}" y="{y(OUTLIER) :.1f}" width="{width - left - right}" '
               f'height="{y(0.1) - y(OUTLIER):.1f}" fill="#dc2626" opacity="0.05"/>')
    points = []
    for metric in ("time", "cells", "area", "freq"):
        color = METRIC_COLOR[metric]
        for i, p in enumerate(items):
            r = p["ratios"][name].get(metric)
            if r is None:
                continue
            radius = 3.2 if metric == "freq" else 2.0
            opacity = 1 if metric == "freq" else 0.55
            label = f'{p["test"]} {METRIC_LABEL[metric]}: {r:.3f}×'
            points.append(f'<circle cx="{x(i):.1f}" cy="{y(r):.1f}" r="{radius}" fill="{color}" '
                          f'opacity="{opacity}"><title>{_e(label)}</title></circle>')
        if metric == "freq":
            path = " ".join(f'{x(i):.1f},{y(p["ratios"][name]["freq"]):.1f}'
                            for i, p in enumerate(items))
            points.append(f'<polyline points="{path}" fill="none" stroke="{color}" '
                          'stroke-width="1.4"/>')
    out.extend(points)
    legend_x = left + 8
    for metric in METRICS:
        out.append(f'<circle cx="{legend_x}" cy="{height - 12}" r="4" fill="{METRIC_COLOR[metric]}"/>'
                   f'<text x="{legend_x + 8}" y="{height - 8}" font-size="11" fill="#374151">'
                   f'{METRIC_LABEL[metric]}</text>')
        legend_x += 120
    out.append(f'<text x="{width - right}" y="{height - 8}" font-size="11" text-anchor="end" '
               f'fill="#6b7280">{len(items)} tests sorted by frequency ratio · shaded: '
               f'frequency more than 20% below the reference</text></svg>')
    return "".join(out)


# ------------------------------------------------------------------ page ----
def _fmt(v, digits=1):
    return "—" if v is None else f"{v:,.{digits}f}"


def _ratio_cell(v: float | None, good_above=1.05) -> str:
    if v is None:
        return '<td class="muted">—</td>'
    cls = "good" if v >= good_above else ("bad" if v <= 1 / good_above else "muted")
    return f'<td class="{cls}">{v:.2f}×</td>'


def _finding(pair: dict, a: str, b: str, followup: dict | None) -> str:
    """One line from the follow-up runs: what, if anything, moved LiveHD to the reference."""
    if not followup:
        return ""
    v = followup["variants"].get(f"{a}/{pair['test']}")
    if not v:
        return ""
    ref = pair["m"][b]["period"]
    base = pair["m"][a]["period"]
    hits = []
    for name, text in (("retarget:" + b, "retargeting synth.delay"), ("flat", "synth.flatten=true"),
                       ("boundary", "synth.boundary=true")):
        m = v.get(name)
        if m and m.get("period") and m["period"] <= ref / OUTLIER:
            hits.append(f"{text} -> {m['period']:,.0f} ps, {m['area']:,.1f} µm²")
    if hits:
        return "within 20% of the reference with " + "; ".join(hits)
    best = min((m["period"] for m in v.values() if m and m.get("period")), default=base)
    return f"no variant reaches the reference (best {best:,.0f} ps)"


def _followup_section(report: dict, followup: dict | None, label: dict) -> str:
    """What re-running LiveHD on its frequency outliers showed (tools/rustsys_followup.py)."""
    from .html import _e

    if not followup:
        return ""
    variants = followup["variants"]
    by = {p["test"]: p for p in report["pairs"]}
    names = {"retarget:yosys": "retarget at yosys period", "retarget:rustsys":
             "retarget at rustsys period", "boundary": "synth.boundary=true",
             "flat": "synth.flatten=true"}
    out = ['<h2>Outlier follow-up: what moves LiveHD</h2><p class="sub">Each outlier was '
           're-synthesized with LiveHD under one change at a time. <b>retarget</b> sets '
           '<code>synth.delay</code> to the reference\'s own minimum period: LiveHD maps to the '
           'SDC period as a budget and spends leftover slack on area, so a loose SDC is not a '
           'defect by itself; this shows whether it reaches the reference. <b>boundary</b> and '
           '<b>flat</b> address nets that cross region boundaries unbuffered. Cells show '
           'minimum period ps / area µm² (SDC period unchanged for STA).</p>'
           '<div class="scroll"><table><thead><tr><th class="l">flow</th><th class="l">test</th>'
           '<th>default</th><th>yosys</th><th>rustsys</th>'
           + "".join(f'<th>{_e(v)}</th>' for v in names.values()) + '</tr></thead><tbody>']

    def cell(m):
        if not m or m.get("period") is None:
            return '<td class="muted">—</td>'
        return f'<td>{m["period"]:,.0f} / {m["area"]:,.1f}</td>'

    for key in sorted(variants):
        flow, test = key.split("/", 1)
        p = by.get(test)
        if not p:
            continue
        base = p["m"][flow]
        out.append(f'<tr><td class="l">{label[flow]}</td><td class="l">{_e(test)}</td>'
                   + cell(base) + cell(p["m"]["yosys"]) + cell(p["m"]["rustsys"])
                   + "".join(cell(variants[key].get(v)) for v in names) + "</tr>")
    out.append('</tbody></table></div>')
    return "".join(out)


def render(report: dict, notes: dict | None = None, followup: dict | None = None,
           findings: str = "", sequential: list | None = None, gap: str = "",
           profiles: dict | None = None) -> str:
    from .html import _e, _page

    notes = notes or {}
    label = {k: v[1] for k, v in FLOWS.items()}
    body = [f'<h1>ASAP7 synthesis: yosys+abc, livehd-abc, livehd-usyn, rustsys</h1>'
            f'<p class="sub">Run {_e(report["run_id"])} on {_e(report["host"])}: '
            f'{report["slots"]} test/configs, one Liberty, one SDC per test, one OpenSTA endpoint. '
            'Every ratio is <b>reference ÷ LiveHD</b>, so above 1 LiveHD is better: '
            'frequency uses the OpenSTA minimum period, synthesis time is the wall time of the '
            'synthesis process (area/STA collection excluded). '
            'Wall times come from a shared 128-core host with parallel jobs; treat differences '
            'under ~20% as noise.</p>']
    body.append('<details><summary>Tools, profiles and coverage</summary><pre>' + _e(json.dumps(
        {"versions": report["versions"], "coverage": report["coverage"],
         "rustsys_netlist_lec_yosys_lgcheck": report["rustsys_lec"],
         "profiles": profiles or {
             "yosys+abc": "read_slang; synth -flatten; dfflibmap; abc -liberty -D <period>",
             "livehd-abc": "lhd synth --set synth.mapper=abc synth.delay=<period>; pass.satopt=true",
             "livehd-usyn": "lhd synth --set synth.mapper=usyn synth.delay=<period>; pass.satopt=true",
             "rustsys": "rustsys synth --lib <asap7> --timing-period <period ns>; defaults otherwise"},
         }, indent=2)) + '</pre></details>')

    if findings:
        body.append(f'<h2>Findings</h2>{findings}')
    if gap:
        body.append(f'<h2>Where RustSys is furthest ahead, and what closes the gap</h2>{gap}')

    # Summary of the four comparisons.
    body.append('<h2>Geomean summary</h2><div class="scroll"><table><thead><tr>'
                '<th class="l">LiveHD flow vs reference</th><th>tests</th><th>frequency</th>'
                '<th>freq: LiveHD better / worse (±5%)</th><th>area</th><th>cells</th>'
                '<th>synthesis time</th><th>≥20% slower than ref</th></tr></thead><tbody>')
    for a, b in PLOTS:
        name = f"{a}/{b}"
        s = report["statistics"][name]
        body.append(f'<tr><td class="l">{label[a]} vs {label[b]}</td><td>{s["freq"]["n"]}</td>'
                    + "".join(_ratio_cell(s[m]["geomean"], 1.02) for m in ("freq",))
                    + f'<td>{s["freq"]["better_5pct"]} / {s["freq"]["worse_5pct"]}</td>'
                    + "".join(_ratio_cell(s[m]["geomean"], 1.02) for m in ("area", "cells", "time"))
                    + f'<td>{len(report["outliers"][name])}</td></tr>')
    for key in ("rustsys", EXTRA[0]):
        st = report["statistics"][f"{key}/yosys"]
        name = "rustsys (timing period)" if key == "rustsys" else "rustsys default (no clock target)"
        body.append(f'<tr><td class="l muted">{name} vs yosys+abc (context)</td>'
                    f'<td>{st["freq"]["n"]}</td>' + _ratio_cell(st["freq"]["geomean"], 1.02)
                    + f'<td>{st["freq"]["better_5pct"]} / {st["freq"]["worse_5pct"]}</td>'
                    + "".join(_ratio_cell(st[m]["geomean"], 1.02) for m in ("area", "cells", "time"))
                    + '<td class="muted">—</td></tr>')
    body.append('</tbody></table></div>')

    # The four plots.
    body.append('<h2>Normalized plots</h2><p class="sub">Each dot is a test; the polyline is '
                'frequency. Above the black line LiveHD is better than the reference.</p>')
    for a, b in PLOTS:
        name = f"{a}/{b}"
        body.append(_svg_plot(f"{label[a]} normalized to {label[b]}", report["pairs"], name))

    # Outliers.
    body.append(f'<h2>Frequency outliers (LiveHD more than {round((1 - OUTLIER) * 100)}% below)</h2>')
    for a, b in PLOTS:
        name = f"{a}/{b}"
        out = report["outliers"][name]
        body.append(f'<h3>{label[a]} vs {label[b]}: {len(out)}</h3>')
        if not out:
            continue
        body.append('<div class="scroll"><table><thead><tr><th class="l">test</th>'
                    '<th>freq ratio</th><th>area ratio</th><th>period ps ' + label[a]
                    + '</th><th>period ps ' + label[b] + '</th><th class="l">SDC / area</th>'
                    '<th class="l">finding</th></tr></thead><tbody>')
        by = {(p["test"], p["config"]): p for p in report["pairs"]}
        for test, config, f in out:
            p = by[(test, config)]
            note = (notes.get(f"{a}/{b}/{test}") or notes.get(f"{a}/{test}") or notes.get(test)
                    or _finding(p, a, b, followup))
            area = p["ratios"][name].get("area")
            kind = verdict(p, a, b)
            body.append(f'<tr><td class="l">{_e(test)}/{_e(config)}</td><td class="bad">{f:.2f}×</td>'
                        f'{_ratio_cell(area)}'
                        f'<td>{_fmt(p["m"][a]["period"])}</td><td>{_fmt(p["m"][b]["period"])}</td>'
                        f'<td class="l">{kind}</td><td class="l note">{_e(note)}</td></tr>')
        body.append('</tbody></table></div>')

    body.append(_followup_section(report, followup, label))
    if sequential:
        body.append('<h2>Sequential synthesis time</h2><p class="sub">Same tests, one job at a '
                    'time on an otherwise idle part of the host (best of the recorded runs); '
                    'seconds of synthesis process wall time.</p><div class="scroll"><table><thead>'
                    '<tr><th class="l">test</th>' + "".join(f"<th>{_e(label[k])}</th>" for k in FLOWS)
                    + '</tr></thead><tbody>')
        for row in sequential:
            body.append(f'<tr><td class="l">{_e(row["test"])}</td>'
                        + "".join(f'<td>{_fmt(row.get(k), 2)}</td>' for k in FLOWS) + '</tr>')
        body.append('</tbody></table></div>')

    # Full table.
    body.append('<h2>All tests</h2><p class="sub">period = OpenSTA minimum period in ps '
                '(frequency = 1/period); sub-columns: area µm², cells, synthesis seconds.</p>'
                '<div class="scroll"><table class="sortable"><thead><tr><th class="l" rowspan="2">'
                'test</th>')
    columns = [*FLOWS, EXTRA[0]]
    label[EXTRA[0]] = EXTRA[2]
    for key in columns:
        body.append(f'<th class="g" colspan="4">{_e(label[key])}</th>')
    for a, b in PLOTS:
        body.append(f'<th class="g" colspan="2">{label[a]} ÷ {label[b]}</th>')
    body.append('<th class="g" rowspan="2">proof</th>')
    body.append('</tr><tr>' + "<th>period ps</th><th>area</th><th>cells</th><th>synth s</th>"
                * len(columns) + "<th>freq</th><th>time</th>" * len(PLOTS)
                + '</tr></thead><tbody>')
    for p in report["pairs"]:
        row = [f'<td class="l">{_e(p["test"])}</td>']
        for key in columns:
            m = p["m"][key]
            if not m.get("usable"):
                row.append(f'<td class="muted" colspan="4" title="{_e(m.get("note", ""))}">'
                           f'{_e(m["status"])}</td>')
            else:
                row.append(f'<td>{_fmt(m["period"])}</td><td>{_fmt(m["area"], 2)}</td>'
                           f'<td>{m["cells"]:,}</td><td>{_fmt(m["synth_s"], 2)}</td>')
        for a, b in PLOTS:
            r = p["ratios"][f"{a}/{b}"]
            row.append(_ratio_cell(r.get("freq")) + _ratio_cell(r.get("time"), 1.2))
        proof = p["rustsys_lec"]
        row.append(f'<td class="g {"good" if proof == "proven" else "muted"}">{_e(proof)}</td>')
        body.append("<tr>" + "".join(row) + "</tr>")
    body.append('</tbody></table></div>')
    return _page("ASAP7 synthesis comparison: yosys, livehd-abc, livehd-usyn, rustsys",
                 "".join(body))


def write(root: Path, host: str, run: str | None = None, notes: dict | None = None):
    """Render the page. data/rustsys-compare-<host>.json, when present, names the run and
    carries the hand-written findings and sequential timings recorded with it."""
    history = Ledger(root).load(host)
    extra_path = root / "data" / f"rustsys-compare-{slug(host)}.json"
    extra = json.loads(extra_path.read_text()) if extra_path.exists() else {}
    run = latest_run(history, host, run or extra.get("run_id"))
    if not run:
        raise ValueError("no run holds all four synthesis flows on ASAP7")
    report = analyze(history, host, run)
    target = root / "target"
    target.mkdir(exist_ok=True)
    html = target / f"results-syn-rustsys-{slug(host)}.html"
    data = html.with_suffix(".json")
    data.write_text(json.dumps(report, indent=1, allow_nan=False) + "\n")
    followup_path = target / f"results-syn-rustsys-followup-{slug(host)}.json"
    # The follow-up experiments belong to the run they were measured against: data names it.
    followup = (json.loads(followup_path.read_text())
                if followup_path.exists() and extra.get("followup", True) else None)
    gap_path = root / "data" / f"rustsys-gap-{slug(host)}.json"
    gap = json.loads(gap_path.read_text()).get("gap_html", "") if gap_path.exists() else ""
    html.write_text(render(report, notes or extra.get("notes"), followup,
                           extra.get("findings_html", ""), extra.get("sequential"), gap,
                           extra.get("profiles")))
    return html, data


if __name__ == "__main__":
    import argparse
    import socket

    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[3])
    ap.add_argument("--host", default=socket.gethostname().split(".")[0])
    ap.add_argument("--run")
    ap.add_argument("--notes", type=Path, help="JSON {key: finding} for the outlier tables")
    args = ap.parse_args()
    notes = json.loads(args.notes.read_text()) if args.notes else None
    print(*write(args.root, args.host, args.run, notes), sep="\n")
