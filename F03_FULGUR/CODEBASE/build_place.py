#!/usr/bin/env python3
import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def run(cmd):
    print("[build]", " ".join(str(c) for c in cmd), flush=True)
    subprocess.run([str(c) for c in cmd], check=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--project", default=str(ROOT / "F03_FULGUR/default.project.json"))
    ap.add_argument("--out", default=str(ROOT / "F03_FULGUR/OUT/place.rbxlx"))
    a = ap.parse_args()
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    run(["rojo", "build", a.project, "-o", out])
    if not out.exists() or out.stat().st_size == 0:
        raise SystemExit("rojo produced no place file")
    print(f"[build] OK {out} ({out.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
