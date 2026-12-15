#!/usr/bin/env python3
"""Build xlsynth-driver from an xlsynth-crate checkout and register it in var/toolchain/toolchain.json.

    tools/stage_xlsynth.py [--crate DIR] [--protoc PATH] [--no-build]

The binary is copied to var/toolchain/xlsynth/<digest>/xlsynth-driver so a later cargo build
cannot move it under a running regression, and `bin.xlsynth_driver` /
`versions.xlsynth_driver` are updated. The `syn_xlsynth` flow and tools/import_xls.py resolve it
only from there, like every other tool. Building xlsynth-g8r needs `protoc` (PROTOC).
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
    ap.add_argument("--crate", type=Path, default=ROOT.parent / "xlsynth-crate")
    ap.add_argument("--protoc", type=Path, help="protoc for the xlsynth-g8r build (PROTOC)")
    ap.add_argument("--no-build", action="store_true")
    args = ap.parse_args()
    env = {**os.environ, "PATH": f"{Path.home()}/.cargo/bin:{os.environ['PATH']}"}
    if args.protoc:
        env["PROTOC"] = str(args.protoc)
    if not args.no_build:
        subprocess.run(["cargo", "build", "--release", "-p", "xlsynth-driver"], cwd=args.crate,
                       env=env, check=True)
    built = args.crate / "target/release/xlsynth-driver"
    digest = hashlib.sha256(built.read_bytes()).hexdigest()[:16]
    dest = ROOT / "var/toolchain/xlsynth" / digest / "xlsynth-driver"
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(built, dest)
    # The driver links the libxls DSO that xlsynth-sys downloaded into the cargo build tree.
    libs = sorted(args.crate.glob("target/release/build/xlsynth-sys/*/out/libxls-*.so"),
                  key=lambda p: p.stat().st_mtime)
    if not libs:
        raise SystemExit("no libxls-*.so under target/release/build/xlsynth-sys")
    shutil.copy2(libs[-1], dest.parent / libs[-1].name)
    version = subprocess.check_output([str(dest), "version"], text=True,
                                      env={**os.environ, "LD_LIBRARY_PATH": str(dest.parent)}).strip()
    rev = subprocess.check_output(["git", "-C", str(args.crate), "rev-parse", "--short", "HEAD"],
                                  text=True).strip()
    dirty = subprocess.run(["git", "-C", str(args.crate), "diff", "--quiet"]).returncode != 0
    path = ROOT / "var/toolchain/toolchain.json"
    doc = json.loads(path.read_text())
    doc["bin"]["xlsynth_driver"] = str(dest)
    doc.setdefault("env", {})["xlsynth_driver"] = {"LD_LIBRARY_PATH": str(dest.parent)}
    doc.setdefault("versions", {})["xlsynth_driver"] = (
        f"xlsynth-driver {version} {rev}{'+dirty' if dirty else ''} sha256:{digest}")
    path.write_text(json.dumps(doc, indent=2) + "\n")
    print(f"xlsynth-driver -> {dest}\n  {doc['versions']['xlsynth_driver']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
