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
from lec_netlist_verilog import CHECK_BOUND, independent_check

NAME = "lec_netlist_rustsys"
KIND = "lec"
NEEDS = ("lhd",)
USES_TECH = True
AFTER = ("syn_rustsys",)


def run(ctx):
    return check_sibling(ctx, "syn_rustsys", "rustsys")


def check_sibling(ctx, flow, mapper, netlist_name=None, *, native=False):
    """Independent proof of the netlist the `flow` job of this run retained (verified by hash).

    `native`: also check it with `lhd lec` (cvc5), so the netlist carries both verdicts: neither may refute.
    """
    ctx.require_sdc()
    artifacts = ctx.work.parent / flow / "synth-artifacts.json"
    if not artifacts.exists():
        raise FlowSkip(f"{mapper} synthesis produced no retained netlist in this run")
    doc = json.loads(artifacts.read_text())
    netlist = Path(doc["netlist"])
    if netlist_name:  # the structural netlist the timer measured (the emission directory may be pruned)
        netlist = artifacts.parent / netlist_name
        if not netlist.exists():
            raise FlowSkip(f"{netlist} is not retained")
        digest = hashlib.sha256(netlist.read_bytes()).hexdigest()
        if doc["mapper"] != mapper:
            raise FlowError("retained netlist belongs to another mapper")
    else:
        digest = hashlib.sha256(netlist.read_bytes()).hexdigest()
        if doc["mapper"] != mapper or digest != doc["sha256"]:
            raise FlowError("retained netlist differs from the measured synthesis artifact")
    ctx.run("models", [ctx.tool("lhd"), "pass", "liberty", "gensim",
                       str(ctx.liberty[0]), "--emit-dir", "lg:models",
                       "--emit", "verilog:models.v", "--workdir", "Wm"],
            timeout=ctx.lec_timeout_s * 2 + 60)
    reference = ctx.write("original-rtl.sv", "`define SYNTHESIS\n`define BR_PPA_SYNTHESIS\n"
                          + "\n".join(f'`include "{p}"' for p in ctx.verilog_sources()) + "\n")
    models = ctx.work / "models.v"
    blocks = {}
    if native:
        from lec_netlist import _check
        native_impl = ctx.write("native-impl.sv", f'`include "{netlist}"\n`include "{models}"\n')
        native_ref = ctx.write("native-ref.sv", f'`include "{reference}"\n`include "{models}"\n')
        blocks["lec_verilog"] = _check(
            ctx, impl=f"verilog:{native_impl}", ref=f"verilog:{native_ref}",
            models=None, solver="cvc5", obligation="verilog-vs-netlist",
            label="lec_cvc5_verilog_netlist", impl_top=ctx.top, ref_top=ctx.top, bound=CHECK_BOUND,
            satopt=True,
        )
    blocks["lec_aux"] = independent_check(ctx, netlist, reference, models=models)
    for block in blocks.values():
        block.update(mapper=mapper, netlist_sha256=digest, liberty_sha256=ctx.tech.sha256)
    return blocks
