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

When updating the pins, check the [J3D shape markers](https://github.com/automata-rtx/dusklight/blob/3965b8b0c91b4a5a588a9455b1c0bc52007461e8/libs/JSystem/src/J3DGraphBase/J3DPacket.cpp), [Aurora submission](https://github.com/automata-rtx/aurora/blob/29511a7f88554ebe3bdc28f6782e8e92a5149d44/lib/d3d9/device.cpp) and [runtime receiver](https://github.com/automata-rtx/dxvk-remix/blob/d291b3a5777976bbbfd8b5ef7e2e198f2faea15d/src/dxvk/rtx_render/rtx_scene_manager.cpp) together. The general Remix branch lacks the water export. Use the runtime pinned by the umbrella to test ripples.

- **Group.** Dusklight's `J3DPacket.cpp` brackets matching normal and fast shape draws with a GX FIFO marker. The model address is an opaque token for grouping within this frame only. Never use it for replacement identity. Aurora's `lib/d3d9/water.hpp` pairs the named roles with decoded GX state after texture binding. This assumes the known roles on one model belong together. Check coverage again for new models.
- **Choose.** Prefer textured MA09. If an MA06 Nigori companion exists, take its palette and omit its duplicate mesh. For the untextured river multiply, use the textured MA06 instead. With a companion, omit the matched WaterKasan glint and Lakebed nami waves. Preserve the scaled lake variant that extends past the surface, TakiKasan falls, mizugiwa shore and independent flows. Never classify by texture alone.
- **Submit.** Aurora resolves the optional x64 `HRESULT WINAPI DusklightWaterV1(IDirect3DDevice9*, DWORD argb, DWORD opacity)` in the loaded D3D9 module. Without the export the fixed-function passes remain. The extension keeps the original indexed draw and slot 0 for replacement lookup. It saves and restores the D3D9 material around the draw. In the integration runtime's `rtx_scene_manager.cpp`, Emissive.a = −0x445701 identifies the snapshot, Diffuse carries normalized C1 ARGB and Ambient.a carries K3 alpha (0–255 normalized). Missing murk defaults to 0x00abdce4 and 128. Palette changes invalidate material reuse. Explicit replacements and portals retain priority.
- **Shade.** The runtime assigns a translucent material with IOR 1.333. Tint = `0.1 + 0.88 × C1.rgb`, attenuation distance in game units = `100 / (0.15 + K3.a × (0.5 + 0.5 × C1.a))`. These are artistic approximations. They do not reconstruct the original depth mask or simulate an underwater volume.
- **Ripple.** I4 replicates intensity across RGBA. It carries no independent normal components. Aurora's `lib/d3d9/water_normal.hpp` treats the ripple as height, takes a wrapping Sobel gradient at strength 0.35 and encodes a linear octahedral normal in RG. Cache it with the source texture and use slot 1 with the game's first scrolling transform. Leave Remix's extra water animation off. A murk-only surface remains smooth.

## Tuning in Dusklight

Use **F1 → Remix → Water** in DX9. The centered window uses Dusklight's graphics tuner. Open a row to preview changes with the arrows or reset that setting. Returning saves the profile. Native DX9 can store the values, but the effect requires the Dusklight Remix water material. Smooth river surfaces without a ripple mask stay smooth.

| Control | Profile key | Default | Range | Effect |
| --- | --- | --- | --- | --- |
| Ripple Strength | `remix.rippleStrength` | 100% | 0–300% | Multiplies the original 0.35 slope. Zero omits the normal map. |
| Ripple Size | `remix.rippleSize` | 100% | 25–400% | Changes spacing using the UV scale and rotation basis. Leaves the scrolling offset and projection row intact. |
| Ripple Smoothing | `remix.rippleSmoothing` | 0% | 0–100% | Blends the height mask toward a wrapping five-tap binomial blur along each axis before computing slopes. |

Values are integer percentages. `applyRemixWaterSettings` runs at startup and on config changes. Aurora rebuilds the cached normal on demand when the source, strength or smoothing changes. Size only changes the submitted texture transform, which can also affect replacements that inherit it. Check the primary texture and mesh hashes for stability. The derived normal and instance material hashes can change during tuning.

## Verification

Run with the [visible set](../testing/Acceptance.md) and no replacements. Compare the mesh, base UV, index and material hashes over two launches at the same clock and camera. Check drawn pixels separately from submitted instances. The integration DLL logs `Dusklight water v1` on first conversion.

| Controlled check | Observed result |
| --- | --- |
| Outdoor stages above | Six translucent surfaces with repeatable identities. Ordon 614 vertices, pond 637, river 383, Field 451, lake 55 and 1080. The smaller lake patch was outside the view. |
| Ordon bank | The separate 308-vertex glint had hidden almost all of the surface. Removing it raised visible surface coverage from 4 to 229,098 pixels in the 1280×720 test view. |
| Ordon camera Y 150 → −50 → 150 across water Y 50 | MA01 bottom depth writes switched off → on → off. Keep [underwater state](Effects.md#terrain-shade-and-underwater-state) separate. Check clipping near the bank. |
| Pond from dock | Both the translucent pond and 936-vertex waterfall contributed pixels. The latter stayed a separate ordinary material. |
| Lakebed `D_MN01,3,0,0` | A test-only switch and event triggered `d_a_obj_lv3Water2.cpp`. The 104-vertex surface followed Y translations 0 → 374.2 → 600, with separate 202-vertex shore. This checks movement only. |

The camera, clock and event overrides were test-only. Still check lowering, other producers such as `d_a_obj_lv3Water.cpp` and `d_a_obj_groundwater.cpp`, and underwater appearance during normal play.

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
