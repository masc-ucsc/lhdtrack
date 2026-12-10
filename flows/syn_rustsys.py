"""RustSys synthesis (RustEDA's synthesis engine): native SystemVerilog in, Liberty cells out.

The fourth synthesis leg next to yosys+slang/abc, LiveHD+abc and LiveHD+usyn.
Every leg reads the same monomorphic Verilog (including `-DSYNTHESIS
-DBR_PPA_SYNTHESIS`), maps onto the same Liberty and lands on the same OpenSTA
endpoint (qor_endpoint.evaluate), so area, cell count and minimum period are
directly comparable.

Profile: rustsys defaults (goal delay, medium effort). The only addition is the
SDC clock period as `--timing-period`, which is RustSys's spelling of what
`abc -D` and `synth.delay` already express for the other legs. Experiments can
append explicit options through LHDTRACK_RUSTSYS_ARGS (space separated); they
are recorded with the row.

NOT CACHEABLE: RustSys is the tool under comparison and is re-measured with it.
"""

from __future__ import annotations

import os
import re
import shlex

from lhdtrack.context import FlowContext, FlowError, FlowSkip

NAME = "syn_rustsys"
KIND = "synth"
NEEDS = ("rustsys", "yosys")
OPTIONAL = ("sta",)
USES_TECH = True


def run(ctx: FlowContext) -> dict:
    return run_profile(ctx, timing=True)


def run_profile(ctx: FlowContext, *, timing: bool) -> dict:
    """timing=False is RustSys with no clock target at all: the plain default profile."""
    ctx.require_sdc()
    if len(ctx.liberty) != 1:
        raise FlowSkip(
            f"RustSys mapping is run with one complete Liberty, but {ctx.tech.name} "
            f"staged {len(ctx.liberty)} files"
        )
    # LHDTRACK_RUSTSYS_PERIOD_PS: an experiment's electrical target in place of the SDC period (e.g. a period no design
    # meets, to measure the best frequency RustSys reaches).
    period_ns = float(os.environ.get("LHDTRACK_RUSTSYS_PERIOD_PS") or ctx.abc_delay_ps()) / 1000.0
    netlist = ctx.work / "mapped.v"
    report = ctx.work / "rustsys.json"
    params = [a for k, v in sorted(ctx.chparams().items()) for a in ("-P", f"{k}={v}")]
    extra = shlex.split(os.environ.get("LHDTRACK_RUSTSYS_ARGS", ""))
    sources = [str(p) for p in ctx.test.verilog_sources()]
    argv = [
        ctx.tool("rustsys"), "--progress", "off", "synth",
        "--top", ctx.top, "--lib", str(ctx.liberty[0]),
        "-DBR_PPA_SYNTHESIS", "-I", str(ctx.test.verilog_dir),
        *(["--timing-period", f"{period_ns:.12g}"] if timing else []),
        *params, *extra,
        "--out", str(netlist), "--report", str(report), "--print", "none",
        *sources,
    ]
    m = ctx.run("synth", argv, check=False)
    if not m.ok:
        text = m.log.read_text(errors="replace")
        lines = [ln for ln in text.splitlines()
                 if ln.startswith("error") or "panicked" in ln]
        if lines:
            raise FlowSkip("rustsys cannot synthesize this design: "
                           + re.sub(r"\s+", " ", lines[0])[:140])
        raise FlowError(f"rustsys synthesis failed\n{m.tail()}")
    if not netlist.exists():
        raise FlowError("rustsys produced no mapped netlist")

    from qor_endpoint import evaluate

    import hashlib
    import json

    digest = hashlib.sha256(netlist.read_bytes()).hexdigest()
    # The same artifact record the LiveHD flows leave, so lec_netlist_rustsys can prove
    # exactly the netlist that was measured.
    ctx.write("synth-artifacts.json", json.dumps({
        "mapper": "rustsys", "netlist": str(netlist), "sha256": digest,
        "sdc_sha256": hashlib.sha256(ctx.sdc.read_bytes()).hexdigest(),
    }, indent=2))
    result = evaluate(ctx, netlist, lgraph=None)
    result["qor"].update(mapper="rustsys", rustsys_args=extra, netlist_sha256=digest,
                         liberty_sha256=ctx.tech.sha256)
    return {"netlist": netlist, **result}
