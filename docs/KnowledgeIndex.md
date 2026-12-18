# Technical index

Start with the row for your change. The second column links the design or test. The third identifies the other side of the boundary.

| Task | Read first | Check alongside it |
| --- | --- | --- |
| Prepare a Windows preview | [Deferred public alpha plan](testing/WindowsAlpha.md) | [Workspace and pins](Workspace.md), [renderer checks](testing/Acceptance.md) |
| Run or extend DX9 | [Backend, fixed-function rules and limits](rendering/D3D9.md) | [Automated checks](testing/Acceptance.md#diagnostics), [GX translation](rendering/FixedFunction.md) |
| Setup, pins or upgrades | [Workspace](Workspace.md) | [Windows baseline decision](decisions/WindowsBaseline.md), [general runtime merge checks](https://github.com/automata-rtx/dxvk-remix/blob/codex/remix-general/documentation/GeneralRemix.md#upstream-merge-checklist) |
| Choose a hook or owner | [Project guide](ProjectGuide.md) | [Source map and pitfalls](reference/SourceMap.md) |
| Windows startup, launcher, presentation or camera | [Renderer and frame ownership](architecture/Renderer.md) | [Hybrid device path](integration/Runtime.md#hybrid-device-path), [native mod imports](integration/NativeMods.md#proposed-dx9-capability-handling) |
| GX commands, TEV, texture copies or depth | [Fixed-function translation](rendering/FixedFunction.md) | [Receiver filters](rendering/DrawHandling.md#conversion-and-raster-fallback), [first control scene](testing/Acceptance.md#first-control-scene) |
| Geometry, materials, skinning or faces | [Identity and animation](rendering/Identity.md) | [Planar wall normals](rendering/Identity.md#planar-wall-normals), [Human Link and hand keys](rendering/Link.md), [GX stages](rendering/FixedFunction.md), [export and reimport](rendering/Identity.md#export-and-reimport) |
| Capture and replace a skinned character | [Bulblin rig capture and replacement](rendering/CharacterReplacement.md) | [Source rig](rendering/Identity.md#preserve-the-source-rig), [Link's parts](rendering/Link.md) |
| Roads and terrain | [Draw handling](rendering/DrawHandling.md#hyrule-field-roads) · [Offline material survey](rendering/TerrainSurvey.md) | [Terrain shade and underwater state](rendering/Effects.md#terrain-shade-and-underwater-state) |
| Water | [Water layers and fixed-function translation](rendering/Water.md) | [Underwater state](rendering/Effects.md#terrain-shade-and-underwater-state), [historical water decoder](history/recovery/DusklightSideChannels.md#water-decoding) |
| HUD and targeting | [Raster boundary](rendering/DrawHandling.md#hud-and-ordering) | [Native callback order](integration/NativeMods.md), [capture checks](testing/Acceptance.md) |
| Sun and moon | [Orbit, lighting palettes and Twilight](rendering/CelestialLighting.md) | [Reversible light test](testing/Acceptance.md#reversible-sdk-light) |
| Local lights | [Actor selection, power and verification](rendering/Effects.md#actor-lights) | [Retained SDK spheres](integration/Runtime.md), [Solid emitters](rendering/Effects.md#solid-emitters), [Two-colour particles](rendering/Effects.md#two-colour-particles) |
| Particle colour and trails | [Coverage masks and two-colour effects](rendering/Effects.md#particle-coverage-masks) | [Twilight square motion check](rendering/Twilight.md#floating-squares-and-local-effects) |
| Twilight | [World state, haze, bloom and floating squares](rendering/Twilight.md) | [Sky gains and cloud coverage](rendering/SkyLighting.md#twilight), [room lights and vertex colour](rendering/Twilight.md#live-room-lighting-and-vertex-colour), [boundary film](rendering/Effects.md#twilight-film-in-hyrule-field), [celestial lighting](rendering/CelestialLighting.md) |
| Distance fog | [GX inputs, per-surface Remix fog and draw diagnostics](rendering/Fog.md) | [Twilight reference scenes](rendering/Twilight.md#phase-1-reference-captures) |
| Bloom and post-processing | [GameCube, Classic and Dusk filters, scaling and Remix pass](rendering/Bloom.md) | [Twilight reference scenes](rendering/Twilight.md#phase-1-reference-captures), [HUD boundary](rendering/DrawHandling.md#hud-and-ordering) |
| Sky, weather, fog and shadows | [Sky colors and buffer tests](rendering/Sky.md), [sky lighting and exposure](rendering/SkyLighting.md), [Twilight Film and transparency](rendering/Effects.md#twilight-film-in-hyrule-field), [effect ownership](rendering/Effects.md) | [Historical atmosphere](history/recovery/DusklightAtmosphere.md), [lighting](history/recovery/DusklightLighting.md), [bloom inputs](history/recovery/ToneMappingExposureNotes.md#dusklight-bloom-inputs) |
| API, metadata or controls | [Runtime interface](integration/Runtime.md) | [Mod lifecycle](integration/NativeMods.md), [previous overlay](history/recovery/DusklightOverlay.md), [historical metadata](history/recovery/DusklightSideChannels.md#draw-metadata-and-ordering) |
| Performance or regression | [Four-scene benchmark](testing/Performance.md) · [Acceptance checks](testing/Acceptance.md) | [Visibility control](decisions/WindowsBaseline.md#visibility-control), [clean tests](integration/NativeMods.md#clean-test-runs) |
| Reconstruct missing work | [History and provenance](history/README.md) | [Old DLL audit](history/recovery/DusklightRebase.md), [naming and search](reference/SourceMap.md) |

[Roadmap](Roadmap.md) tracks remaining work. Keep new findings in the closest feature guide. Link from here when a new topic needs its own page.
