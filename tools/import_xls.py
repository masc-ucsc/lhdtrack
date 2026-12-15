#!/usr/bin/env python3
"""Import XLS DSLX designs as lhdtrack tests (suite `xls`).

    tools/import_xls.py [--xls DIR] [--only NAME ...] [--force]

Each design becomes tests/xls_<name>/ with:

    dslx/            the DSLX top file and every repository module it imports, at their
                     repository-relative paths (so `--dslx_path dslx` resolves them);
                     stdlib imports come from the staged driver
    verilog/         the RTL xlsynth generates for it (`dslx2pipeline`, one stage with flopped
                     inputs and outputs, so every design is register-to-register) -- the SAME
                     pre-synthesis Verilog yosys+abc and LiveHD synthesize
    constraints/     a clocked SDC per technology (tools/gen_sdc.py shape and periods)
    design.toml      synthesis flows: yosys+abc, LiveHD, and xlsynth's own gate flow
                     (`syn_xlsynth`: dslx-stitch-g8r-pipeline + g8r2gv)

A design is imported only when xlsynth both generates its RTL and lowers it to gates, so
the comparison never has a hole on the xlsynth side by construction.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from gen_sdc import generate  # noqa: E402
from ports import Port, PortList  # noqa: E402

# name -> (repository file or None for a wrapper, DSLX top function, wrapper source)
WRAPPERS = {
    "fp32_add": "import float32;\nfn fp32_add(x: float32::F32, y: float32::F32) -> float32::F32 { float32::add(x, y) }\n",
    "fp32_mul": "import float32;\nfn fp32_mul(x: float32::F32, y: float32::F32) -> float32::F32 { float32::mul(x, y) }\n",
    "fp32_fma": "import float32;\nfn fp32_fma(a: float32::F32, b: float32::F32, c: float32::F32) -> float32::F32 { float32::fma(a, b, c) }\n",
    "bf16_add": "import bfloat16;\nfn bf16_add(x: bfloat16::BF16, y: bfloat16::BF16) -> bfloat16::BF16 { bfloat16::add(x, y) }\n",
    "bf16_mul": "import bfloat16;\nfn bf16_mul(x: bfloat16::BF16, y: bfloat16::BF16) -> bfloat16::BF16 { bfloat16::mul(x, y) }\n",
    "fp64_add": "import float64;\nfn fp64_add(x: float64::F64, y: float64::F64) -> float64::F64 { float64::add(x, y) }\n",
    "fp64_mul": "import float64;\nfn fp64_mul(x: float64::F64, y: float64::F64) -> float64::F64 { float64::mul(x, y) }\n",
    "umul32": "fn umul32(x: u32, y: u32) -> u64 { (x as u64) * (y as u64) }\n",
    "add64": "fn add64(x: u64, y: u64) -> u64 { x + y }\n",
}
DESIGNS = {
    # name: (repo-relative file, top)
    "tiny_adder": ("xls/examples/tiny_adder.x", "tiny_adder"),
    "sha256": ("xls/examples/sha256.x", "main"),
    "cubic_bezier": ("xls/examples/cubic_bezier.x", "main"),
    "nested_sel": ("xls/examples/nested_sel.x", "main"),
    "overflow_detect": ("xls/examples/overflow_detect.x", "main"),
    "capitalize": ("xls/examples/capitalize.x", "main"),
    "find_index": ("xls/examples/find_index.x", "find_index"),
    "prefix_sum": ("xls/examples/prefix_sum.x", "prefix_sum"),
    "sparse_prefix_sum": ("xls/examples/sparse_prefix_sum.x", "sparse_prefix_sum"),
    "lfsr8": ("xls/examples/lfsr.x", "lfsr8"),
    "large_array": ("xls/examples/large_array.x", "large_array"),
    "riscv_simple": ("xls/examples/riscv_simple.x", "run_instruction"),
    "hack_cpu": ("xls/examples/hack_cpu.x", "cpu"),
    "aes_encrypt": ("xls/modules/aes/aes.x", "encrypt"),
    "aes_decrypt": ("xls/modules/aes/aes.x", "decrypt"),
    "gf128_mul": ("xls/modules/aes/ghash.x", "gf128_mul"),
    "add_dual_path_f32": ("xls/modules/add_dual_path/dual_path.x", "add_dual_path_f32"),
    "add_dual_path_bf16": ("xls/modules/add_dual_path/dual_path.x", "add_dual_path_bf16"),
    **{name: (None, name) for name in WRAPPERS},
}
IMPORT_RE = re.compile(r"^\s*import\s+([A-Za-z_][\w.]*)", re.MULTILINE)


def toolchain() -> dict:
    return json.loads((ROOT / "var/toolchain/toolchain.json").read_text())


def driver(tc: dict) -> tuple[str, dict]:
    path = tc["bin"].get("xlsynth_driver")
    if not path:
        raise SystemExit("xlsynth_driver is not staged; run tools/stage_xlsynth.py")
    return path, {**os.environ, **tc.get("env", {}).get("xlsynth_driver", {})}


def closure(xls: Path, rel: str) -> list[str]:
    """The file and every repository module it imports (dotted paths under the checkout)."""
    seen, todo = [], [rel]
    while todo:
        cur = todo.pop()
        if cur in seen:
            continue
        seen.append(cur)
        for mod in IMPORT_RE.findall((xls / cur).read_text()):
            path = mod.replace(".", "/") + ".x"
            if "." in mod and (xls / path).exists():
                todo.append(path)
    return seen


def run(argv: list[str], env: dict, cwd: Path) -> subprocess.CompletedProcess:
    return subprocess.run(argv, env=env, cwd=cwd, capture_output=True, text=True, timeout=1800)


def ports_of(verilog: str, top: str) -> PortList:
    """xlsynth emits one `module top(input wire [N:0] a, ...)`; read it directly."""
    head = verilog[verilog.index(f"module {top}("):]
    head = head[:head.index(");")]
    ports = []
    for m in re.finditer(r"(input|output)\s+wire\s*(?:\[(\d+):0\])?\s*(\w+)", head):
        ports.append(Port(m.group(3), m.group(1), int(m.group(2)) + 1 if m.group(2) else 1))
    return PortList(top=top, ports=ports, source="regex")


def import_one(name: str, xls: Path, rev: str, exe: str, env: dict, force: bool) -> str:
    test = f"xls_{name}"
    dest = ROOT / "tests" / test
    if dest.exists() and not force:
        return "exists"
    rel, top = DESIGNS[name]
    tmp = ROOT / "var" / "xls-import" / test  # outside tests/: corpus discovery sees only finished tests
    shutil.rmtree(tmp, ignore_errors=True)
    (tmp / "dslx").mkdir(parents=True)
    if rel is None:
        rel = f"lhdtrack/xls/{name}.x"
        (tmp / "dslx" / rel).parent.mkdir(parents=True, exist_ok=True)
        (tmp / "dslx" / rel).write_text(
            "// lhdtrack wrapper: exposes one DSLX standard-library operator as a top function.\n"
            + WRAPPERS[name])
        files = [rel]
    else:
        files = closure(xls, rel)
        for f in files:
            (tmp / "dslx" / f).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(xls / f, tmp / "dslx" / f)
    dslx = tmp / "dslx"
    common = ["--dslx_input_file", str(dslx / rel), "--dslx_path", str(dslx)]
    rtl = run([exe, "dslx2pipeline", *common, "--dslx_top", top, "--delay_model", "asap7",
               "--pipeline_stages", "1", "--flop_inputs", "true", "--flop_outputs", "true",
               "--module_name", test, "--use_system_verilog", "false"], env, tmp)
    if rtl.returncode != 0 or f"module {test}(" not in rtl.stdout:
        shutil.rmtree(tmp)
        return "rtl failed: " + (rtl.stderr.strip().splitlines() or ["?"])[-1][:160]
    gates = run([exe, "dslx-stitch-g8r-pipeline", *common, "--stages", top,
                 "--output_design_name", test], env, tmp)
    if gates.returncode != 0 or not gates.stdout.startswith("g8r"):
        shutil.rmtree(tmp)
        return "g8r failed: " + (gates.stderr.strip().splitlines() or ["?"])[-1][:160]
    (tmp / "verilog").mkdir()
    (tmp / "verilog" / f"{test}.v").write_text(rtl.stdout)
    (tmp / "verilog" / "filelist.f").write_text(f"{test}.v\n")
    pl = ports_of(rtl.stdout, test)
    (tmp / "constraints").mkdir()
    (tmp / "constraints" / "asap7.sdc").write_text(generate(pl, 400.0, "ps"))
    (tmp / "constraints" / "sky130.sdc").write_text(generate(pl, 20.0, "ns"))
    shutil.copy2(xls / "LICENSE", tmp / "LICENSE")
    (tmp / "design.toml").write_text(f"""# {test} -- generated by tools/import_xls.py; see the [xls] table for the DSLX source.
[design]
name  = "{test}"
top   = "{test}"
kind  = "sequential"
suite = "xls"

[provenance]
upstream = "xlsynth"
rev      = "{rev}"
path     = "{rel if DESIGNS[name][0] else 'lhdtrack wrapper over the DSLX standard library'}"
license  = "Apache-2.0"

[status]
# Machine-generated RTL (xlsynth codegen), no Pyrope port.
pyrope = "none"
lec    = "none"

[xls]
# xlsynth's own flow reads the DSLX, the others read verilog/ (generated from it).
dslx_file = "{rel}"
dslx_top  = "{top}"
dslx_path = "dslx"
# dslx2pipeline: one stage, flopped inputs and outputs.
pipeline  = "--pipeline_stages 1 --flop_inputs true --flop_outputs true --delay_model asap7"

[[config]]
id     = "default"
params = {{}}

[synth]
flows = ["syn_yosys_abc", "syn_lhd_verilog", "syn_xlsynth"]

[lec]
flows = ["lec_xlsynth"]
""")
    (tmp / "README.md").write_text(
        f"# {test}\n\nDSLX `{top}` from xlsynth `{rel}` (rev {rev}), lowered to Verilog by "
        "`xlsynth-driver dslx2pipeline` with one stage and flopped inputs/outputs. "
        "Generated by `tools/import_xls.py`.\n")
    shutil.rmtree(dest, ignore_errors=True)
    tmp.rename(dest)
    return "imported"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--xls", type=Path, default=ROOT.parent / "xlsynth")
    ap.add_argument("--only", action="append")
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()
    exe, env = driver(toolchain())
    rev = subprocess.check_output(["git", "-C", str(args.xls), "rev-parse", "HEAD"], text=True).strip()
    for name in args.only or DESIGNS:
        print(f"{name:20} {import_one(name, args.xls, rev, exe, env, args.force)}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
