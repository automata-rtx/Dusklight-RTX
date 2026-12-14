# Identity and animation

[Feature index](../KnowledgeIndex.md) · [Project guide](../ProjectGuide.md)

## Separate the things that change

| Identity | Expected behaviour | Failure to catch |
| --- | --- | --- |
| Mesh replacement target | A repeatable key per intended replaceable part and topology variant. Camera, pose, visibility of neighbours and allocation order leave it stable. | One mesh produces many keys, or unrelated targets collapse onto one key. |
| Live instance | Two copies can share a mesh and have independent transforms, pose and motion history. Reset history at despawn or a discontinuity. | Swapped poses, trails or stale state after reuse. Runtime handles need no cross-launch stability. |
| Source texture and material | Preserve source image, palette, UV set and material slot. Allow deliberate texture frames and palette changes. Record which key selects the replacement. | One material overwrites another, an eye freezes, or an optional pack changes the base target. |
| Per-frame state | Update pose, texture matrices, scrolling, colour, opacity and lighting independently. | A stable key masks stale output or unnecessary geometry rebuilds. |

**D3D9 source check.** The [default asset rule](https://github.com/automata-rtx/dxvk-remix/blob/d70d39c9c8fa5e6006af4cf4bfa38e351e0ce3ec/src/dxvk/rtx_render/rtx_options.h#L282-L291) uses positions, indices and the geometry descriptor. The [descriptor](https://github.com/automata-rtx/dxvk-remix/blob/d70d39c9c8fa5e6006af4cf4bfa38e351e0ce3ec/src/dxvk/rtx_render/rtx_hashing.cpp#L82-L92) includes index and vertex counts, topology and index type. [Hash generation](https://github.com/automata-rtx/dxvk-remix/blob/d70d39c9c8fa5e6006af4cf4bfa38e351e0ce3ec/src/d3d9/d3d9_rtx_geometry.cpp#L127-L214) also tracks other components, including UVs. Capture and replacement consult the active asset rule. Record effective settings for every run.

- Keep object-space positions, index order and width, topology and part boundaries deterministic. Keep camera and instance transforms separate. Test batching with neighbours culled, reordered and restored. Preserve authored splits across materials and matrix groups until merging proves safe.
- Correlate a source model, shape, group and variant with the actual runtime mesh and material keys. A source ID is useful for diagnosis. It changes lookup only if the receiver consumes it. Never derive persistent keys from pointers, temporary slots or draw sequence.
- On drift, compare component hashes at the first divergent draw. Check both unwanted splits and accidental sharing, especially equal positions with different UVs or materials. Fix unstable inputs before changing global hash rules. Document deliberate LOD or topology variants and any migration for existing mods.

## Skinning and faces

Check the [game and Aurora source map](../reference/SourceMap.md) for model data and command ownership.

**First prototype** — Submit stable rest vertices with indexed fixed-function blending. Keep the changing palette separate. Preserve original joints, parents, bind transforms, indices and weights before J3D combines envelopes. A blended GX matrix can reproduce the pose while losing the individual influences an editor needs.

1. Follow the [J3D matrix trace](../history/recovery/DusklightGeometry.md). Resolve each GX slot at draw time, including skipped `0xffff` loads, slot reuse and LOD. Split or remap conflicting loads. Verify view is applied once and normals follow the pose.
2. Test a weighted draw with two active matrices alongside rigid and indices-only controls. [D3D9](https://github.com/automata-rtx/dxvk-remix/blob/d70d39c9c8fa5e6006af4cf4bfa38e351e0ce3ec/src/d3d9/d3d9_rtx.cpp#L890-L926) can accept zero weights. [Finalisation](https://github.com/automata-rtx/dxvk-remix/blob/d70d39c9c8fa5e6006af4cf4bfa38e351e0ce3ec/src/dxvk/rtx_render/rtx_types.cpp#L331-L360) expects a weight buffer and [dispatch](https://github.com/automata-rtx/dxvk-remix/blob/d70d39c9c8fa5e6006af4cf4bfa38e351e0ce3ec/src/dxvk/rtx_render/rtx_geometry_utils.cpp#L280-L332) checks for one. Check reported palette limits, excess influences and split seams. Never silently drop weights.
3. Measure where skinning runs. The general runtime can process eligible draws of up to 256 vertices on the CPU. Target GPU skinning for substantial animated work. Check stable inputs and actual dispatch independently.
4. Inspect exported parts, joints, bind space, weights and animation across frames. Verify a rigid attachment and a weighted part on two instances. The [capturer records blend data and matrices](https://github.com/automata-rtx/dxvk-remix/blob/d70d39c9c8fa5e6006af4cf4bfa38e351e0ce3ec/src/dxvk/rtx_render/rtx_game_capturer.cpp#L637-L674). If the export lacks a usable hierarchy, investigate the [historical skeleton experiment](../history/Renderer.md#incompatible-experiments) before designing a small extension. Correct deformation alone cannot establish editability.

**Face source check.** In [Dusklight](https://github.com/TwilitRealm/dusklight/blob/40457c6adb381928e4b5fef6ed459ed291edd5e2/src/d/actor/d_a_alink.cpp#L2033-L2059) and [TP](https://github.com/zeldaret/tp/blob/def29adbab12886082cd2d543d3cf71a7990894a/src/d/actor/d_a_alink.cpp#L2015-L2045), trace `setEyeMove` and `daAlink_matAnm_c::calc` for texture translation, `setFaceBtp` for texture selection and `setFaceBtk` for texture transforms. Log actual shapes and material slots during gaze, blinks, dialogue and the status screen. Separate eye geometry remains unverified. Preserve independent material animation even if the body is grouped for replacement.
