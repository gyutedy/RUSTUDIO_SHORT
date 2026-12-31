#!/usr/bin/env python3
"""Bake one GLB decor into a clean normalized .blend (one Blender process per decor).

Usage: blender --background --python bake_decor.py -- <input.glb> <output.blend>

Isolates the glTF importer so decors never accumulate in one Blender process
(avoids the Blender 4.2 headless SIGSEGV on multi-GLB imports).
Deterministic: caps mesh count, normalizes largest dimension to 20 units,
centers XY, rests lowest point on Z=0, copies BSDF base color into
material.diffuse_color for Workbench, saves a single 'Decor' collection.
"""
import sys
from pathlib import Path

import bpy
from mathutils import Vector

TARGET_HEIGHT = 8.0   # Roblox human scale: door ~4-5, ceiling ~7-8 for a 5-unit character
MAX_MESHES = 250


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


def world_bounds(meshes):
    pts = [o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
    if not pts:
        return None, None
    mn = Vector((min(p[i] for p in pts) for i in range(3)))
    mx = Vector((max(p[i] for p in pts) for i in range(3)))
    return mn, mx


def roots_of(objs):
    s = set(objs)
    return [o for o in objs if o.parent is None or o.parent not in s]


def main():
    argv = sys.argv
    argv = argv[argv.index('--') + 1:] if '--' in argv else []
    src, dst = Path(argv[0]).resolve(), Path(argv[1]).resolve()
    dst.parent.mkdir(parents=True, exist_ok=True)

    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(src))
    meshes = [o for o in bpy.data.objects if o.type == 'MESH']
    if not meshes:
        raise SystemExit(f'no mesh in {src}')

    if len(meshes) > MAX_MESHES:
        ranked = sorted(meshes, key=lambda o: len(o.data.polygons), reverse=True)
        for o in ranked[MAX_MESHES:]:
            bpy.data.objects.remove(o, do_unlink=True)
        meshes = ranked[:MAX_MESHES]

    sync_diffuse()

    # Apply transform to every hierarchy root (Empty OR Mesh)
    roots = roots_of(list(bpy.data.objects))

    mn, mx = world_bounds(meshes)
    height = (mx - mn).z if mn else 0.0
    if height <= 0:
        height = max((mx - mn)) if mn else 0.0
    scale = (TARGET_HEIGHT / height) if height > 0 else 1.0
    for o in roots:
        o.scale *= scale
    bpy.context.view_layer.update()

    mn, mx = world_bounds(meshes)
    cx, cy = (mn.x + mx.x) / 2, (mn.y + mx.y) / 2
    for o in roots:
        o.location.x -= cx
        o.location.y -= cy
        o.location.z -= mn.z
    bpy.context.view_layer.update()

    mn, mx = world_bounds(meshes)
    final_size = tuple(round(v, 2) for v in (mx - mn))

    coll = bpy.data.collections.new('Decor')
    bpy.context.scene.collection.children.link(coll)
    names = {o.name for o in bpy.data.objects}
    for o in list(bpy.data.objects):
        for c in list(o.users_collection):
            c.objects.unlink(o)
        coll.objects.link(o)

    bpy.ops.wm.save_as_mainfile(filepath=str(dst))
    print(f'[bake] {src.name} -> {dst.name} | meshes={len(meshes)} roots={len(roots)} '
          f'scale={round(scale,5)} final_size={final_size}', flush=True)


if __name__ == '__main__':
    main()
