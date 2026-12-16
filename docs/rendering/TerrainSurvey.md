# Terrain overlay survey

**Start automation with roads and paving.** Keep [mesh overrides](DrawHandling.md#hyrule-field-roads) for ambiguous surfaces. This is a candidate survey only. It does not change draw classification.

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

## Proposed integration

Classify original stage shapes once when the material name is available. Follow the existing J3D shape scope through the GX FIFO and validate the final decoded draw in Aurora. Preserve the original geometry and texture identity. A confirmed overlay can request Remix's static decal category directly for that draw. Keep unknown draws unchanged. Compare automatic decisions with the existing hashes before retiring any. Use the sampled geometry test offline only.

## Repeat the survey

From the umbrella checkout, use 64-bit Python 3.10+ and the matching Dusklight build's nod library. Pass local paths for the image and library.

```powershell
python scripts/survey_terrain.py $image $nodDll local/terrain
```

The [scanner](../../scripts/survey_terrain.py) reads the disc without extracting assets. `materials.csv` lists every shape. `roads.csv` selects `road_review=1`. Stage, archive, RARC entry and shape index identify a row. Identical member names can occur in different directories.

The scanner follows INF1 material assignments, MAT3 and SHP1 remaps, TEX1 slots and actual indexed VTX1 references. See Dusklight's `J3DModelLoader.h`, `J3DMaterialFactory.cpp` and `J3DShapeFactory.cpp`. Stored state can change during play. Texture names are bound slots and vertex alpha is an input to TEV.

`backed_10_pct` estimates the share of total nondegenerate area within 10 model units above depth-writing opaque triangles in the same model. It samples three interior points per triangle, weighted by area, on slopes up to 60° from horizontal in local XZ. Blanks mean unmeasured. Other bins use 1, 50 and 200 units. The test misses vertical surfaces and other models, ignores runtime transforms and visibility, and cannot prove the visual result. Distances and the 90% comparison are survey choices.
