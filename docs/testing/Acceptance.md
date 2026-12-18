# Acceptance checks

[Feature index](../KnowledgeIndex.md) · [Project guide](../ProjectGuide.md)

Compare the original renderer, native DX9, DX9 with general Remix and, when present, DX9 with the game extension. Use the same save, camera path, clock, weather, resolution and settings. Match composition, intent, alpha and motion while allowing lighting to change. Disable replacement packs and mods for the baseline.

For visual comparison captures, DLAA is permitted for clarity. Keep it identical across the pair. Prefer an isolated profile, preserve its previous settings and restore them after the run even on failure. With the pinned runtime, use DLSS Custom (`rtx.dlssPreset = 2`), DLSS upscaling (`rtx.upscalerType = 1`) and FullResolution (`rtx.qualityDLSS = 5`). Verify the effective settings in the runtime log. The list of available DLSS presets alone does not confirm the active mode. Keep performance comparisons at the requested gameplay settings.

| Test | Evidence required to pass |
| --- | --- |
| Repeated scenery in Ordon and Hyrule Field | Compare stationary, moving camera, culling, room return and two cold launches. Zero unexplained changes per expected mesh variant and zero unintended aliases. Compare captured keys with live lookup. |
| Character close-up and two animated instances | Rigid and weighted parts follow independent poses. Gaze, blinks and expressions survive without mesh churn. Inspect single-frame and animated exports in the modding workflow. Record editable parts and any missing rig data. |
| Roads, foliage, water and shadows | Check Hyrule Field, Faron Woods and a shoreline at multiple angles. Preserve intended layers and cutouts. No duplicate shadows or category leakage. Check [water](../rendering/Water.md#verification) above and below the surface. Preserve independent shores and falls. Keep unsupported framebuffer projections out of the scene. |
| Targeting and transitions | Exercise HUD on/off, menus, letterboxing, cutscenes, fades and target changes. Record the injection draw and surrounding passes. No missing world elements or duplicated UI. |
| Environment and recovery | Compare dawn, noon, dusk, rain, an interior and Twilight. Test camera cuts, scene reload, disabled extensions and device recreation. No stale lights, doubled effects or abrupt unintended palette jumps. |
| Performance | Compare repeated warm runs and cold traversal separately. Record hardware, settings, median and 95th percentile frame time, CPU submission, uploads, skinning, acceleration structure builds/refits, GPU shading, memory and stalls. Set budgets from baseline measurements. Investigate regressions before accepting a new path. |

## Hyrule Field motion check

Use the [four-scene benchmark](Performance.md) for repeatable frame pacing, camera sweeps and player movement. Keep manual flicker diagnosis separate.

The first playtest reported roughly 100 FPS in Hyrule Field with Ultra, DLSS Quality, Ray Reconstruction preset F and frame generation off. This is a user observation without a fixed camera route. Use matching settings for comparisons and record frame times on the same route before drawing performance conclusions.

The reported issue is intermittent lighting flicker on foliage and distant mountain cutouts during motion. Its cause remains unconfirmed. Hold still, pan quickly, stop, then move Link and stop again. Track brightness inside the same visible surfaces, with nearby stable ground as a control. Record changes in shadows, instance visibility, mesh hashes and alpha coverage separately. A shimmering silhouette alone does not reproduce the report.

Check the shape of the blue-to-white sky transition during a separate slow pan with time held fixed.

## First control scene

**Startup control.** If the x64 runtime crashes during presentation setup, repeat with `rtx.dlfg.enable = False` in the test deployment's `rtx.conf`. During the water tests both the general and integration DLLs intermittently faulted at the same offset in `nvoglv64.dll` with frame generation enabled. Record the setting for both sides of any comparison. This workaround does not establish the root cause.

**Proposed, unrun.** Start with the existing Windows renderer. Check a normal launcher session first, then try a repeatable stage entry. In PowerShell set `$dvd` to a validated local image and `$profileDir` to a separate test data directory. Use a clean deployment as described in [mod isolation](../integration/NativeMods.md#clean-test-runs).

```powershell
.\Dusklight.exe --dvd $dvd --user-dir $profileDir --console --develop --stage 'F_SP103,0,0,-1'
```

Dusklight `src/m_Do/m_Do_main.cpp:562–605,632,803–834` and `src/d/d_s_logo.cpp:839–852` support stage entry with blank state when no save is requested. `src/dusk/map_loader_definitions.h:68–93` lists Ordon Village room 0, spawn 0. Room 1 is outside Link's house. Use `F_SP121,0,0,-1` for a Hyrule Field starting point. Confirm actual access, state and a visible road before adopting a checkpoint.

1. Use `pos` and `camera pos` in the game console. Record stage, room, point, layer, player and camera transforms, FOV, time, weather, profile, loaded mods and actual backend. CLI order is stage, room, point, layer. Console `warp` puts point before room (`src/dusk/commands.cpp`). A spawn alone cannot reproduce a view.
2. Hold still, pan, pass an occluder and return. Repeat with interpolation off and on. Save one reference frame plus a short motion sequence. Repeat across a cold restart. Measure performance separately with development diagnostics off.
3. Add `--backend d3d9` to the same command for [system DX9 and general Remix](../rendering/D3D9.md). Verify the actual backend, loaded DLL and [SDK registration](../integration/Runtime.md#hybrid-device-path). Keep launcher, menu and scene results separate.

For an isolated future GX test, combine two textured triangles in separate groups, a copy sampled after its source changes, an occluder and a translucent overlay. Vary submission order, target size and colour mask one at a time. This can localize translation errors before an in-game comparison.

## Reversible SDK light

Use a separate Windows x64 test build with `-DAURORA_REMIX_LIGHT_TEST=ON` and the pinned Remix SDK header. Run with the ordinary [Remix deployment](../rendering/D3D9.md) and original assets. In that deployment only, add the following to the starter `rtx.conf` to isolate the sphere and enable position readback.

```ini
rtx.fallbackLightMode = 0
rtx.autoExposure.enabled = False
rtx.tonemappingMode = 0
rtx.tonemap.tonemappingEnabled = False
rtx.enableRawAovOutputs = True
```

Start windowed at 1280×720 with the prelaunch UI skipped. Use a separate test profile, no save and no movement. From the deployment directory run

```powershell
.\dusklight.exe --backend d3d9 --dvd $dvd --user-dir $profileDir --stage 'F_SP103,0,0,0' --console
```

Require `remix-light-test` and `PASS linear red gain` in the same run. Missing output, an incomplete test or any `FAIL` means the check did not pass. Repeat with a resize between the intensity and position updates. A slow stage load can delay the baseline. The test times out if it cannot find both ground patches. Disable the build option and remove the test settings before normal use or timing runs.

Aurora's `tests/remix_light_test.hpp` measures three settled frames in each phase. It matches ground pixels by raw world position within 28 horizontal units and 15 vertical units of each receiver. It decodes the final SDR red channel with Remix's power 2.2 (`utility/color.slangh`) before averaging. The radius-10 sphere starts 65 units above the left receiver. Updates are 90 frames apart. No image files are written.

| Ordon phase | Left linear red | Right linear red |
| --- | ---: | ---: |
| No light | 0.00000062 | 0.00000061 |
| Add at (−1810, 790, 7715), RGB (1, 0.25, 0.125) | 0.002898 | 0.000031 |
| Raise RGB to (4, 1, 0.5) | 0.011543 | 0.000124 |
| Move to (−1495, 770, 7750) | 0.000118 | 0.014121 |
| Remove | 0.00000091 | 0.00000117 |

Measured gain was 3.984× at 1280×720 and 4.013× with a reset to 1152×648. Require 3.5–4.5× gain, at least 4× contrast on the illuminated side and both unlit windows below 1% of the dim left reading. This tests placement relative to known receivers and relative output. Absolute photometric calibration and game-authored lighting remain open.

**Negative control.** Changing only `rtx.fallbackLightMode` back to 1 must invalidate the dark-baseline test. The distant light returned after removal. Left and right readings went from 0.2457 and 0.3046 before the test to 0.2441 and 0.3039 afterward. The apparent gain with this changing background is meaningless.

## Identity regression

For [architectural normals](../rendering/Identity.md#planar-wall-normals), compare separate launches of Kakariko `R_SP109,2,1,0` with `--cvar remix.architecturalNormals=false` and `--cvar remix.architecturalNormals=true`. Keep the torch camera and exposure fixed, then repeat with the rounded woodwork in view. Expect wider light on the flat wall and unchanged mesh and replacement keys in both views. Check the woodwork normals separately with debug view 24. Matching hashes alone cannot detect lost smoothing.

Use [check_identity.py](../../scripts/check_identity.py) with 64-bit Python 3.10+ and a separate local test deployment. In its `rtx.conf`, retain the [project settings](../../config/rtx.conf) and add `rtx.visibleSetDump.maxInstances = 0`. The normal 512-entry cap truncates Ordon. Set `$env:RTX_VISIBLE_SET_DUMP_ENABLE = '1'` in the shell launching the game. Use a repeatable stage and no replacements. The ordinary general runtime supports these snapshots.

From the umbrella root, set `$game` to the absolute game directory and `$gamePid` to that run's process ID. Collect once in a new directory, then relaunch at the same checkpoint and repeat with the second directory and new process ID. The exporter overwrites its JSON file. Use one collector per process.

```powershell
$source = Join-Path $game 'rtx-remix/logs/remix-visible-set.json'
python scripts/check_identity.py capture $gamePid $source local/ordon-a --count 24
# After relaunch, update $gamePid.
python scripts/check_identity.py capture $gamePid $source local/ordon-b --count 24
python scripts/check_identity.py check local/ordon-a local/ordon-b
```

The collector requests full detail by ID with no image flags. The checker rejects truncated and repeated frames. For each current game instance it matches vertex count, index count, index hash and UV hash. To test mesh keys it also holds the albedo hash fixed. To test albedo it holds the geometry component (`meshHash ^ materialHash` on this runtime) fixed. It excludes signatures duplicated in any sample or present in fewer than 70% of frames. Inspect the [limits and findings](../rendering/Identity.md#regression-evidence) before interpreting a low change count.

Use `--start` and `--end` to restrict frame IDs. For the measured Ordon window around frames 155–340, try `--min-shared 300 --max-mesh-changes 7 --max-albedo-changes 4`. Check the seven against the expected vegetation, cloud and particle draws. Inspect albedo changes for deliberate animation such as blinks. Calibrate thresholds on repeated controls for other windows. Each configured limit also requires matching keys across restarts for signatures stable within every run. Exit 1 indicates a threshold failure, 2 invalid input or insufficient coverage. The separate per-draw diagnostic build below explains which draws were submitted and classified.

## Diagnostics

After validating a window with the runtime checker below, run `python scripts/check_hud.py local/draws.jsonl` from the umbrella root. The report flags [ordering and classification](../rendering/DrawHandling.md#observed-boundaries) for review. It checks converted draws against the project config even when testing an older deployment. A bound texture can be unused. For an entirely raster menu, require `ui_trigger` instead of `converted` in the runtime checker. A draw-zero trigger and depth-tested item preview are expected there. The review fields are informational.

Use the [pinned runtime diagnostic build and checker](https://github.com/automata-rtx/dxvk-remix/blob/908dadfb3138969ac80045d993e00d2afc0f8368/documentation/DrawDiagnostics.md) for a short window after stage entry. Record the DLL revision. Test visible world geometry with `--require converted`. Investigate `missing_texture_hash`, `vertex_buffer_range` and the first `ui_trigger`. A world draw after early injection can be lost even when its DX9 raster image looks correct. Compare bound stages to selected material slots. Conversion records a front-end decision. Inspect a scene capture for actual mesh keys and replacements.

Run the checker after a clean process exit. Choose the window using the observed scene state. Loading duration can change frame numbers. Match stable parts and their materials across windows. Allow idle animation, weather, haze and particles to vary where expected. Avoid fixed whole-frame draw totals and pixel equality. Keep timing runs on the ordinary build.

Save a bounded trace with revisions and effective options. Correlate simulation tick → presentation and view → pass and target → source part and instance → FIFO range → D3D9 call → Remix decision and capture. Include matrix palette, component hashes, selected textures and revisions, material key, category, injection point and reason. Count unsupported states and retain the first example. Compare traces at the first mismatch. Profile with verbose logging off.

**After the original-asset baseline** — Use isolated, reversible test overrides in Remix tools for one rigid part, one animated character and one road or material. Confirm intended scope, continued animation, reload stability and clean removal without game-format edits. Record any unsupported workflow before promising replacement support.

See [mod isolation](../integration/NativeMods.md#clean-test-runs) and compare both states of [Increased Draw Distance](../decisions/WindowsBaseline.md#visibility-control). Record separate results. A clean checkout or a successful build is only a setup result.
