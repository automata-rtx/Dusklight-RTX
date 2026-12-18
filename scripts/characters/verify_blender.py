"""Verify and save an editable capture in background Blender or Bforartists."""
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils import Vector


def verify(folder, reference, reopen):
    reference = reference.resolve()
    scene_file = folder / "Camp.blend"
    if reopen:
        bpy.ops.wm.open_mainfile(filepath=str(scene_file))
    else:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        result = bpy.ops.wm.usd_import(filepath=str(folder / "Camp.usdc"), import_skeletons=True,
                                       apply_unit_conversion_scale=True, validate_meshes=True,
                                       import_materials=True)
        assert "FINISHED" in result
    scene = bpy.context.scene
    if not reopen:
        scene.render.fps = 30
        scene.render.fps_base = 1
    assert scene.render.fps / scene.render.fps_base == 30
    meshes = [o for o in scene.objects if o.type == "MESH"]
    expected = np.load(reference, allow_pickle=False)
    actors = list(expected["actors"])
    assert len(meshes) == len(actors) == len([o for o in scene.objects if o.type == "ARMATURE"])
    assert scene.frame_start == 1 and scene.frame_end == len(expected["world"])
    rigs, actions = set(), set()
    for obj in meshes:
        actor = int(obj.parent.name.split("_")[-1])
        rig, = [mod.object for mod in obj.modifiers if mod.type == "ARMATURE"]
        assert rig.parent == obj.parent
        rigs.add(rig)
        actions.add(rig.animation_data.action)
        names = list(expected["names"])
        assert set(rig.data.bones.keys()) == set(names)
        for name, parent in zip(names, expected["parents"]):
            bone = rig.data.bones[name]
            assert (bone.parent.name if bone.parent else None) == (names[parent] if parent >= 0 else None)
        data = obj.data
        assert len(data.vertices) == len(expected["weights"])
        weights = np.zeros_like(expected["weights"])
        for vert in data.vertices:
            for group in vert.groups:
                weights[vert.index, names.index(obj.vertex_groups[group.group].name)] = group.weight
        np.testing.assert_allclose(weights, expected["weights"], atol=1e-6)
        np.testing.assert_array_equal([list(poly.vertices) for poly in data.polygons], expected["triangles"])
        materials = [mat.name.split(".")[0] for mat in data.materials]
        np.testing.assert_array_equal([materials[poly.material_index] for poly in data.polygons],
                                      expected["materials"])
        uv = np.array([item.uv[:] for item in data.uv_layers.active.data])
        np.testing.assert_allclose(uv, expected["uv"], atol=1e-6)
        normals = np.array([item.vector[:] for item in data.corner_normals])
        alignment = (normals * expected["normals"]).sum(axis=1).min()
        assert data.has_custom_normals and alignment > 0.9999, (actor, alignment)
        if not reopen:
            obj.name = f"Body_{actor}"
            rig.name = f"Skeleton_{actor}"
            rig.animation_data.action.name = f"Motion_{actor}"
            rig.data.display_type = "STICK"
    assert len(actions) == len(rigs) == len(actors)

    maximum = 0
    for f, points in enumerate(expected["world"], 1):
        scene.frame_set(f)
        graph = bpy.context.evaluated_depsgraph_get()
        for obj in meshes:
            index = actors.index(int(obj.parent.name.split("_")[-1]))
            ev = obj.evaluated_get(graph)
            vertices = np.empty((len(ev.data.vertices), 3), dtype=np.float32)
            ev.data.vertices.foreach_get("co", vertices.ravel())
            transform = np.array(ev.matrix_world)
            world = vertices @ transform[:3, :3].T + transform[:3, 3]
            target = points[index][:, [0, 2, 1]] * [0.01, -0.01, 0.01]
            error = np.linalg.norm(world - target, axis=1).max()
            assert error < 0.0001, (obj.name, f, error)
            maximum = max(maximum, error)
    print("Validated", len(rigs), "actors over", scene.frame_end, "frames. Max error (m)", maximum, flush=True)
    if reopen:
        return

    scene.frame_set(min(130, scene.frame_end))
    bpy.ops.object.select_all(action="DESELECT")
    bpy.context.view_layer.objects.active = meshes[0]
    meshes[0].select_set(True)
    graph = bpy.context.evaluated_depsgraph_get()
    centers = []
    for obj in meshes:
        ev = obj.evaluated_get(graph)
        centers.append(ev.matrix_world @ (sum((Vector(v) for v in ev.bound_box), Vector()) / 8))
    center = sum(centers, Vector()) / len(centers)
    across = centers[-1] - centers[0]
    direction = Vector((-across.y, across.x, -0.25 * across.length))
    for screen in [bpy.context.screen]:
        for area in screen.areas:
            if area.type == "VIEW_3D":
                space = area.spaces.active
                space.region_3d.view_location = center
                space.region_3d.view_distance = max(4.5, across.length * 1.8)
                space.region_3d.view_rotation = direction.to_track_quat("-Z", "Y")
                space.overlay.show_bones = False
                space.overlay.show_extras = False
                space.overlay.show_relationship_lines = False
                space.overlay.show_outline_selected = False
    bpy.context.preferences.filepaths.save_version = 0
    assert "FINISHED" in bpy.ops.wm.save_as_mainfile(filepath=str(scene_file), compress=True, check_existing=False)


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1:]
    verify(Path(args[0]).resolve(), Path(args[1]), "--reopen" in args)
