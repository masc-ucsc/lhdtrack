"""Independent LEC of the exact RustSys netlist against the original RTL (yosys/lgcheck).

RustSys ships its own `lec`, but that is the tool under test checking itself: a
mapped netlist is accepted here only when the yosys-based checker the LiveHD
netlist proofs already use agrees. The proof input is the retained netlist of
`syn_rustsys` from the same run, verified by hash.
"""
import hashlib
import json
from pathlib import Path

from lhdtrack.context import FlowError, FlowSkip
from lec_netlist_verilog import independent_check

NAME = "lec_netlist_rustsys"
KIND = "lec"
NEEDS = ("lhd",)
USES_TECH = True
AFTER = ("syn_rustsys",)


def run(ctx):
    ctx.require_sdc()
    artifacts = ctx.work.parent / "syn_rustsys" / "synth-artifacts.json"
    if not artifacts.exists():
        raise FlowSkip("rustsys synthesis produced no retained netlist in this run")
    doc = json.loads(artifacts.read_text())
    netlist = Path(doc["netlist"])
    digest = hashlib.sha256(netlist.read_bytes()).hexdigest()
    if doc["mapper"] != "rustsys" or digest != doc["sha256"]:
        raise FlowError("retained netlist differs from the measured synthesis artifact")
    ctx.run("models", [ctx.tool("lhd"), "pass", "liberty", "gensim",
                       str(ctx.liberty[0]), "--emit-dir", "lg:models",
                       "--emit", "verilog:models.v", "--workdir", "Wm"],
            timeout=ctx.lec_timeout_s * 2 + 60)
    reference = ctx.write("original-rtl.sv", "`define SYNTHESIS\n`define BR_PPA_SYNTHESIS\n"
                          + "\n".join(f'`include "{p}"' for p in ctx.verilog_sources()) + "\n")
    oracle = independent_check(ctx, netlist, reference, models=ctx.work / "models.v")
    oracle.update(mapper="rustsys", netlist_sha256=digest, liberty_sha256=ctx.tech.sha256)
    return {"lec_aux": oracle}
