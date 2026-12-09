"""LiveHD synthesis, PYROPE in -- the flow the whole tracker exists to measure.

Uses the ONE-SHOT `lhd synth`: compile, color, abc and opentimer over one
in-memory design, which is what a Pyrope user actually runs. Its per-phase
timings come from lhd's own `phases` account in --result-json, so the row splits
the same way the Verilog row does instead of collapsing into one opaque total.

READ THE `pyrope_status` OF THE TEST BEFORE READING THIS ROW. On a test whose
pyrope/ is still an `auto` seed from `lhd compile verilog --emit-dir pyrope:`,
both LiveHD flows enter the same LGraph and this measures the two front ends,
not the two languages. The report keeps those rows in a separate population and
the headline geomean excludes them; see corpus.Test.comparable().
"""

from __future__ import annotations

import hashlib
import json

from lhdtrack.context import FlowContext, FlowError, FlowSkip
from lib.lhd_synth_policy import color_settings, mapping_settings

NAME = "syn_lhd_pyrope"
KIND = "synth"
NEEDS = ("lhd", "yosys")
OPTIONAL = ("sta",)
USES_TECH = True


def run(ctx: FlowContext, *, settings: list[str] | None = None) -> dict:
    ctx.require_sdc()
    lhd = ctx.tool("lhd")
    if not ctx.test.pyrope_top.exists():
        raise FlowSkip(f"no pyrope source: {ctx.test.pyrope_top.name}")

    # A `monomorphic` Pyrope pins its parameters as comptime constants, so
    # there is nothing to pass and passing something would be a lie. Only a
    # test that declares `[pyrope] param_binding = "set"` gets --set flags --
    # and `lhdtrack check` refuses a monomorphic test with more than one config,
    # which is the case where the mismatch would otherwise go unnoticed.
    # TELL lhd WHICH LIBRARY. `synth.liberty` defaults to
    # $HAGENT_TECH_DIR/sky130_..., so without this every technology would
    # silently map to sky130 and the ASAP7 rows would be sky130 wearing an
    # ASAP7 label. The staged ASAP7 Liberty is merged ahead of time because
    # ABC's read_lib takes one file.
    if len(ctx.liberty) != 1:
        raise FlowSkip(
            f"lhd's synth.liberty takes a single Liberty file, but "
            f"{ctx.tech.name} staged {len(ctx.liberty)} Liberty files; "
            "merge the technology before running LiveHD"
        )
    # ONE spelling for every path: `synth.liberty` feeds pass.abc AND
    # pass.opentimer, whether it arrives through the one-shot `lhd synth` here
    # or the manual `pass abc` in syn_lhd_verilog.py. The old per-pass
    # `pass.abc.library` was removed and is now a hard usage error.
    lib_args = ["--set", f"synth.liberty={ctx.liberty[0]}"]

    sets = [
        *lib_args,
        *color_settings(ctx.tech.name),
        *(settings if settings is not None
          else mapping_settings(ctx.tech.name, "abc", ctx.abc_delay_ps())),
    ]
    if ctx.test.pyrope_binding == "set":
        sets += [a for k, v in sorted(ctx.chparams().items()) for a in ("--set", f"compile.{k}={v}")]

    m = ctx.run(
        "synth",
        [
            lhd, "synth", str(ctx.test.pyrope_top), "--top", ctx.top,
            "--workdir", "W", "--emit-dir", "lg:netlist",
            "--result-json", "synth.json", "--stats", *sets,
        ],
        # ABC has no internal wall watchdog. Reuse the formal policy's outer
        # bound so one pathological map cannot hold a nightly worker forever.
        timeout=ctx.lec_timeout_s * 2 + 60,
    )

    # Replace the single wall-clock with lhd's own phase account, so this row
    # is comparable stage-for-stage with the yosys and lhd-verilog rows.
    phases = _phases(ctx)
    if phases:
        del ctx.stage.time_ms["synth"]
        rss = ctx.stage.peak_rss_kb.pop("synth", 0)
        ctx.stage.time_ms.update(phases)
        # lhd runs the phases in one process, so the peak belongs to whichever
        # phase was largest. Attributing it to the map stage is the honest
        # approximation: on every design measured so far, ABC is that phase.
        ctx.stage.peak_rss_kb["map"] = rss

    # There is no `pass cgen`. A gate-level Verilog emission comes from feeding
    # the mapped lg: library back through `lhd compile` with an
    # `--emit-dir verilog:` -- lg: directories are valid compile INPUTS.
    #
    # This emission is what lets OpenSTA time the SAME netlist LiveHD's own
    # OpenTimer times. Without it the two engines would be timing two different
    # things and the correlation column would mean nothing.
    ctx.run(
        "emit",
        # `--recipe O0` was removed from the CLI along with recipes; compile
        # always runs cprop + bitwidth now (see syn_lhd_verilog.py).
        [lhd, "compile", "lg:netlist", "--top", f"{ctx.top}.{ctx.top}",
         "--emit-dir", "verilog:netv", "--workdir", "Wemit"],
    )
    from qor_endpoint import emitted_verilog, evaluate

    try:
        netlist = emitted_verilog(ctx, ctx.work / "netv")
    except FlowError as error:
        raise FlowError("lhd emitted no gate-level Verilog for the Pyrope design") from error

    out = {"netlist": netlist, **evaluate(ctx, netlist, lgraph=ctx.work / "netlist",
                     # The ONE-SHOT `lhd synth` nests its report under <workdir>/synth/,
                     # unlike the manual `pass abc` path which writes it at the top.
                     qor_json=ctx.work / "W" / "synth" / "qor.json")}
    out["pyrope_status"] = ctx.test.pyrope_status
    document = json.loads((ctx.work / "synth.json").read_text())
    regions = document.get("qor", {}).get("abc", {}).get("regions", [])
    out["qor"]["timing_breakdown"] = {
        "schema_version": 1,
        "phases": document.get("phases", []),
        "regions": regions,
    }
    out["qor"]["arithmetic_trials"] = sum(r.get("ware_trials", 0) for r in regions)
    out["qor"]["netlist_sha256"] = hashlib.sha256(netlist.read_bytes()).hexdigest()
    out["qor"]["liberty_sha256"] = ctx.tech.sha256
    out["qor"]["sdc_sha256"] = hashlib.sha256(ctx.sdc.read_bytes()).hexdigest()
    out["qor"]["source_sha256"] = {
        str(p): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in ctx.test.source_files() if p.is_file()
    }
    for name, path in {
        "synth_groups": ctx.work / "W/synth/synth_groups.json",
        "synth_tune_applied": ctx.work / "W/synth_tune/applied.json",
        "synth_tune_state": ctx.work / "W/synth_tune/state.json",
    }.items():
        if path.exists():
            out["qor"][name] = json.loads(path.read_text())
    return out


def _phases(ctx: FlowContext) -> dict[str, int]:
    """compile / color / map, from lhd's `phases` block."""
    path = ctx.work / "synth.json"
    if not path.exists():
        return {}
    try:
        doc = json.loads(path.read_text())
    except (OSError, json.JSONDecodeError):
        return {}
    phases = doc.get("phases", {})
    if isinstance(phases, dict):
        entries = phases.items()
    elif isinstance(phases, list):
        entries = ((phase.get("name", ""), phase.get("ms"))
                   for phase in phases if isinstance(phase, dict))
    else:
        return {}

    out = {"compile": 0.0, "color": 0.0, "map": 0.0}
    for name, ms in entries:
        try:
            ms = float(ms)
        except (TypeError, ValueError):
            continue
        low = name.lower()
        if "color" in low:
            out["color"] += ms
        elif "abc" in low or "usyn" in low or "map" in low:
            out["map"] += ms
        elif "opentimer" in low or "sta" in low:
            continue  # qor_endpoint times STA itself, on both engines
        else:
            out["compile"] += ms
    return {k: round(v) for k, v in out.items() if v}
