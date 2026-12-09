#!/usr/bin/env python3
"""Build RustSys from the RustEDA checkout and register it in var/toolchain/toolchain.json.

    tools/stage_rustsys.py [--rustsys DIR] [--no-build]

The binary is copied to var/toolchain/rustsys/<digest>/rustsys so a later cargo build cannot
move it under a running regression, and `bin.rustsys` / `versions.rustsys` are updated. The
`syn_rustsys*` flows resolve it only from there, like every other tool.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--rustsys", type=Path, default=ROOT.parent / "RustEDA/modules/RustSys")
    ap.add_argument("--no-build", action="store_true")
    args = ap.parse_args()
    env = {**os.environ, "PATH": f"{Path.home()}/.cargo/bin:{os.environ['PATH']}"}
    if not args.no_build:
        subprocess.run(["cargo", "build", "--release", "-p", "rustsys-cli"], cwd=args.rustsys,
                       env=env, check=True)
    built = args.rustsys / "target/release/rustsys"
    digest = hashlib.sha256(built.read_bytes()).hexdigest()[:16]
    dest = ROOT / "var/toolchain/rustsys" / digest / "rustsys"
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(built, dest)
    version = subprocess.check_output([str(dest), "--version"], text=True).strip()
    rev = subprocess.check_output(["git", "-C", str(args.rustsys), "rev-parse", "--short", "HEAD"],
                                  text=True).strip()
    dirty = subprocess.run(["git", "-C", str(args.rustsys), "diff", "--quiet"]).returncode != 0
    path = ROOT / "var/toolchain/toolchain.json"
    doc = json.loads(path.read_text())
    doc["bin"]["rustsys"] = str(dest)
    doc.setdefault("versions", {})["rustsys"] = (
        f"{version} {rev}{'+dirty' if dirty else ''} sha256:{digest}")
    path.write_text(json.dumps(doc, indent=2) + "\n")
    print(f"rustsys -> {dest}\n  {doc['versions']['rustsys']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
