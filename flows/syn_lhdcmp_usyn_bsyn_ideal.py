"""LiveHD mapper comparison leg: usyn_bsyn under the ideal profile (see lib/lhd_compare.py)."""
from lib.lhd_compare import run_leg
from syn_lhd_verilog import KIND, NEEDS, OPTIONAL, USES_TECH  # noqa: F401

NAME = "syn_lhdcmp_usyn_bsyn_ideal"


def run(ctx):
    return run_leg(ctx, "usyn_bsyn", "ideal")
