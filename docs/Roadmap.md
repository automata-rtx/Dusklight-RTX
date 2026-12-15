# Implementation order

**Current stage — Windows D3D9 and first path-traced title sequence.** See [native and Remix checks](rendering/D3D9.md) and [test setup](testing/Acceptance.md#diagnostics). The [Windows baseline](decisions/WindowsBaseline.md) remains the visual control. Sky and HUD classification, broader gameplay and performance checks are pending.

**Next evidence** — Run the launcher and [control scene](testing/Acceptance.md#first-control-scene) on the original renderer, system DX9 and DX9 with general Remix. Check texture selection and injection order on real game draws. Then verify [SDK registration and shutdown](integration/Runtime.md#hybrid-device-path) on the same device.

The [first identity checks](rendering/Identity.md#regression-evidence) cover the title ride, Ordon and one field view. Verify [one hand replacement and one weighted body section](rendering/Link.md#first-replacement-test). Keep vegetation batched. Retain roads, facial animation and HUD ordering in the test set.

| Step | Deliverable and exit condition |
| --- | --- |
| 1. Trace the baseline | Follow [frame ownership](architecture/Renderer.md), [GX state](rendering/FixedFunction.md) and [pass order](rendering/DrawHandling.md#hud-and-ordering) in a real frame. Record the first lost fact and any difference from the source trace. |
| 2. Bring up native DX9 | Keep the existing renderer selectable. Implement device, presentation, reset, buffers, targets, texture upload, transforms, depth, alpha and basic TEV translation. Render a textured world sample with correct camera motion and draw tracing. |
| 3. Test general Remix immediately | Run that sample through the general DLL. Add repeated scenery, a weighted character with live facial state, road layers and HUD as early test cases. Diagnose hash drift and capture failures before widening coverage or optimising batches. |
| 4. Prove direct integration | Exercise the standard API light and its fallback in the same scene. Confirm frame alignment and no duplicate submission. Record the first missing capability. |
| 5. Expand by category | Complete material handling and effect isolation. Add necessary game extensions one at a time, starting with resolved sky colours and time, then celestial and local lights, weather, fog, water and remaining special effects. Repeat affected checks after each change. |
| 6. Establish the modding baseline | Pass the [acceptance checks](testing/Acceptance.md) with original assets. Archive captures and the compatibility record. Then use disposable replacement tests before production art. |

[Technical index](KnowledgeIndex.md) · [Acceptance checks](testing/Acceptance.md)
