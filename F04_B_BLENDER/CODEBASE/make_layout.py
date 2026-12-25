#!/usr/bin/env python3
"""Deterministic layout for F04-B (option b).

Produces rustudio.layout.v1 from timing.json (single clock) + frozen asset list.
Pure function of timing.json + optional qa.json (DeepSeek framing/pose/QA fixes only).
DeepSeek never writes render code: it only edits qa.json fields (camera radius,
shot list, pose names, face names). scene.py renders deterministically from this.
"""
import argparse
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DECOR_ORDER = [
    'low_poly_city_v2.glb',        # 0.0 s -> "In this town..." opening street
    'modern_house_low_poly.glb',
    'low_poly_kitchen_simple.glb',
    'classroom_model_1.glb',
]
FACES = ['Classic Roblox Face.png', 'Friendly Smile.png', 'Shocked.png', 'Happy Wink.png']
POSES = ['idle', 'point', 'react', 'freeze']
RIG = 'Rigs/Starter_Blocky_Rig.blend'


def build(timing, qa=None):
    qa = qa or {}
    fps = timing['meta']['fps']
    total = timing['meta']['total_frames']
    duration = timing['meta']['duration_seconds']
    segments = timing.get('segments') or []
    overrides = {int(k): v for k, v in (qa.get('shots') or {}).items()}
    radius = float(qa.get('camera_radius', 11.0))
    radius = max(radius, 9.0)  # never inside the character / walls
    shots = []

    # Shot 0 always opens on the town (required by "In this town" formula)
    n_seg = max(1, len(segments))
    for i in range(n_seg):
        seg = segments[i] if segments else {}
        t0 = float(seg.get('start', i * duration / n_seg))
        t1 = float(seg.get('end', (i + 1) * duration / n_seg))
        frame = max(0, int(round(t0 * fps)))
        ov = overrides.get(i, {})
        decor = ov.get('decor') or (DECOR_ORDER[min(i, len(DECOR_ORDER) - 1)] if i < len(DECOR_ORDER)
                                    else DECOR_ORDER[(i % (len(DECOR_ORDER) - 1)) + 1])
        ang = (math.pi / 4 - i * 0.24) % (2 * math.pi)
        r = float(ov.get('radius', radius)) * 1.15
        cam = ov.get('camera') or {
            'position': [round(math.cos(ang) * r, 4), round(math.sin(ang) * r, 4), round(9.0 + (i % 3) * 0.8, 4)],
            'look_at': [0.0, 0.0, 1.2],
        }
        shots.append({
            'at': round(t0, 4),
            'end': round(t1, 4),
            'frame': frame,
            'decor': decor,
            'rig': RIG,
            'face': ov.get('face') or FACES[i % len(FACES)],
            'pose': ov.get('pose') or POSES[i % len(POSES)],
            'character_pos': ov.get('character_pos') or [0.0, 0.0, 0.0],
            'camera': cam,
        })

    return {
        'schema_version': 'rustudio.layout.v1',
        'fps': fps,
        'total_frames': total,
        'duration_seconds': duration,
        'camera_radius_min': 9.0,
        'shots': shots,
        'qa': qa,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--timing', default=str(ROOT / 'F02_GRIMALDUS/OUT/timing.json'))
    ap.add_argument('--qa', default='')
    ap.add_argument('--out', default=str(ROOT / 'F04_B_BLENDER/OUT_B/layout.json'))
    a = ap.parse_args()
    timing = json.loads(Path(a.timing).read_text(encoding='utf-8'))
    qa = json.loads(Path(a.qa).read_text(encoding='utf-8')) if a.qa and Path(a.qa).exists() else {}
    layout = build(timing, qa)
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(layout, indent=2), encoding='utf-8')
    print(f"layout: {len(layout['shots'])} shots, {layout['total_frames']} frames -> {out}")


if __name__ == '__main__':
    main()
