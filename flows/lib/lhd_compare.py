"""The LiveHD mapper comparison legs (`make bsyn`, results-syn-bsyn-<host>.html).

Six LiveHD configurations x two timing profiles, all run through the ordinary
`syn_lhd_verilog.run_mapper` so every leg retains its netlist, lands on the same
OpenSTA endpoint and records its exact settings. The yosys+abc baseline
(`syn_yosys_abc`) is measured in the same run as the external reference.

Configurations (the letters are the page's column names):

    A livehd+abc                 synth.mapper=abc
    B livehd+usyn+native_tmap    synth.mapper=usyn pass.usyn.tmap=native
    C livehd+usyn+bsyn           synth.mapper=bsyn ... synth.backsynth.seed=native
    D livehd+bsyn                synth.mapper=bsyn ... synth.backsynth.seed=balanced
    E livehd+usyn+bsyn_nopeep    synth.mapper=bsyn ... synth.backsynth.seed=usyn   (diagnostic)
    F livehd+bsyn_clean          synth.mapper=bsyn ... synth.backsynth.seed=clean  (diagnostic)

Profiles:

    phys   the physical proxy (wire RC + IO load from the technology); judged by
           LiveHD's own fast STA (`qor.lhd_sta`), the timer the mappers optimize.
    ideal  ideal wires (no wire RC, no IO load); judged by OpenSTA, the same
           judge the yosys+abc baseline gets.

Every other BSYN budget stays at the LiveHD default; the page prints the
settings each leg recorded.
"""
from __future__ import annotations

from lhdtrack.context import FlowContext

# key -> (mapper, extra settings, label, letter, diagnostic)
CONFIGS: dict[str, tuple[str, tuple[str, ...], str, str, bool]] = {
    "abc": ("abc", (), "livehd+abc", "A", False),
    "usyn": ("usyn", ("pass.usyn.tmap=native",), "livehd+usyn+native_tmap", "B", False),
    "usyn_bsyn": ("bsyn", ("pass.usyn.tmap=native", "synth.backsynth.seed=native"),
                  "livehd+usyn+bsyn", "C", False),
    "bsyn": ("bsyn", ("pass.usyn.tmap=native", "synth.backsynth.seed=balanced"),
             "livehd+bsyn", "D", False),
    "usyn_bsyn_nopeep": ("bsyn", ("pass.usyn.tmap=native", "synth.backsynth.seed=usyn"),
                         "livehd+usyn+bsyn_nopeephole", "E", True),
    "bsyn_clean": ("bsyn", ("pass.usyn.tmap=native", "synth.backsynth.seed=clean"),
                   "livehd+bsyn_clean", "F", True),
}

# Process node for the wire model, per staged technology.
TECH_NODE_NM = {"asap7": "7", "sky130": "130"}

PROFILES = {
    "phys": ("Physical proxy (primary)", "LiveHD fast STA"),
    "ideal": ("Ideal wires (OpenSTA comparison)", "OpenSTA"),
}

# Common to every leg: no incremental reuse, so synthesis time is a cold run,
# and a fixed 8 worker threads so CPU/wall compare fairly against the other
# tools (OpenROAD runs with 8 threads too; yosys+abc and xlsynth are serial).
COMMON = ("lhd.incremental=false", "lhd.jobs=8")


def profile_settings(profile: str, tech: str) -> tuple[str, ...]:
    if profile == "phys":
        node = TECH_NODE_NM.get(tech)
        return ((f"synth.tech_node_nm={node}",) if node else ()) + (
            "synth.wire_rc=auto", "synth.io_load=auto")
    if profile == "ideal":
        return ("synth.wire_rc=0", "synth.io_load=0")
    raise ValueError(f"unknown profile {profile!r}")


def flow_name(config: str, profile: str) -> str:
    return f"syn_lhdcmp_{config}_{profile}"


def lec_flow_name(config: str, profile: str) -> str:
    return f"lec_lhdcmp_{config}_{profile}"


def run_leg(ctx: FlowContext, config: str, profile: str) -> dict:
    from syn_lhd_verilog import run_mapper

    mapper, extra, label, letter, _ = CONFIGS[config]
    settings = COMMON + extra + profile_settings(profile, ctx.tech.name)
    # SAT optimization on, as in the default synthesis flow (`syn_lhd_verilog`).
    result = run_mapper(ctx, mapper, satopt=True, extra=settings, sdc=True)
    result["qor"]["lhdcmp"] = {"config": config, "profile": profile, "label": label,
                               "letter": letter, "settings": list(settings)}
    return result


def run_lec(ctx: FlowContext, config: str, profile: str) -> dict:
    from lec_netlist_verilog import run_mapper

    mapper = CONFIGS[config][0]
    out = run_mapper(ctx, mapper, satopt=True, synthesis_flow=flow_name(config, profile))
    for block in out.values():
        block["lhdcmp"] = {"config": config, "profile": profile}
    return out
