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

**Replacement key.** For the pinned runtime, [DrawCallState::getHash](https://github.com/automata-rtx/dxvk-remix/blob/d70d39c9c8fa5e6006af4cf4bfa38e351e0ce3ec/src/dxvk/rtx_render/rtx_types.h#L802-L815) XORs the geometry result with the original material hash. Both `rtx_scene_manager.cpp` (mesh lookup) and `rtx_game_capturer.cpp` (mesh export) use it. An animated texture can change the replacement key while geometry stays fixed. In an unreplaced D3D9 visible set, compare `meshHash ^ materialHash` for geometry alone. Recheck this relationship on runtime upgrades. Use the full key for mods.

- Keep object-space positions, index order and width, topology and part boundaries deterministic. Keep camera and instance transforms separate. Test batching with neighbours culled, reordered and restored. Preserve authored splits across materials and matrix groups until merging proves safe.
- Correlate a source model, shape, group and variant with the actual runtime mesh and material keys. A source ID is useful for diagnosis. It changes lookup only if the receiver consumes it. Never derive persistent keys from pointers, temporary slots or draw sequence.
- On drift, compare component hashes at the first divergent draw. Check both unwanted splits and accidental sharing, especially equal positions with different UVs or materials. Fix unstable inputs before changing global hash rules. Document deliberate LOD or topology variants and any migration for existing mods.

## Measured DX9 behaviour

**Mixed GX matrices.** Aurora's `lib/gx/d3d9_decode.cpp` keeps positions and normals in source space for mixed-selector perspective draws when the Remix device supports indexed blending. It copies the current PN matrices at FIFO consumption, compacts slots by first reference and splits oversized palettes in triangle order. At a fixed palette limit the split depends on selectors and topology only. Each batch has local 16-bit indices and normally up to eight matrices. A rigid draw keeps its single transform. System DX9 and orthographic draws retain the CPU fallback for mixed selectors.

`lib/d3d9/device.cpp` removes the view once per matrix and submits `XYZB2 | LASTBETA_UBYTE4` with one explicit weight of 1 and a zero implicit weight on the same slot. Use [the matching config](../../config/rtx.conf) with `rtx.assumeWorldSpaceSkinnedBones = True` so Remix treats each matrix as world placement. Check effective options after merging a mod config. Each matrix can already contain an envelope. These selectors reproduce a pose without recovering the artist's bone hierarchy or independent weights. Verify nonuniformly scaled normals and seams separately.

**Grass and flowers.** Keep the buckets in Dusklight `src/d/actor/d_grass.inc` and `d_flower.inc`. Their eye-space triangles change with view, movement and bucket membership. Expect mesh churn here. Track the source template and texture separately. If replacement becomes important, test stable local templates with batched instance data before changing submission granularity. Never give changing geometry a constant hash just to pass a check.

### Regression evidence

USA, 1280×720, no save or replacements, general x64 Remix, [full visible sets](../testing/Acceptance.md#identity-regression). These counts describe comparable signatures under the current rules. Splitting and instancing change the sample population.

| Scene | Mesh signatures changing before | Changing after | Albedo signatures changing after |
| --- | --- | --- | --- |
| Ordon `F_SP103,0,0,0` | 127/195 and 130/198 | 7/311 in each of two batched runs | 4/304 and 2/304 |
| Opening ride | 64/107 | 0/158 | 1/158 |
| Field `F_SP121,6,3,0` | Unmeasured | 1/182 | 0/181 |

In two Ordon runs with 25 samples each from frame 155 onward, all 304 stable mesh signatures and 300 albedo signatures stable in both runs agreed across launches. The albedo check now holds geometry fixed. The earlier zero-change result held the combined key fixed, hiding texture swaps. Two draws (8 and 24 vertices) changed texture and returned in both samples. A synchronized pair of 20-vertex eye draws also changed in one run. Ambiguous groups, brief appearances and simultaneous changes to multiple inputs can evade matching. Confirm individual targets through capture and a reversible replacement.

The seven changing signatures have distinct causes. In Ordon at frame 210 we saw three vegetation batches (14,400, 3,744 and 10,908 vertices) and four alpha-blended quads. A temporary diagnostic build marked GX alpha references at the producers. The same three cloud textures hit `drawVrkumo` in `d_kankyo_rain.cpp` and the fourth texture hit `JPABaseShape::setGX` in the particle system. The specific emitter remains unknown. Recheck the producers if the set changes.

The per-plant experiment turned three buckets into about 400 draws. With palette splitting and batching restored we measured 443–444 converted draws at frame 210, down from 841 with individual plants. These are submission counts. Measure frame time separately on the ordinary DLL.

## Planar wall normals

**F1 → Remix → Debug → Correct Architectural Normals** defaults on for DX9. Quit and relaunch to change the active setting. For a one-run control use `--cvar remix.architecturalNormals=false`. The saved preference and the active launch value can differ.

The [Kakariko torch](Effects.md#actor-lights) lights an exactly flat wall in `R_SP109/R02_00.arc`, `model.bmd`, shape 11 (`aa_house_wall_v`). The VTX1 normals at the doorway match the DX9 inputs. At (-1600,950,-1800), the interpolated normal's dot product with the direction to the light centre is −0.167. The plane gives +0.161. These are calculated values before Remix bends the normal for the view. See `surface_interaction.slangh` and the nonpositive dot-product rejection in `RtxdiApplicationBridge.slangh`. Removing flame sprites left the narrow spread intact. Correcting the wall widened it at fixed light power and exposure.

**Offline scope check.** GZ2E01 revision 0, using the [terrain survey's](TerrainSurvey.md) room archive reader. Of 746 models, 559 supplied normals. The exploratory scan considered 3,939 shapes with normal data, blending off, back culling, depth test and writes on, and alpha comparison `7/0/1/7/0`. Counts include repeated assets and measure candidates, not correctness.

| Cumulative screen | Patches |
| --- | ---: |
| Connected vertical constant-X or constant-Z plane with broad support, tilted normals and perpendicular joins | 145 |
| No original primitive vertex also used outside the patch | 110 |
| At least 95% of perimeter runs horizontally or vertically | 68 |
| Material name contains `wall` or `kabe` case-insensitively | 37 |

The first screen required ≥3 triangles, ≥250 units each way, ≥90,000 square units, ≥55% rectangle coverage and ≥2 distinct points tilted over 25°. Match whole edges by exact XYZ within the shape, even across UV or index seams. Require roughly right-angle neighbours (absolute face dot <0.1) along both horizontal and vertical boundaries, with matching source normals across at least two boundary points. Reject other observed bends and non-manifold edges. A disconnected or unseen neighbour provides no evidence. These thresholds are provisional. The 68 include `IwaYama` and `tree` labels. Even the final 37 across nine shapes and five stages require review. The torch plane spans **10 triangles across four strips** inside a 326-triangle shape. The same room's `aa_tree_v` has 1,105 nearly flat edge joins and 1,763 joins between 1° and 50°. Keep it as a rounded control.

**Implementation.** Dusklight marks rigid room wall packets at `daBg_c::createHeap`. Both paths through `drawTaggedShape` send a FIFO bracket for one matrix group. Aurora's `record_d3d9` collects the original draws until the bracket closes. Skip incomplete groups, billboards, PN selectors, NBT, missing normals, water and overlays. The [detector](../../projects/dusklight/extern/aurora/lib/gx/planar_normals.hpp) uses model space and orients the plane to the source hemisphere. [WallNormals](../../projects/dusklight/extern/aurora/lib/gx/wall_normals.hpp) changes only copied DX9 normals after texture coordinate generation. It caches sparse edits and misses by original positions, normals and indices, bounded to 256 entries and 262,144 edits. Groups over 65,536 vertices retain the original normals.

**Checks.** The compiled detector changed 311 submitted vertex normals across nine of 605 eligible source shapes in the offline scan. Kakariko accounted for 18 at Z = −1800 and 28 at Z = −300. These are vertex references, including duplicates. Only Kakariko was verified live. Run `d3d9_planar_normals_tests` for seam, curvature, index sharing, cache and attribute controls.

For a [cold-start comparison](../testing/Acceptance.md#identity-regression), use `R_SP109,2,1,0` and the torch camera in [Actor lights](Effects.md#actor-lights). The wider light reached the left wall. All 36 rigid perspective draws kept positions, indices and UVs. For a rounded control look from (−860,198,−1060) toward (−400,195,−1750). All 89 rigid draws retained those attributes and only shape 11 changed normals. The woodwork (`aa_tree_v`, 3,762 vertices) kept its normals. Remix reported the same geometry and replacement hashes in both settings for the wall and woodwork. Of 119 and 122 stable mesh signatures respectively, zero changed across launches. Exclude animated and ambiguous signatures from this comparison.

Remix excludes normals from `FullGeometryHash` and can reuse vertex data on `kUpdateInstance` (`rtx_hashing.h`, `rtx_scene_manager.cpp`). Correct from first submission across all instances sharing geometry. Avoid camera-dependent selection and live toggles without invalidation. Compare cold starts with debug views 14, 24, 15 and 16 (triangle, interpolated, geometry and shading normals). Verify unchanged replacement keys, UVs, neighbouring faces and curved controls. `rtx.smoothNormalsTextures` accumulates across coincident positions by texture selection and lacks a crease test.

## Skinning and faces

See [Link's model and replacement boundaries](Link.md) for the verified hand variants, outfit sharing, eye geometry and first replacement test.

### Preserve the source rig

Use a narrow Dusklight hook for information lost before [GX translation](FixedFunction.md#where-to-intercept). The following boundaries are visible in `libs/JSystem/src` at the [reviewed pins](../architecture/Renderer.md).

| When | Source | Preserve or compare |
| --- | --- | --- |
| Model load | `J3DGraphLoader/J3DModelLoader.cpp:572–612`, `J3DGraphAnimator/J3DJointTree.cpp:24–69` | Envelope counts, joint indices and weights, inverse binds, draw flags and remaps, optional names, parents, material and shape links. Convert big-endian fields once. Use stable joint indices even when names are missing. |
| Before pose evaluation | `J3DGraphAnimator/J3DModel.cpp:399–450,480–512` | Cache rest data before fast skin can rewrite vertices or display lists. Distinguish base placement, morph deformation, colour changes, CPU skin and joint animation. Boss door lock and demo models in `d_a_door_boss.cpp` and `d_a_demo00.cpp` exercise explicit skin-deform paths. |
| Envelope evaluation | `J3DMtxBuffer.cpp:315–325` | Animated joint times inverse bind contributes to each weighted matrix. Resolve rigid joint-local positions into compatible bind space before sharing that palette. Factor out placement exactly once. Compare reconstructed positions to the original envelope result. |
| Presentation | `src/dusk/interp/frame_interpolation.cpp:69–81,236–252`, `lerp.h:48–55`, `vertex.cpp:80–106` | Matrix replacements interpolate elements and concatenation can resolve both operands. Vertex capture requires deformation data and eligible float arrays. Compare displayed pose and camera at fractional ticks. Preserve real vertex deformation separately from bone motion. |
| Slot load | `J3DGraphBase/J3DShapeMtx.cpp:307–351,431–499` | Track skipped and reused slots, LOD, inverse-transpose normals and NBT scaling. Remix `src/dxvk/shaders/rtx/pass/skinning.h:98–134` applies the position bones to normals and normalizes. Test nonuniform scaling and tangent-space lighting. |

### First weighted draw

**Next rig check** — Preserve original joints, parents, bind transforms, indices and weights before J3D combines envelopes. Compare the exported rig against the current GX palette path.

1. Follow the [J3D matrix trace](../history/recovery/DusklightGeometry.md). Resolve each GX slot at draw time, including skipped `0xffff` loads, slot reuse and LOD. Split or remap conflicting loads. Verify view is applied once and normals follow the pose.
2. Test a weighted draw with two active matrices alongside rigid and indices-only controls. [D3D9](https://github.com/automata-rtx/dxvk-remix/blob/d70d39c9c8fa5e6006af4cf4bfa38e351e0ce3ec/src/d3d9/d3d9_rtx.cpp#L890-L926) can accept zero weights. [Finalisation](https://github.com/automata-rtx/dxvk-remix/blob/d70d39c9c8fa5e6006af4cf4bfa38e351e0ce3ec/src/dxvk/rtx_render/rtx_types.cpp#L331-L360) expects a weight buffer and [dispatch](https://github.com/automata-rtx/dxvk-remix/blob/d70d39c9c8fa5e6006af4cf4bfa38e351e0ce3ec/src/dxvk/rtx_render/rtx_geometry_utils.cpp#L280-L332) checks for one. Check reported palette limits, excess influences and split seams. Never silently drop weights.
3. The [project configuration](../../config/rtx.conf) selects `rtx.forceGpuSkinning = True` for Remix vertex deformation. The [general runtime](../../projects/dxvk-remix/documentation/GeneralRemix.md#skinning-and-matrix-palettes) defaults to automatic selection, which can process eligible draws of up to 256 vertices on the CPU. Changing this setting preserves draw boundaries and source rig data. Check stable inputs and actual dispatch independently in the [performance benchmark](../testing/Performance.md).
4. Inspect exported parts, joints, bind space, weights and animation across frames. Verify a rigid attachment and a weighted part on two instances. The [capturer records blend data and matrices](https://github.com/automata-rtx/dxvk-remix/blob/d70d39c9c8fa5e6006af4cf4bfa38e351e0ce3ec/src/dxvk/rtx_render/rtx_game_capturer.cpp#L637-L674). If the export lacks a usable hierarchy, investigate the [historical skeleton experiment](../history/Renderer.md#incompatible-experiments) before designing a small extension. Correct deformation alone cannot establish editability.

**Palette limit.** Keep the default eight-slot path for existing captures. Aurora accepts maximum index 7 or 8 as slots 0–7 because older Remix builds report 8 but upload only eight matrices. The experimental `d3d9.extendedVertexBlendPalette = True` in `rtx.conf` requires a restart. The extended runtime reports maximum index 9 and uploads slots 0–9. Aurora then retains all ten GX matrices in one draw. Verify the startup log reports `Indexed GX matrix blending 10 slots`. Disable the option and restart to restore `8 slots`. This changes the boundaries and potential replacement hashes of nine- and ten-slot draws. Compare them separately from GPU dispatch changes. Neither mode recovers a complete character rig.

**Instance pairing.** Keep placement explicit where possible. If bones carry world placement, test `rtx.assumeWorldSpaceSkinnedBones` separately. `rtx_draw_call_cache.cpp:136–151` can use the lowest referenced bone as a representative position. A moving limb can upset pairing. Cross two copies of the same actor and reverse submission order.

### Export and reimport

See [Character replacement](CharacterReplacement.md) for the Toolkit's mapping behaviour, runtime lookup, proposed body grouping and proof of playback.

The following are source risks in DXVK-Remix, pending capture tests.

- **Rig fidelity.** `src/lssusd/game_exporter.cpp:94–167,905–924` estimates bind translations from weighted vertex positions and generates `root/jointN` siblings with root-relative poses. The original hierarchy and names are absent from that reconstruction. `usd_mesh_importer.cpp:524–574,617–652` can limit and renormalize influences and packs byte indices. Verify joint order, bind space, attachment offsets and actual replacement playback before deciding whether a rig extension is warranted.
- **Stationary animation.** In `src/dxvk/rtx_render/rtx_game_capturer.cpp:488–505`, per-instance bone samples are gated by a new instance or transform update. Compare `rtx_scene_manager.cpp:1745–1752` and `rtx_instance_manager.cpp:351–363`. Export an idle gesture with a fixed root, then repeat while translating it. Check sample times and values, even when live deformation looks correct.
- **Shared geometry.** `rtx_hashing.h:34–44` has no separate weight component. The capturer records UVs, colours and blending for new meshes (`:663–674`). Test identical positions and indices with different weights, UVs or palette mappings. Inspect both export and live lookup before proposing a change to hash rules.

## Texture and face identity

Aurora `lib/gx/texture.cpp:281–315,353–368,645–696` handles source keys, palettes and optional replacements. Remix `d3d9_common_texture.cpp:661–686` hashes uploaded subresource-zero bytes on this path. `rtx_materials.h:2102–2114` uses the first colour image for legacy material lookup. Record the source, palette and uploaded image independently. `rtx.recomputeTextureHashOnWrite` defaults off. Compare fresh allocation and reuse with two different frames, then restore the first frame. Avoid a global option change until both stale content and unwanted key churn have been checked.

In both game trees trace `src/d/actor/d_a_alink.cpp` for `setEyeMove` and `daAlink_matAnm_c::calc` (translation), `setFaceBtp` (texture selection) and `setFaceBtk` (texture transforms).

- Dusklight `d_a_alink_wolf.inc:371–394,500–503` selects `al_face.bmd` or `zl_face.bmd` and assigns material animation to slots 2 and 3. Both human face models have separate eyeball shapes at those slots. Wolf uses 4 and 5 at lines 226–227. TP has matching assignments at 438–439 and 192–193. `d_a_alink.cpp:5981` attaches the separate face model to body joint 4.
- Preserve the PC maximum LOD zero adjustment for `al_eyeball`, `highlight02` and `eye_kage01`. Trace shape, material slot, selected image, UV matrix and mesh key during gaze, blinks, dialogue, distance changes and the status screen. Verify these still animate with a disposable body replacement.
