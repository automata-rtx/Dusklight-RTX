# Runtime interface

[Feature index](../KnowledgeIndex.md) · [Project guide](../ProjectGuide.md)

- **One submission owner per feature.** Prefer D3D9 for replaceable geometry. The general [capturer](https://github.com/automata-rtx/dxvk-remix/blob/d70d39c9c8fa5e6006af4cf4bfa38e351e0ce3ec/src/dxvk/rtx_render/rtx_game_capturer.cpp#L450-L526) skips external API draws even with deterministic API hashes. Require equivalent capture and [replacement lookup](https://github.com/automata-rtx/dxvk-remix/blob/d70d39c9c8fa5e6006af4cf4bfa38e351e0ce3ec/src/dxvk/rtx_render/rtx_scene_manager.cpp#L898-L928) before changing that route.
- **Use the [standard API](https://github.com/automata-rtx/dxvk-remix/blob/d70d39c9c8fa5e6006af4cf4bfa38e351e0ce3ec/public/include/remix/remix_c.h) first.** Resolve capabilities and device creation requirements before creating the device. Check registration and call results. Prototype one reversible light with known position, colour, lifetime and removal. Test absence, incompatible versions, reset and shutdown. Keep original rendering available.
- **Match data lifetime to its use.** Cache model and resource facts at load. Publish one coherent, frame-numbered snapshot of resolved clock, palette, weather, fog and celestial data before its consuming pass. Invalidate stale state on scene or device changes. Resend a full snapshot on reconnect.
- **Preserve [draw metadata order](../history/recovery/DusklightSideChannels.md#draw-metadata-and-ordering).** Carry shape and group facts through queued GX commands and both ordinary and indexed draws. Split batches on incompatible state. Bind and clear at actual submission. Test adjacent marked and unmarked shapes sharing one material. Avoid per-draw string configuration, synchronous readbacks and global mutable latches.
- **Extend only for a demonstrated gap.** Document units, coordinate and colour spaces, ownership, validity, size, version, defaults, reset and fallback on both ends. Keep extensions optional. Validate a consumed result. The [old overlay protocol](../history/recovery/DusklightOverlay.md#protocol-registry) is distinct from the SDK version.

## Hybrid device path

**Source finding at `cb88fe03`.** For a Windows x64 host that needs converted D3D9 draws and direct API calls, test the following sequence. This relies on the fork's implementation. The comment in `public/include/remix/remix_c.h:158–163` describes a narrower registration path. Repeat the experiment after a runtime merge.

1. Select the intended DLL before device creation. Use its ordinary `Direct3DCreate9Ex` and create the host device with `CreateDeviceEx`. In `src/d3d9/d3d9_main.cpp:26–32,83–84` conversion defaults on. `d3d9_interface.cpp` passes that flag to the device. The SDK's `dxvk_CreateD3D9` passes **false**, and `Startup` uses that factory (`src/dxvk/rtx_render/rtx_remix_api.cpp:2101–2144,2394–2406`). This bypasses conversion on buffered and UP draws (`d3d9_rtx.cpp:1304,1353`).
2. Leave `rtx.gpuResidentScene=false` at process start. Enabling it excludes D3D9 scene submissions (`rtx_scene_manager.h:129–132`, `.cpp:861–866`). `SceneInstanceAdd` requires it enabled. This switch is independent of [GPU skinning](../rendering/Identity.md#skinning-and-faces).
3. Obtain `remixInitialize` from that same Remix module. Zero the interface, use the matching header, validate results and feature pointers. `src/util/util_remix_api_version.h:41–69` accepts matching minor versions for major zero. The 0.7.0 table has 33 pointers and 0.7.1 has 36. Keep native system D3D9 independent of the SDK.
4. Register the **same** device once. `remixapi_dxvk_RegisterD3D9Device` checks the concrete device and its parent and stores them without changing draw conversion. Keep rendering through D3D9 if the optional API is unavailable. Preserve original effects until the receiver can consume their replacements. Use one host present. SDK `Present` also presents the device.

The ordinary factory also defaults `WithRemixAPI` to false. At this pin the flag changes the default for `d3d9.enumerateByDisplays` in `d3d9_options.cpp:98`. It does not gate registration. SDK factory settings for GUI composition, sRGB output and editor mode at `rtx_remix_api.cpp:2114–2124` are separate. Record adapter, monitor and output behaviour during comparison.

**First comparison** — Capture the same textured mesh through Remix with the SDK disconnected, registered but idle, then registered with one reversible light. Require identical mesh and material lookup, camera and instance count. Exercise buffered and user-memory (UP) submissions. Compare visible light change, duplicate contribution, removal and failure fallback. A successful registration alone proves none of these.

## Device lifetime

- Registration stores a raw device pointer and obtains its parent via `GetDirect3D`. Each registration clears retained light IDs and queues a map clear (`rtx_remix_api.cpp:2146–2182`). Avoid re-registering on a same-device reset. Explicitly remove retained lights before discarding handles. Test reset with a live light and verify no orphan remains.
- **Teardown hazard.** At `:2470–2508`, SDK `Shutdown` releases the registered device and parent repeatedly to zero. The SDK unload helper calls shutdown. Quiesce producers and callbacks, retire work and release child resources first. Coordinate a single final owner so host wrappers neither destroy the registered device early nor release invalid pointers afterward. Verify failed startup, normal exit and recreation separately. Prefer restart for switching modes until live reconnect has been proven.
- Tie callbacks, handles and pending snapshots to a device generation. On a genuinely new device discard stale references and republish all valid state. Test missing or incompatible DLL, missing optional entry, minimized frame and failed recreation.

## What belongs on the API

| Need | First experiment and limit |
| --- | --- |
| Camera | Begin with [D3D transforms](../architecture/Renderer.md#camera-contract). Verify a usable world camera before attributing missing sky or lights to the API. |
| Light | Queue before [injection](../rendering/DrawHandling.md#hud-and-ordering) on the same device timeline. `rtx_remix_api.cpp:1766–1870` supports retained non-dome lights via `SceneLightAdd/Update/Remove`. Compare add, update, omit, remove and reset with per-frame `CreateLight`, `DrawLightInstance` and eventual `DestroyLight`. |
| Sky | Try a textured dome with transform, opacity and blend mode via the per-frame path, or a SKY API mesh. `rtx_context.cpp:698–704,937–946,1165–1204,3135–3156` queues valid layers, clears game matte and probe on the first API layer and discards pending work at frame end. Check visible sky and reflection probe with a valid camera. Opacity alone cannot preserve the cleared game sky. Measure [palette fidelity](../rendering/Effects.md#environment-fog-and-lights) before designing an analytic extension. |
| Water | Evaluate `SetWaterSim`, `AddWaterDisturbance` and `SetCameraMediumMaterial` independently. They do not identify a game's projected surface or supply its masks and UVs. Verify entry, exit and removal with original materials. |
| Pass or part exception | `InstanceInfo.categoryFlags` applies to API instances. The public table has no next-D3D9-draw tag. Configuration updates after injection are unsuitable for per-draw state. First test standard heuristics with negative controls. |

If scoped metadata proves necessary, follow all four `DrawContext` producers in `src/d3d9/d3d9_device.cpp:2616,2670,2732,2808`. Carry device-local data by value, consume it even on early exits, and distinguish pre-filter routing decisions from category assignment after the state reset in `d3d9_rtx.cpp:760–841`. Preserve it through queued submission. Test a rejected draw followed by an unmarked draw with the same texture. Keep the original geometry and image hashes observable.
