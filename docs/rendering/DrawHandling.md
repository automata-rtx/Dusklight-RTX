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

## Conversion and raster fallback

Trace the [GX translation](FixedFunction.md) through `D3D9Rtx::makeDrawCallType` and preparation in `src/d3d9/d3d9_rtx.cpp:465–689`. Record the receiver's actual decision. An ignored call can disappear entirely with ray tracing enabled.

- Early filters include unsupported primitives, a programmable vertex shader without capture, invalid targets and any missing RGB write channel. Triangle lists, strips and fans are the supported primitive families. Test alpha-only shadow channels and depth-only work explicitly. Sending an effect to a smaller target cannot guarantee rasterization because filters run first.
- `d3d9_rtx_utils.cpp:35–38` checks primary status by **width and height**. A full-size offscreen copy can qualify and a scaled world target can miss conversion. Check the resolution override and tagged ray-traced targets too. Log target identity, extent, backbuffer extent and write masks.
- Separate a needed raster pass, an intentional omission and an RTX scene draw. For missing world geometry, check filtering, camera validity, image hash and prior injection before debugging lighting.

See [terrain shade, mist and the underwater control](Effects.md) before suppressing a layer.

## Hyrule Field roads

The former solution is unknown. Capture the base and road separately, including topology, blend factors, depth writes, bias, UVs and vertex alpha. Disable one draw at a time in a diagnostic run.

- A single authored surface should keep its own material. For overlapping, mostly horizontal blended ground layers, evaluate the [terrain baker](https://github.com/automata-rtx/dxvk-remix/blob/d70d39c9c8fa5e6006af4cf4bfa38e351e0ce3ec/src/dxvk/rtx_render/rtx_terrain_baker.h#L67-L73) with the correct up axis.
- For a separate geometric overlay, evaluate [static decal handling](https://github.com/automata-rtx/dxvk-remix/blob/d70d39c9c8fa5e6006af4cf4bfa38e351e0ce3ec/src/dxvk/rtx_render/rtx_options.h#L222-L225). Check the [terrain-to-decal fallback](https://github.com/automata-rtx/dxvk-remix/blob/d70d39c9c8fa5e6006af4cf4bfa38e351e0ce3ec/src/d3d9/d3d9_rtx.cpp#L1276-L1291) when baking is off.
- Compare seams, flicker, floating edges, opacity, shadows, cost and whether a modder can still target the intended surface. Test the same texture on unrelated geometry. Select the rule by surface behaviour and record the evidence.

**Terrain replacement risk.** `rtx_types.cpp:390–432` uses the first colour texture hash for several categories. `rtx_context.cpp:3010–3056` can substitute baked material data and only accepts opaque replacements for baking. At `cb88fe03`, `rtx_terrain_baker.cpp:383–393` passes stage **7** from `rtx_replacement_material_texture_type.h:51` to `getColorTextureSlot`. The accessor directly indexes a **two-entry** array in `rtx_materials.h:2066–2068,2110–2114`. Resolve this stage-versus-slot mismatch in the general runtime before relying on replacement baking. Its effect on actual road draws is unknown. Test original layers independently.

## HUD and ordering

The [general D3D9 receiver](https://github.com/automata-rtx/dxvk-remix/blob/d70d39c9c8fa5e6006af4cf4bfa38e351e0ce3ec/src/d3d9/d3d9_rtx.cpp#L590-L689) can inject RTX at a qualifying UI draw on the primary target and rasterise that draw. Later draws normally rasterise too. Check post-injection skipping and ray-traced target exceptions. The [WORLD_UI category](https://github.com/automata-rtx/dxvk-remix/blob/d70d39c9c8fa5e6006af4cf4bfa38e351e0ce3ec/src/dxvk/rtx_render/rtx_remix_api.cpp#L697) describes a scene instance. It does not request injection.

At the pin, `orthographicIsUI` defaults on. Fixed-function projection with element [3][3] equal to 1 and Z writes disabled can trigger injection, as can `rtx.uiTextures`. The separate `preTransformedVerticesIsUI` option defaults off. A pre-transformed draw can rasterize without triggering. `EndScene` is insufficient. `rtx_context.cpp:937–946` has an end-frame fallback when requested, subject to a valid scene and camera.

Follow conditional branches in Dusklight `src/m_Do/m_Do_graphic.cpp::mDoGph_Painter`. TP's corresponding painter preserves the broad order. The PC port adds interpolation, [mod callbacks](../integration/NativeMods.md) and mirror handling.

| Dusklight lines | Draw sequence | Boundary test |
| --- | --- | --- |
| 2221–2241 | Copy2D, then real-shadow image generation | Trace the map's temporary framebuffer in `d_map_path.cpp:477–525`. Exclude premature UI detection and preserve its copy and restore. |
| 2275–2395 | Presented view, projection, lights, both sky lists, SCENE_BEGIN, backgrounds, shadow projection and opaque lists | SCENE_BEGIN is too late for the sky. Trace actual camera selection and first converted draw. |
| 2452–2535 | Motion blur, depth effects, invisible lists, projection particles and further world effects | `motionBlure` at 1995–2005 already uses orthographic projection with Z writes off. Compare enabled and disabled. A trigger here can strand later world draws. |
| 2595–2705 | Temporary perspective screen list, bloom, late 3D, particles, trimming and conditional mirror copy | A perspective draw can be screen content. Trace `d_attention.cpp` targeting on `List3Dlast` and the source of the mirror copy. |
| 2759–2839 | FRAME_BEFORE_HUD, 2D lists surrounding `drawItem3D`, FRAME_AFTER_HUD, ImGui console and endRender | Decide the menu item's raster treatment deliberately. Test pause, fades, cutscenes, no HUD and UI-only frames. |

Record the last required scene draw, first trigger and next raster draw on each target. Repeat the [historical two-arrow texture test](https://github.com/automata-rtx/dxvk-remix/commit/a2e88fc0) with targeting on and off. Aurora reordering remains unconfirmed. If heuristics are ambiguous, prefer an explicit boundary. Move draws only after tracing depth, copies and blending. Check the captured scene, reflections and temporal history for HUD leakage.
