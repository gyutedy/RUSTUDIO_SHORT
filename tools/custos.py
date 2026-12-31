#!/usr/bin/env python3
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONTRACTS = {
    "F01": ["story.v1.json", "audio_clean.mp3"],
    "F02": ["timing.json"],
    "F03": ["place.rbxlx", "poses.json", "sheet.jpg"],
    "F04": ["final.mp4", "render.v1.json"],
    "F04B": ["final.mp4", "render.v1.json"],
    "F04C": [],
}
OUT = {
    "F01": ROOT / "F01_CERVEAU/OUT",
    "F02": ROOT / "F02_GRIMALDUS/OUT",
    "F03": ROOT / "F03_FULGUR/OUT",
    "F04": ROOT / "F04_MACHINA/OUT",
    "F04B": ROOT / "F04_B_BLENDER/OUT_B",
    "F04C": ROOT / "F04_C_TOWN/OUT_C",
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--frigate", required=True, choices=list(CONTRACTS))
    ap.add_argument("--mode", choices=["check-in", "check-out"], required=True)
    a = ap.parse_args()
    folder = OUT[a.frigate]
    missing = [name for name in CONTRACTS[a.frigate] if not (folder / name).exists()]
    if missing:
        print(f"VICTORIA FAIL — {a.frigate} {a.mode}: missing " + ", ".join(missing), file=sys.stderr)
        sys.exit(1)
    for name in CONTRACTS[a.frigate]:
        p = folder / name
        if p.stat().st_size == 0:
            print(f"VICTORIA FAIL — {a.frigate} {a.mode}: empty {name}", file=sys.stderr)
            sys.exit(1)
    extra = []
    for name in CONTRACTS[a.frigate]:
        if name.endswith(".json"):
            data = json.loads((folder / name).read_text(encoding="utf-8"))
            if "schema_version" in data and not data["schema_version"].startswith("rustudio."):
                extra.append(f"bad schema_version in {name}")
    if extra:
        print("VICTORIA FAIL — " + "; ".join(extra), file=sys.stderr)
        sys.exit(1)
    print(f"VICTORIA — {a.frigate} {a.mode} OK")


if __name__ == "__main__":
    main()
