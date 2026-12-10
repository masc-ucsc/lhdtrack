"""Independent (yosys/lgcheck) and native (`lhd lec`) LEC of the exact usyn netlist `syn_lhd_verilog_usyn` measured, against the RTL.

Opt-in (LHDTRACK_EXTRA_FLOWS=lec_oracle_usyn): the proof input is the retained netlist of the same
run, verified by hash, so a variant measured with LHDTRACK_LHD_SET is proven as measured.
"""
from lec_netlist_rustsys import KIND, NEEDS, USES_TECH, check_sibling

NAME = "lec_oracle_usyn"
AFTER = ("syn_lhd_verilog_usyn",)


def run(ctx):
    return check_sibling(ctx, "syn_lhd_verilog_usyn", "usyn", "structural.v", native=True)
