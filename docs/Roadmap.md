# Implementation order

**Current stage — source investigation.** The Windows checkout and [baseline](decisions/WindowsBaseline.md) are established. The DX9 backend and game integration are still to be built. Start with a frame trace and a reproducible control scene.

The old implementation reportedly had widespread mesh hash churn. Use roads, facial animation and HUD ordering as early tests. Verify behaviour with captures from the rebuilt renderer.

| Step | Deliverable and exit condition |
| --- | --- |
| 1. Trace the baseline | Map renderer selection, device ownership, GX state and original game passes. Record reproducible views, performance and the first point each required fact disappears. Resolve the SDK device path before freezing the backend interface. |
| 2. Bring up native DX9 | Keep the existing renderer selectable. Implement device, presentation, reset, buffers, targets, texture upload, transforms, depth, alpha and basic TEV translation. Render a textured world sample with correct camera motion and draw tracing. |
| 3. Test general Remix immediately | Run that sample through the general DLL. Add repeated scenery, a weighted character with live facial state, road layers and HUD as early test cases. Diagnose hash drift and capture failures before widening coverage or optimising batches. |
| 4. Prove direct integration | Exercise the standard API light and its fallback in the same scene. Confirm frame alignment and no duplicate submission. Record the first missing capability. |
| 5. Expand by category | Complete material handling and effect isolation. Add necessary game extensions one at a time, starting with resolved sky colours and time, then celestial and local lights, weather, fog, water and remaining special effects. Repeat affected checks after each change. |
| 6. Establish the modding baseline | Pass the checks below with original assets. Archive captures and the compatibility record. Then use disposable replacement tests before production art. |

[Technical index](KnowledgeIndex.md) · [Acceptance checks](testing/Acceptance.md)
