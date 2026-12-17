# Terrain overlay survey

**Start offline review with `nearby.csv`.** Automatic selection covers roads, paving and reviewed edges in Faron Woods, Lake Hylia and the Fishing Hole. Keep [mesh overrides](DrawHandling.md#hyrule-field-roads) for ambiguous surfaces. The survey does not change submitted draws.

## Evidence

GZ2E01 revision 0 contained 384 archives in 79 stage directories. 78 contained models. All 746 BMD entries passed material and shape coverage checks. They contained 6,038 shapes and 2,390 distinct material names. Repeated assets count once per occurrence unless specified.

| Filter | Shapes | Interpretation |
| --- | ---: | --- |
| Name ends in `_v_x` | 913 | Includes 323 outside the blend and depth criteria below. |
| Source alpha over inverse source alpha, depth test on, writes off | 800 | Includes unrelated effects. |
| Same state with multiple referenced CLR0 alpha values | 564 | All end in `_v_x`. Includes mist, shadows and water. Only 135 carry `MA00`. |
| Road or paving term, suffix and conservative state checks | 45 | 19 full names in 17 stages. 39 shapes after collapsing identical model files by SHA-256 and shape index. |

Search case-insensitively for `Michi`, `Miti`, `Road`, `Ishidatami` and `Isidatami` with optional trailing digits and a token boundary. Six further road-like names with the suffix write depth and have blending off. The 45 candidates also have textures, back-face culling, LEQUAL depth and an always-pass alpha comparison. Seven lack the `MA00` prefix. Keep the original spelling and ordering prefix in diagnostics.

At 90% area coverage within 10 model units, the two-sided survey retained every previous candidate and added 186. These counts measure proximity. A window shadow in `D_MN06` room 2 scores 100%. The tagged 214-reference gravel in `F_SP121` room 0 scores only 0.92%. Preserve independent checks for effect type and draw order.

| Group | Downward only | Two-sided |
| --- | ---: | ---: |
| All 564 variable-alpha shapes | 124 | 310 |
| 45 road candidates | 43 | 43 |
| 61 names containing Kusa, siba or grass | 14 | 50 |
| 16 names containing Jari | 0 | 7 |

Check the two lowest roads in `F_SP121` rooms 4 and 15 (84.76% and 87.22%).

## Hyrule Field controls

Earlier captured draw counts, culling, blend, depth and alpha ranges matched the archived shapes below. Counts are vertex references in `model.bmd`, useful for this comparison only. The [starter](../../config/rtx.conf) selects five road candidates and six other meshes. The offline pass did not launch the game.

| Room | Road candidates already tagged | Other tagged shapes | Comparison |
| --- | --- | --- | --- |
| 0 | ZIshidatami 647 | Jari 214 and 2316, IwaKusa 2063 | Opaque ground sharing the texture |
| 6 | TuchiMichi 128 and 216, RengaMichi 91 | Kusa 290, mizusoko 627 | Keep KiKage suppressed |
| 10 | RengaMichi 135 | Kusa 188 | Jari 525 remains an opt-in test |

- Room 6 `dd_MA00_TuchiMichi_A_v_x` uses alpha 229–255. Requiring a transparent endpoint would lose it.
- Room 0 material 24 and room 10 material 16 are both `dd_MA00_Jari_A_v_x` with `I_tuchi128`, `I_kumo`, three TEV stages, identical blend and depth state, and five alpha values spanning 0–255. The first is tagged. The prominent 2316-reference overlay in room 0 is **another** material, `ii_MA00_Jari_A_v_x`. Preserve that prefix and test the cases independently.
- Room 6 `dd_MA00_mizusoko_v_x` is a bottom layer. Keep [traced water](Water.md) and its controls independent. Avoid inferring a surface role from the word `water` or `mizu` alone.

## Faron Woods and Lake Hylia

The first road rule missed all Lake Hylia blends and all but one Faron Woods candidate. In `F_SP108` the transition names use `MA04_Kiwa` followed by terms such as Tuti, Kusa, Kabe and Rock. In `F_SP115` room 0 look for `dd_MA00_seal_v_x` and `ee_MA00_kusa_v_x`. Room 1 adds `dd_iz_koke_v_x` and `aa_box_yuka02_v_x`. Keep the bird pattern, doors, mist, water and distant mountain cards separate.

The 30 additional shapes had at least 90% nearby coverage. Faron's `gg_MA04_KiwaKusaA_v_x` scored 98.4% in room 0 and 0% in room 1. The room rules preserve this difference.

## Automatic classification

1. In DX9, `daBg_c::createHeap` checks room shape names once with `src/dusk/terrain_overlay.hpp`. Only matching instance packets get the candidate flag. `J3DPacket.cpp` brackets both shape draw paths with `GX_AURORA_TERRAIN_OVERLAY` in FIFO order. Water labels take priority.
2. After texture binding, Aurora's `gx::is_terrain_overlay` requires a textured perspective colour draw with back-face culling, LEQUAL depth testing, no depth writes, ordinary source-alpha blending and varying alpha among referenced vertices. Both alpha comparisons must be ALWAYS. Accept OR from MAT3 and AND from `J3DPEBlockXlu`. Exclude sky, water and indexed matrix palettes. A constant-alpha subdraw can miss even if the full shape varies. Keep backing tests offline.
3. During replay, the optional x64 `DusklightStaticDecalV1(device, &previous)` saves the material and marks only Emissive.a with −0x444301. Aurora restores the material after submission. System D3D9 and general Remix lack the export and receive the ordinary draw. Geometry, UVs and texture bytes stay unchanged.
4. In the integration runtime, `rtx_types.cpp::setupCategoriesForGeometry` accepts the captured marker or a configured mesh hash. Both routes require blending and defer to existing decal, terrain and sky classifications. No per-frame hash list updates or external geometry submissions are needed.

## Verification

**Field channel.** At `F_SP121,10,7,0`, noon, GT7, DLAA, 1280×720, 53° vertical FOV, change only the presence of `0xe13ca63411fa424e` in `rtx.decalGeometries`. Use eye (−47500, −2500, −37000) looking at (−45750, −3800, −42200). The same mesh changed category 0 → 4096 and instance mask 4 → 10. The dark band on the curved masonry behind the rock largely cleared. A second view below water at (−45500, −3440, −40100) looking at (−45500, −3860, −43800) showed brighter stonework too. A ±0.43 radian yaw sweep over 120 frames from the first view did not establish a tag-specific pop. The earlier report of a bad blend remains unconfirmed. Recheck during player movement before generalising. Nearby coverage was 99.73%, with 70.91% of total area nearest brickwork and 2.73% nearest the water bottom.

An offline check fed the compiled name and draw filters all 6,038 survey rows using stored state and synthetic vertices with the recorded alpha extrema. Of 82 name matches, 76 passed (45 roads, 26 further Faron shapes, four lake shapes and one Fishing Hole shape). All 12 Field controls agreed, including the room 10 gravel exclusion.

**Fishing Hole dock.** In `F_SP127,0,0,0` at noon, inspect the grass meeting the planks at the starting camera. With GT7, the dark strip persisted when marking only `ee_MA00_Kusa02_v_x` (1,367 references). Marking only `ff_MA00_Kusa_v_x` (room 0, `model.bmd` shape 29, 1,359 references) removed it and preserved the plank texture. The rebuilt rule selected that draw with the existing state checks. Only 42.87% of the shape's total area passed the horizontal 10-unit backing test. The test excludes steep triangles, so a low score alone cannot reject a candidate. Other views of that shape remain unverified.

**Live comparison.** In an instrumented DX9 build with Remix, toggle only Aurora's automatic overlay marker. Keep the 11 fallback hashes enabled. Both tests used room 0, noon, a fixed 53° vertical field of view and 1280×720 captures. The following mesh hashes stayed stable as the category changed from 0 to 4096 (static decal).

| Stage and camera (eye → target) | Visible result |
| --- | --- |
| `F_SP108` (−15750, 420, 1150) → (−15760, 0, 360) | The dark polygonal ring around the clearing disappeared. Visible meshes included `a47d1ef7248c510e`, `191c7fef27cd59b9` and `8561c693cee8769b`. A fourth marked mesh drew no pixels in this view. |
| `F_SP115` (−103810, −17680, 54850) → (−103460, −18220, 55590) | The black patches along the rocky bank cleared. Both `04998083e72b4936` and `997bb4e03cf84ffb` remained visible. |

Other rooms and viewing angles still need visual checks.

Start in each affected room. Look for `Dusklight terrain: accepted automatic static decal` or `accepted geometry hash fallback` in the Remix log. Each message fires once per process and proves only that one draw took that path. Use per-draw diagnostics to attribute a particular mesh. Inspect the lake dirt and grass and Faron's rock and grass edges from both directions.

For that check, use a temporary config omitting only the five overlapping hashes (`1c383e5dc98b2ac0`, `71250eb1e9d559ec`, `308df866a223e849`, `99197a795d42af73`, `7c1010c7731981c9`). Confirm those draws still become static decals. Check the six remaining fallback tags, untagged gravel, opaque ground sharing a texture and the next unmarked draw. Compare rooms 4 and 15 on camera turns before widening the rule. Leave the starter config intact.

## Repeat the survey

From the umbrella checkout, use 64-bit Python 3.10+ and the matching Dusklight build's nod library. Pass local paths for the image and library.

```powershell
python scripts/survey_terrain.py $image $nodDll local/terrain
```

The [scanner](../../scripts/survey_terrain.py) reads the disc without extracting assets. `materials.csv` lists every shape. `nearby.csv` selects `nearby_review=1` (at least 90% coverage before rounding). `roads.csv` independently selects `road_review=1`. Stage, archive, RARC entry and shape index identify a row. Identical member names can occur in different directories.

The scanner follows INF1 material assignments, MAT3 and SHP1 remaps, TEX1 slots and actual indexed VTX1 references. See Dusklight's `J3DModelLoader.h`, `J3DMaterialFactory.cpp` and `J3DShapeFactory.cpp`. Stored state can change during play. Texture names are bound slots and vertex alpha is an input to TEV.

`nearby_10_pct` uses the largest absolute component of each triangle's normal as the projection axis. Sample three interior points per triangle, weighted by 3D area. Count the nearest opaque, depth-writing triangle within 10 units in either direction in the same model. `nearest_10_by_material_pct` reports each nearest material's share of total area. At the Fishing Hole, shape 29 scores 94.48% but only 12.69% is nearest the dock planks. At X −884.6 and Z 5700, 5800 and 5900 the grass sits at Y 37 and the planks at Y 35.

The older `backed_10_pct` measures only downward on slopes up to 60° from horizontal while including all nondegenerate area in the denominator. Other downward bins use 1, 50 and 200 units. Blanks mean unmeasured. Neither method accounts for other models, runtime transforms or visibility.
