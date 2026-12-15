"""LiveHD mapper comparison leg: bsyn_clean under the phys profile (see lib/lhd_compare.py)."""
from lib.lhd_compare import run_leg
from syn_lhd_verilog import KIND, NEEDS, OPTIONAL, USES_TECH  # noqa: F401

NAME = "syn_lhdcmp_bsyn_clean_phys"


def run(ctx):
    return run_leg(ctx, "bsyn_clean", "phys")
