#!/usr/bin/env python3
import argparse
import shutil
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def run(cmd, check=True):
    print("[qa]", " ".join(str(c) for c in cmd), flush=True)
    return subprocess.run([str(c) for c in cmd], capture_output=True, text=True, check=check)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--place", default=str(ROOT / "F03_FULGUR/OUT/place.rbxlx"))
    ap.add_argument("--out", default=str(ROOT / "F03_FULGUR/OUT/sheet.jpg"))
    a = ap.parse_args()
    place = Path(a.place)
    out = Path(a.out)
    if not place.exists():
        raise SystemExit(f"place missing: {place}")
    if not shutil.which("rhr"):
        raise SystemExit("rhr not installed: pip install roblox-headless-renderer")

    checked = run(["rhr", "check", str(place)], check=False)
    print(checked.stdout.strip()[:800])
    if checked.stderr.strip():
        print(checked.stderr.strip()[:400])

    preview = out.parent / "qa_preview.png"
    run(["rhr", "preview", str(place), "--device", "phone", "--out", str(preview)])
    if not preview.exists():
        raise SystemExit("rhr preview produced no image")

    if shutil.which("ffmpeg"):
        subprocess.run(
            ["ffmpeg", "-y", "-v", "error", "-i", str(preview),
             "-q:v", "2", "-frames:v", "1", str(out)],
            check=True,
        )
    else:
        shutil.copyfile(preview, out)
    print(f"[qa] sheet ready: {out} ({out.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
