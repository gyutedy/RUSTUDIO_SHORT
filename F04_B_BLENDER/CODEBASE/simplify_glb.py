#!/usr/bin/env python3
"""Simplify a GLB by merging meshes that share the same material into one mesh per material.

Removes per-object nodes, keeps one root node with N merged meshes (one per material),
preserving each primitive's world transform (baked into vertex positions/normals).
Deterministic: no randomness, same input -> byte-identical output.
"""
import argparse
import json
import struct
from pathlib import Path

COMP = {5120: ('b', 1), 5121: ('B', 1), 5122: ('h', 2), 5123: ('H', 2), 5125: ('I', 4), 5126: ('f', 4)}
NCOMP = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT2': 4, 'MAT3': 9, 'MAT4': 16}


def read_glb(path):
    raw = Path(path).read_bytes()
    assert raw[:4] == b'glTF', 'not a GLB'
    ver, length = struct.unpack_from('<II', raw, 4)
    assert ver == 2 and length == len(raw)
    off = 12
    js = bin_chunk = None
    while off < len(raw):
        clen, ctype = struct.unpack_from('<II', raw, off)
        off += 8
        chunk = raw[off:off + clen]
        off += clen
        if ctype == 0x4E4F534A:
            js = json.loads(chunk.decode('utf-8'))
        elif ctype == 0x004E4942:
            bin_chunk = chunk
    return js, bin_chunk


def accessor_data(gltf, blob, idx):
    acc = gltf['accessors'][idx]
    bv = gltf['bufferViews'][acc['bufferView']]
    fmt, size = COMP[acc['componentType']]
    n = NCOMP[acc['type']]
    stride = bv.get('byteStride', size * n)
    start = bv.get('byteOffset', 0) + acc.get('byteOffset', 0)
    out = []
    for i in range(acc['count']):
        base = start + i * stride
        out.append(struct.unpack_from('<' + fmt * n, blob, base))
    return out


def node_matrix(gltf, node):
    import math
    if 'matrix' in node:
        m = node['matrix']
        return [[m[c * 4 + r] for c in range(4)] for r in range(4)]
    t = node.get('translation', [0, 0, 0])
    q = node.get('rotation', [0, 0, 0, 1])
    s = node.get('scale', [1, 1, 1])
    x, y, z, w = q
    rot = [
        [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
        [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
        [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)],
    ]
    m = [[rot[r][c] * s[c] for c in range(3)] + [t[r]] for r in range(3)]
    m.append([0, 0, 0, 1])
    return m


def matmul(a, b):
    return [[sum(a[r][k] * b[k][c] for k in range(4)) for c in range(4)] for r in range(4)]


def xform(m, v):
    return tuple(sum(m[r][c] * v[c] for c in range(3)) + m[r][3] for r in range(3))


def xform_dir(m, v):
    import math
    r = [sum(m[a][c] * v[c] for c in range(3)) for a in range(3)]
    ln = math.sqrt(sum(x * x for x in r)) or 1.0
    return tuple(x / ln for x in r)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('src')
    ap.add_argument('dst')
    ap.add_argument('--max-tris', type=int, default=0, help='drop primitives with more than N triangles (0 = keep all)')
    a = ap.parse_args()

    gltf, blob = read_glb(a.src)
    nodes = gltf.get('nodes', [])
    parent = {}
    for i, n in enumerate(nodes):
        for c in n.get('children', []):
            parent[c] = i

    # World matrices for nodes leading to meshes
    world = {}

    def get_world(i):
        if i in world:
            return world[i]
        m = node_matrix(gltf, nodes[i])
        if i in parent:
            m = matmul(get_world(parent[i]), m)
        world[i] = m
        return m

    # Group primitives by material
    groups = {}  # (material or -1) -> list of (positions, normals, indices)
    dropped = 0
    for ni, node in enumerate(nodes):
        if 'mesh' not in node:
            continue
        M = get_world(ni)
        mesh = gltf['meshes'][node['mesh']]
        for prim in mesh.get('primitives', []):
            if 'POSITION' not in prim.get('attributes', {}):
                continue
            pos = accessor_data(gltf, blob, prim['attributes']['POSITION'])
            idx = accessor_data(gltf, blob, prim['indices'])[0] if 'indices' in prim else None
            if idx is None:
                idx = tuple(range(len(pos)))
            tris = len(idx) // 3
            if a.max_tris and tris > a.max_tris:
                dropped += 1
                continue
            pos = [xform(M, p) for p in pos]
            if 'NORMAL' in prim.get('attributes', {}):
                nrm = [xform_dir(M, n) for n in accessor_data(gltf, blob, prim['attributes']['NORMAL'])]
            else:
                nrm = [(0.0, 1.0, 0.0)] * len(pos)
            key = prim.get('material', -1)
            groups.setdefault(key, []).append((pos, nrm, idx))

    # Build packed buffers
    out_bin = bytearray()
    out_acc = []
    out_bv = []

    def add_accessor(data, ctype, typ, target=None):
        fmt, size = COMP[ctype]
        n = NCOMP[typ]
        flat = [v for row in data for v in (row if isinstance(row, (tuple, list)) else (row,))]
        raw = struct.pack('<' + fmt * len(flat), *flat)
        while len(out_bin) % 4:
            out_bin.append(0)
        off = len(out_bin)
        out_bin.extend(raw)
        bv = {'buffer': 0, 'byteOffset': off, 'byteLength': len(raw)}
        if target:
            bv['target'] = target
        bi = len(out_bv)
        out_bv.append(bv)
        ai = len(out_acc)
        out_acc.append({
            'bufferView': bi, 'componentType': ctype, 'count': len(data), 'type': typ,
        })
        if typ == 'VEC3' and ctype == 5126:
            mins = [min(row[k] for row in data) for k in range(3)]
            maxs = [max(row[k] for row in data) for k in range(3)]
            out_acc[ai]['min'] = mins
            out_acc[ai]['max'] = maxs
        return ai

    out_meshes = []
    for key, parts in sorted(groups.items(), key=lambda kv: kv[0]):
        positions, normals, indices = [], [], []
        for pos, nrm, idx in parts:
            base = len(positions)
            positions.extend(pos)
            normals.extend(nrm)
            indices.extend(base + int(i) for i in idx)
        if not indices:
            continue
        pi = add_accessor(positions, 5126, 'VEC3', 34962)
        ni = add_accessor(normals, 5126, 'VEC3', 34962)
        ii = add_accessor([(i,) for i in indices], 5125, 'SCALAR', 34963)
        prim = {'attributes': {'POSITION': pi, 'NORMAL': ni}, 'indices': ii}
        if key >= 0:
            prim['material'] = key
        out_meshes.append({'primitives': [prim]})

    out = {
        'asset': {'version': '2.0', 'generator': 'rustudio-glb-simplify'},
        'scene': 0,
        'scenes': [{'nodes': list(range(len(out_meshes)))}],
        'nodes': [{'mesh': i} for i in range(len(out_meshes))],
        'meshes': out_meshes,
        'materials': gltf.get('materials', []),
        'accessors': out_acc,
        'bufferViews': out_bv,
        'buffers': [{'byteLength': len(out_bin)}],
    }
    for k in ('textures', 'images', 'samplers'):
        if k in gltf:
            out[k] = gltf[k]
    js = json.dumps(out, separators=(',', ':')).encode('utf-8')
    js += b' ' * ((4 - len(js) % 4) % 4)
    while len(out_bin) % 4:
        out_bin.append(0)
    total = 12 + 8 + len(js) + 8 + len(out_bin)
    with open(a.dst, 'wb') as f:
        f.write(struct.pack('<4sII', b'glTF', 2, total))
        f.write(struct.pack('<II', len(js), 0x4E4F534A))
        f.write(js)
        f.write(struct.pack('<II', len(out_bin), 0x004E4942))
        f.write(out_bin)
    print(f"in meshes={len(gltf.get('meshes',[]))} nodes={len(nodes)} -> "
          f"out meshes={len(out_meshes)} nodes={len(out_meshes)} dropped_prims={dropped} "
          f"size={total/1024/1024:.2f} Mo")


if __name__ == '__main__':
    main()
