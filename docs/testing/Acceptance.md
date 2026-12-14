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

## First control scene

**Proposed, unrun.** Start with the existing Windows renderer. Check a normal launcher session first, then try a repeatable stage entry. In PowerShell set `$dvd` to a validated local image and `$profileDir` to a separate test data directory. Use a clean deployment as described in [mod isolation](../integration/NativeMods.md#clean-test-runs).

```powershell
.\Dusklight.exe --dvd $dvd --user-dir $profileDir --console --develop --stage 'F_SP103,0,0,-1'
```

Dusklight `src/m_Do/m_Do_main.cpp:562–605,632,803–834` and `src/d/d_s_logo.cpp:839–852` support stage entry with blank state when no save is requested. `src/dusk/map_loader_definitions.h:68–93` lists Ordon Village room 0, spawn 0. Room 1 is outside Link's house. Use `F_SP121,0,0,-1` for a Hyrule Field starting point. Confirm actual access, state and a visible road before adopting a checkpoint.

1. Use `pos` and `camera pos` in the game console. Record stage, room, point, layer, player and camera transforms, FOV, time, weather, profile, loaded mods and actual backend. CLI order is stage, room, point, layer. Console `warp` puts point before room (`src/dusk/commands.cpp`). A spawn alone cannot reproduce a view.
2. Hold still, pan, pass an occluder and return. Repeat with interpolation off and on. Save one reference frame plus a short motion sequence. Repeat across a cold restart. Measure performance separately with development diagnostics off.
3. When available, compare native DX9 then [Remix with registration off and on](../integration/Runtime.md#hybrid-device-path). No DX9 flag exists at the reviewed game pin. Keep launcher, menu and scene results separate.

For an isolated future GX test, combine two textured triangles in separate groups, a copy sampled after its source changes, an occluder and a translucent overlay. Vary submission order, target size and colour mask one at a time. This can localize translation errors before an in-game comparison.

## Diagnostics

Save a bounded trace with revisions and effective options. Correlate simulation tick → presentation and view → pass and target → source part and instance → FIFO range → D3D9 call → Remix decision and capture. Include matrix palette, component hashes, selected textures and revisions, material key, category, injection point and reason. Count unsupported states and retain the first example. Compare traces at the first mismatch. Profile with verbose logging off.

**After the original-asset baseline** — Use isolated, reversible test overrides in Remix tools for one rigid part, one animated character and one road or material. Confirm intended scope, continued animation, reload stability and clean removal without game-format edits. Record any unsupported workflow before promising replacement support.

See [mod isolation](../integration/NativeMods.md#clean-test-runs) and compare both states of [Increased Draw Distance](../decisions/WindowsBaseline.md#visibility-control). Record separate results. A clean checkout or a successful build is only a setup result.
