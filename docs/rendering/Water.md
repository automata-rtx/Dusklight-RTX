# Water layers and fixed-function translation

Native DX9 keeps the independent colour, shimmer and additive passes. The Dusklight runtime combines overlapping passes into one traced water surface while retaining distinct waterfalls, shores and flows. Both paths keep the game's geometry and moving texture matrices. See [runtime integration](#one-traced-surface) and [verification](#verification).

## What reaches DX9

The baseline survey used Dusklight `998773e2b0` and Aurora `bb35218`. Temporary J3D labels followed the GX FIFO into `decode_d3d9_draw`. These are submitted draws in the starting view. Use the visible set to check which ones actually contributed pixels.

| Stage argument | Observed layers | Regression to catch |
| --- | --- | --- |
| `F_SP103,0,0,0` Ordon Village | MA09 shimmer, MA03 additive, MA02 distortion, MA00/01 `Mizusoko` bottom | Black banks, white seams, lost bottom detail |
| `F_SP115,0,0,0` Lake Hylia | Two MA06 murk draws, two textured MA09 draws, MA03 and MA02 | Same material across multiple meshes. Different MA03 equation from Ordon |
| `F_SP127,0,0,0` Fishing Pond | Three-stage MA06, MA09, MA03 `TakiKasan`, MA02 | Dense water, waterfall detail and a much larger projected quad |
| `F_SP126,0,0,0` Upper Zora's River | Two-stage MA06, **untextured** MA09 `jyozan`, MA03, MA02 | A rule requiring a ripple texture misses this multiply layer |
| `F_SP121,0,0,0` Hyrule Field, Eldin cleared | MA09 with 128×128 `I_Water_mip4`, MA02 | Different mask size and no MA06 in this sample |

**Geometry.** In Ordon, the pond and the lake, the sampled MA09 draws retained their position/index and base UV fingerprints while multiple texture matrices changed. In the pond, MA06 and MA09 each had 637 vertices, the same base UV fingerprint and slightly different positions. MA02 had four vertices and 2.36 times the MA09 triangle area in model space. In Ordon the MA02 and MA09 areas were nearly equal. Area alone cannot establish coverage. Check alignment in world space before combining layers. These local fingerprints establish input stability only. Verify Remix hashes separately.

## How the game builds the layers

The pinned decomp and Dusklight both use `src/d/d_kankyo.cpp::dKy_bg_MAxx_proc`. With a player present, it reads material names at byte offset 3. In `src/d/actor/d_a_bg.cpp` the room code processes materials before model entry and restores the background list afterwards. List choices can affect the whole model. Use the GX equation, blend, coordinates and copy provenance to identify translations. Names help diagnose ambiguous cases.

### MA06 — water colour and depth appearance

`dKy_murky_set` starts with background palette 1 RGB, palette 2 alpha in C1 and palette 1 alpha in K3. Overrides, sun visibility and lens distance can change opacity. The Diababa room has additional logic. Read the final registers. Avoid hardcoding a water colour or inferring physical depth from the mask.

In the traced `Nigori` materials the I4 sample *t* controls opacity. With the observed black K0 RGB and C0 RGB, colour reduces to raster RGB × C1 RGB. Let *a* be raster alpha and `sat` clamp to [0,1]. Ignoring byte rounding, the observed TEV chains give

| Variant | Final opacity |
| --- | --- |
| Lake and river, two stages | `K3.a × sat(C1.a + a × (1 − t))` |
| Pond, three stages | `K3.a × sat(a × C1.a + a × (1 − t))` |

The pond supplied C1 RGBA (125, 137, 112, 160) and K3 alpha 180 in one sample. Aurora matches the observed chains in `lib/gx/d3d9_decode.cpp`. In `lib/d3d9/device.cpp::set_water` the first stage multiplies raster RGB by C1 RGB and raster alpha by the **complement** of the mask. The second adds C1.a or uses multiply-add for the vertex-weighted variant. The third applies K3.a after saturation. Changing the order or directly multiplying by intensity reverses or flattens the opacity gradient.

### Twilight water

The Twilight lake is a different asset. On GZ2E01 r0, F_SP115 room 0 uses `ACTe` → `@bg001f` for the drained lake and `ACT0` → `@bg0020` for the full lake. Both have MA06 and MA09. Only the latter has the MA03 glint on this model. The engine already selects the mesh. [dKy_murky_set](../../projects/dusklight/src/d/d_kankyo.cpp) supplies the live palette. Twilight at the [reference camera](Twilight.md#phase-1-reference-captures) sent C1 (255, 155, 108, 20), K3 alpha 189 and linear fog (196, 110, 41) over 6,000–60,000. The noon control sent (159, 200, 197, 0), 255 and (186, 193, 192) over −10,000–110,000. These are observations, not lookup keys.

* [J3DPacket](../../projects/dusklight/libs/JSystem/src/J3DGraphBase/J3DPacket.cpp) marks murk in the active dark world. [Aurora](../../projects/dusklight/extern/aurora/lib/gx/command_processor.cpp) checks the decoded two-stage TEV recipe and a positively biased I4 mask with uniform, progressively darker mips. The lake's 32×32 mask contains 255, 204 and 136. The base level alone suggests almost no opacity.
* The merged draw retains MA09 UVs. [WaterSurface](../../projects/dusklight/extern/aurora/lib/d3d9/water.hpp) approximates MA06 using full vertex alpha and the far mip. At density 25% the calculated 103/255 coverage is scaled to 82/255 to preserve some reflection and account for thinner shores. Below 25% it fades toward clear. This calibration does not recover the original per-pixel LOD or bank gradient. Unrelated masks, ordinary daylight and unmatched shimmer have no display tint.
* At any time of day the combined draw takes [GX fog](Fog.md) from MA06. The white MA09 multiplier must never supply the atmosphere. The fixed-function stages ignore the display tint carried in `D3DRS_TEXTUREFACTOR`. Remix tags the internal fog mode's high bit on explicit water submissions. The [first-hit shader](../../projects/dxvk-remix/src/dxvk/shaders/rtx/algorithm/geometry_resolver.slangh) accepts a translucent hit only with that marker and composites the tint under the fog using the existing temporal mask. Disabling GX fog also disables this display tint. Reflection rays and medium scattering remain unchanged.

**Lake Hylia retest.** At 1280×720, tick 300, DLAA for Remix, the water patch at (900, 370), 170×26 sampled every other pixel, averaged the following display RGB values. The original test forced K3 alpha to zero only in a local diagnostic build.

| Renderer | Control | With MA06 |
| --- | --- | --- |
| Original | (59, 48, 34) with MA06 transparent | (159, 110, 69) |
| Remix | (22, 24, 19) before water fog, (45, 39, 29) with water fog alone | (149, 106, 66) with fog and calibrated tint |

Full endpoint coverage gave (190, 130, 77). The calibrated result retained the previous cliff and foreground patch averages. The noon control used layer 0, environment 0, Twilight off and celestial lighting on. Its display tint was zero. Atmospheric fog raised the mean of the lower-right lake patch (650, 480, 520×190) from (79, 87, 92) to (89, 97, 101). Check close shorelines, moving views and other stages before extending the tint rule.

### MA09 — shimmer

The textured variant multiplies the existing scene colour. Two direct samples of the same intensity texture move independently on UV0. Another sample perturbs the lookups. A red-channel comparison chooses K1 or white. The first threshold includes raster colour and a constant. With valid fog data the game sets K1 RGB to `245 − shine × (45,45,35)`, observed as (200, 200, 210). A room part containing MA09 sets its BTK texture animation speed to `0.1 + 0.9 × shine`.

DX9 approximates the comparison over four stages with a smooth transition between K1 and white, using both scrolling samples. Black bank vertices influence the threshold without turning the multiplier black. The untextured river path uses K1 plus inverted raster alpha. Neither path reproduces per-pixel indirect offsets.

### MA03 — additive detail

The sampled layers blend source alpha against one. Both texture samples participate in alpha. Ordon uses raster alpha in RGB and indirect offsets. The lake uses scaled texture × raster RGB and a later colour scale. The pond and river use raster RGB. The game can supply C1 from background palette 2. Do not force the Ordon recipe onto waterfalls.

DX9 combines both masks with their own transforms. The Ordon and lake chains add a bias (7/8 or 6/8) to the mask product times raster alpha with clamping disabled. Aurora's original `lib/gx/shader.cpp` wraps the result in byte space. Saturating it would create a bright sheet. With six blend stages and TEMP, DX9 softens that discontinuity over 1/16. Error can be large right at the wrap. Otherwise it keeps the product alone.

### MA02 — distortion of the existing scene

`src/d/d_resorce.cpp::setIndirectTex` replaces `fbtex_dummy` with the framebuffer texture. MA02 sets a camera projection and requests the list spelled `setListInvisisble`. In `src/m_Do/m_Do_graphic.cpp`, check `drawDepth2`, `retry_captue_frame` and the invisible lists on both sides of the blur branch. MA10 also sets a projection with different coefficients. Projection alone does not establish water.

All five samples selected a 304×224 copy on map 0 and an animated 32×32 I4 `M_WaterIndirect_Fix` on indirect map 1. Aurora's `lib/d3d9/texture.cpp::bind_stage` rejects the copy and `lib/gx/command_processor.cpp::record_d3d9` skips that draw. Retain this guard. Binding the distortion mask as diffuse colour would expose the projection mesh. A raster experiment with `D3DTOP_BUMPENVMAP` would still require a valid ordered copy and offset encoding. It would add little to the Remix input.

## One traced surface

When updating the pins, check the [J3D shape markers](https://github.com/automata-rtx/dusklight/blob/696f8de194531a3bdd4cdc8550b6178ae21aa75b/libs/JSystem/src/J3DGraphBase/J3DPacket.cpp), [Aurora submission](https://github.com/automata-rtx/aurora/blob/65a492f11b53e2460b4c39a5e0b4fb2ae391bdc1/lib/d3d9/device.cpp) and [runtime receiver](https://github.com/automata-rtx/dxvk-remix/blob/ce4345c3f4d26c3dc393b986fcb4e239222ee9df/src/dxvk/rtx_render/rtx_scene_manager.cpp) together. The general Remix branch lacks the water export. Use the runtime pinned by the umbrella to test ripples.

- **Group.** Dusklight's `J3DPacket.cpp` brackets matching normal and fast shape draws with a GX FIFO marker. The model address is an opaque token for grouping within this frame only. Never use it for replacement identity. Aurora's `lib/d3d9/water.hpp` pairs the named roles with decoded GX state after texture binding. This assumes the known roles on one model belong together. Check coverage again for new models.
- **Choose.** Prefer textured MA09. If an MA06 Nigori companion exists, take its palette and omit its duplicate mesh. For the untextured river multiply, use the textured MA06 instead. With a companion, omit the matched WaterKasan glint and Lakebed nami waves. Preserve the scaled lake variant that extends past the surface, TakiKasan falls, mizugiwa shore and independent flows. Never classify by texture alone.
- **Submit.** Aurora prefers the x64 export `HRESULT WINAPI DusklightWaterV3(IDirect3DDevice9*, DWORD argb, DWORD opacity, DWORD densityPercent, DWORD scattering)`. V2 omits scattering, V1 also omits density and defaults to 100%. Both legacy paths disable scattering. Without any export the fixed-function passes remain. The extension keeps the original indexed draw and slot 0 for replacement lookup. It saves and restores the D3D9 material around the draw. In `rtx_scene_manager.cpp`, Emissive.a = −0x445701 identifies the snapshot, Diffuse carries normalized C1 ARGB, Ambient.a carries normalized K3 alpha and Ambient.r holds the density scale. Ambient.g carries the scattering toggle (0 or 1). Missing murk defaults to 0x00abdce4 and 128. Density, scattering and palette changes invalidate material reuse. Explicit replacements and portals retain priority.
- **Shade.** The runtime assigns a translucent material with IOR 1.333. Tint = `0.1 + 0.88 × C1.rgb`, attenuation distance in game units = `100 / (0.15 + K3.a × (0.5 + 0.5 × C1.a))`. These are artistic approximations. They do not reconstruct the original depth mask or simulate an underwater volume.
- **Ripple.** I4 replicates intensity across RGBA. It carries no independent normal components. Aurora caches one linear octahedral normal map in slot 1. Converted mode samples it twice. Procedural mode uses simulated wind detail on horizontal animated water. A murk-only surface remains smooth.

### Ripple direction

The original MA09 mask controls shimmer. For the City entrance (`cc_MA09_SuiroWater_v`), 31,203 of 65,536 base texels in `M_Water_mip4_060314b` are pure white on GZ2E01 revision 0. Use dark strokes as crests (`1 − intensity`). Inverting the old convention alone reversed the highlights but retained long glossy streaks.

For masks at least 8×8, mix the broad height (0.56) with a finer offset copy (0.22) before smoothing and the wrapping Sobel gradient. On square masks the integer transform `(2u + v, 2v − u)` rotates the detail by about 27° and repeats it √5 times as fast without a seam. Rectangular masks use 2× tiling. The lower broad weight compensates for blending two moving normals. These weights are artistic choices.

Aurora computes `(-dH/dU, -dH/dV, 1)` before packing. In Remix, `surface_interaction.slangh` passes transformed UVs to `genTangSpace`, which corrects bitangent handedness. The translucent shader calls `unsignedOctahedralToHemisphereDirection` in `packing.slangh`. RG encodes the sum and difference of the slopes after L1 projection. To reverse relief, negate **both** slopes before packing. Flipping just the packed green channel swaps the decoded axes.

### Two moving samples

In the Dusklight runtime, `SceneManager::submitDrawState` sets the surface's `isAnimatedWater` bit only for the generated translucent material with a normal. Explicit material, portal and mesh replacements retain their own handling. Avoid tagging the shared mask texture globally. The translucent shader blends two samples using reoriented normal mapping. No new geometry, per-frame image synthesis or additional normal texture is needed.

The City entrance and Fishing Pond had MA09 transforms approximately 170° apart. [The project configuration](../../config/rtx.conf) leaves the game's first scroll intact (zero extra primary motion) and adds (−0.072, −0.060) UV units per second to the second sample. This approximates the opposing motion. Remix uses its own clock and the same basis for both samples, so the second pass can drift during pauses or game speed changes. The velocity options affect other surfaces using Remix animated water too. Check `rtx.translucentMaterial.animatedWaterEnable` (default on) if the second sample disappears. The optional `rtx.waterSim` is separate and can override normals.

For regression checks, compare the City entrance and `F_SP127,0,0,0` starting view at noon and 25% density. Check the bright reflection to the right of the player in the City pool and the distant cliff reflections at the pond. Expect differences in ripple phase across launches.

## Tuning in Dusklight

Use **F1 → Remix → Water** in DX9. The centered window uses Dusklight's graphics tuner. Open a row to preview changes with the arrows or reset that setting. Returning saves the profile. **Reset Water to Defaults** resets and saves all eight water settings, including the inactive source. Existing saved choices take precedence over defaults. Native DX9 can store the values, but the effect requires the Dusklight Remix water material. Smooth river surfaces without a ripple mask stay smooth.

| Control | Profile key | Default | Range | Effect |
| --- | --- | --- | --- | --- |
| Ripple Source | `remix.proceduralWater` | Procedural | Converted / Procedural | Left and right switch live. Requires V2 or later and a registered SDK with configuration support. |
| Water Density | `remix.waterDensity` | 25% | 0–300% | V2 or later. At the default, the same tint takes four times the baseline distance (100%). Zero uses unit transmittance and preserves reflection and refraction. Reset the row to apply the default to an existing saved override. |
| Water Scattering | `remix.waterScattering` | On | Off / On | V3. Adds distance-dependent palette haze through the surface for either source. Zero density disables it. |
| Wave Style | `remix.tunedWaves` | Tuned | Stock / Tuned | Procedural only. Stock restores 36 cm, 0.77 s, slope 0.035 and spread 0.40. Tuned uses adjustable wavelength, slope 0.050 and spread 0.65. |
| Wavelength | `remix.waveLengthCm` | 68 cm | 10–200 cm | Tuned only. Period in seconds is 0.77 × √(cm / 36), rounded to hundredths. The saved length survives switching modes. |
| Ripple Strength | `remix.rippleStrength` | 100% | 0–300% | Scales the 0.35 Sobel strength for both converted layers. At zero, Converted omits the map. Procedural retains a flat map to mark eligible surfaces. |
| Ripple Size | `remix.rippleSize` | 100% | 25–400% | Changes spacing using the UV scale and rotation basis. Leaves the scrolling offset and projection row intact. |
| Ripple Smoothing | `remix.rippleSmoothing` | 0% | 0–100% | Blends the height mask toward a wrapping five-tap binomial blur along each axis before computing slopes. |

Density and scattering apply to both modes. Strength, size and smoothing tune the converted pattern and survive source changes. Aurora rebuilds the cached normal on demand when the input texture, strength or smoothing changes. Size changes the submitted texture transform, which can affect replacements that inherit it. Check the primary texture and mesh hashes for stability. Derived normal and instance material hashes can change during tuning.

Aurora sets `rtx.waterSim.enable` through the SDK at startup and when changing sources. Procedural also enables `rtx.waterSim.detail`. These are runtime-wide settings for animated water. The starter disables silhouette rays and sets parallax steps to zero to match the wind-only preview. `RtxWaterSim::prepareSceneData` can start detail one frame after activation. Switching off releases simulation resources. No performance measurements yet.

## Verification

Compare 100%, 50% and 0% looking down at the same bottom from above. A reflection at grazing angles can still hide the bottom at 0%. Check both smooth and rippled surfaces. A persistent opaque sheet warrants checking the layers and material override before changing the density further.

The City in the Sky entrance (`D_MN07`, room 0) uses lowercase `MA06_nigoriWater_v_x`. Its 36 triangles sit four units below the 36-triangle MA09 surface. Faron Woods (`F_SP108`, room 1) uses `MA06_water_v_x` and a 333-triangle MA09 surface with matching bounds. Both pairs use the same stored TEV operations as Lake Hylia. Earlier name matching missed those MA06 draws. The live City trace showed one skipped murk pass and one translucent rippled surface. The separate City glass and Faron room 1 still need checks.

**City entrance regression.** At noon, use eye (−300, 570, 6800), target (0, −260, 5570) and 53° vertical FOV. At 25% density, adding `0x747dea340f9b6a99` to `rtx.particleTextures` removed rectangular cuts in the pool. All 44 matching wind quads gained the particle category in the comparison. This tag applies wherever the texture appears. Check for shared use if other effects change.

With the tag active, separate launches at 0%, 25%, 50%, 100% and 300% confirmed the floor was clearest at 0%, still easy to see at 25%, dimmer at 50% and largely hidden by 100%. The change to 300% was most visible on the shallow steps. Reflections persisted at 0%. This tests profile values loaded at startup.

**Live switch.** An instrumented City entrance run opened the Ripple Source tuner and drove its right, left and right commands at frames 280, 380 and 480. Backbuffer samples over the same reflection changed with each switch. The runtime created the simulation twice. Returning saved Procedural and a restart restored it. Repeating with converted strength zero alternated between smooth water and wind waves. This exercised the tuner directly, bypassing menu navigation.

Run with the [visible set](../testing/Acceptance.md) and no replacements. Compare the mesh, base UV, index and material hashes over two launches at the same clock and camera. Check drawn pixels separately from submitted instances. The integration DLL logs `Dusklight water: translucent surface` with or without a ripple map on first use of each path.

| Controlled check | Observed result |
| --- | --- |
| Outdoor stages above | Six translucent surfaces with repeatable identities. Ordon 614 vertices, pond 637, river 383, Field 451, lake 55 and 1080. The smaller lake patch was outside the view. |
| Ordon bank | The separate 308-vertex glint had hidden almost all of the surface. Removing it raised visible surface coverage from 4 to 229,098 pixels in the 1280×720 test view. |
| Ordon camera Y 150 → −50 → 150 across water Y 50 | MA01 bottom depth writes switched off → on → off. Keep [underwater state](Effects.md#terrain-shade-and-underwater-state) separate. Check clipping near the bank. |
| Pond from dock | Both the translucent pond and 936-vertex waterfall contributed pixels. The latter stayed a separate ordinary material. |
| Lakebed `D_MN01,3,0,0` | A test-only switch and event triggered `d_a_obj_lv3Water2.cpp`. The 104-vertex surface followed Y translations 0 → 374.2 → 600, with separate 202-vertex shore. This checks movement only. |

The camera, clock and event overrides were test-only. Still check lowering, other producers such as `d_a_obj_lv3Water.cpp` and `d_a_obj_groundwater.cpp`, and underwater appearance during normal play.

## Water appearance

### Breaking up reflections

Keep IOR at 1.333. Remix's global IOR scale affects other translucent materials too. At the City entrance, reducing that scale to 0.90 exposed more floor but left sharp reflections.

Aurora submits `rtx.waterSim.waveSlope`, `waveSpread`, `wavePeakLengthMeters` and `wavePeriodSeconds` through the same SDK interface when enabling Procedural or adjusting its controls. F1 takes precedence over startup config values. A changed spectrum incurs a rebuild, so compare settled frames.

At the same slope and spread, 0.68 m / 1.06 s broke up the reflected stairs and sky farther across the City pool than 0.36 m / 0.77 s. The paired periods keep wavelength divided by period squared nearly constant. `rtx_water_sim.cpp` splits the spectrum at 0.48 m and normalizes the slopes across both grids. `waterSimEvalDetail` fades the short grid over a projected footprint of 4–16 world units. Both presets use the same wave dispatches. The reflection is still sharp locally. Check motion and grazing views before changing defaults.

### Scattering seen through the surface

Use **Water Scattering** with the V3 runtime. The first eligible draw logs `Dusklight water: transmission scattering`. This applies to generated water with positive density, independently of the ripple source. Authored replacements take precedence. Keep explicit water identity separate from the animated normal flag so smooth water can participate.

- `rtx_scene_manager.cpp` sets a scene-linear strength of 0.012. `rtx_materials.h` accounts for it in both caches. CPU packing and shader `surface_material.h` agree on half-word 18 of the 64-byte translucent material. Rebuild runtime and shaders together.
- In `algorithm/geometry_resolver.slangh`, the full transmission PSR path adds `incoming throughput × (1 − T) × 0.012 × tint²` before multiplying throughput by the existing segment transmittance T. On misses it uses the same infinite-distance T as absorption. The tint comes from the water material, including the game palette where supplied. This uniform source has no knowledge of nearby shadows or actual incident lighting. It adds no light samples, texture fetches, passes or traced rays.
- City entrance check at noon, frame 360, 1280×720, eye (−300, 570, 6800), look-at (0, −260, 5570), FOV 53°, density 25%. With the long waves above, the foreground tile region (x 350–919, y 460–639) averaged approximately RGB (20, 40, 81) off and (32, 52, 90) on. A strength of 0.12 washed the same region out to (88, 103, 121). These are display values. Confirm the G-buffer pass ran before using a capture from a cold shader cache.

The converted ripple control gave the same approximate tile averages at 25%. At density zero both procedural runs averaged (50, 86, 151) with no experimental log entry. The V3 build compiled and validated 317 G-buffer SPIR-V variants. Game runs used Ray Query (CS). Ray-pipeline execution, night scenes, smooth water and authored replacements still need checks.

**Lake Hylia.** Compare `F_SP115,0,0,0` at noon, eye (−99300, −17970, 47500), target (−96000, −18900, 44400), vertical FOV 53°, frame 360, 1280×720 DLAA and density 25%. Stock with scattering off → Tuned 68 cm with scattering off → Tuned 68 cm with scattering on. The bright reflection breaks into larger ripples and the deeper water takes on the green palette. Small floating squares vary between runs. The instrumented menu check changed wavelength to 125 cm (1.43 s), switched to Converted, altered density and ripple size, then activated the reset button and verified all eight saved defaults.

### Camera immersion is separate

No camera binding is active. `d_camera.cpp` compares the water height at the eye with the eye’s Y coordinate. Link can swim with the camera still in air. Only a submerged eye needs the starting medium for the path from the lens to the first hit, even when the waterline is off screen. The status bit gives no material, color or depth along that path.

A future test would supply a matching external translucent material via `SetCameraMediumMaterial`, clear with a valid info struct whose `medium` handle is null, and rebind after scene resets. The existing starting-medium path handles absorption. Scattering on that first segment would need separate support. Check `remixapi_medium_test.cpp`, the original `dKy_undwater_filter_draw` for double tint, and an above → below → above crossing in Ordon before adopting it.


### Performance checks

Compare warmed median and 95th-percentile GPU frame times for the same camera and quality settings with frame generation off. Include a pool filling the screen, a shoreline and dry ground. Check motion, grazing angles and underwater views separately. The live switch measurements above are visual checks, not timings.

## Which meshes overlap

Checked the original GZ2E01 data in memory. Follow the room's `mmvbg` actors through `d_com_static.cpp::daSetBgObj_c::getArcName` and `d_a_bg_obj.cpp` as well as the room BMDs. Join INF1 shape indices to MAT3 material names and decode SHP1 triangles against VTX1 positions. For each nondegenerate triangle, test its centroid and permutations of barycentric weights (0.90, 0.05, 0.05) and (0.45, 0.45, 0.10). Check for another triangle at the same XZ within three model units in Y, then repeat in reverse. The checks below use models with an identity root joint. These are sampled coverage estimates before animation or visibility tests.

| View and model | Candidate surface and other layers |
| --- | --- |
| Ordon `R00_00/model.bmd` | `cc_MA09_Water_v` covers all sampled `cd_MA03_WaterKasan_v_x` points. The additive detail covers about a third of the surface. |
| Lake `@bg0020/model0.bmd` | `cd_MA09_MeraWater_v` and `cc_MA06_NigoriWater_v_x` overlap in both directions despite 702 vs 720 triangles. Part of `ce_MA03_WaterKasan_v_x` extends beyond this pair. The smaller `R00_00/model.bmd` pair uses the same murk name with `cd_MA09_MeraWater_v_x`. |
| Pond `R00_00/model4.bmd` | `cc_MA09_Nigori_Water_v` and `cc_MA06_Nigori_Water_v_x` overlap in both directions. Keep the separate `model2.bmd` waterfall `cd_MA03_TakiKasan_v_x`. Only about 4% of its sampled area overlaps the pond. |
| Upper river `@bg0029/model0.bmd` | `cc_MA06_NigoriWater_v_x` covers the same surface as untextured `cb_MA09_jyozan_v_x`. All sampled `cd_MA03_WaterKasan_v` points sit on the latter. |
| Field `R00_00/model.bmd` | `cd_MA09_MeraWater_v` is the textured surface. The separate projection has fewer triangles and different coverage. |
| Lakebed `D_MN01,3,0,0` | `l3wat02` loads resource 5 of `Kr03wat04`. Its `cc_MA09_mera_v` and `cc_MA06_nami_v_x` cover the basin. The `cc_MA06_mizugiwa_v_x` shoreline covers only about 17%. The actor uses the invisible list even for this surface. Resource 6 is the separate MA02 model. |

Avoid suppressing every MA06 on a model with an MA09. `Kr10wat01` and `Kr11wat00` each include a pool and a separate flow using MA06 `mizu` and `water`. Check the material pair and geometry within each instance. Keep moving transforms and shore detail.

**Hash collision control.** In the original pond assets, `model4.bmd` texture `M_Nigori_Turiba` and `vrbox_sora.bmd` texture `shibo02` have identical 64×64 I4 base pixels. The initial Remix trace selected `0xa6a7a11fe903c30e` for both. The [sky](Sky.md) tag hid the pond's MA06 instance from tracing. Its MA09 instead shared `0x8881b7874f9799d1` with the waterfall. Check all three roles separately whenever changing texture classification.
