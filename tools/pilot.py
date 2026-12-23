#!/usr/bin/env python3
import argparse
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCHEMAS = ROOT / "schemas"
FPS = 30


def load_json(path):
    p = Path(path)
    if not p.exists():
        raise SystemExit(f"missing file: {p}")
    with p.open(encoding="utf-8") as f:
        return json.load(f)


def no_nulls(obj, trail=""):
    if obj is None:
        return [trail or "root"]
    if isinstance(obj, dict):
        out = []
        for k, v in obj.items():
            out.extend(no_nulls(v, f"{trail}.{k}" if trail else k))
        return out
    if isinstance(obj, list):
        out = []
        for i, v in enumerate(obj):
            out.extend(no_nulls(v, f"{trail}[{i}]"))
        return out
    return []


def check_timing(path):
    data = load_json(path)
    meta = data.get("meta", {})
    errors = []
    if data.get("schema_version") != "rustudio.timing.v1":
        errors.append("schema_version != rustudio.timing.v1")
    if meta.get("fps") != FPS:
        errors.append("meta.fps != 30")
    dur = meta.get("duration_seconds")
    frames = meta.get("total_frames")
    if not isinstance(dur, (int, float)) or dur <= 0:
        errors.append("meta.duration_seconds invalid")
    elif frames != round(dur * FPS):
        errors.append(f"meta.total_frames {frames} != round({dur} * 30) = {round(dur * FPS)}")
    for key in ("words", "segments"):
        if not isinstance(data.get(key), list):
            errors.append(f"{key} missing or not a list")
    nulls = no_nulls(data)
    if nulls:
        errors.append("null fields: " + ", ".join(nulls[:5]))
    return errors


def check_poses(path, timing_path=None):
    data = load_json(path)
    poses = data.get("poses") if isinstance(data, dict) else data
    errors = []
    if not isinstance(poses, list) or not poses:
        return ["poses missing or empty"]
    if len(poses) > 3000:
        errors.append(f"poses count {len(poses)} > 3000 (shot_path limit)")
    for i, p in enumerate(poses):
        if not isinstance(p, dict) or "position" not in p or "look_at" not in p:
            errors.append(f"pose {i} missing position/look_at")
            break
    if timing_path:
        t = load_json(timing_path)
        expected = (t.get("meta") or {}).get("total_frames")
        if expected and len(poses) != expected:
            errors.append(f"poses {len(poses)} != timing total_frames {expected}")
    return errors


def ffprobe(path):
    cmd = [
        "ffprobe", "-v", "error", "-select_streams", "v:0",
        "-show_entries", "stream=width,height,r_frame_rate,nb_frames:format=duration",
        "-of", "json", str(path),
    ]
    out = subprocess.run(cmd, capture_output=True, text=True, check=True)
    return json.loads(out.stdout)


def check_render(path):
    if not Path(path).exists():
        return [f"video missing: {path}"]
    try:
        info = ffprobe(path)
    except Exception as exc:
        return [f"ffprobe failed: {exc}"]
    streams = info.get("streams") or [{}]
    v = streams[0]
    fmt = info.get("format") or {}
    errors = []
    if (v.get("width"), v.get("height")) != (1080, 1920):
        errors.append(f"resolution {v.get('width')}x{v.get('height')} != 1080x1920")
    if v.get("r_frame_rate") != "30/1":
        errors.append(f"fps {v.get('r_frame_rate')} != 30/1")
    dur = float(fmt.get("duration") or 0)
    if dur <= 0:
        errors.append("duration <= 0")
    return errors


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("command", choices=["check-timing", "check-poses", "check-render", "status"])
    ap.add_argument("--timing", default=str(ROOT / "F02_GRIMALDUS/OUT/timing.json"))
    ap.add_argument("--poses", default=str(ROOT / "F03_FULGUR/OUT/poses.json"))
    ap.add_argument("--video", default=str(ROOT / "F04_MACHINA/OUT/final.mp4"))
    a = ap.parse_args()
    if a.command == "status":
        targets = {
            "audio_clean": ROOT / "F01_CERVEAU/OUT/audio_clean.mp3",
            "timing": ROOT / a.timing,
            "poses": ROOT / a.poses if not Path(a.poses).is_absolute() else Path(a.poses),
            "video": ROOT / a.video if not Path(a.video).is_absolute() else Path(a.video),
        }
        for name, path in targets.items():
            print(f"{name}: {'OK' if path.exists() else 'MISSING'} ({path})")
        return
    if a.command == "check-timing":
        errors = check_timing(a.timing)
    elif a.command == "check-poses":
        errors = check_poses(a.poses, a.timing)
    else:
        errors = check_render(a.video)
    if errors:
        for e in errors:
            print("FAIL:", e, file=sys.stderr)
        sys.exit(1)
    print("VICTORIA — validation OK")


if __name__ == "__main__":
    main()
