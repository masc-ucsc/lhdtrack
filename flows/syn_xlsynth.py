"""xlsynth's own gate flow on an XLS test (suite `xls`, tools/import_xls.py).

The test's verilog/ is the RTL xlsynth generated from its DSLX; yosys+abc and LiveHD
synthesize that Verilog. This flow instead takes the DSLX straight through xlsynth:

    xlsynth-driver dslx-stitch-g8r-pipeline   DSLX -> optimized IR -> sequential g8r
                                              (one stage, flopped inputs and outputs:
                                              the same registers as the RTL)
    xlsynth-driver g8r2gv                     g8r -> Liberty cells (native mapper,
                                              its default delay strategy + resizing)

and lands on the same OpenSTA endpoint as every other synthesis flow. The g8r2gv
output port of a function is `output_value`; it is renamed to the RTL's `out` so the
netlist LEC (`lec_xlsynth`) compares the same interface.
"""
from __future__ import annotations

import hashlib
import json
import re

from lhdtrack.context import FlowContext, FlowError, FlowSkip

NAME = "syn_xlsynth"
KIND = "synth"
NEEDS = ("xlsynth_driver",)
OPTIONAL = ("sta",)
USES_TECH = True


def liberty_proto(ctx: FlowContext) -> str:
    """The staged Liberty as xlsynth's timing proto.

    xlsynth's Liberty reader rejects the quoted boolean `clock : "false";` that the
    sky130 library uses; the unquoted form means the same thing."""
    if len(ctx.liberty) != 1:
        raise FlowSkip(f"xlsynth maps to one Liberty, {ctx.tech.name} staged {len(ctx.liberty)}")
    text = ctx.liberty[0].read_text(errors="replace")
    lib = ctx.write("xlsynth.lib", re.sub(r'clock\s*:\s*"(true|false)"\s*;', r"clock : \1;", text))
    proto = ctx.work / "liberty.proto"
    ctx.run("liberty", [ctx.tool("xlsynth_driver"), "lib2proto", "--include-timing", str(lib),
                        "--output", str(proto)])
    ctx.stage.time_ms.pop("liberty", None)  # setup, not synthesis
    return str(proto)


def run(ctx: FlowContext) -> dict:
    ctx.require_sdc()
    xls = ctx.test.raw.get("xls")
    if not xls:
        raise FlowSkip("not an XLS test: no [xls] DSLX source")
    exe = ctx.tool("xlsynth_driver")
    root = ctx.test.root / xls.get("dslx_path", "dslx")
    proto = liberty_proto(ctx)
    m = ctx.run("compile", [exe, "dslx-stitch-g8r-pipeline",
                            "--dslx_input_file", str(root / xls["dslx_file"]),
                            "--dslx_path", str(root), "--stages", xls["dslx_top"],
                            "--output_design_name", ctx.top, "--bin-out", str(ctx.work / "design.g8rbin")],
                timeout=ctx.lec_timeout_s * 2 + 60, check=False)
    if not m.ok:
        raise FlowError(f"xlsynth DSLX -> g8r failed\n{m.tail()}")
    raw = ctx.work / "mapped_raw.v"
    m = ctx.run("map", [exe, "g8r2gv", str(ctx.work / "design.g8rbin"), "--liberty-proto", proto,
                        "--output-load-ff", "0", "-o", str(raw)],
                timeout=ctx.lec_timeout_s * 2 + 60, check=False)
    if not m.ok or not raw.exists():
        raise FlowError(f"xlsynth g8r -> gates failed\n{m.tail()}")
    rtl = "\n".join(p.read_text(errors="replace") for p in ctx.verilog_sources())
    text = raw.read_text()
    if re.search(r"\boutput\s+wire\s*(\[[^\]]*\])?\s*out\b", rtl):
        text = re.sub(r"\boutput_value\b", "out", text)
    netlist = ctx.write("mapped.v", text)
    digest = hashlib.sha256(netlist.read_bytes()).hexdigest()
    ctx.write("synth-artifacts.json", json.dumps({
        "mapper": "xlsynth", "netlist": str(netlist), "sha256": digest,
        "sdc_sha256": hashlib.sha256(ctx.sdc.read_bytes()).hexdigest()}, indent=2))
    from qor_endpoint import evaluate

    result = evaluate(ctx, netlist, lgraph=None)
    result["qor"].update(mapper="xlsynth", netlist_sha256=digest, liberty_sha256=ctx.tech.sha256,
                         xlsynth={"dslx_file": xls["dslx_file"], "dslx_top": xls["dslx_top"],
                                  "mapping": "g8r2gv native, default (delay) strategy"})
    return {"netlist": netlist, **result}
