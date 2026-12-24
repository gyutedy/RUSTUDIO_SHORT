#!/usr/bin/env python3
import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SHOTS_PER_RUN = 300
SHOT_RE = re.compile(r"shot-([0-9.]+)s\.png$")


def run(cmd):
    print("[render]", " ".join(str(c) for c in cmd), flush=True)
    subprocess.run([str(c) for c in cmd], check=True)


def shot_files(chunks_dir):
    found = []
    for p in Path(chunks_dir).glob("part_*/shot-*.png"):
        m = SHOT_RE.search(p.name)
        if m:
            found.append((float(m.group(1)), p))
    found.sort(key=lambda x: x[0])
    return [p for _, p in found]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--place", default=str(ROOT / "F03_FULGUR/OUT/place.rbxlx"))
    ap.add_argument("--poses", default=str(ROOT / "F03_FULGUR/OUT/poses.json"))
    ap.add_argument("--out", default=str(ROOT / "F04_MACHINA/OUT"))
    ap.add_argument("--rustudio-bin", default="rustudio")
    ap.add_argument("--width", type=int, default=1080)
    ap.add_argument("--height", type=int, default=1920)
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()

    out = Path(a.out)
    chunks_dir = out / "chunks"
    chunks_dir.mkdir(parents=True, exist_ok=True)
    for old in chunks_dir.glob("part_*"):
        if old.is_dir():
            import shutil
            shutil.rmtree(old)

    poses_data = json.loads(Path(a.poses).read_text(encoding="utf-8"))
    fps = int(poses_data.get("fps", 30))
    total = int(poses_data["total_frames"])
    times = [i / fps for i in range(total)]
    groups = [times[i:i + SHOTS_PER_RUN] for i in range(0, len(times), SHOTS_PER_RUN)]

    if a.dry_run:
        manifest = {"fps": fps, "total_frames": total,
                    "chunk_sizes": [len(g) for g in groups], "frames": []}
        (out / "frames_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
        print(json.dumps(manifest, indent=2))
        return

    place = str(Path(a.place).resolve())
    for idx, group in enumerate(groups):
        target = chunks_dir / f"part_{idx:02d}"
        target.mkdir(parents=True, exist_ok=True)
        shot_arg = ",".join(f"{t:.6f}" for t in group)
        print(f"[render] chunk {idx + 1}/{len(groups)} ({len(group)} frames)", flush=True)
        cmd = [
            a.rustudio_bin, place,
            "--play", "--headless", "--no-ui", "--no-core-ui",
            "--window", f"{a.width}x{a.height}",
            "--fixed-dt", f"1/{fps}",
            "--screenshot", str((target / "shot.png").resolve()),
            "--shots", shot_arg,
            "--result", str((target / "result.json").resolve()),
        ]
        run(cmd)

    pngs = shot_files(chunks_dir)
    if len(pngs) < total:
        print(f"[render] WARNING: {len(pngs)} frames for {total} expected", file=sys.stderr)
    manifest = {
        "fps": fps,
        "total_frames": total,
        "chunk_sizes": [len(g) for g in groups],
        "frames": [str(p) for p in pngs],
    }
    (out / "frames_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(json.dumps({"frames": len(pngs), "chunks": len(groups)}, indent=2))


if __name__ == "__main__":
    main()
