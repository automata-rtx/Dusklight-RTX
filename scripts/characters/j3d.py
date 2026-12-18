"""Offline J3D rig reader for rd.bmd and models with the same GX layout.

Matrices use column vectors. Rest is the local JNT1 transform, bind is the
model-space inverse of the actual EVP1 inverse bind. Keep those independent:
JNT1 rotation quantization means composed rest and bind differ slightly.
Positions and normals are in model bind space. UVs and winding retain GX
conventions. No animation, actor scale or camera transform is applied.
"""

import math
from contextlib import closing
from pathlib import Path
import struct
import sys

import numpy as np

if __package__ and "." in __package__:
    from .. import survey_terrain as j3d
else:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    import survey_terrain as j3d

u16, u32 = j3d.u16, j3d.u32


def _require(condition, message):
    if not condition:
        raise ValueError(message)


def _hierarchy(inf):
    """Track the nearest joint through INF1 material and shape nodes."""
    parent = last = -1
    stack, source_ids, parents = [], [], []
    for offset in range(u32(inf, 20), len(inf), 4):
        tag, index = struct.unpack_from(">HH", inf, offset)
        if tag == 0:
            _require(not stack, "Unbalanced INF1 hierarchy")
            return source_ids, parents
        if tag == 1:
            stack.append(parent)
            parent = last
        elif tag == 2:
            _require(stack, "Unexpected INF1 pop")
            last = parent = stack.pop()
        elif tag == 0x10:
            parents.append(parent)
            last = len(source_ids)
            source_ids.append(index)
        elif tag in (0x11, 0x12):
            last = parent
        else:
            raise ValueError(f"Unsupported INF1 node {tag:#x}")
    raise ValueError("Unterminated INF1 hierarchy")


def _local(jnt, index):
    offset = u32(jnt, 12) + 64 * u16(jnt, u32(jnt, 16) + 2 * index)
    scale, angles, xyz = (struct.unpack_from(fmt, jnt, offset + start)
                          for fmt, start in ((">3f", 4), (">3h", 16), (">3f", 24)))
    _require(scale == (1, 1, 1), "Scaled joints require J3D scale compensation")
    # JMASSin/JMASCos index TSinCosTable<13, f32> with the high 13 bits.
    radians = float(np.float32(2 * math.pi)) / 8192
    x, y, z = [((angle & 0xffff) >> 3) * radians for angle in angles]
    a, b, c = math.cos(x), math.cos(y), math.cos(z)
    u, v, w = math.sin(x), math.sin(y), math.sin(z)
    # T @ Rz @ Ry @ Rx, as in J3DGetTranslateRotateMtx.
    return [[c*b, c*v*u - w*a, c*v*a + w*u, xyz[0]],
            [w*b, w*v*u + c*a, w*v*a - c*u, xyz[1]],
            [-v, b*u, b*a, xyz[2]],
            [0, 0, 0, 1]]


def _rig(inf, jnt, evp):
    ids, parents = _hierarchy(inf)
    count = u16(jnt, 8)
    names = j3d.names(jnt, 20)
    _require(sorted(ids) == list(range(count)) and len(names) == count
             and parents.count(-1) == 1, "Incomplete JNT1 hierarchy")
    base = u32(evp, 24)
    _require(base and base + 48 * count <= len(evp), "Expected full EVP1 inverse binds")
    inverse = np.tile(np.eye(4), (count, 1, 1))
    inverse[:, :3] = np.frombuffer(evp, ">f4", 12 * count, base).reshape(count, 3, 4)
    _require(np.all(np.isfinite(inverse)) and np.all(np.abs(np.linalg.det(inverse)) > 1e-8),
             "Invalid EVP1 inverse binds")
    return dict(names=[names[i] for i in ids], source_ids=ids, parents=parents,
                rest=[_local(jnt, i) for i in ids], binds=np.linalg.inv(inverse[ids]).tolist())


def _envelopes(evp, remap):
    joint, weight = u32(evp, 16), u32(evp, 20)
    envelopes = []
    for index in range(u16(evp, 8)):
        count = evp[u32(evp, 12) + index]
        _require(1 <= count <= 4, f"Unsupported influence count {count}")
        ids = [remap[u16(evp, joint + 2*i)] for i in range(count)]
        weights = struct.unpack_from(f">{count}f", evp, weight)
        total = sum(weights)
        _require(all(w >= 0 for w in weights) and abs(total - 1) < 1e-4,
                 "Invalid EVP1 weights")
        envelopes.append((ids, [w / total for w in weights]))
        joint += 2 * count
        weight += 4 * count
    return envelopes


def _attributes(vtx):
    formats = {}
    p = u32(vtx, 8)
    while u32(vtx, p) != 255:
        attr, count, kind, shift = struct.unpack_from(">IIIB", vtx, p)
        formats[attr] = (count, kind, shift)
        p += 16
    for attr, field, size in ((9, 12, 3), (10, 16, 3), (13, 32, 2)):
        count, kind, shift = formats[attr]
        _require(count == int(attr != 10) and kind in (3, 4), f"Unsupported GX attribute {attr}")
        start = u32(vtx, field)
        end = min([len(vtx)] + [n for n in (u32(vtx, i) for i in range(12, 64, 4)) if n > start])
        _require(start, f"No GX attribute data for {attr}")
        dtype = np.dtype(">f4" if kind == 4 else ">i2")
        n = (end - start) // (dtype.itemsize * size)
        data = np.frombuffer(vtx, dtype, n*size, start).reshape(n, size).astype(float)
        if kind == 3 and attr != 10:  # Normals are normalized after the bind transform.
            data *= 2.0 ** -shift
        yield data


def _triangles(op, n):
    if op == 0x90 and n % 3 == 0:
        for i in range(0, n, 3):
            yield i, i+1, i+2
    elif op == 0x80 and n % 4 == 0:
        for i in range(0, n, 4):
            yield i, i+1, i+2
            yield i+2, i+3, i
    elif op in (0x98, 0xa0):
        for i in range(2, n):
            if op == 0xa0:
                yield 0, i-1, i
            elif i & 1:
                yield i-1, i-2, i
            else:
                yield i-2, i-1, i
    else:
        raise ValueError(f"Invalid GX primitive {op:#x} ({n} vertices)")


def _packets(shp, shape):
    start = u32(shp, 12) + 40 * u16(shp, u32(shp, 16) + 2 * shape)
    mode, count, desc, first_mtx, first_dl = struct.unpack_from(">Bx4H", shp, start)
    _require(mode in (0, 3), f"Unsupported SHP1 matrix mode {mode}")
    cursor = u32(shp, 24) + desc
    attrs = []
    while u32(shp, cursor) != 255:
        attrs.append(struct.unpack_from(">II", shp, cursor))
        cursor += 8
    expected = ([(0, 1)] if mode == 3 else []) + [(9, 3), (10, 3), (13, 3)]
    _require(attrs == expected, f"Unsupported SHP1 layout {attrs}")
    vertex = struct.Struct(">B3H" if mode == 3 else ">3H")
    slots = [None] * 10
    for group in range(count):
        mtx = u32(shp, 36) + 8 * (first_mtx + group)
        single, length, first = struct.unpack_from(">HHI", shp, mtx)
        if mode == 0:
            slots[0] = single
        else:
            _require(length <= len(slots), "Too many SHP1 matrix slots")
            for slot in range(length):
                index = u16(shp, u32(shp, 28) + 2 * (first + slot))
                if index != 0xffff:  # J3DShapeMtxMulti::load preserves the old slot.
                    slots[slot] = index

        packet = first_dl + group
        size, offset = struct.unpack_from(">II", shp, u32(shp, 40) + 8 * packet)
        cursor = u32(shp, 32) + offset
        end = cursor + size
        _require(end <= len(shp), "Truncated SHP1 packet")
        while cursor < end:
            opcode = shp[cursor]
            cursor += 1
            if opcode == 0:
                continue
            n = u16(shp, cursor)
            cursor += 2
            tail = cursor + n * vertex.size
            _require(n >= 3 and tail <= end, "Malformed GX primitive")
            refs = []
            for row in vertex.iter_unpack(shp[cursor:tail]):
                selector = row[0] if mode == 3 else 0
                _require(selector % 3 == 0 and selector < 30, "Invalid GX PN selector")
                draw = slots[selector // 3]
                _require(draw is not None, "Unresolved SHP1 matrix slot")
                refs.append((draw, *row[-3:]))
            yield packet, refs, _triangles(opcode & 0xf8, n)
            cursor = tail


def _parse(data):
    _require(data[:8] == b"J3D2bmd3" and u32(data, 8) == len(data), "Expected intact J3D2 BMD3")
    blocks = j3d.blocks(data)
    inf, evp, drw, shp = (blocks[key] for key in ("INF1", "EVP1", "DRW1", "SHP1"))
    result = _rig(inf, blocks["JNT1"], evp)
    remap = {source: i for i, source in enumerate(result["source_ids"])}
    envelopes = _envelopes(evp, remap)
    pos, nrm, uv = _attributes(blocks["VTX1"])
    binds = np.array(result["binds"])
    normal_binds = np.linalg.inv(binds[:, :3, :3]).transpose(0, 2, 1)
    for key in ("points", "normals", "uv", "joints", "weights", "draw_indices",
                "source_indices", "triangles", "materials", "shape_ids", "group_ids"):
        result[key] = []

    def add_vertex(draw, p, n, t):
        _require(draw < u16(drw, 8) and p < u32(inf, 16), "Out-of-range GX reference")
        weighted = drw[u32(drw, 12) + draw]
        index = u16(drw, u32(drw, 16) + 2 * draw)
        point, normal = pos[p], nrm[n]
        if weighted == 0:
            # Rigid positions are joint-local. Convert once so a skinner applying
            # animatedJoint @ inverseBind gives exactly animatedJoint @ local.
            joint = remap[index]
            ids, weights = [joint], [1.0]
            point = binds[joint, :3, :3] @ point + binds[joint, :3, 3]
            normal = normal_binds[joint] @ normal
        elif weighted == 1:
            # J3DMtxBuffer uses the envelope's joint @ inverseBind sum directly.
            ids, weights = envelopes[index]
        else:
            raise ValueError("Unsupported DRW1 matrix type")
        length = np.linalg.norm(normal)
        _require(length > 0 and np.isfinite(length) and np.isfinite(point).all()
                 and np.isfinite(uv[t]).all(), "Invalid vertex data")
        result["draw_indices"].append(draw)
        result["source_indices"].append([p, n, t])
        result["points"].append(point.tolist())
        result["normals"].append((normal / length).tolist())
        result["uv"].append(uv[t].tolist())
        result["joints"].append(ids + [0] * (4 - len(ids)))
        result["weights"].append(weights + [0.0] * (4 - len(weights)))

    labels = j3d.names(blocks["MAT3"], 20)
    sections = list(j3d.hierarchy(inf))
    _require(sorted(shape for _, shape in sections) == list(range(u16(shp, 8))),
             "Incomplete SHP1 coverage")
    for material, shape in sections:
        vertices = {}
        for packet, refs, triangles in _packets(shp, shape):
            indices = []
            for ref in refs:
                if ref not in vertices:
                    vertices[ref] = len(result["points"])
                    add_vertex(*ref)
                indices.append(vertices[ref])
            for tri in triangles:
                result["triangles"].append([indices[i] for i in tri])
                result["materials"].append(labels[material])
                result["shape_ids"].append(shape)
                result["group_ids"].append(packet)
    _require(result["triangles"], "No geometry")
    return result


def parse(data: bytes) -> dict:
    """Return a JSON-compatible shared bind mesh with four influences per vertex."""
    try:
        return _parse(data)
    except (IndexError, KeyError, struct.error, np.linalg.LinAlgError) as error:
        raise ValueError(f"Invalid or unsupported J3D model: {error}") from error


def load_bulblin(image: Path, dll: Path) -> dict:
    """Read the regular Bulblin body from the user's disc, without extraction."""
    pattern = r"(^|/)res/Object/E_rd\.arc$"
    with closing(j3d.files(image, dll, path_pattern=pattern)) as archives:
        for _, arc in archives:
            for _, label, data in j3d.members(arc):
                if label == "rd.bmd":
                    return parse(data)
    raise FileNotFoundError("Missing res/Object/E_rd.arc/rd.bmd on disc")
