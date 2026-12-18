"""Offline GameCube TP terrain survey. Reads the disc through Dusklight's nod library."""
import argparse
import collections
import csv
import ctypes as ct
import re
import math
import hashlib
import struct
from pathlib import Path


def files(image, dll, *, path_pattern=r"(^|/)res/Stage/"):
    nod = ct.CDLL(str(dll.resolve()))
    handle, uint = ct.c_void_p, ct.c_uint32
    callback = ct.CFUNCTYPE(uint, uint, ct.c_int, ct.c_char_p, uint, handle)
    out = ct.POINTER(handle)
    for func, result, args in (
        (nod.nod_error_message, ct.c_char_p, []),
        (nod.nod_disc_open, ct.c_int, [ct.c_char_p, handle, out]),
        (nod.nod_disc_header, ct.c_int, [handle, handle]),
        (nod.nod_disc_open_partition, ct.c_int, [handle, uint, handle, out]),
        (nod.nod_partition_iterate_fst, None, [handle, callback, handle]),
        (nod.nod_partition_open_file, ct.c_int, [handle, uint, out]),
        (nod.nod_read, ct.c_int64, [handle, handle, ct.c_size_t]),
        (nod.nod_free, None, [handle]),
    ):
        func.restype, func.argtypes = result, args

    def check(error):
        if error:
            raise RuntimeError(nod.nod_error_message())

    stack, entries = [], []

    @callback
    def visit(idx, kind, name, size, _):
        while stack and stack[-1][0] <= idx:
            stack.pop()
        label = name.decode("shift_jis", errors="replace")
        if kind:
            stack.append((size, label))
        else:
            path = "/".join([item[1] for item in stack] + [label]).strip("/")
            entries.append((idx, path, size))
        return idx + 1

    disc, part = handle(), handle()
    check(nod.nod_disc_open(str(image).encode(), None, ct.byref(disc)))
    try:
        # NodDiscHeader, from the pinned nod.h. No partition or disc writes.
        header = ct.create_string_buffer(1024)
        check(nod.nod_disc_header(disc, header))
        print(f"Disc {header.raw[:6].decode('ascii')}, revision {header.raw[7]}")
        check(nod.nod_disc_open_partition(disc, 0, None, ct.byref(part)))
        nod.nod_partition_iterate_fst(part, visit, None)
        for idx, path, size in entries:
            if not re.search(path_pattern, path, re.I):
                continue
            f = handle()
            check(nod.nod_partition_open_file(part, idx, ct.byref(f)))
            try:
                buf = ct.create_string_buffer(size)
                pos = 0
                while pos < size:
                    n = nod.nod_read(f, ct.byref(buf, pos), size - pos)
                    if n <= 0:
                        raise IOError(f"Short read at {path}")
                    pos += n
                yield path, buf.raw
            finally:
                nod.nod_free(f)
    finally:
        nod.nod_free(part)
        nod.nod_free(disc)


def u32(b, i):
    return struct.unpack_from(">I", b, i)[0]


def u16(b, i):
    return struct.unpack_from(">H", b, i)[0]


def string(b, i):
    return b[i:b.index(b"\0", i)].decode("shift_jis", errors="replace")


def unpack(data):
    if data[:4] != b"Yaz0":
        return data
    size = u32(data, 4)
    if size > 128 * 1024 * 1024:
        raise ValueError("Unexpected archive size")
    dst = bytearray()
    i = 16
    while len(dst) < size:
        mask = data[i]
        i += 1
        for bit in (128, 64, 32, 16, 8, 4, 2, 1):
            if mask & bit:
                dst.append(data[i])
                i += 1
            else:
                a, b = data[i], data[i + 1]
                i += 2
                off = ((a & 15) << 8) + b + 1
                n = (a >> 4) + 2
                if n == 2:
                    n = data[i] + 18
                    i += 1
                if off > len(dst):
                    raise ValueError("Invalid Yaz0 offset")
                start = len(dst) - off
                if n <= off:
                    dst.extend(dst[start:start+n])
                else:
                    dst.extend((dst[start:] * ((n+off-1)//off))[:n])
            if len(dst) >= size:
                break
    if len(dst) != size:
        raise ValueError("Invalid Yaz0 length")
    return bytes(dst)


def members(data):
    b = unpack(data)
    if b[:4] != b"RARC":
        raise ValueError("Unexpected stage archive")
    h = u32(b, 8)
    payload = h + u32(b, 12)
    table, names = h + u32(b, h + 12), h + u32(b, h + 20)
    for k in range(u32(b, h + 8)):
        p = table + 20 * k
        if b[p + 4] & 2:
            continue
        label = string(b, names + (u32(b, p + 4) & 0xffffff))
        start, size = payload + u32(b, p + 8), u32(b, p + 12)
        if start + size > len(b):
            raise ValueError(f"Truncated member {label}")
        yield k, label, unpack(b[start:start+size])


def blocks(data):
    result = {}
    p = 32
    for _ in range(u32(data, 12)):
        length = u32(data, p + 4)
        if length < 8 or p + length > len(data):
            raise ValueError("Bad J3D block")
        result[data[p:p+4].decode()] = data[p:p+length]
        p += length
    return result


def names(block, field):
    base = u32(block, field)
    return [string(block, base + u16(block, base + 6 + 4*i))
            for i in range(u16(block, base))]


def material(m, index, label, textures):
    # J3DMaterialFactory resolves each field through a remapped MAT3 initializer.
    p = u32(m, 12) + 0x14c * u16(m, u32(m, 16) + 2*index)
    cull, tev, z = m[p+1], m[p+4], m[p+6]
    alpha, blend = struct.unpack_from(">HH", m, p+0x146)
    if 255 in (cull, tev, z) or 65535 in (alpha, blend):
        raise ValueError(f"Implicit MAT3 defaults in {label}")
    bp = u32(m, 0x70) + 4*blend
    zp = u32(m, 0x74) + 4*z
    ap = u32(m, 0x6c) + 8*alpha
    bound = [textures[u16(m, u32(m, 0x48) + 2*x)]
             for x in struct.unpack_from(">8H", m, p+0x84) if x != 65535]
    return dict(material=index, name=label, textures="|".join(bound), mode=m[p],
                tev=m[u32(m, 0x58)+tev], cull=u32(m, u32(m, 0x1c)+4*cull),
                blend=m[bp], src=m[bp+1], dst=m[bp+2], depth=m[zp],
                func=m[zp+1], write=m[zp+2],
                alpha_test="/".join(map(str, m[ap:ap+5])))


def hierarchy(inf):
    # INF1 uses logical indices. Preserve material scope across child nodes.
    stack = []
    current = None
    for p in range(u32(inf, 20), len(inf), 4):
        code, idx = struct.unpack_from(">HH", inf, p)
        if code == 0:
            return
        if code == 1:
            stack.append(current)
        elif code == 2:
            current = stack.pop()
        elif code == 0x11:
            current = idx
        elif code == 0x12 and current is not None:
            yield current, idx
        elif code != 0x10:
            raise ValueError(f"Unsupported hierarchy node {code}")
    raise ValueError("Unterminated INF1")


def packets(s, idx):
    p = u32(s, 12) + 40 * u16(s, u32(s, 16) + 2*idx)
    groups, desc, _, first = struct.unpack_from(">4H", s, p+2)
    q = u32(s, 24) + desc
    attrs = []
    while u32(s, q) != 255:
        if u32(s, q+4) != 3:
            raise ValueError("Expected indexed 16-bit vertex attributes")
        attrs.append(u32(s, q))
        q += 8
    layout = struct.Struct(">" + "H"*len(attrs))
    for group in range(first, first+groups):
        size, offset = struct.unpack_from(">II", s, u32(s, 40) + 8*group)
        cur = u32(s, 32) + offset
        end = cur + size
        while cur < end:
            op = s[cur]
            cur += 1
            if op == 0:
                continue
            n = u16(s, cur)
            cur += 2
            tail = cur + n*layout.size
            if tail > end or op & 0xf8 not in (0x80, 0x90, 0x98, 0xa0):
                raise ValueError(f"Unexpected primitive {op:#x} at {cur}")
            yield attrs, op & 0xf8, list(layout.iter_unpack(s[cur:tail]))
            cur = tail


def triangles(op, vertices):
    if op == 0x90:
        yield from zip(*[iter(vertices)]*3, strict=True)
    elif op == 0x80:
        for a, b, c, d in zip(*[iter(vertices)]*4, strict=True):
            yield a, b, c
            yield a, c, d
    else:
        for i in range(2, len(vertices)):
            yield vertices[0 if op == 0xa0 else i-2], vertices[i-1], vertices[i]


def model(data):
    m = blocks(data)
    v, s, mat, inf = (m[k] for k in ("VTX1", "SHP1", "MAT3", "INF1"))
    labels, textures = names(mat, 20), names(m["TEX1"], 16)
    pairs = list(hierarchy(inf))
    if (len(labels) != u16(mat, 8) or {a for a, _ in pairs} != set(range(len(labels)))
            or sorted(b for _, b in pairs) != list(range(u16(s, 8)))):
        raise ValueError("Material or shape coverage mismatch")
    if u16(m["JNT1"], 8) != 1:
        raise ValueError("Expected rigid stage geometry")
    fmt = {}
    p = u32(v, 8)
    while u32(v, p) != 255:
        key, count, kind, shift = struct.unpack_from(">IIIB", v, p)
        fmt[key] = count, kind, shift
        p += 16
    count, kind, shift = fmt[9]
    if count != 1 or kind not in (3, 4):
        raise ValueError("Unsupported position format")
    pos = struct.Struct(">3f" if kind == 4 else ">3h")
    start = u32(v, 12)
    scale = 1 if kind == 4 else 2**(-shift)
    xyz = [tuple(x*scale for x in pos.unpack_from(v, start + i*pos.size))
           for i in range(u32(inf, 16))]
    result = []
    for a, b in pairs:
        row = material(mat, a, labels[a], textures)
        references = 0
        colors, unique, faces = set(), set(), []
        for attrs, op, vertices in packets(s, b):
            if 11 in attrs:
                if fmt[11][:2] != (1, 5):
                    raise ValueError("Expected RGBA8")
                color = attrs.index(11)
                colors.update(v[u32(v, 24) + 4*x[color] + 3] for x in vertices)
            references += len(vertices)
            unique.update(vertices)
            pi = attrs.index(9)
            faces.extend(triangles(op, [xyz[x[pi]] for x in vertices]))
        row.update(shape=b, references=references, unique_tuples=len(unique), triangles=len(faces),
                   alpha_min=min(colors, default=""), alpha_max=max(colors, default=""),
                   alpha_levels=len(colors))
        row["overlay_state"] = int((row["blend"], row["src"], row["dst"],
                                    row["depth"], row["write"]) == (1, 4, 5, 1, 0))
        result.append((row, faces))
    return result


def projection(bases, axis):
    """Index opaque triangles in the plane perpendicular to the sample ray."""
    i, j = ((1, 2), (0, 2), (0, 1))[axis]
    span = max((abs(v[k]) for _, tri in bases for v in tri for k in (i, j)), default=1)
    cell = max(1, span / 32)
    grid = collections.defaultdict(list)
    for name, tri in bases:
        (x, y, z), (x1, y1, z1), (x2, y2, z2) = ((p[i], p[axis], p[j]) for p in tri)
        ax, az, bx, bz = x1-x, z1-z, x2-x, z2-z
        det = ax*bz-az*bx
        if abs(det) < 1e-8:
            continue
        plane = x, y, z, bz/det, -bx/det, -az/det, ax/det, y1-y, y2-y, name
        for gx in range(math.floor(min(x,x1,x2)/cell), math.floor(max(x,x1,x2)/cell)+1):
            for gz in range(math.floor(min(z,z1,z2)/cell), math.floor(max(z,z1,z2)/cell)+1):
                grid[gx,gz].append(plane)

    def gap(point):
        px, py, pz = point[i], point[axis], point[j]
        nearest = below = math.inf
        receiver = None
        for x,y,z,a,b,c,d,h,k,name in grid.get((math.floor(px/cell), math.floor(pz/cell)), ()):
            dx, dz = px-x, pz-z
            u = a*dx+b*dz
            if -1e-6 <= u <= 1.000001:
                v = c*dx+d*dz
                if v >= -1e-6 and u+v <= 1.000001:
                    dy = py-(y+u*h+v*k)
                    if abs(dy) < nearest:
                        nearest, receiver = abs(dy), name
                    if dy >= -0.01:
                        below = min(below, max(dy, 0))
        return nearest, receiver, below

    return gap


def measure(shapes):
    """Rank by two-sided proximity. Keep the original downward test for comparison."""
    candidates = [(r, f) for r, f in shapes if r["overlay_state"] and r["alpha_levels"] > 1]
    if not candidates:
        return
    bases = [(row["name"], tri) for row, faces in shapes if row["depth"] and row["write"] and
             not row["blend"] and row["alpha_test"] == "7/0/1/7/0" for tri in faces]
    probes = {}

    for row, faces in candidates:
        total, flat = 0., 0.
        downward, receivers = [], collections.Counter()
        for tri in faces:
            (x,y,z), (x1,y1,z1), (x2,y2,z2) = tri
            ax, ay, az = x1-x, y1-y, z1-z
            bx, by, bz = x2-x, y2-y, z2-z
            normal = (abs(ay*bz-az*by), abs(ax*bz-az*bx), abs(ax*by-ay*bx))
            area = math.hypot(*normal)
            if area < 1e-8:
                continue
            total += area
            axis = normal.index(max(normal))
            horizontal = normal[1] >= area*0.5
            if horizontal:
                flat += area
            if axis not in probes:
                probes[axis] = projection(bases, axis)
            if horizontal and 1 not in probes:
                probes[1] = projection(bases, 1)
            # Three interior points per triangle, weighted by triangle area.
            for u, v in ((1/6,1/6), (2/3,1/6), (1/6,2/3)):
                point = x+u*ax+v*bx, y+u*ay+v*by, z+u*az+v*bz
                distance, receiver, below = probes[axis](point)
                if distance <= 10:
                    receivers[receiver] += area/3
                if horizontal:
                    if axis != 1:
                        below = probes[1](point)[2]
                    downward.append((below, area/3))
        nearby = sum(receivers.values())
        row["nearby_10_pct"] = round(100*nearby/total, 2) if total else ""
        row["nearest_10_by_material_pct"] = " | ".join(
            f"{name}={100*weight/total:.2f}" for name, weight in receivers.most_common())
        row["nearby_review"] = int(total > 0 and nearby >= 0.9*total)
        row["slope_le60_pct"] = round(100*flat/total, 2) if total else ""
        for lim in (1, 10, 50, 200):
            backed = sum(w for h,w in downward if h <= lim)
            row[f"backed_{lim}_pct"] = round(100*backed/total, 2) if total else ""


# Name fragments are search terms, never sufficient to set a runtime category.
ROAD = re.compile(r"(?:michi|miti|road|i(?:sh|s)idatami)(?:\d+)?(?:_|$)", re.I)


# Rank offline review only. A nearby surface can also be a shadow receiver.
GROUND = re.compile(r"kusa|tuchi|tuti|tsuchi|siba|grass|ground|zimen|jari|sand|suna|floor|yuka|mizusoko", re.I)


def ground_review(archive, model_name, shapes):
    if not (re.fullmatch(r"R\d\d_00\.arc", archive) and re.fullmatch(r"model[1-5]?\.bmd", model_name)):
        return
    # A reused first texture name is evidence for an edge of an opaque surface.
    # The opaque material need not be the receiver directly under the edge.
    opaque = {r["textures"].split("|")[0] for r, _ in shapes
              if r["depth"] and r["write"] and not r["blend"] and r["alpha_test"] == "7/0/1/7/0"}
    for row, _ in shapes:
        comp0, _, op, comp1, _ = map(int, row["alpha_test"].split("/"))
        if not (row["overlay_state"] and row["alpha_levels"] > 1 and row["textures"] and
                row["func"] == 3 and row["cull"] == 2 and comp0 == comp1 == 7 and op in (0, 1)):
            continue
        name = row["name"]
        reuse = row["textures"].split("|")[0] in opaque
        row["opaque_base_reuse"] = int(reuse)
        nearby = row["nearby_10_pct"] or 0
        if name.endswith("_v_x") and nearby >= 60 and (GROUND.search(name) or ROAD.search(name)):
            strong = nearby >= 80 and reuse and ("_MA00_" in name or "_MA04_" in name)
            row["ground_review"] = "first" if strong else "secondary"


def survey(image, dll):
    archives, models, stages = 0, 0, set()
    rows = []
    for path, raw in files(image, dll):
        stage, archive = path.split("/")[-2:]
        archives += 1
        stages.add(stage)
        for entry, name, data in members(raw):
            if not name.lower().endswith((".bmd", ".bdl")) and data[4:7] not in (b"bmd", b"bdl"):
                continue
            if data[:8] != b"J3D2bmd3":
                raise ValueError(f"Unsupported model {path}/{name}")
            models += 1
            try:
                shapes = model(data)
                measure(shapes)
                ground_review(archive, name, shapes)
            except Exception as error:
                raise ValueError(f"Cannot survey {path}/{entry}/{name}") from error
            # RARC members can have duplicate filenames in different directories.
            digest = hashlib.sha256(data).hexdigest()
            for row, _ in shapes:
                variable = row["overlay_state"] and row["alpha_levels"] > 1
                label = row["name"]
                road = ROAD.search(label) is not None
                review = (road and variable and label.endswith("_v_x") and
                          row["func"] == 3 and row["cull"] == 2 and
                          row["alpha_test"] == "7/0/1/7/0" and bool(row["textures"]))
                rows.append(dict(stage=stage, archive=archive, entry=entry, model=name,
                                 model_sha256=digest, road_word=int(road), road_review=int(review),
                                 **row))
    if not rows:
        raise ValueError("No stage materials found")
    print(f"{archives} stage archives across {len(stages)} directories, {models} models")
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("image", type=Path, help="GameCube disc image")
    parser.add_argument("dll", type=Path, help="Path to the build's nod.dll")
    parser.add_argument("output", type=Path, help="Directory for local CSV reports")
    args = parser.parse_args()
    rows = survey(args.image, args.dll)
    args.output.mkdir(parents=True, exist_ok=True)
    fields = list(dict.fromkeys(k for row in rows for k in row))
    for report, subset in (
        ("materials", rows),
        ("nearby", [r for r in rows if r.get("nearby_review")]),
        ("roads", [r for r in rows if r["road_review"]]),
        ("ground", [r for r in rows if r.get("ground_review")]),
    ):
        with (args.output / f"{report}.csv").open("w", newline="", encoding="utf-8-sig") as f:
            writer = csv.DictWriter(f, fields)
            writer.writeheader()
            writer.writerows(subset)
        print(f"{report}: {len(subset)} shapes across {len({r['stage'] for r in subset})} stages")


if __name__ == "__main__":
    main()
