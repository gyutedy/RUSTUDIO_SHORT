#!/usr/bin/env python3
"""Bake one GLB decor into a clean .blend (one Blender process per decor).

Usage: blender --background --python bake_decor.py -- <input.glb> <output.blend>

Isolates the glTF importer so decors never accumulate in one Blender process
(avoids the Blender 4.2 headless SIGSEGV on multi-GLB imports).
Deterministic: centers XY, rests lowest point on Z=0, copies BSDF base color
into material.diffuse_color for Workbench, saves a single 'Decor' collection.
"""
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector


def sync_diffuse():
    for mat in bpy.data.materials:
        if not mat.use_nodes or not mat.node_tree:
            continue
        bsdf = next((n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None)
        if not bsdf:
            continue
        inp = bsdf.inputs.get('Base Color')
        if not inp:
            continue
        if inp.is_linked:
            src = inp.links[0].from_node
            if src.type == 'TEX_IMAGE' and src.image:
                mat.diffuse_color = (0.85, 0.85, 0.85, 1.0)
                continue
        c = inp.default_value
        mat.diffuse_color = (c[0], c[1], c[2], 1.0)


def main():
    argv = sys.argv
    argv = argv[argv.index('--') + 1:] if '--' in argv else []
    src, dst = Path(argv[0]).resolve(), Path(argv[1]).resolve()
    dst.parent.mkdir(parents=True, exist_ok=True)

    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(src))
    objs = [o for o in bpy.data.objects if o.type == 'MESH']
    if not objs:
        raise SystemExit(f'no mesh in {src}')

    # Cap mesh count (Blender 4.2 headless segfaults on thousands of objects)
    MAX_MESHES = 250
    if len(objs) > MAX_MESHES:
        ranked = sorted(objs, key=lambda o: len(o.data.polygons), reverse=True)
        for o in ranked[MAX_MESHES:]:
            bpy.data.objects.remove(o, do_unlink=True)
        objs = ranked[:MAX_MESHES]

    sync_diffuse()

    # Normalize scale: largest dimension -> 20 units (matches the town bas-relief)
    pts = [o.matrix_world @ Vector(c) for o in objs for c in o.bound_box]
    mn = Vector((min(p[i] for p in pts) for i in range(3)))
    mx = Vector((max(p[i] for p in pts) for i in range(3)))
    span = mx - mn
    longest = max(span.x, span.y, span.z)
    scale = (20.0 / longest) if longest > 0 else 1.0
    for o in objs:
        if o.parent is None:
            o.scale *= scale
    bpy.context.view_layer.update()

    # Center on XY, rest lowest point on Z=0
    pts = [o.matrix_world @ Vector(c) for o in objs for c in o.bound_box]
    mn = Vector((min(p[i] for p in pts) for i in range(3)))
    mx = Vector((max(p[i] for p in pts) for i in range(3)))
    cx, cy = (mn.x + mx.x) / 2, (mn.y + mx.y) / 2
    for o in objs:
        if o.parent is None:
            o.location.x -= cx
            o.location.y -= cy
            o.location.z -= mn.z
    bpy.context.view_layer.update()

    coll = bpy.data.collections.new('Decor')
    bpy.context.scene.collection.children.link(coll)
    for o in list(bpy.context.scene.collection.objects):
        if o.name in {x.name for x in objs}:
            bpy.context.scene.collection.objects.unlink(o)
            coll.objects.link(o)
    for o in objs:
        if o.name not in coll.objects:
            for c in list(o.users_collection):
                c.objects.unlink(o)
            coll.objects.link(o)

    bpy.ops.wm.save_as_mainfile(filepath=str(dst))
    print(f'[bake] {src.name} -> {dst.name} | meshes={len(objs)} scale={round(scale,4)} size={tuple(round(v,2) for v in (mx-mn))}', flush=True)


if __name__ == '__main__':
    main()
