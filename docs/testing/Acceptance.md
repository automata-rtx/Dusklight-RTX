# Acceptance checks

[Feature index](../KnowledgeIndex.md) · [Project guide](../ProjectGuide.md)

Compare the original renderer, native DX9, DX9 with general Remix and, when present, DX9 with the game extension. Use the same save, camera path, clock, weather, resolution and settings. Match composition, intent, alpha and motion while allowing lighting to change. Disable replacement packs and mods for the baseline.

| Test | Evidence required to pass |
| --- | --- |
| Repeated scenery in Ordon and Hyrule Field | Compare stationary, moving camera, culling, room return and two cold launches. Zero unexplained changes per expected mesh variant and zero unintended aliases. Compare captured keys with live lookup. |
| Character close-up and two animated instances | Rigid and weighted parts follow independent poses. Gaze, blinks and expressions survive without mesh churn. Inspect single-frame and animated exports in the modding workflow. Record editable parts and any missing rig data. |
| Roads, foliage, water and shadows | Check Hyrule Field, Faron Woods and a shoreline at multiple angles. Preserve intended layers and cutouts. No duplicate shadows, lost water projection or category leakage. |
| Targeting and transitions | Exercise HUD on/off, menus, letterboxing, cutscenes, fades and target changes. Record the injection draw and surrounding passes. No missing world elements or duplicated UI. |
| Environment and recovery | Compare dawn, noon, dusk, rain, an interior and Twilight. Test camera cuts, scene reload, disabled extensions and device recreation. No stale lights, doubled effects or abrupt unintended palette jumps. |
| Performance | Compare repeated warm runs and cold traversal separately. Record hardware, settings, median and 95th percentile frame time, CPU submission, uploads, skinning, acceleration structure builds/refits, GPU shading, memory and stalls. Set budgets from baseline measurements. Investigate regressions before accepting a new path. |

**Diagnostics** — Save a bounded trace with revisions, effective hash rules, frame, pass, source part, instance, matrix palette, component hashes, selected textures, material key, category, destination and reason. Count unsupported states and retain the first example. Compare traces at the first mismatch. Profile with verbose logging off.

**After the original-asset baseline** — Use isolated, reversible test overrides in Remix tools for one rigid part, one animated character and one road or material. Confirm intended scope, continued animation, reload stability and clean removal without game-format edits. Record any unsupported workflow before promising replacement support.

See [mod isolation](../integration/NativeMods.md#clean-test-runs) and compare both states of [Increased Draw Distance](../decisions/WindowsBaseline.md#visibility-control). Record separate results. A clean checkout or a successful build is only a setup result.
