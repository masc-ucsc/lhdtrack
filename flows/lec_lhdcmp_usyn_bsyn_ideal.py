"""Exact-netlist LEC of the usyn_bsyn ideal comparison leg against the original RTL."""
from lib.lhd_compare import run_lec
from lec_netlist_verilog import KIND, NEEDS, USES_TECH  # noqa: F401

NAME = "lec_lhdcmp_usyn_bsyn_ideal"
AFTER = ("syn_lhdcmp_usyn_bsyn_ideal",)


def run(ctx):
    return run_lec(ctx, "usyn_bsyn", "ideal")
