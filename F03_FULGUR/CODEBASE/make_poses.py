#!/usr/bin/env python3
import argparse
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MAX_POSES = 3000
FPS = 30

STYLES = ("pushIn", "orbit", "low", "high", "closeup")


def luau_str(s):
    return json.dumps(s, ensure_ascii=False)


def camera_for(frame, segments, total_frames):
    idx = 0
    for i, seg in enumerate(segments):
        if seg["start_frame"] <= frame:
            idx = i
        else:
            break
    seg = segments[idx] if segments else {"start_frame": 1, "end_frame": total_frames}
    start = max(1, int(seg.get("start_frame", 1)))
    end = max(start + 1, int(seg.get("end_frame", total_frames)))
    p = max(0.0, min(1.0, (frame - start) / (end - start)))
    style = STYLES[idx % len(STYLES)]

    targets = [(-0.8, 1.8, 1.5), (1.6, 1.8, -2.2), (-2.1, 1.2, -4.0)]
    tx, ty, tz = targets[idx % len(targets)]
    angle = -0.35 + (idx % 3) * 0.45 + (p - 0.5) * (0.5 if style == "orbit" else 0.12)
    radius = {"pushIn": 7.5 - 2.0 * p, "orbit": 7.0, "low": 6.5,
              "high": 8.0, "closeup": 4.5 - 0.8 * p}.get(style, 7.0)
    height = {"low": 1.1, "high": 5.0 + 1.5 * p, "closeup": 2.1}.get(style, 2.4 + 0.4 * p)

    px = tx + math.sin(angle) * radius
    pz = tz + math.cos(angle) * radius
    py = max(0.45, height)
    return {
        "position": [round(px, 4), round(py, 4), round(pz, 4)],
        "look_at": [round(tx, 4), round(ty, 4), round(tz, 4)],
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--timing", default=str(ROOT / "F02_GRIMALDUS/OUT/timing.json"))
    ap.add_argument("--out", default=str(ROOT / "F03_FULGUR/OUT/poses.json"))
    ap.add_argument("--generated", default=str(ROOT / "F03_FULGUR/src/generated"))
    a = ap.parse_args()

    timing = json.loads(Path(a.timing).read_text(encoding="utf-8"))
    meta = timing["meta"]
    segments = timing["segments"]
    total = min(int(meta["total_frames"]), MAX_POSES)
    poses = [camera_for(f, segments, total) for f in range(1, total + 1)]

    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({
        "schema_version": "rustudio.poses.v1",
        "fps": FPS,
        "total_frames": total,
        "poses": poses,
    }, indent=2), encoding="utf-8")

    gen = Path(a.generated)
    gen.mkdir(parents=True, exist_ok=True)
    words = [{
        "word": w["word"],
        "start_frame": w["start_frame"],
        "end_frame": w["end_frame"],
        "is_strong": bool(w["is_strong"]),
    } for w in timing["words"]]
    timing_luau = (
        "return {\n"
        f"  meta = {{ fps = {FPS}, duration_seconds = {meta['duration_seconds']}, "
        f"total_frames = {total}, audio_path = {luau_str(meta['audio_path'])} }},\n"
        "  words = {\n"
        + "".join(
            f"    {{ word = {luau_str(w['word'])}, start_frame = {w['start_frame']}, "
            f"end_frame = {w['end_frame']}, is_strong = {'true' if w['is_strong'] else 'false'} }},\n"
            for w in words
        )
        + "  },\n}\n"
    )
    (gen / "timing.luau").write_text(timing_luau, encoding="utf-8")

    poses_luau = (
        "return {\n"
        + "".join(
            f"  {{ position = {{{', '.join(str(v) for v in p['position'])}}}, "
            f"look_at = {{{', '.join(str(v) for v in p['look_at'])}}} }},\n"
            for p in poses
        )
        + "}\n"
    )
    (gen / "poses.luau").write_text(poses_luau, encoding="utf-8")
    print(json.dumps({"poses": total, "poses_json": str(out), "generated": str(gen)}, indent=2))


if __name__ == "__main__":
    main()
