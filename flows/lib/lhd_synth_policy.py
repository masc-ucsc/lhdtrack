"""Measured synthesis profiles shared by Verilog, Pyrope and netlist LEC."""
from __future__ import annotations

import os
import shlex


def color_settings(tech: str) -> list[str]:
    """Let the compiler select its default coloring for either technology."""
    return []


def abc_settings(tech: str) -> list[str]:
    """The optional comparison changes only ABC's SAT optimization switch.

    LHDTRACK_LHD_SET adds explicit `key=value` lhd settings (space separated)
    for an experiment run, e.g. `pass.abc.memory=true`; they are recorded with
    each measurement through recorded_settings."""
    out = []
    for item in os.environ.get("LHDTRACK_LHD_SET", "").split():
        if "=" not in item:
            raise ValueError(f"LHDTRACK_LHD_SET entries must be key=value, got {item!r}")
        out += ["--set", item]
    satopt = os.environ.get("LHDTRACK_ABC_SATOPT")
    if satopt is None or satopt == "true":
        return out
    if satopt not in {"true", "false"}:
        raise ValueError("LHDTRACK_ABC_SATOPT must be true or false")
    return out + ["--set", f"pass.abc.satopt={satopt}"]


def mapping_settings(tech: str, mapper: str, delay: str | None) -> list[str]:
    """Apply an explicit mapping-delay experiment without duplicate CLI keys."""
    key = "synth.delay"
    legacy = {"abc.delay": "abc", "pass.abc.delay": "abc",
              "usyn.delay": "usyn", "pass.usyn.delay": "usyn"}
    settings = abc_settings(tech)
    other = []
    override = None
    for i in range(0, len(settings), 2):
        name, value = settings[i + 1].split("=", 1)
        if name in legacy and legacy[name] != mapper:
            continue
        if name == key or name in legacy:
            if override is not None and override != value:
                raise ValueError(f"conflicting {key} overrides")
            override = value
        else:
            other.extend(settings[i:i + 2])
    fractional = any(option.startswith("synth.delay_frac=") for option in other[1::2])
    target = override
    if target is None and not fractional:
        target = delay
    return (["--set", f"{key}={target}"] if target is not None else []) + other


def abc_sn_settings(settings: list[str]) -> list[str]:
    """Fixed arithmetic only for the named SN comparison; defaults are untouched."""
    fixed = {"pass.abc.adder": "brent", "pass.abc.multiplier": "sn",
             "pass.abc.barrel": "log", "pass.abc.region_opts": "{}"}
    out = []
    for i in range(0, len(settings), 2):
        if settings[i + 1].split("=", 1)[0] not in fixed:
            out.extend(settings[i:i + 2])
    for key, value in fixed.items():
        out.extend(["--set", f"{key}={value}"])
    return out


def recorded_settings(commands: list[str]) -> dict[str, str]:
    """Store actual command settings with each measurement; never infer history."""
    selected = {"pass.color.synth_alg", "pass.color.ctrl_cones", "pass.color.forward",
                "pass.color.stop_arith", "pass.color.stop_mux", "pass.color.max_gate",
                "pass.abc.area_relax", "pass.abc.area_flow", "pass.abc.satopt",
                "pass.abc.memory", "pass.satopt"}
    selected.update({"pass.abc.adder", "pass.abc.multiplier", "pass.abc.barrel",
                     "pass.abc.region_opts", "pass.abc.ware_max_cells"})
    settings = {"base": "compiler defaults"}
    for command in commands:
        argv = shlex.split(command)
        for i, token in enumerate(argv[:-1]):
            if token != "--set":
                continue
            key, value = argv[i + 1].split("=", 1)
            if key.startswith("abc."):
                key = "pass." + key
            if (key in selected or key.startswith(("pass.usyn.", "pass.color."))
                    or key in {"pass.abc.large_ge", "pass.abc.flatten"}
                    or key in {"pass.abc.delay", "synth.delay", "synth.delay_frac", "synth.mapper"}
                    or key.startswith(("synth.tune.", "synth.backsynth."))
                    or key in {"synth.adder", "synth.multiplier", "synth.barrel",
                               "synth.block_size"}):
                settings[key] = value
    return settings
