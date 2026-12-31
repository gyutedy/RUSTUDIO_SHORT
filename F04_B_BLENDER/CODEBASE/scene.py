#!/usr/bin/env python3
"""F04-B deterministic Blender renderer.

Invoked inside Blender: blender --background --python scene.py -- --frame N [--frame M ...]
or with --start/--end for a contiguous range. Pure function of (frame, layout.json,
timing.json, frozen assets). No os.clock, no cumulative physics, no randomness.
"""
import argparse
import json
import math
import os
import sys
from pathlib import Path

import bpy
from mathutils import Vector

W, H = 1080, 1920

ROOT = Path(__file__).resolve().parents[2]
ASSETS = ROOT / 'F04_B_BLENDER' / 'assets'


def parse_args():
    argv = sys.argv
    argv = argv[argv.index('--') + 1:] if '--' in argv else []
    ap = argparse.ArgumentParser()
    ap.add_argument('--layout', default=str(ROOT / 'F04_B_BLENDER/OUT_B/layout.json'))
    ap.add_argument('--frames', default='', help='comma-separated frame indices')
    ap.add_argument('--start', type=int, default=0)
    ap.add_argument('--end', type=int, default=-1)
    ap.add_argument('--out', default=str(ROOT / 'F04_B_BLENDER/OUT_B/frames'))
    ap.add_argument('--width', type=int, default=W)
    ap.add_argument('--height', type=int, default=H)
    return ap.parse_args(argv)


def scene_setup():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    for engine in ('BLENDER_WORKBENCH', 'BLENDER_EEVEE_NEXT', 'BLENDER_EEVEE'):
        try:
            sc.render.engine = engine
            break
        except TypeError:
            continue
    if sc.render.engine == 'BLENDER_WORKBENCH':
        sh = sc.display.shading
        sh.light = 'STUDIO'
        sh.color_type = 'TEXTURE'
        sh.show_shadows = True
        sh.show_cavity = True
        sh.studio_light = 'paint.sl'
        sh.background_type = 'WORLD'
    sc.render.resolution_x, sc.render.resolution_y = W, H
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = 'PNG'
    sc.render.film_transparent = False
    sc.world = bpy.data.worlds.new('Sky')
    sc.world.use_nodes = False
    sc.world.color = (0.45, 0.72, 0.95)
    sun = bpy.data.lights.new('Sun', type='SUN')
    sun.energy = 2.6
    sun_obj = bpy.data.objects.new('Sun', sun)
    sc.collection.objects.link(sun_obj)
    sun_obj.rotation_euler = (math.radians(35), 0, math.radians(25))
    cam_data = bpy.data.cameras.new('Camera')
    cam = bpy.data.objects.new('Camera', cam_data)
    sc.collection.objects.link(cam)
    sc.camera = cam
    return sc, cam


def log_bounds(label, objs):
    from mathutils import Vector
    pts = []
    for o in objs:
        if o.type == 'MESH':
            for c in o.bound_box:
                pts.append(o.matrix_world @ Vector(c))
    if pts:
        mn = Vector((min(p[i] for p in pts) for i in range(3)))
        mx = Vector((max(p[i] for p in pts) for i in range(3)))
        print(f"[bounds] {label}: min={tuple(round(v,2) for v in mn)} max={tuple(round(v,2) for v in mx)} size={tuple(round(v,2) for v in (mx-mn))}", flush=True)


def solid_material(name, color):
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.diffuse_color = color
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get('Principled BSDF')
    if bsdf:
        bsdf.inputs['Base Color'].default_value = color
    return mat


def sync_diffuse_colors():
    """Workbench reads material.diffuse_color; copy from Principled BSDF base color."""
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
                mat.diffuse_color = (0.95, 0.80, 0.30, 1.0)
                continue
        c = inp.default_value
        mat.diffuse_color = (c[0], c[1], c[2], 1.0)


def load_decor(path, dy=-9.0):
    """Load a pre-baked .blend decor and place it BEHIND the character (never glTF)."""
    with bpy.data.libraries.load(str(path), link=False) as (src, dst):
        dst.collections = [n for n in src.collections if n == 'Decor']
    coll = next((c for c in dst.collections if c), None)
    if coll is None:
        raise RuntimeError(f'no Decor collection in {path}')
    if coll.name not in bpy.context.scene.collection.children:
        bpy.context.scene.collection.children.link(coll)
    objs = list(coll.all_objects)
    for o in objs:
        if o.parent is None:
            o.location.y += dy
    bpy.context.view_layer.update()
    return objs


def box(name, size, pos, color, coll):
    mat = solid_material('Street_' + name, color)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=pos)
    o = bpy.context.active_object
    o.name = name
    o.scale = size
    o.data.materials.clear()
    o.data.materials.append(mat)
    for c in list(o.users_collection):
        c.objects.unlink(o)
    coll.objects.link(o)
    return o


def build_street(dy=0.0):
    """Procedural Roblox-style 3D street at human scale (houses ~8, character 5)."""
    coll = bpy.data.collections.new('Street3D')
    bpy.context.scene.collection.children.link(coll)
    y = dy
    box('Ground', (80, 80, 0.3), (0, y, -0.15), (0.40, 0.87, 0.27, 1.0), coll)
    box('Road', (9.0, 80, 0.1), (0, y, 0.05), (0.28, 0.32, 0.40, 1.0), coll)
    for i in range(-10, 11):
        box('Lane_' + str(i), (0.3, 0.04, 2.8), (0, y + i * 3.6, 0.11),
            (1.0, 0.88, 0.12, 1.0), coll)
    house_colors = [
        (1.0, 0.90, 0.32, 1.0), (0.46, 0.90, 1.0, 1.0), (1.0, 0.71, 0.41, 1.0),
        (0.81, 0.60, 0.98, 1.0), (1.0, 0.96, 0.84, 1.0),
    ]
    roof_colors = [
        (1.0, 0.20, 0.24, 1.0), (0.09, 0.43, 0.88, 1.0), (0.60, 0.31, 0.15, 1.0),
    ]
    for side in (-1, 1):
        for j in range(-4, 5):
            hx = side * 11.0
            hy = y + j * 8.0
            c = house_colors[(j + 4 + (side > 0)) % len(house_colors)]
            r = roof_colors[(j + 4 + (side > 0)) % len(roof_colors)]
            box(f'House_{side}_{j}', (8.0, 6.5, 7.0), (hx, hy, 3.5), c, coll)
            box(f'Roof_{side}_{j}', (8.6, 7.1, 0.6), (hx, hy, 7.3), r, coll)
            box(f'Door_{side}_{j}', (1.8, 0.3, 4.2), (hx, hy - side * 3.4, 2.1), r, coll)
            for wx in (-2.4, 2.4):
                box(f'Win_{side}_{j}_{wx}', (1.6, 0.25, 1.9),
                    (hx + wx, hy - side * 3.4, 5.0), (0.61, 0.96, 1.0, 1.0), coll)
    return list(coll.all_objects)


NOOB = {
    'head': (0.96, 0.80, 0.19, 1.0),
    'leftarm': (0.96, 0.80, 0.19, 1.0),
    'rightarm': (0.96, 0.80, 0.19, 1.0),
    'torso': (0.05, 0.41, 0.67, 1.0),
    'leftleg': (0.64, 0.74, 0.28, 1.0),
    'rightleg': (0.64, 0.74, 0.28, 1.0),
}


CHAR_HEIGHT = 5.0   # Roblox R6 human scale (matches decor TARGET_HEIGHT=8)
HEAD_Z = 4.45       # head center for a 5-unit character
FACE_SIZE = 0.42    # face quad half-size (head ~1.1 wide)


def append_rig(path):
    want = 'Starter Blocky Rig'
    with bpy.data.libraries.load(str(path), link=False) as (src, dst):
        dst.collections = [n for n in src.collections if n == want]
    for coll in dst.collections:
        if coll and coll.name not in bpy.context.scene.collection.children:
            bpy.context.scene.collection.children.link(coll)
    objs = [o for c in dst.collections if c for o in c.all_objects]
    bpy.context.view_layer.update()
    body = []
    for o in objs:
        if o.type == 'MESH':
            key = o.name.lower().replace(' ', '')
            if key in NOOB:
                mat = solid_material('Noob_' + key, NOOB[key])
                o.data.materials.clear()
                o.data.materials.append(mat)
                body.append(o)
            if 'man head' in key or 'woman head' in key:
                o.hide_render = True
                o.hide_viewport = True
    # Scale from the 6 body meshes so character is exactly CHAR_HEIGHT tall, feet at Z=0
    pts = [o.matrix_world @ Vector(c) for o in body for c in o.bound_box]
    mn = Vector((min(p[i] for p in pts) for i in range(3)))
    mx = Vector((max(p[i] for p in pts) for i in range(3)))
    print(f'[rig] body={len(body)} raw_min={tuple(round(v,2) for v in mn)} raw_max={tuple(round(v,2) for v in mx)}', flush=True)
    height = (mx.z - mn.z) or 1.0
    s = CHAR_HEIGHT / height
    cx, cy = (mn.x + mx.x) / 2, (mn.y + mx.y) / 2
    for o in objs:
        if o.parent is None:
            o.scale = (s, s, s)
            o.location.x -= cx * s
            o.location.y -= cy * s
            o.location.z -= mn.z * s
    bpy.context.view_layer.update()
    log_bounds(path.name, body)
    return objs


def face_material(name):
    p = ASSETS / 'faces' / name
    if not p.exists():
        return None
    mat = bpy.data.materials.get('Face_' + name) or bpy.data.materials.new('Face_' + name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get('Principled BSDF')
    for n in list(nt.nodes):
        if n.type == 'TEX_IMAGE':
            nt.nodes.remove(n)
    tex = nt.nodes.new('ShaderNodeTexImage')
    tex.image = bpy.data.images.load(str(p), check_existing=True)
    nt.links.new(tex.outputs['Color'], bsdf.inputs['Base Color'])
    mat.diffuse_color = (0.98, 0.82, 0.28, 1.0)
    return mat


def face_plane(name):
    """Create a UV-mapped quad for the face, placed on the head's front (+Y)."""
    mat = face_material(name)
    if not mat:
        return None
    old = bpy.data.objects.get('FacePlane')
    if old:
        bpy.data.objects.remove(old, do_unlink=True)
    mesh = bpy.data.meshes.new('FacePlaneMesh')
    s = FACE_SIZE
    mesh.from_pydata([(-s, 0, -s), (s, 0, -s), (s, 0, s), (-s, 0, s)], [], [(0, 1, 2, 3)])
    uv = mesh.uv_layers.new(name='UVMap')
    for i, co in enumerate([(0, 0), (1, 0), (1, 1), (0, 1)]):
        uv.data[i].uv = co
    mesh.materials.append(mat)
    mesh.update()
    obj = bpy.data.objects.new('FacePlane', mesh)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def ground_decor(objs):
    """Center decor on XY and rest its lowest point on Z=0, once per decor."""
    from mathutils import Vector
    pts = [o.matrix_world @ Vector(c) for o in objs if o.type == 'MESH' for c in o.bound_box]
    if not pts:
        return
    mn = Vector((min(p[i] for p in pts) for i in range(3)))
    mx = Vector((max(p[i] for p in pts) for i in range(3)))
    cx, cy = (mn.x + mx.x) / 2, (mn.y + mx.y) / 2
    for o in objs:
        if o.parent is None:
            o.location.x -= cx
            o.location.y -= cy
            o.location.z -= mn.z
    bpy.context.view_layer.update()


def rig_ground_offset(objs):
    """Z offset: rig's local Z is centered (-1.79..1.84); feet sit ~1.79 below origin."""
    from mathutils import Vector
    return Vector((0.0, 0.0, 0.0))


def pose_char(objs, pose, t, strong=False):
    """Deterministic walking animation on body MESHES (not inactive armature bones).
    Returns horizontal forward displacement dx (walking), never a vertical bob.
    """
    phase = t * 6.0
    swing = math.radians(32) * math.sin(phase)
    dx = math.sin(t * 1.2) * 0.8
    if pose == 'freeze':
        swing, dx = 0.0, 0.0
    elif strong:
        swing = math.radians(-75)
    for o in objs:
        if o.type != 'MESH':
            continue
        key = o.name.lower().replace(' ', '')
        if key == 'leftarm':
            o.rotation_euler = (swing, 0.0, 0.0)
        elif key == 'rightarm':
            o.rotation_euler = (-swing, 0.0, 0.0)
        elif key == 'leftleg':
            o.rotation_euler = (-swing * 0.8, 0.0, 0.0)
        elif key == 'rightleg':
            o.rotation_euler = (swing * 0.8, 0.0, 0.0)
        elif key == 'head':
            o.rotation_euler = (0.0, 0.0, math.sin(t * 2.0) * 0.08)
    return dx


def active_shot(shots, frame):
    cur = shots[0]
    for s in shots:
        if s['frame'] <= frame:
            cur = s
        else:
            break
    return cur


def main():
    a = parse_args()
    layout = json.loads(Path(a.layout).read_text(encoding='utf-8'))
    timing = json.loads((ROOT / 'F02_GRIMALDUS/OUT/timing.json').read_text(encoding='utf-8'))
    strong_frames = {w['start_frame'] for w in timing.get('words', []) if w.get('is_strong')}
    shots = layout['shots']
    fps = layout['fps']
    total = layout['total_frames']
    if a.frames:
        frames = [int(x) for x in a.frames.split(',') if x.strip()]
    else:
        end = a.end if a.end >= 0 else total - 1
        frames = list(range(a.start, min(end + 1, total)))
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    sc, cam = scene_setup()

    decor_cache = {}
    rig_cache = {}
    face_cache = {}
    rig_offset = {}
    obj_cache = {}
    cur_decor = cur_rig = cur_face = None

    for frame in frames:
        shot = active_shot(shots, frame)
        dname = shot['decor']
        rname = shot['rig']
        fname = shot['face']
        if dname != cur_decor:
            for o in obj_cache.get('decor', []):
                o.hide_render = True
            if dname not in decor_cache:
                if dname == 'STREET_3D':
                    decor_cache[dname] = build_street()
                else:
                    baked = ASSETS / 'baked' / (Path(dname).stem + '.blend')
                    decor_cache[dname] = load_decor(baked, float(shot.get('decor_y', -4.0)))
            obj_cache['decor'] = decor_cache[dname]
            for o in obj_cache['decor']:
                o.hide_render = False
            cur_decor = dname
        if rname != cur_rig:
            for o in obj_cache.get('rig', []):
                o.hide_render = True
            if rname not in rig_cache:
                rig_cache[rname] = append_rig(ASSETS / 'rigs' / rname)
            obj_cache['rig'] = rig_cache[rname]
            for o in obj_cache['rig']:
                o.hide_render = False
            rig_offset[rname] = rig_ground_offset(obj_cache['rig'])
            cur_rig = rname
        cp = shot.get('character_pos') or [0.0, 0.0, 0.0]
        strong = frame in strong_frames
        dx = pose_char(obj_cache.get('rig', []), shot.get('pose', 'idle'), frame / fps, strong)
        yaw = math.radians(float(shot.get('rig_yaw', 0.0)))
        pos = Vector((cp[0] + dx, cp[1], 0.0)) + rig_offset.get(rname, Vector((0, 0, 0)))
        for o in obj_cache.get('rig', []):
            if o.parent is None:
                o.location = pos
                o.rotation_euler.z = yaw
        if fname != cur_face:
            face_plane(fname)
            cur_face = fname
        fp = bpy.data.objects.get('FacePlane')
        if fp:
            cam_pos = shot['camera']['position']
            cam_dir = Vector((cam_pos[0] - pos.x, cam_pos[1] - pos.y, 0.0)).normalized()
            fp.location = Vector((pos.x, pos.y, 0.0)) + cam_dir * 0.62 + Vector((0, 0, HEAD_Z))
            fp.rotation_euler = (0.0, 0.0, math.atan2(cam_dir.y, cam_dir.x) - math.pi / 2)
        c = shot['camera']
        cam.location = Vector(c['position'])
        direction = Vector(c['look_at']) - cam.location
        cam.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
        sc.render.filepath = str(out / f'frame_{frame:05d}.png')
        bpy.ops.render.render(write_still=True)

    print(f"[scene] rendered {len(frames)} frames -> {out}")


if __name__ == '__main__':
    main()
