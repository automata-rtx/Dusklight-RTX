# Terrain overlay survey

**Automatic selection covers roads, paving and reviewed edge materials in Faron Woods and Lake Hylia.** Keep [mesh overrides](DrawHandling.md#hyrule-field-roads) for ambiguous surfaces. The offline survey measures candidates. Actual classification depends on submitted draws.

## Evidence

GZ2E01 revision 0 contained 384 archives in 79 stage directories. 78 contained models. All 746 BMD entries passed material and shape coverage checks. They contained 6,038 shapes and 2,390 distinct material names. Repeated assets count once per occurrence unless specified.

| Filter | Shapes | Interpretation |
| --- | ---: | --- |
| Name ends in `_v_x` | 913 | Includes 323 outside the blend and depth criteria below. |
| Source alpha over inverse source alpha, depth test on, writes off | 800 | Includes unrelated effects. |
| Same state with multiple referenced CLR0 alpha values | 564 | All end in `_v_x`. Includes mist, shadows and water. Only 135 carry `MA00`. |
| Road or paving term, suffix and conservative state checks | 45 | 19 full names in 17 stages. 39 shapes after collapsing identical model files by SHA-256 and shape index. |

Search case-insensitively for `Michi`, `Miti`, `Road`, `Ishidatami` and `Isidatami` with optional trailing digits and a token boundary. Six further road-like names with the suffix write depth and have blending off. The 45 candidates also have textures, back-face culling, LEQUAL depth and an always-pass alpha comparison. Seven lack the `MA00` prefix. Keep the original spelling and ordering prefix in diagnostics.

43 of 45 road candidates had nearby opaque geometry below at least 90% of their sampled area. Check the two lowest first, `F_SP121` rooms 4 and 15 (84.76% and 87.22%). Close backing alone would also select 81 other shapes at that threshold, including window shadows. In the variable-alpha group 0 of 16 `Jari` shapes and 14 of 61 `Kusa`/`siba`/`grass` shapes reached 90%. Steep rock transitions can legitimately score low.

## Hyrule Field controls

Earlier captured draw counts, culling, blend, depth and alpha ranges matched the archived shapes below. Counts are vertex references in `model.bmd`, useful for this comparison only. The [starter](../../config/rtx.conf) selects five road candidates and six other meshes. The offline pass did not launch the game.

| Room | Road candidates already tagged | Other tagged shapes | Negative control |
| --- | --- | --- | --- |
| 0 | ZIshidatami 647 | Jari 214 and 2316, IwaKusa 2063 | Opaque ground sharing the texture |
| 6 | TuchiMichi 128 and 216, RengaMichi 91 | Kusa 290, mizusoko 627 | Keep KiKage suppressed |
| 10 | RengaMichi 135 | Kusa 188 | Jari 525 must stay untagged |

- Room 6 `dd_MA00_TuchiMichi_A_v_x` uses alpha 229–255. Requiring a transparent endpoint would lose it.
- Room 0 material 24 and room 10 material 16 are both `dd_MA00_Jari_A_v_x` with `I_tuchi128`, `I_kumo`, three TEV stages, identical blend and depth state, and five alpha values spanning 0–255. The first is tagged. Tagging the second disturbed a patch near water. The prominent 2316-reference overlay in room 0 is **another** material, `ii_MA00_Jari_A_v_x`. Preserve that prefix and test the cases independently.
- Room 6 `dd_MA00_mizusoko_v_x` is a bottom layer. Keep [traced water](Water.md) and its controls independent. Avoid inferring a surface role from the word `water` or `mizu` alone.

## Faron Woods and Lake Hylia

The first road rule missed all Lake Hylia blends and all but one Faron Woods candidate. In `F_SP108` the transition names use `MA04_Kiwa` followed by terms such as Tuti, Kusa, Kabe and Rock. In `F_SP115` room 0 look for `dd_MA00_seal_v_x` and `ee_MA00_kusa_v_x`. Room 1 adds `dd_iz_koke_v_x` and `aa_box_yuka02_v_x`. Keep the bird pattern, doors, mist, water and distant mountain cards separate.

For these two stages we checked steep surfaces offline too. For each triangle use its largest absolute normal component as the projection axis. At the same three interior samples used below, check for an opaque triangle within 10 units **in either direction** on that axis. Weight by 3D area. The 30 additional shapes had at least 90% nearby coverage. Faron's `gg_MA04_KiwaKusaA_v_x` scored 98.4% in room 0 and 0% in room 1. The room rules preserve this difference. Proximity cannot establish draw order or safe decal behaviour. The excluded Field room 10 gravel scored 99.7% by this measure.

## Automatic classification

1. In DX9, `daBg_c::createHeap` checks room shape names once with `src/dusk/terrain_overlay.hpp`. Only matching instance packets get the candidate flag. `J3DPacket.cpp` brackets both shape draw paths with `GX_AURORA_TERRAIN_OVERLAY` in FIFO order. Water labels take priority.
2. After texture binding, Aurora's `gx::is_terrain_overlay` requires a textured perspective colour draw with back-face culling, LEQUAL depth testing, no depth writes, ordinary source-alpha blending and varying alpha among referenced vertices. Both alpha comparisons must be ALWAYS. Accept OR from MAT3 and AND from `J3DPEBlockXlu`. Exclude sky, water and indexed matrix palettes. A constant-alpha subdraw can miss even if the full shape varies. Keep backing tests offline.
3. During replay, the optional x64 `DusklightStaticDecalV1(device, &previous)` saves the material and marks only Emissive.a with −0x444301. Aurora restores the material after submission. System D3D9 and general Remix lack the export and receive the ordinary draw. Geometry, UVs and texture bytes stay unchanged.
4. In the integration runtime, `rtx_types.cpp::setupCategoriesForGeometry` accepts the captured marker or a configured mesh hash. Both routes require blending and defer to existing decal, terrain and sky classifications. No per-frame hash list updates or external geometry submissions are needed.

## Verification

An offline check fed the compiled name and draw filters all 6,038 survey rows using stored state and synthetic vertices with the recorded alpha extrema. Of 81 name matches, 75 passed (45 roads, 26 further Faron shapes and four lake shapes). All 12 Field controls agreed, including the room 10 gravel exclusion.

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

The [scanner](../../scripts/survey_terrain.py) reads the disc without extracting assets. `materials.csv` lists every shape. `roads.csv` selects `road_review=1`. Stage, archive, RARC entry and shape index identify a row. Identical member names can occur in different directories.

The scanner follows INF1 material assignments, MAT3 and SHP1 remaps, TEX1 slots and actual indexed VTX1 references. See Dusklight's `J3DModelLoader.h`, `J3DMaterialFactory.cpp` and `J3DShapeFactory.cpp`. Stored state can change during play. Texture names are bound slots and vertex alpha is an input to TEV.

`backed_10_pct` estimates the share of total nondegenerate area within 10 model units above depth-writing opaque triangles in the same model. It samples three interior points per triangle, weighted by area, on slopes up to 60° from horizontal in local XZ. Blanks mean unmeasured. Other bins use 1, 50 and 200 units. The test misses vertical surfaces and other models, ignores runtime transforms and visibility, and cannot prove the visual result. Distances and the 90% comparison are survey choices.
