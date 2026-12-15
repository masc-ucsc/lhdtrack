"""Exact-netlist LEC of xlsynth's gates (syn_xlsynth) against the test's generated RTL."""
from lec_netlist_verilog import KIND, NEEDS, USES_TECH, run_mapper  # noqa: F401

NAME = "lec_xlsynth"
AFTER = ("syn_xlsynth",)


def run(ctx):
    return run_mapper(ctx, "xlsynth", synthesis_flow="syn_xlsynth")
