# Draw handling

[Feature index](../KnowledgeIndex.md) · [Project guide](../ProjectGuide.md)

Use a small set of explicit draw decisions. Record the originating pass, target, reason and fallback. Keep unsupported combinations visible in a bounded report. Preserve native behaviour when a replacement capability is unavailable.

| Draw family | Initial treatment | Required control |
| --- | --- | --- |
| World, characters, foliage | Submit capturable fixed-function geometry. Translate base texture, vertex colour, texgen, cutout, blending and normals. | Compare camera motion, mirrored transforms, alpha edges and two materials sharing a shape. |
| Terrain and roads | Inspect layering before selecting ordinary geometry, terrain baking or decals. | Compare a road edge and bare ground at grazing angles and across a slope. |
| Water, particles, glass and emissives | Keep distinct passes. Preserve projection, scroll, depth, ordering and opacity. Rework unsupported TEV combinations individually. | Compare a projected water draw with a projected shadow. Check particle brightness independently of emitted lights. |
| Fake shadows and baked illumination | Suppress confirmed duplicate contributions only when the traced equivalent is active. | Test [ground discs, real-shadow maps and moving overlays](../history/recovery/DusklightRebase.md#shadow-suppression) independently. Preserve casters, copy channels and framebuffer restoration. |
| Sky, cloud, fog, sunlight and local lights | Preserve resolved artist values. Replace one component at a time and gate its original contribution separately. | Compare [environment transitions](../history/recovery/DusklightAtmosphere.md), [light lifetime](../history/recovery/DusklightLighting.md), exposure and bloom. Check for double lighting or grading. |
| HUD, menus and overlays | Preserve screen-space rasterisation, alpha and draw order. Keep world markers explicit. | Check targeting, letterbox, fades, cutscenes, menus and a frame with no HUD. |

**Texture selection.** The general [fixed-function receiver](https://github.com/automata-rtx/dxvk-remix/blob/d70d39c9c8fa5e6006af4cf4bfa38e351e0ce3ec/src/d3d9/d3d9_rtx.cpp#L1149-L1224) orders eligible stages by texture coordinate index and retains up to two textures. Record source TEV inputs and the actual selected stages. Test reversed coordinate order, shared UVs, scrolling, projection, palette swaps and alpha separately. Catalogue each approximation with a scene that exposes its error.

See [terrain shade, mist and the underwater control](Effects.md) before suppressing a layer.

## Hyrule Field roads

The former solution is unknown. Capture the base and road separately, including topology, blend factors, depth writes, bias, UVs and vertex alpha. Disable one draw at a time in a diagnostic run.

- A single authored surface should keep its own material. For overlapping, mostly horizontal blended ground layers, evaluate the [terrain baker](https://github.com/automata-rtx/dxvk-remix/blob/d70d39c9c8fa5e6006af4cf4bfa38e351e0ce3ec/src/dxvk/rtx_render/rtx_terrain_baker.h#L67-L73) with the correct up axis.
- For a separate geometric overlay, evaluate [static decal handling](https://github.com/automata-rtx/dxvk-remix/blob/d70d39c9c8fa5e6006af4cf4bfa38e351e0ce3ec/src/dxvk/rtx_render/rtx_options.h#L222-L225). Check the [terrain-to-decal fallback](https://github.com/automata-rtx/dxvk-remix/blob/d70d39c9c8fa5e6006af4cf4bfa38e351e0ce3ec/src/d3d9/d3d9_rtx.cpp#L1276-L1291) when baking is off.
- Compare seams, flicker, floating edges, opacity, shadows, cost and whether a modder can still target the intended surface. Test the same texture on unrelated geometry. Select the rule by surface behaviour and record the evidence.

## HUD and ordering

The [general D3D9 receiver](https://github.com/automata-rtx/dxvk-remix/blob/d70d39c9c8fa5e6006af4cf4bfa38e351e0ce3ec/src/d3d9/d3d9_rtx.cpp#L590-L689) can inject RTX at a qualifying UI draw on the primary target and rasterise that draw. Later draws normally rasterise too. Check post-injection skipping and ray-traced target exceptions. The [WORLD_UI category](https://github.com/automata-rtx/dxvk-remix/blob/d70d39c9c8fa5e6006af4cf4bfa38e351e0ce3ec/src/dxvk/rtx_render/rtx_remix_api.cpp#L697) describes a scene instance. It does not request injection.

1. Trace the last required world draw, first trigger and subsequent targets. Include orthographic draws with depth writes disabled, pre-transformed vertices and `rtx.uiTextures`. Check offscreen passes before moving anything.
2. Both games queue targeting via `d_attention.cpp` on `List3Dlast` before the later 2D HUD in `m_Do_graphic.cpp`. An [old report](https://github.com/automata-rtx/dxvk-remix/commit/a2e88fc0) found that tagging the two arrow textures worked. Reproduce it as a control. Aurora reordering remains unconfirmed. The [mod stage sequence](../integration/NativeMods.md) includes a 3D item draw after the before-HUD callback.
3. Prefer an explicit pass boundary if detection is ambiguous. Reorder only after proving that depth, copies, blending and intervening draws permit it. Verify no world draw disappears and no HUD element enters scene capture, reflections or temporal history.
