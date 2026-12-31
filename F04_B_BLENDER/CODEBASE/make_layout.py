#!/usr/bin/env python3
"""Deterministic layout for F04-B (option b).

Produces rustudio.layout.v1 from timing.json (single clock) + frozen asset list.
Pure function of timing.json + optional qa.json (DeepSeek framing/pose/QA fixes only).
DeepSeek never writes render code: it only edits qa.json fields (camera radius,
shot list, pose names, face names). scene.py renders deterministically from this.

Staging rule: decor sits BEHIND at Y=-9, character at Y=0, camera in +Y facing
the character's front (face visible). Shot 0 opens on Brookhaven street.
"""
import argparse
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DECOR_ORDER = [
    'STREET_3D',                   # 0.0 s -> procedural 3D Roblox street (opening)
    'modern_house_low_poly.glb',
    'low_poly_kitchen.glb',
    'classroom_model_1.glb',
]
FACES = ['Classic Roblox Face.png', 'Friendly Smile.png', 'Shocked.png', 'Happy Wink.png']
POSES = ['idle', 'point', 'react', 'freeze']
RIG = 'Rigs/Starter_Blocky_Rig.blend'
DECOR_Y = 0.0     # decor centered on the character (interiors surround the actor)


def build(timing, qa=None):
    qa = qa or {}
    fps = timing['meta']['fps']
    total = timing['meta']['total_frames']
    duration = timing['meta']['duration_seconds']
    segments = timing.get('segments') or []
    overrides = {int(k): v for k, v in (qa.get('shots') or {}).items()}
    radius = max(float(qa.get('camera_radius', 9.0)), 3.0)
    rig_yaw = float(qa.get('rig_yaw', 180.0))
    shots = []
    strong = [w for w in timing.get('words', []) if w.get('is_strong')]

    n_seg = max(1, len(segments))
    for i in range(n_seg):
        seg = segments[i] if segments else {}
        t0 = float(seg.get('start', i * duration / n_seg))
        t1 = float(seg.get('end', (i + 1) * duration / n_seg))
        frame = max(0, int(round(t0 * fps)))
        ov = overrides.get(i, {})
        decor = ov.get('decor') or (DECOR_ORDER[min(i, len(DECOR_ORDER) - 1)] if i < len(DECOR_ORDER)
                                    else DECOR_ORDER[(i % (len(DECOR_ORDER) - 1)) + 1])
        close = (i % 3 == 2) or (i % 2 == 1 and any(t0 <= w['start'] <= t1 for w in strong))
        # Camera in +Y (front of character), slight yaw for variety
        yaw = ((i % 5) - 2) * 0.12
        # Camera at eye height (~4.4) for a 5-unit character, looking at face (~4.4)
        if i == 0:
            r, z, look_z, kind = 11.0, 4.6, 3.6, 'opening'
        elif close:
            r, z, look_z, kind = 5.0, 4.6, 4.3, 'close'
        elif i % 3 == 1:
            r, z, look_z, kind = 7.5, 4.8, 3.8, 'medium'
        else:
            r, z, look_z, kind = 9.5, 5.0, 3.4, 'wide'
        r = float(ov.get('radius', r))
        cam = ov.get('camera') or {
            'position': [round(math.sin(yaw) * r, 4), round(math.cos(yaw) * r, 4), z],
            'look_at': [0.0, 0.0, look_z],
        }
        step = (i % 4) - 1.5
        cp = ov.get('character_pos') or [round(step * 0.3, 4), 0.0, 0.0]
        shots.append({
            'at': round(t0, 4),
            'end': round(t1, 4),
            'frame': frame,
            'decor': decor,
            'decor_y': DECOR_Y,
            'rig': RIG,
            'face': ov.get('face') or FACES[i % len(FACES)],
            'pose': ov.get('pose') or POSES[0 if i == 0 else (i % 3)],
            'character_pos': cp,
            'rig_yaw': rig_yaw,
            'camera': cam,
            'shot_kind': kind,
            'cue': strong[i % len(strong)]['word'].strip('[]') if strong else '',
        })

    return {
        'schema_version': 'rustudio.layout.v1',
        'fps': fps,
        'total_frames': total,
        'duration_seconds': duration,
        'decor_y': DECOR_Y,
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
