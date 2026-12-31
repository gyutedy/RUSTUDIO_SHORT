#!/usr/bin/env python3
"""Bake the Roblox Starter Blocky Rig into a clean upright .blend (1 Blender process).

Usage: blender --background --python bake_rig.py -- <src.blend> <dst.blend>

Flattens parent/armature transforms via applied world matrices, orients the
character upright (+Z height, feet on Z=0), faces +Y (toward the camera),
scales to 1.8 units tall, applies Noob colors, saves collection 'Rig'.
"""
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector, Matrix

SRC_COLLECTION = 'Starter Blocky Rig'
NOOB = {
    'head': (0.96, 0.80, 0.19, 1.0),
    'leftarm': (0.96, 0.80, 0.19, 1.0),
    'rightarm': (0.96, 0.80, 0.19, 1.0),
    'torso': (0.05, 0.41, 0.67, 1.0),
    'leftleg': (0.64, 0.74, 0.28, 1.0),
    'rightleg': (0.64, 0.74, 0.28, 1.0),
}
TARGET_HEIGHT = 1.8


def solid(name, color):
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.diffuse_color = color
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get('Principled BSDF')
    if bsdf:
        bsdf.inputs['Base Color'].default_value = color
    return mat


def main():
    argv = sys.argv
    argv = argv[argv.index('--') + 1:] if '--' in argv else []
    src, dst = Path(argv[0]).resolve(), Path(argv[1]).resolve()
    dst.parent.mkdir(parents=True, exist_ok=True)

    bpy.ops.wm.read_factory_settings(use_empty=True)
    with bpy.data.libraries.load(str(src), link=False) as (a, b):
        b.collections = [n for n in a.collections if n == SRC_COLLECTION]
    coll = next((c for c in b.collections if c), None)
    if coll is None:
        raise SystemExit(f'collection {SRC_COLLECTION} not found in {src}')
    bpy.context.scene.collection.children.link(coll)
    bpy.context.view_layer.update()

    keep = []
    for o in list(coll.all_objects):
        key = o.name.lower().replace(' ', '')
        if 'man head' in key or 'woman head' in key:
            bpy.data.objects.remove(o, do_unlink=True)
            continue
        if o.type == 'MESH' and o.name in {'Head', 'Torso', 'Left Arm', 'Right Arm', 'Left Leg', 'Right Leg'}:
            keep.append(o)

    if not keep:
        raise SystemExit('no body meshes found')

    # Flatten world transforms into mesh geometry (kills armature parent inverse)
    for o in keep:
        mw = o.matrix_world.copy()
        o.parent = None
        o.matrix_world = Matrix.Identity(4)
        o.data.transform(mw)
        o.data.update()
        key = o.name.lower().replace(' ', '')
        if key in NOOB:
            mat = solid('Noob_' + key, NOOB[key])
            o.data.materials.clear()
            o.data.materials.append(mat)

    # Remove everything else (armature, shapes, helpers)
    for o in list(bpy.data.objects):
        if o not in keep:
            bpy.data.objects.remove(o, do_unlink=True)

    bpy.context.view_layer.update()
    pts = [o.matrix_world @ Vector(c) for o in keep for c in o.bound_box]
    mn = Vector((min(p[i] for p in pts) for i in range(3)))
    mx = Vector((max(p[i] for p in pts) for i in range(3)))
    span = mx - mn
    print(f'[rig-bake] raw min={tuple(round(v,2) for v in mn)} max={tuple(round(v,2) for v in mx)} size={tuple(round(v,2) for v in span)}', flush=True)

    # Height is the largest of X/Y/Z (Y-up in Roblox starter rigs)
    axis = max(range(3), key=lambda i: span[i])
    # Rotate so that `axis` becomes +Z and the front face (+Z or -Y) points to +Y
    rot = Matrix.Identity(4)
    if axis == 1:  # Y-up -> Z-up: +90 deg around X
        rot = Matrix.Rotation(math.pi / 2, 4, 'X')
    elif axis == 0:  # X-up -> Z-up: -90 deg around Y
        rot = Matrix.Rotation(-math.pi / 2, 4, 'Y')
    for o in keep:
        o.data.transform(rot)
        o.data.update()
    bpy.context.view_layer.update()

    pts = [o.matrix_world @ Vector(c) for o in keep for c in o.bound_box]
    mn = Vector((min(p[i] for p in pts) for i in range(3)))
    mx = Vector((max(p[i] for p in pts) for i in range(3)))
    h = mx.z - mn.z
    s = TARGET_HEIGHT / h if h > 0 else 1.0
    cx, cy = (mn.x + mx.x) / 2, (mn.y + mx.y) / 2
    for o in keep:
        o.location = (-cx * s, -cy * s, -mn.z * s)
        o.scale = (s, s, s)
    bpy.context.view_layer.update()

    # Clean collection
    out = bpy.data.collections.new('Rig')
    bpy.context.scene.collection.children.link(out)
    for o in keep:
        for c in list(o.users_collection):
            c.objects.unlink(o)
        out.objects.link(o)

    pts = [o.matrix_world @ Vector(c) for o in keep for c in o.bound_box]
    mn = Vector((min(p[i] for p in pts) for i in range(3)))
    mx = Vector((max(p[i] for p in pts) for i in range(3)))
    bpy.ops.wm.save_as_mainfile(filepath=str(dst))
    print(f'[rig-bake] {src.name} -> {dst.name} | meshes={len(keep)} scale={round(s,4)} '
          f'final_min={tuple(round(v,2) for v in mn)} final_max={tuple(round(v,2) for v in mx)}', flush=True)


if __name__ == '__main__':
    main()
