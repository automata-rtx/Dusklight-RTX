"""Export a neutral Bulblin rig and an editable scene from live J3D poses."""
import argparse
import json
from pathlib import Path

import numpy as np
from pxr import Gf, Sdf, Usd, UsdGeom, UsdShade, UsdSkel, Vt

import j3d


def read_tracks(path, actors, start, frames, model):
    if frames < 1 or not actors or len(set(actors)) != len(actors):
        raise ValueError("Select distinct actors and at least one frame")
    tracks = {actor: {} for actor in actors}
    epochs = set()
    with path.open(encoding="utf8") as stream:
        for line in stream:
            row = json.loads(line)
            tick, actor = row["tick"], row["actor_id"]
            if actor not in tracks or not start <= tick < start + frames:
                continue
            if (row["version"], row["archive"], row["file_index"], row["meters_per_unit"],
                    row["joint_count"]) != (1, "E_RD", 68, 0.01, len(model["names"])):
                raise ValueError("Unexpected model, scale or pose format")
            epochs.add(row["epoch"])
            if tick in tracks[actor]:
                raise ValueError(f"Repeated actor {actor} at {tick}")
            mats = np.array(row["joints"], dtype=float)[model["source_ids"]]
            if mats.shape != (len(model["names"]), 12) or not np.isfinite(mats).all():
                raise ValueError(f"Invalid pose at {tick}")
            world = np.tile(np.eye(4), (len(mats), 1, 1))
            world[:, :3] = mats.reshape(-1, 3, 4)
            tracks[actor][tick] = world
    if len(epochs) != 1 or any(len(t) != frames for t in tracks.values()):
        raise ValueError("Need a single uninterrupted epoch with every requested actor and tick")
    return {actor: np.stack([track[t] for t in range(start, start + frames)])
            for actor, track in tracks.items()}


def matrices(values):
    # J3D acts on column vectors, USD on row vectors.
    return Vt.Matrix4dArray([Gf.Matrix4d(m.T.tolist()) for m in np.asarray(values)])


def stage_for(root_type, name):
    stage = Usd.Stage.CreateInMemory()
    UsdGeom.SetStageMetersPerUnit(stage, 0.01)
    UsdGeom.SetStageUpAxis(stage, UsdGeom.Tokens.y)
    root = root_type.Define(stage, "/" + name)
    stage.SetDefaultPrim(root.GetPrim())
    return stage


def body(stage, path, model):
    root = UsdSkel.Root.Define(stage, path)
    root.GetPrim().SetCustomDataByKey("dusklight:body", "E_RD/rd.bmd")
    skel = UsdSkel.Skeleton.Define(stage, path + "/skel")
    paths = []
    for parent, name in zip(model["parents"], model["names"]):
        paths.append((paths[parent] + "/" if parent >= 0 else "") + name)
    skel.CreateJointsAttr(paths)
    skel.CreateJointNamesAttr(model["names"])
    skel.CreateBindTransformsAttr(matrices(model["binds"]))
    # Quantized JNT1 rest angles differ slightly from EVP1. Start editors at
    # the exact bind pose, preserving original rest channels for reference.
    binds = np.asarray(model["binds"])
    rest = binds.copy()
    rest[1:] = np.linalg.inv(binds[model["parents"][1:]]) @ binds[1:]
    skel.CreateRestTransformsAttr(matrices(rest))
    skel.GetPrim().CreateAttribute("dusklight:jnt1Rest", Sdf.ValueTypeNames.Matrix4dArray,
                                   custom=True).Set(matrices(model["rest"]))

    mesh = UsdGeom.Mesh.Define(stage, path + "/Body")
    mesh.CreateSubdivisionSchemeAttr(UsdGeom.Tokens.none)
    # Keep the original connected topology across UV and shading seams.
    # A reused position may only be joined when its bind coordinates and skin agree.
    _, first, remap = np.unique(np.array(model["source_indices"])[:, 0],
                                return_index=True, return_inverse=True)
    for field in ("points", "joints", "weights"):
        data = np.asarray(model[field])
        if not np.array_equal(data[first][remap], data):
            raise ValueError(f"Incompatible {field} at a shared source position")
    points = np.array(model["points"], np.float32)[first]
    mesh.CreatePointsAttr(Vt.Vec3fArray.FromNumpy(points))
    # Convert GX front faces and top-origin UVs.
    triangles = np.array(model["triangles"], np.int32)[:, [0, 2, 1]]
    mesh.CreateFaceVertexCountsAttr([3] * len(triangles))
    mesh.CreateFaceVertexIndicesAttr(Vt.IntArray.FromNumpy(remap[triangles].astype(np.int32).flatten()))
    corners = triangles.flatten()
    normals = np.array(model["normals"], np.float32)[corners]
    mesh.CreateNormalsAttr(Vt.Vec3fArray.FromNumpy(normals))
    mesh.SetNormalsInterpolation(UsdGeom.Tokens.faceVarying)
    uv = np.array(model["uv"], np.float32)
    uv[:, 1] = 1 - uv[:, 1]
    UsdGeom.PrimvarsAPI(mesh).CreatePrimvar(
        "st", Sdf.ValueTypeNames.TexCoord2fArray, UsdGeom.Tokens.faceVarying
    ).Set(Vt.Vec2fArray.FromNumpy(uv[corners]))

    api = UsdSkel.BindingAPI.Apply(mesh.GetPrim())
    api.CreateSkeletonRel().SetTargets([skel.GetPath()])
    api.CreateGeomBindTransformAttr(Gf.Matrix4d(1))
    api.CreateJointsAttr(paths)
    api.CreateJointIndicesPrimvar(False, 4).Set(
        Vt.IntArray.FromNumpy(np.array(model["joints"], np.int32)[first].flatten()))
    api.CreateJointWeightsPrimvar(False, 4).Set(
        Vt.FloatArray.FromNumpy(np.array(model["weights"], np.float32)[first].flatten()))

    binding = UsdShade.MaterialBindingAPI.Apply(mesh.GetPrim())
    for name in dict.fromkeys(model["materials"]):
        material = UsdShade.Material.Define(stage, path + "/Materials/" + name)
        shader = UsdShade.Shader.Define(stage, str(material.GetPath()) + "/Surface")
        shader.CreateIdAttr("UsdPreviewSurface")
        material.CreateSurfaceOutput().ConnectToSource(shader.ConnectableAPI(), "surface")
        indices = [i for i, label in enumerate(model["materials"]) if label == name]
        subset = binding.CreateMaterialBindSubset(name, indices)
        UsdShade.MaterialBindingAPI.Apply(subset.GetPrim()).Bind(material)
    binding.SetMaterialBindSubsetsFamilyType(UsdGeom.Tokens.partition)
    return skel


def animate(stage, actor, model, world):
    path = f"/Camp/Bulblin_{actor}"
    skel = body(stage, path, model)
    root = UsdSkel.Root.Get(stage, path)
    root.GetPrim().SetCustomDataByKey("dusklight:actor", actor)
    # Factor static placement out of root motion. UsdSkel uses half-precision
    # animated scales, which would round the actor's uniform 1.2 scale.
    origin = world[0, 0, :3, 3]
    scale = float(np.linalg.norm(world[0, 0, :3, 0]))
    if scale <= 0:
        raise ValueError("Degenerate root")
    root.AddTranslateOp().Set(Gf.Vec3d(*origin))
    root.AddScaleOp().Set(Gf.Vec3f(scale))
    local = world.copy()
    local[:, 0, :3, 3] -= origin
    local[:, 0, :3] /= scale
    local[:, 1:] = np.linalg.inv(world[:, model["parents"][1:]]) @ world[:, 1:]
    rot = local[:, :, :3, :3]
    if (not np.allclose(rot.swapaxes(-1, -2) @ rot, np.eye(3), atol=1e-5)
            or np.any(np.linalg.det(rot) < 0)):
        raise ValueError("This body requires rigid joint motion after placement")

    anim = UsdSkel.Animation.Define(stage, path + "/Motion")
    anim.CreateJointsAttr(skel.GetJointsAttr().Get())
    UsdSkel.BindingAPI.Apply(skel.GetPrim()).CreateAnimationSourceRel().SetTargets([anim.GetPath()])
    previous = None
    for frame, pose in enumerate(local, 1):
        translations, rotations, scales = UsdSkel.DecomposeTransforms(matrices(pose))
        if previous is not None:
            for i, quat in enumerate(rotations):
                if Gf.Dot(previous[i], quat) < 0:
                    rotations[i] = -quat
        previous = rotations
        anim.GetTranslationsAttr().Set(translations, frame)
        anim.GetRotationsAttr().Set(rotations, frame)
        anim.GetScalesAttr().Set(scales, frame)


def export(model, tracks, start, out):
    neutral = stage_for(UsdSkel.Root, "Bulblin")
    body(neutral, "/Bulblin", model)
    scene = stage_for(UsdGeom.Xform, "Camp")
    scene.GetDefaultPrim().SetCustomDataByKey("dusklight:firstTick", start)
    scene.SetFramesPerSecond(30)
    scene.SetTimeCodesPerSecond(30)
    scene.SetStartTimeCode(1)
    scene.SetEndTimeCode(len(next(iter(tracks.values()))))
    for actor, world in tracks.items():
        animate(scene, actor, model, world)
    out.mkdir(parents=True, exist_ok=True)
    for stage, name in ((neutral, "Bulblin.usdc"), (scene, "Camp.usdc")):
        if not stage.GetRootLayer().Export(str(out / name)):
            raise OSError(f"Could not export {name}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("disc", "nod", "poses", "out"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--actors", type=int, nargs="+", required=True)
    parser.add_argument("--start", type=int, required=True)
    parser.add_argument("--frames", type=int, required=True)
    args = parser.parse_args()
    model = j3d.load_bulblin(args.disc, args.nod)
    tracks = read_tracks(args.poses, args.actors, args.start, args.frames, model)
    export(model, tracks, args.start, args.out)


if __name__ == "__main__":
    main()
