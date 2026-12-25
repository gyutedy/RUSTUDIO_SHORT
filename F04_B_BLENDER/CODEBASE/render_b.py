#!/usr/bin/env python3
"""Chunked deterministic frame capture for F04-B.

Runs `blender --background --python scene.py -- --start A --end B` per chunk,
then writes frames_manifest.json in the exact format expected by mux.py.
"""
import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FRAMES_PER_CHUNK = 150  # lighter than A (300) because Blender CPU rendering is slower


def run(cmd):
    print('[render_b]', ' '.join(str(c) for c in cmd), flush=True)
    subprocess.run([str(c) for c in cmd], check=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--layout', default=str(ROOT / 'F04_B_BLENDER/OUT_B/layout.json'))
    ap.add_argument('--out', default=str(ROOT / 'F04_B_BLENDER/OUT_B'))
    ap.add_argument('--blender-bin', default='blender')
    ap.add_argument('--scene', default=str(ROOT / 'F04_B_BLENDER/CODEBASE/scene.py'))
    ap.add_argument('--chunk', type=int, default=FRAMES_PER_CHUNK)
    ap.add_argument('--dry-run', action='store_true')
    a = ap.parse_args()

    out = Path(a.out)
    chunks = out / 'chunks'
    frames_dir = out / 'frames'
    if chunks.exists():
        shutil.rmtree(chunks)
    chunks.mkdir(parents=True)
    frames_dir.mkdir(parents=True, exist_ok=True)

    layout = json.loads(Path(a.layout).read_text(encoding='utf-8'))
    fps = layout['fps']
    total = int(layout['total_frames'])
    ranges = [(i, min(i + a.chunk - 1, total - 1)) for i in range(0, total, a.chunk)]
    if a.dry_run:
        print(json.dumps({'fps': fps, 'total_frames': total,
                          'chunk_ranges': ranges}, indent=2))
        return

    for idx, (start, end) in enumerate(ranges):
        print(f'[render_b] chunk {idx + 1}/{len(ranges)} frames {start}..{end}', flush=True)
        run([a.blender_bin, '--background', '--python', a.scene, '--',
             '--layout', a.layout, '--start', str(start), '--end', str(end),
             '--out', str(chunks / f'part_{idx:02d}')])

    pngs = sorted(chunks.glob('part_*/frame_*.png'))
    if len(pngs) < total:
        print(f'[render_b] WARNING {len(pngs)} frames for {total} expected', file=sys.stderr)
    manifest = {
        'fps': fps,
        'total_frames': total,
        'chunk_sizes': [e - s + 1 for s, e in ranges],
        'frames': [str(p) for p in pngs],
    }
    (out / 'frames_manifest.json').write_text(json.dumps(manifest, indent=2), encoding='utf-8')
    print(json.dumps({'frames': len(pngs), 'chunks': len(ranges)}, indent=2))


if __name__ == '__main__':
    main()
