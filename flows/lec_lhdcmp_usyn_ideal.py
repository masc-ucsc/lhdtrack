"""Exact-netlist LEC of the usyn ideal comparison leg against the original RTL."""
from lib.lhd_compare import run_lec
from lec_netlist_verilog import KIND, NEEDS, USES_TECH  # noqa: F401

NAME = "lec_lhdcmp_usyn_ideal"
AFTER = ("syn_lhdcmp_usyn_ideal",)


def run(ctx):
    return run_lec(ctx, "usyn", "ideal")
