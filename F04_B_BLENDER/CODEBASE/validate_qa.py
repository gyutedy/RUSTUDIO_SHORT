#!/usr/bin/env python3
"""Validate qa.json produced by DeepSeek before applying it to layout.json."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DECORS = {p.stem + '.glb' for p in (ROOT / 'F04_B_BLENDER/assets/decors').glob('*.glb')}
FACES = {p.name for p in (ROOT / 'F04_B_BLENDER/assets/faces').glob('*.png')}
POSES = {'idle', 'point', 'react', 'freeze'}


def main():
    p = Path(sys.argv[1] if len(sys.argv) > 1 else ROOT / 'F04_B_BLENDER/OUT_B/qa.json')
    if not p.exists():
        print('qa.json missing', file=sys.stderr)
        return 1
    try:
        d = json.loads(p.read_text(encoding='utf-8'))
    except Exception as e:
        print('qa.json invalid JSON:', e, file=sys.stderr)
        return 1
    if d.get('schema_version') != 'rustudio.qa.v1':
        print('bad schema_version', file=sys.stderr)
        return 1
    radius = float(d.get('camera_radius', 11.0))
    if radius < 9.0:
        print('camera_radius < 9', file=sys.stderr)
        return 1
    shots = d.get('shots') or {}
    if not isinstance(shots, dict) or not shots:
        print('shots missing', file=sys.stderr)
        return 1
    for key, s in shots.items():
        try:
            int(key)
        except ValueError:
            print('bad shot index', key, file=sys.stderr)
            return 1
        if 'decor' in s and s['decor'] not in DECORS:
            print('unknown decor', s['decor'], file=sys.stderr)
            return 1
        if 'face' in s and s['face'] not in FACES:
            print('unknown face', s['face'], file=sys.stderr)
            return 1
        if 'pose' in s and s['pose'] not in POSES:
            print('unknown pose', s['pose'], file=sys.stderr)
            return 1
        if 'radius' in s and float(s['radius']) < 9.0:
            print('shot radius < 9', key, file=sys.stderr)
            return 1
        cam = s.get('camera') or {}
        if cam:
            pos = cam.get('position')
            if not isinstance(pos, list) or len(pos) != 3:
                print('bad camera.position', key, file=sys.stderr)
                return 1
    if '0' in shots and shots['0'].get('decor') and shots['0']['decor'] != 'low_poly_city_v2.glb':
        print('shot 0 must be low_poly_city_v2.glb', file=sys.stderr)
        return 1
    print(f'qa.json OK ({len(shots)} shot overrides)')
    return 0


if __name__ == '__main__':
    sys.exit(main())
