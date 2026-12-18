"""Compare all USD points with live J3D poses. Optionally prepare Blender test data."""
import argparse
from pathlib import Path

import numpy as np
from pxr import Usd, UsdGeom, UsdSkel

import capture


def verify(scene_path, model, tracks, reference=None):
    scene = Usd.Stage.Open(str(scene_path))
    if not scene or UsdGeom.GetStageMetersPerUnit(scene) != 0.01 or scene.GetTimeCodesPerSecond() != 30:
        raise ValueError("Wrong scene units or timing")
    _, first, remap = np.unique(np.array(model["source_indices"])[:, 0],
                                return_index=True, return_inverse=True)
    ids = np.array(model["joints"])[first]
    weights = np.array(model["weights"])[first]
    points = np.c_[np.array(model["points"])[first], np.ones(len(first))]
    inverse = np.linalg.inv(model["binds"])
    samples = []
    for actor, worlds in tracks.items():
        path = f"/Camp/Bulblin_{actor}"
        root = UsdSkel.Root.Get(scene, path)
        mesh = UsdGeom.Mesh.Get(scene, path + "/Body")
        cache = UsdSkel.Cache()
        cache.Populate(root, Usd.PrimDefaultPredicate)
        query = cache.GetSkelQuery(UsdSkel.Skeleton.Get(scene, path + "/skel"))
        skin = cache.GetSkinningQuery(mesh.GetPrim())
        maximum = 0
        frames = []
        for frame, world in enumerate(worlds, 1):
            target = np.einsum("vi,vijk,vk->vj", weights, (world @ inverse)[ids], points)[:, :3]
            transformed = mesh.GetPointsAttr().Get()
            if not skin.ComputeSkinnedPoints(query.ComputeSkinningTransforms(frame), transformed, frame):
                raise ValueError(f"Skinning failed for {actor} at {frame}")
            matrix = np.array(mesh.ComputeLocalToWorldTransform(frame))
            actual = (np.c_[np.array(transformed), np.ones(len(transformed))] @ matrix)[:, :3]
            error = np.linalg.norm(actual - target, axis=1).max()
            if not error < 0.001:
                raise ValueError(f"Actor {actor}, frame {frame}, error {error} cm")
            maximum = max(maximum, error)
            if reference:
                frames.append(target)
        samples.append(frames)
        print(f"Actor {actor}, {len(worlds)} frames, maximum error {maximum:.6g} cm")

    if reference:
        triangles = np.array(model["triangles"])[:, [0, 2, 1]]
        corners = triangles.flatten()
        uv = np.array(model["uv"])[corners]
        uv[:, 1] = 1 - uv[:, 1]
        dense = np.zeros((len(points), len(model["names"])))
        np.add.at(dense, (np.arange(len(points))[:, None], ids), weights)
        np.savez(reference, actors=list(tracks), world=np.swapaxes(samples, 0, 1),
                 names=model["names"], parents=model["parents"], weights=dense,
                 triangles=remap[triangles],
                 normals=np.array(model["normals"])[corners], uv=uv, materials=model["materials"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("disc", "nod", "poses", "scene"):
        parser.add_argument("--" + arg, type=Path, required=True)
    parser.add_argument("--reference", type=Path)
    args = parser.parse_args()
    stage = Usd.Stage.Open(str(args.scene))
    root = stage.GetDefaultPrim()
    actors = [child.GetCustomDataByKey("dusklight:actor") for child in root.GetChildren()]
    model = capture.j3d.load_bulblin(args.disc, args.nod)
    tracks = capture.read_tracks(args.poses, actors, root.GetCustomDataByKey("dusklight:firstTick"),
                                 int(stage.GetEndTimeCode()), model)
    verify(args.scene, model, tracks, args.reference)
