# Implementation order

**Current stage — Windows D3D9 with Remix.** Initial [HUD classification](rendering/DrawHandling.md#observed-boundaries), [SDK registration](integration/Runtime.md#hybrid-device-path) and [one reversible light](testing/Acceptance.md#reversible-sdk-light) are tested. The [Windows baseline](decisions/WindowsBaseline.md) remains the visual control.

**Next evidence** — [Sun and moon](rendering/CelestialLighting.md#sunlight-and-moonlight-in-remix) follow the game with the fallback disabled. [Sky controls](rendering/SkyLighting.md#ownership-in-remix) are verified at fixed exposure. Keep the original sky. [Twilight Film](rendering/Effects.md#twilight-film-in-hyrule-field) has a verified exterior fix. Check other story variants and close approaches before expanding the mesh list. Keep scene draws on D3D9. Live targeting, HUD transitions, gameplay and performance checks remain open.

[Twilight](rendering/Twilight.md#live-room-lighting-and-vertex-colour) now uses room lights, camera fill and scoped vertex colour alongside fog, bloom and [independent sky gains](rendering/SkyLighting.md#twilight). Verify the dark distant silhouettes in the Field and Kakariko separately from sky brightness. Check room changes, Senses, the dark ice in Zora's Domain and Palace highlights before further tuning. Authored ambient is deferred.

[Compute skinning](testing/Performance.md#compute-skinning-result) raised the measured Bulblin Camp 33–34 s interval from 53.9 to 84.2 and 84.4 FPS at the same palette width. [Live Bulblin replacement](rendering/CharacterReplacement.md#live-body-replacement) works with a loose USD package and independent poses. Native grouped capture, Toolkit round trips and other rigs remain open.

The [first identity checks](rendering/Identity.md#regression-evidence) cover the title ride, Ordon and one field view. Verify [one hand replacement and one weighted body section](rendering/Link.md#first-replacement-test). Keep vegetation batched. Retain roads, facial animation and HUD ordering in the test set.

| Step | Deliverable and exit condition |
| --- | --- |
| 1. Trace the baseline | Follow [frame ownership](architecture/Renderer.md), [GX state](rendering/FixedFunction.md) and [pass order](rendering/DrawHandling.md#hud-and-ordering) in a real frame. Record the first lost fact and any difference from the source trace. |
| 2. Bring up native DX9 | Keep the existing renderer selectable. Implement device, presentation, reset, buffers, targets, texture upload, transforms, depth, alpha and basic TEV translation. Render a textured world sample with correct camera motion and draw tracing. |
| 3. Test general Remix immediately | Run that sample through the general DLL. Add repeated scenery, a weighted character with live facial state, road layers and HUD as early test cases. Diagnose hash drift and capture failures before widening coverage or optimising batches. |
| 4. Prove direct integration | Exercise the standard API light and its fallback in the same scene. Confirm frame alignment and no duplicate submission. Record the first missing capability. |
| 5. Expand by category | Complete material handling and effect isolation. Verify the game sky path before adding extensions. Check local lights, weather, fog, water and remaining special effects individually. Repeat affected checks after each change. |
| 6. Establish the modding baseline | Pass the [acceptance checks](testing/Acceptance.md) with original assets. Archive captures and the compatibility record. Then use disposable replacement tests before production art. |

[Technical index](KnowledgeIndex.md) · [Acceptance checks](testing/Acceptance.md)
