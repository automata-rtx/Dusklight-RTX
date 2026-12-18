# Terrain overlay survey

**Start with [ground.csv](#ground-review), then check nearby.csv for other families.** Distinguish translucent overlays from [opaque two-texture blends](#opaque-ground-blends) before selecting a fix. Keep [mesh overrides](DrawHandling.md#hyrule-field-roads) for ambiguous surfaces. The survey does not change submitted draws.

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

## Ground review

The [scanner](../../scripts/survey_terrain.py) writes `ground.csv` with two review priorities. This report has no effect on game draws. It includes existing matches so it remains independent of the live rules.

- Start with a room model, textured variable alpha, the blend and depth state above, back-face culling, LEQUAL and two ALWAYS comparisons joined by AND or OR. Require the suffix, a ground or road term and at least 60% two-sided support. This yields 178 rows.
- **First** requires at least 80% support, MA00 or MA04, and reuse of the first bound texture name by an opaque depth-writing material in that model. The opaque material can differ from the receiver. This gives 77 rows. Excluding the 79 earlier automatic matches, six additional configured Field meshes and the separate room 10 gravel control leaves **43** across 17 stages, or 35 distinct model digest and shape pairs.
- **Secondary** includes the other 101 rows. The same exclusions leave 58. Review cliffs and unusual labels separately. The combined list misses nine earlier examples, including six Faron cliff shapes, lake moss and seal, and the 214-reference Field gravel. Keep the existing rules and mesh overrides.

All 820 room-model labels with the suffix were unique within stage and owning room on this disc. The [generator](../../scripts/generate_terrain_overlays.py) checks for collisions in the full materials report. Dusklight reads the resulting 43 additions through `src/dusk/terrain_overlays.inc`. Run `python scripts/generate_terrain_overlays.py <report-dir>/materials.csv --check` from the umbrella root. Omit `--check` to regenerate, then review the changed models and shapes. Retain the live GX checks. The candidate flag already affects eligibility for architectural normals and Twilight shading before Aurora tests the draw. Remix can blend a floating decal onto a farther surface along the same ray. It has four primary decal sorting bins and warns beyond 255 instances.

**Why use multiple signals?** Of 85 baseline examples, 77 pass 90% proximity, 73 pass when sampling just triangles with changing alpha, and 84 pass 60% proximity. The window shadow scores 100% even on the changing-alpha test. The three CMPR and TEV stage/order combinations seen in the 85 examples also admit a distant mountain overlay.

### Ordon controls

Compare at noon, 53° vertical field of view, 1280×720, DLAA, matched exposure.

| Start and view | Observation |
| --- | --- |
| `F_SP00,0,0,0` from (−9360,15460,−21350) toward (−9310,15000,−22380) | Ranch gate. Marking `hh_MA00_kusakiwa_v_x` and `jj_MA00_tutikiwa_v_x` together cleared the dark polygon around the path. A narrow inner seam remained. Both draws reached the static decal export. |
| `F_SP103,0,0,0` from (1130,415,2520) toward (1500,77,1956) | Village. The 209-reference `ee_MA00_kusa_v_x` softened the bank. The other candidate `dd_MA00_tuchi_v_x` was absent in this view. The overlay alone leaves the pumpkin patch with a hard outline. |

## Opaque ground blends

Of the room shapes with this suffix, 130 write depth with blending disabled. Ordon Village shape 7, `aa_MA00_KusaTuchiBlend_v_x`, includes the pumpkin patch. Its five-stage TEV recipe mixes `I_hatake2` with `I_kusa` using vertex alpha. The intervening `I_kumo` is a cloud shadow. Twelve shapes in seven stages share the stage and order bytes. Eleven read TEX0 and TEX1, while `F_SP122` room 17 uses TEX0 for both. Live layout and GX state still decide eligibility.

* Aurora matches TEV operations, depth and channel state and both UV sources. Submit one opaque, depth-writing TEX2 draw. Stage 1 uses `D3DTOP_BLENDDIFFUSEALPHA` with CURRENT first and TEXTURE second. Alpha 255 selects GX map 0 and alpha 0 selects map 2. Keep lighting and cloud shadows out of albedo.
* The Dusklight runtime recognises stage 1 constant `0x44554701` with the matching FVF and stage state. It samples both albedos with independent UV gradients and blends the sampled colours before the receiver's albedo gamma conversion and lighting. Opacity stays one. Wrapping and min/mag filters agree in all twelve cases. Four pairs differ in source mip count or LOD bias. Remix uses one sampler.
* **F1 → Remix → Debug → Terrain Vertex Colors** (`remix.terrainVertexColors`, default on) controls RGB on these twelve shapes. Off leaves both textures, UVs and the alpha blend intact. The shape packet sends the role with the draw so a loaded room can change without rebuilding packets. The separate architectural normals option still requires a restart.
* Dusklight checks the rigid room flag and the exact material label in `groundColorRole`. Aurora additionally requires the ground recipe and a vertex RGB source. Stage 0 modulates the first texture only. At zero alpha the second texture must remain unchanged.

| Room material | Matches | Treatment |
|---|---:|---|
| `aa_MA00_KusaTuchiBlend_v_x` | 1 | Preserve authored soil rows in Ordon. |
| `aa_MA00_Iwa_Suna_Blend_v_x` and `aa_MA00_IwaKabe_Suna_Blend_v_x` | 9 | Keep some shading with a 60% minimum peak RGB. |
| `aa_MA00_Iwa_Jari_Blend_v_x` | 2 | Keep the tint with a roughly 90% minimum peak RGB. |

Remix multiplies before its 2.2 gamma conversion. Dark RGB can severely reduce reflectance. For rock, Aurora maps the largest channel `m` to `floor + (255 - floor) * (m / 255)^2`, using byte floors 153 and 230. It scales all channels together, maps black to neutral gray, and preserves alpha. This limits darkening without trying to identify individual painted shadows. The floor applies to the multiplier, not screen brightness.

* Both texture hashes remain available. An explicit primary material replacement takes over the whole blend. Independent per-layer PBR replacements are outside this path.
* For live checks, switch the setting off and on in the same room. Observe the overhang and lower wall in `F_SP121,11,0,0` (eye −89000,−1120,−3100 toward −88700,−980,−975), the gorge below the rail in room 7 and the gravel in `F_SP123` room 13. The gravel passage was already dark with unmodulated albedo. Treat that as a separate lighting check.
* The GZ2E01 revision 0 Remix test changed the setting programmatically in all twelve cases. Shape roles and stage 0 modulation switched in place. Alpha checksums and index counts stayed constant and the original packed colours returned after switching back. A matching checksum alone cannot establish the appearance of every pixel.
* Verify the village camera in native DX9 and Remix. The 729-vertex, 1,581-index draw should transition from soil to grass. The previous runtime displayed only the first layer even after native DX9 blended correctly. Check the new runtime log for `Dusklight ground blend: two albedos with vertex alpha` and check the bank decal separately. For a close view use eye (1320,535,1850) toward (1330,115,1350) at noon. Compare both planting rows and the grass perimeter with the same exposure.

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

1. In DX9, `daBg_c::createHeap` checks room shape names once with `src/dusk/terrain_overlay.hpp`. Only matching instance packets get the candidate flag. `J3DPacket.cpp` brackets both shape draw paths with `GX_AURORA_TERRAIN_ROLE` in FIFO order. The overlay role is distinct from painted opaque ground. Water labels take priority.
2. After texture binding, Aurora's `gx::is_terrain_overlay` requires a textured perspective colour draw with back-face culling, LEQUAL depth testing, no depth writes, ordinary source-alpha blending and varying alpha among referenced vertices. Both alpha comparisons must be ALWAYS. Accept OR from MAT3 and AND from `J3DPEBlockXlu`. Exclude sky, water and indexed matrix palettes. A constant-alpha subdraw can miss even if the full shape varies. Keep backing tests offline.
3. During replay, the optional x64 `DusklightStaticDecalV1(device, &previous)` saves the material and marks only Emissive.a with −0x444301. Aurora restores the material after submission. System D3D9 and general Remix lack the export and receive the ordinary draw. Geometry, UVs and texture bytes stay unchanged.
4. In the integration runtime, `rtx_types.cpp::setupCategoriesForGeometry` accepts the captured marker or a configured mesh hash. Both routes require blending and defer to existing decal, terrain and sky classifications. No per-frame hash list updates or external geometry submissions are needed.

## Verification

**Field channel.** At `F_SP121,10,7,0`, noon, GT7, DLAA, 1280×720, 53° vertical FOV, change only the presence of `0xe13ca63411fa424e` in `rtx.decalGeometries`. Use eye (−47500, −2500, −37000) looking at (−45750, −3800, −42200). The same mesh changed category 0 → 4096 and instance mask 4 → 10. The dark band on the curved masonry behind the rock largely cleared. A second view below water at (−45500, −3440, −40100) looking at (−45500, −3860, −43800) showed brighter stonework too. A ±0.43 radian yaw sweep over 120 frames from the first view did not establish a tag-specific pop. The earlier report of a bad blend remains unconfirmed. Recheck during player movement before generalising. Nearby coverage was 99.73%, with 70.91% of total area nearest brickwork and 2.73% nearest the water bottom.

An offline check fed the compiled name and draw filters all 6,038 survey rows using stored state and synthetic vertices with the recorded alpha extrema. Of 128 name matches, 122 passed (the previous 79 plus exactly the 43 reviewed additions). The other 5,995 results were unchanged. This checks selection and synthetic draw state. Visual coverage is narrower. All 12 Field controls agreed, including the room 10 gravel exclusion.

**Desert and camp.** Use the [night campfire views](Effects.md) at 1280×720, frame 150, power 1000 and radius 85. Match the camera and animation phase. In each case Aurora passed the varying-alpha draws and Remix accepted the automatic static decal. The figures below are mean display luma on a 0–255 scale, with pixel coordinates from the upper left.

- Gerudo Desert room 0, `hh_Sand_v_x` (784 references, 94.08% nearby). The dark edge left of the boar cleared. A 10×6 patch at (370,328) went from 40 to 100. Keep opaque `aa_Sand_v` separate despite the shared texture.
- Bulblin Camp starts in room 1, but the visible roast paving uses **room 0**. The live draws were `hh_MA00_Sand_v_x` (869 references, 84.66% nearby) and `hh_floor_v_x` (100 references, 67.40%). Marking the pair cleared the dark band right of the roast. A 16×16 patch at (976,492) went from 60 to 171. Room 1's `hh_128_Sand_v_x` was loaded but absent from the captured draws. The same sand label in room 3 remains unverified.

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
