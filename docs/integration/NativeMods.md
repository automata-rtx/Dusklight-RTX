# Native Dusklight mods

**Decision** — Keep the renderer, frame timing and required Remix data in the game and Aurora. Use a native mod when a feature can disappear during play without breaking rendering. No extra mod is required for the baseline.

## Boundaries verified in the selected source

| Mechanism | Consequence |
| --- | --- |
| [Game startup](https://github.com/automata-rtx/dusklight/blob/cc279a3f3098c91caedced0031e3462bdfa2373b/src/m_Do/m_Do_main.cpp#L713-L935) calls `aurora_initialize` before `mods_init`. | Select the backend and negotiate device creation in the host. |
| In separate presentation mode `main01` can run zero or multiple simulation ticks before `cAPIGph_Painter`. `fapGm_Execute` reaches `ModLoader::tick` and `mod_update`. | Publish camera, lights and pose against the actual presented frame. Check high refresh, low frame rates and interpolation. |
| [GfxService](https://github.com/automata-rtx/dusklight/blob/cc279a3f3098c91caedced0031e3462bdfa2373b/sdk/include/mods/svc/gfx.h) exposes WebGPU resources and render stages. `CameraService` uses column-major, right-handed view matrices and WebGPU clip conventions, usually reversed Z. | Preserve existing WebGPU mods on the original backend. Define capability handling for incompatible graphics imports under DX9 before enabling those mods. Verify depth and projection explicitly. |
| In [the painter](https://github.com/automata-rtx/dusklight/blob/cc279a3f3098c91caedced0031e3462bdfa2373b/src/m_Do/m_Do_graphic.cpp#L2328-L2820), both sky lists precede `SCENE_BEGIN`. The late 3D list precedes `FRAME_BEFORE_HUD`, which precedes `drawItem3D`. | These are useful observation points. Check [actual injection order](../rendering/DrawHandling.md#hud-and-ordering) including the targeting arrow, menu items and fades. |
| Native hooks can intercept named functions. The loader can disable or reload mods. Hook resolution and inlining matter. | A future optional panel could inspect palette values, draw counts and identities via configuration, UI and logging services. Expose a small host service only if needed. Test unloading and absence. |

## Proposed DX9 capability handling

Dusklight `src/dusk/mods/svc/registry.cpp:263–296` registers `g_gfxModule` alongside the other services. The implementation in `gfx.cpp` expects Dawn resources. Withhold that service when the active backend cannot provide its contract. The importer at `registry.cpp:375–386` already clears an unavailable optional slot and fails a required import. Check indirect users and actual stage dispatch before declaring a mod compatible.

Test an optional graphics import, a required one, a non-graphics mod and reload under each backend. Preserve the original WebGPU service on the existing renderer. Keep the [launcher and built-in UI](../architecture/Renderer.md#window-and-ui-are-part-of-bring-up) functional with every mod absent.

## Clean test runs

1. Use a dedicated Windows deployment. `--mods` replaces the user search directory. The game also scans `mods/` beside the executable. Check both locations and record which packages actually loaded. Preserve the player's files.
2. Disable texture packs, overlays and Remix replacements for the control. The Aurora texture loader can substitute images before upload, including TLUT paths. Record original source, palette and observed runtime hashes before testing a pack separately.
3. Keep extra graphics passes out of capture comparisons. The bundled `mods/shadow_mod/src/mod.cpp` hooks shadow functions and replays opaque lists. `mods/ao_mod` inserts WebGPU work after opaque rendering. Reintroduce one feature at a time.
4. Record the stage, room, spawn, layer, save, clock, weather, camera and settings. The game accepts `--stage`, `--load-save`, `--develop` and `--cvar`. Check available flags at the pin.

## Research sources

The [graphics mods](https://github.com/automata-rtx/dusklight-mods/tree/3dee0c0a7dac7c16f4c44a11e705912d010fc458) under `references/dusklight-mods` default to game v2.0.0. Their CMake release list includes VBAO, SMAA and Deferred Fog. Inspect Deferred Fog for immediate fog writes, shared material display lists and grass/flower paths. Verify each hook at our pin before considering reuse.

The [unreleased list](https://github.com/automata-rtx/dusklight-mods/blob/3dee0c0a7dac7c16f4c44a11e705912d010fc458/docs/unreleased/README.md) identifies outdated dependencies and unchecked hook targets. Treat Effect Remover, Celestial Orbit, Realtime Sun Shadows and SSILVB as source references. See the [effect checks](../rendering/Effects.md). No reference package is installed by setup.
