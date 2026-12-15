"""LiveHD mapper comparison leg: usyn under the phys profile (see lib/lhd_compare.py)."""
from lib.lhd_compare import run_leg
from syn_lhd_verilog import KIND, NEEDS, OPTIONAL, USES_TECH  # noqa: F401

NAME = "syn_lhdcmp_usyn_phys"


def run(ctx):
    return run_leg(ctx, "usyn", "phys")
