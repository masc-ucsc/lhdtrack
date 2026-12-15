"""LiveHD mapper comparison leg: abc under the ideal profile (see lib/lhd_compare.py)."""
from lib.lhd_compare import run_leg
from syn_lhd_verilog import KIND, NEEDS, OPTIONAL, USES_TECH  # noqa: F401

NAME = "syn_lhdcmp_abc_ideal"


def run(ctx):
    return run_leg(ctx, "abc", "ideal")
