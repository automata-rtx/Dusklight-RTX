# Windows renderer and frame ownership

[Technical index](../KnowledgeIndex.md) · [GX translation](../rendering/FixedFunction.md) · [Device and SDK](../integration/Runtime.md)

Baseline review at Dusklight `9f4ebddaec`, Aurora `75237ee`, Borealis `4ac5e705`, TP `def29adbab` and DXVK-Remix `cb88fe03`. Paths below are relative to each checkout. See [D3D9 bring-up](../rendering/D3D9.md) for implemented boundaries and remaining limitations. The settings and console now share backend names and parsing.

## Startup and recovery

| Owner | Existing path | First design |
| --- | --- | --- |
| Dusklight | `src/m_Do/m_Do_main.cpp:372–412,567,704–713` resolves CLI before saved preference. An unknown CLI value fails parsing, an unavailable choice falls back to Auto. | Offer DX9 explicitly on Windows, with restart. Keep both sets of names, IDs and parsing in `src/dusk/imgui/ImGuiConsole.cpp` and `src/dusk/ui/settings.cpp` consistent with help and configuration. Log requested backend, actual backend and loaded DLL. |
| Aurora core | `include/aurora/aurora.h`, `lib/aurora.cpp:67–95,129–205,458–463` share the preferred order with discovery. Unmapped values reach Dawn Null in `lib/webgpu/gpu.cpp`. | Append an enum value. Separate availability from Auto preference. Dispatch after SDL window creation and before WebGPU initialization. Reuse the HWND lookup in `lib/dawn/BackendBinding.cpp`. Give native initialization its own success check and unwind path. |
| Build and platform | The game links both Aurora libraries with RmlUi enabled. Aurora's `cmake/aurora_core.cmake` and `aurora_gx.cmake` build against Dawn. Borealis `src/presentation.cpp` has an Android frame-rate hint. | Keep Dawn selectable in the same build. Put Windows device, UI and presentation in core and GX translation in the GX library. Leave platform utilities in Borealis. |

Dusklight `src/dusk/main.cpp:35–55,162–170` replays the original command line on restart. A saved change or Retry Auto can lose to the same forced backend again. Test a failed forced launch, report the override and ensure a recovery launch can drop it. Distinguish system D3D9, Remix without API and Remix with API. Never silently report a fallback as a successful test.

## Window and UI are part of bring-up

- `m_Do_main.cpp:151–185,728–766,842–949` applies settings immediately. It can present a launcher before mods initialize and return to prelaunch later. Exercise a missing image and a valid image. A direct stage launch alone skips useful coverage.
- Aurora `lib/rmlui/RmlUi_Backend_Aurora.cpp` constructs the WebGPU renderer. `lib/rmlui.cpp:46–86,350–378,452–484` also assumes its concrete type, updates the context and composites overlays or scene-backed filters. Preserve SDL input, clipping, textures, transparent composition and filter fallbacks.
- Aurora `extern/CMakeLists.txt:245–250` selects SDL3, SDL Renderer and WebGPU ImGui backends. DX9 needs a renderer binding and texture lifecycle support in `lib/imgui.cpp`. Keep one presenter even on UI-only frames.
- Route `lib/window.cpp` resize, scale, fullscreen and surface refresh plus `lib/aurora.cpp` presentation settings through the active backend. Keep native pixels, scaled render extent, viewport and pointer mapping distinct. Defer zero-size work. On resize or reset retire affected targets, depth snapshots, copies and UI resources before reuse. Test minimize, restore, DPI, letterboxing and changes during a menu.
- Cover startup aborts and normal exits (`m_Do_main.cpp:752,882,988`). Stop producers, finish pending work and follow the [registered device lifetime](../integration/Runtime.md#device-lifetime). Check [native mod imports](../integration/NativeMods.md) separately.

## One presentation can span several ticks

1. Dusklight `m_Do_main.cpp:275–335` brackets the frame with Aurora begin/end. In coupled mode `src/f_pc/f_pc_manager.cpp:52–108` paints collected lists before executing and collecting the next ones, as in TP `:61–85`. Separate presentation can run zero or multiple ticks and an extra draw iteration before painting. Preserve pending capture handling. Give the consumed presentation an ID distinct from simulation tick and scene generation.
2. Freeze resolved [camera and environment](../rendering/Effects.md#environment-fog-and-lights) for that view. Carry pass and part markers through [the FIFO](../rendering/FixedFunction.md#where-to-intercept). Link resource revisions and source tick to that presentation. Avoid reading mutable game globals during replay.
3. Aurora `lib/gx/fifo.cpp:172–199,234–261` publishes work and waits for consumption. Today `lib/gfx/frame.cpp`, `lib/gfx/recording.cpp:541–549,1158–1171` and `lib/aurora.cpp:236–424` use mapped buffers, queued pass encoding and Dawn submission. For the first DX9 experiment, record owned commands, drain the FIFO, replay in order on the window/device thread and present once. Measure wait time, copies and queue depth before adding overlap. FIFO consumption alone gives no GPU completion guarantee.
4. Dusklight `src/dusk/stubs.cpp:306–319` emulates retrace callbacks. Aurora's `GXCopyDisp` is empty. Neither owns presentation. Keep GPU retirement separate from CPU packet lifetime, including on a skipped frame.

## Camera contract

Use the presented J3D view (`J3DSys::setViewMtx` resolves interpolation) and the projection active for the world. Preserve object transforms before view concatenation. The mod camera service reports WebGPU conventions. Aurora `lib/dolphin/gx/GXTransform.cpp` packs six coefficients plus type, `lib/gx/regs.cpp:903–928` reconstructs the matrix and `shader_info.cpp:392–398` adjusts the depth row. Start with forward D3D9 depth and validate matrix layout, handedness, near/far mapping, clear, comparison, viewport and winding together.

Use separate D3D9 world, view and projection first. Remix `src/d3d9/d3d9_rtx.cpp:394–408` feeds `rtx_camera_manager.cpp:48–90`, which can reject identity projection, fused transforms, shear or invalid FOV. Check the selected camera with a moving object, a stationary camera, a cut, a mirror and an orthographic overlay. `rtx_camera.cpp:645–650` guards repeat updates per camera type. API `SetupCamera` interacts with near-plane override and the external update path lacks the normal cut bookkeeping. Avoid competing camera sources.

[Pass order and injection](../rendering/DrawHandling.md#hud-and-ordering) · [Control scene](../testing/Acceptance.md#first-control-scene)
