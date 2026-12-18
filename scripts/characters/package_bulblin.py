"""Package a rigged Bulblin body USD for the Dusklight Remix runtime."""
import argparse
from pathlib import Path

import numpy as np
from pxr import Sdf, Usd, UsdGeom, UsdShade, UsdSkel, Vt

# Reserved E_RD/rd.bmd v1 keys. The runtime selects the entire set atomically.
SLOTS = ("eye", "rd_skin", "rd_suso", "rd_bow")
BASE = 0x4455534B52440100


def require(condition, message):
    if not condition:
        raise ValueError(message)


def influences(binding, remap, count):
    indices = binding.GetJointIndicesPrimvar()
    weights = binding.GetJointWeightsPrimvar()
    n = weights.GetElementSize()
    require(n > 0 and n == indices.GetElementSize() and
            indices.GetInterpolation() == weights.GetInterpolation() == UsdGeom.Tokens.vertex,
            "Expected matching per-vertex joint indices and weights")
    ids = np.array(indices.ComputeFlattened()).reshape(count, n)
    w = np.array(weights.ComputeFlattened(), dtype=float).reshape(count, n)
    require(np.isfinite(w).all() and w.min() >= 0 and ids.min() >= 0 and ids.max() < len(remap),
            "Invalid joint or weight")
    dense = np.zeros((count, 26))
    np.add.at(dense, (np.arange(count)[:, None], remap[ids]), w)
    require(np.allclose(dense.sum(axis=1), 1, atol=1e-4), "Normalize weights before exporting")
    # Keep four strongest. Remix reconstructs the last weight by subtraction.
    top = np.argsort(dense, axis=1, kind="stable")[:, -4:]
    best = np.take_along_axis(dense, top, axis=1)
    reduced = (dense > 0).sum(axis=1) > 4
    if reduced.any():
        print(f"Reduced {reduced.sum()} vertices to four weights. "
              f"Maximum discarded weight {1 - best.sum(axis=1).min():.5f}")
    top[best == 0] = 0
    return top.astype(np.int32), (best / best.sum(axis=1, keepdims=True)).astype(np.float32)


def corners(values, interpolation, indices, width):
    values = np.array(values, dtype=np.float32)
    if interpolation == UsdGeom.Tokens.vertex:
        values = values[indices]
    else:
        require(interpolation == UsdGeom.Tokens.faceVarying, "Use vertex or face-corner data")
    require(values.shape == (len(indices), width) and np.isfinite(values).all(), "Invalid UVs or normals")
    return values


def package(reference, source, output):
    require(output.suffix in (".usd", ".usda", ".usdc"), "Output must be USD")
    require(output.resolve() not in (reference.resolve(), source.resolve()), "Choose a separate mod output")
    template = Usd.Stage.Open(str(reference))
    original = UsdSkel.Skeleton.Get(template, "/Bulblin/skel")
    paths = list(original.GetJointsAttr().Get())
    # V1 uses J3D source order. An edited reference can silently swap siblings.
    expected = ("kosi hip1 kokaL momoL suneL1 asiL kokaR momorR suneR1 asiR mune1 mune2 "
                "kubi head himoL himoR shoulderL armL1 armL2 handL yubiL shoulderR armR1 armR2 handR yubiR")
    require([p.split("/")[-1] for p in paths] == expected.split(), "Use the original Bulblin.usdc reference")
    stage = Usd.Stage.Open(str(source))
    mesh, = [UsdGeom.Mesh(p) for p in stage.Traverse() if p.IsA(UsdGeom.Mesh)]
    binding = UsdSkel.BindingAPI(mesh.GetPrim())
    skel = binding.GetInheritedSkeleton()
    names = list(skel.GetJointsAttr().Get())
    require(len(names) == 26 and set(names) == set(paths), "Joint paths must match the reference")
    binds = np.array(skel.GetBindTransformsAttr().Get())[[names.index(j) for j in paths]]
    require(np.allclose(binds, original.GetBindTransformsAttr().Get(), atol=0.001, rtol=0),
            "Keep the original bind matrices in model space")
    require(np.allclose(binding.GetGeomBindTransformAttr().Get(), np.eye(4), atol=1e-5),
            "Apply mesh transforms before binding")
    order = list(binding.GetJointsAttr().Get() or names)
    require(len(set(order)) == len(order) and set(order) <= set(paths), "Ambiguous mesh joint order")
    pts = np.array(mesh.GetPointsAttr().Get(), np.float32)
    require(np.isfinite(pts).all(), "Invalid points")
    ids, weights = influences(binding, np.array([paths.index(j) for j in order]), len(pts))
    require(mesh.GetOrientationAttr().Get() == UsdGeom.Tokens.rightHanded and
            np.all(np.array(mesh.GetFaceVertexCountsAttr().Get()) == 3), "Export right-handed triangles")
    indices = np.array(mesh.GetFaceVertexIndicesAttr().Get())
    require(len(indices) == 3 * len(mesh.GetFaceVertexCountsAttr().Get()) and len(indices) > 0,
            "Incomplete triangle indices")
    require(indices.min() >= 0 and indices.max() < len(pts), "Vertex index out of bounds")
    uv = UsdGeom.PrimvarsAPI(mesh).GetPrimvar("st")
    st = corners(uv.ComputeFlattened(), uv.GetInterpolation(), indices, 2)
    normals = corners(mesh.GetNormalsAttr().Get(), mesh.GetNormalsInterpolation(), indices, 3)
    require(np.allclose(np.linalg.norm(normals, axis=1), 1, atol=0.002), "Expected unit normals")
    sections = {}
    for subset in UsdGeom.Subset.GetAllGeomSubsets(mesh):
        require(subset.GetElementTypeAttr().Get() == UsdGeom.Tokens.face, "Expected material face subsets")
        mat = UsdShade.MaterialBindingAPI(subset.GetPrim()).ComputeBoundMaterial()[0]
        name = mat.GetPrim().GetName()
        require(name in SLOTS and name not in sections, f"Unexpected or repeated material {name}")
        sections[name] = np.array(subset.GetIndicesAttr().Get())
    require(set(sections) == set(SLOTS) and all(map(len, sections.values())) and
            np.array_equal(np.sort(np.concatenate(list(sections.values()))), np.arange(len(indices)//3)),
            "All faces must be assigned exactly once to the four original materials")

    mod = Usd.Stage.CreateInMemory()
    root = UsdGeom.Xform.Define(mod, "/RootNode")
    mod.SetDefaultPrim(root.GetPrim())
    UsdGeom.SetStageUpAxis(mod, UsdGeom.Tokens.y)
    UsdGeom.SetStageMetersPerUnit(mod, 0.01)
    for i, name in enumerate(SLOTS):
        path = f"/RootNode/meshes/mesh_{BASE+i:016X}"
        group = UsdGeom.Xform.Define(mod, path)
        group.GetPrim().CreateAttribute("preserveOriginalDrawCall", Sdf.ValueTypeNames.Int).Set(0)
        part = UsdGeom.Mesh.Define(mod, path + "/" + name)
        faces = sections[name]
        which = (3 * faces[:, None] + np.arange(3)).flatten()
        vertices, mapped = np.unique(indices[which], return_inverse=True)
        part.CreateSubdivisionSchemeAttr("none")
        part.CreateOrientationAttr("rightHanded")
        part.CreatePointsAttr(Vt.Vec3fArray.FromNumpy(pts[vertices]))
        part.CreateFaceVertexCountsAttr([3] * len(faces))
        part.CreateFaceVertexIndicesAttr(Vt.IntArray.FromNumpy(mapped.astype(np.int32)))
        part.CreateNormalsAttr(Vt.Vec3fArray.FromNumpy(normals[which]))
        part.SetNormalsInterpolation(UsdGeom.Tokens.faceVarying)
        UsdGeom.PrimvarsAPI(part).CreatePrimvar(
            "st", Sdf.ValueTypeNames.TexCoord2fArray, UsdGeom.Tokens.faceVarying
        ).Set(Vt.Vec2fArray.FromNumpy(st[which]))
        api = UsdSkel.BindingAPI.Apply(part.GetPrim())
        api.CreateJointsAttr(paths)
        api.CreateJointIndicesPrimvar(False, 4).Set(Vt.IntArray.FromNumpy(ids[vertices].flatten()))
        api.CreateJointWeightsPrimvar(False, 4).Set(Vt.FloatArray.FromNumpy(weights[vertices].flatten()))
        # No material binding here. Remix inherits each live material and texture.
        print(name, len(vertices), "positions,", len(faces), "triangles")
    output.parent.mkdir(parents=True, exist_ok=True)
    if not mod.GetRootLayer().Export(str(output)):
        raise OSError(output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("reference", "source", "output"):
        parser.add_argument(arg, type=Path)
    args = parser.parse_args()
    package(args.reference, args.source, args.output)
