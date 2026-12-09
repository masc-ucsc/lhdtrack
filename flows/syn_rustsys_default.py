"""RustSys synthesis with its plain default profile: no `--timing-period`.

The reference leg next to `syn_rustsys` (which passes the SDC clock period): it shows what
the timing-driven profile buys and costs in area. Same sources, Liberty and OpenSTA endpoint.
"""
from syn_rustsys import KIND, NEEDS, OPTIONAL, USES_TECH, run_profile

NAME = "syn_rustsys_default"


def run(ctx):
    return run_profile(ctx, timing=False)
