"""LiveHD mapper comparison leg: bsyn_clean under the ideal profile (see lib/lhd_compare.py)."""
from lib.lhd_compare import run_leg
from syn_lhd_verilog import KIND, NEEDS, OPTIONAL, USES_TECH  # noqa: F401

NAME = "syn_lhdcmp_bsyn_clean_ideal"


def run(ctx):
    return run_leg(ctx, "bsyn_clean", "ideal")
