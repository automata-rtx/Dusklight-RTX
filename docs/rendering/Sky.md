# Sky color and rendering

[Environment effects](Effects.md#environment-fog-and-lights) · [Sun and moon](CelestialLighting.md) · [Runtime](../integration/Runtime.md#what-belongs-on-the-api)

**First test the original layers with bound geometry.** The game supplies usable sky colors. A temporary change to the submission of one haze layer restored color in a black region in Remix. The published build still uses the original submission path. The experiment did not restore the entire sky.

## Where the colors come from

Paths below refer to Dusklight unless otherwise indicated. Search for `kankyo` (environment), `vrbox`, `sora` (sky), `kumo` (cloud), `kasumi` (haze), `moya` (mist), `wether`, `pselect` and `schejule`. Function names alone can be misleading.

1. `src/d/d_stage.cpp` uses room and game layer to select the environment layer through `ELST`, with a layer-zero fallback. `Env#` selects `Col#` patterns, which reference `PAL#` entries. Each palette has a `vrboxcol_id` pointing into `VRB#`. The ordinary schedule has six time anchors. Boss rooms use a different schedule.
2. In `src/d/d_kankyo.cpp`, `setLight_palno_get` selects two times for each of the previous and next patterns. It mutates transition state. **Never call it again to inspect a frame.** `setLight` blends the four records using `kankyo_color_ratio_set`. Each interpolation truncates the delta, then the game applies offsets, global and channel scales and clamps to 0–255. The sky calculation matches pinned TP `def29adb` at lines 2618–2765.
3. Read the six resolved `g_env_light.vrbox_*_col` values by value. For a presentation snapshot, use `src/m_Do/m_Do_graphic.cpp` after `dKy_setLight` and optional `dKy_setLight_again`, before `dComIfGd_drawOpaListSky` and `dComIfGd_drawXluListSky`. The scene-begin mod callback runs later. Keep this independent of the direct-light eligibility gate. Include a view identifier, source tick and validity. Compare against the material values consumed by the interpolated lists.

| Resolved field suffix | Actual use |
| --- | --- |
| `sky_col` | Opaque dome RGB on `vrbox_sora.bmd` material 0 |
| `kasumi_inner_col` | Inner haze RGBA on the same model's material 1 |
| `kasumi_outer_col` | Separate outer haze RGBA on `vrbox_kasumiM.bmd` |
| `kumo_top_col` | Weather cloud top RGB. Its alpha comes from the source **shadow** alpha and controls both model cloud materials. |
| `kumo_bottom_col` | Model cloud K0 RGB and weather cloud bottom RGB |
| `kumo_shadow_col` | Model cloud C0 RGB. Neither this resolved alpha nor bottom alpha drives the model. |

Ordinary visibility uses `dComIfGp_checkStatus(1)` and `!hide_vrbox`. The stage creates both actors when `vrbox_sora.bmd` exists. A zero sum across sky, outer haze and cloud-top RGB hides the models. Wolf Power Up can zero all six RGBs. Respect per-effect room switches, missing models, camera loss and the `0xff` palette sentinel that skips normal writes. Avoid carrying a previous room's colors into a missing sky.

## Fixed-view evidence

US GameCube, F_SP121 room 0, layer 0, Eldin cleared in memory. These are game values before rendering. They are neither physical radiance nor final pixels.

| Time | Sky RGB | Inner haze RGB | Outer haze RGBA |
| --- | --- | --- | --- |
| 06:00 | 146,129,129 | 255,212,132 | 255,207,120,216 |
| 12:00 | 48,66,122 | 129,156,175 | 184,195,187,255 |
| 17:00 | 242,161,122 | 255,255,206 | 253,255,210,138 |
| 19:00 | 1,9,18 | 154,94,69 | 255,182,147,255 |
| Midnight | 26,33,35 | 30,36,30 | 40,43,42,255 |

The 19:00 dome is darker than midnight while the horizon stays warm. A single sun tint or a smooth time-of-day gradient loses that contrast.

### Black sky experiment

Tested Dusklight `bc0aafe196`, Aurora `5f879c5`, Remix `4815d4b7` with a temporary diagnostic executable. Fixed noon, 1280×720, camera near (13950, 1783.29, 19343.43), global tone mapping, automatic exposure off and post-injection HUD skipped. Hold each case for 38 updates, sample the 24th presentation in each case. Compare mean 8-bit backbuffer RGB for x in [640,1024), y in [28,120).

- Alternate the usual `DrawIndexedPrimitiveUP` with `DrawIndexedPrimitive` using bound vertex and index buffers for **only** the 40-triangle layer with texture `0xa6a7a11fe903c30e`. Keep geometry, transforms and materials identical. Across three pairs, RGB repeated near **(3,3,3)** and **(66,78,87)** respectively. Both had prepare flags 3. The tint matched inner haze at all seven sampled times, including noon `0x819caf`. Identify the layer by its content and pass, never a global draw number.
- With `rtx.skyUseProbeForPrimaryRays = True`, the same buffer change gave approximately (66,78,87) against a near-black baseline. This samples the environment probe through the main view. It does not measure indirect illumination on a surface.
- Buffering the untextured dome alone left the normal view dark but produced nearly white probe samples. Its sampled first and last diffuse colors were white, with no tint. A diagnostic early sky classification on the untextured layers changed prepare flags from 1 to 3. That alone left the normal view dark. Do not ship a depth-range override. The cloud draws also lacked explicit tints in this sample.

Aurora `lib/gx/d3d9_decode.cpp` handles selected TEV patterns and texture transforms. Its stock shader path in `lib/gx/shader.cpp` has more complete stage evaluation. Check GX inputs against the decoded colors separately from the buffer test. A working haze layer cannot supply the missing dome color.

In Remix `src/d3d9/d3d9_rtx.cpp`, early sky detection can request `ApplyDrawState` before the geometry hash is available in `rtx_types.cpp`. In `d3d9_device.cpp`, the UP command unbinds temporary vertex and index data before the later `CommitGeometryToRT` command. `rtx_context.cpp` rerasterizes sky to a screen matte and six probe faces. This ordering is a suspect. The experiment isolates a submission-path difference without proving which internal operation caused it. A forced opaque cyan material also generated visible color on the UP path.

## What to preserve and test next

1. Reproduce the single-layer result with reusable buffers and a second stage. Check the matte, probe, a reflective surface and a shadowed diffuse receiver. Compare cost and identity stability before changing the general draw path. Aurora currently discards DX9 debug-group text in `lib/gx/command_processor.cpp`. If explicit pass identity is needed, carry it in FIFO order.
2. Compare the stock renderer and DX9 with the same palette. In `src/d/actor/d_a_vrbox*.cpp`, dome and cloud geometry track the eye with a vertical correction of 9% of height above room sea level. The two cloud materials scroll four texture matrices at different rates with wind and view direction. Preserve motion separately from texture identity.
3. Keep `d_kankyo_wether.cpp` simulation running. `d_kankyo_rain.cpp::drawVrkumo` blends top and bottom by distance with separate particle opacity. It can draw alpha-tested depth before color when the sun is in view. `dKyr_sun_move` checks five delayed depth samples and alters flare, sky, fog and surface ratios. Aurora's DX9 command processor currently skips depth snapshot requests. Verify feedback before reusing view-dependent color changes for global illumination. `drawCloudShadow` is a separate screen effect. `mFogDensity` receives cloud shadow density.
4. Keep visible discs and stars independent of direct lights. Check Ordon's fixed moon, F_SP102 sun placement, F_SP127 reflections, the 13 authored `hokuto_position` stars and the moon exclusion region. Test weather transitions, lightning, Twilight, an interior and a camera cut before deleting any sky draw.
5. Try the standard API only for a demonstrated gap. The first API sky layer clears **both** game targets each frame in `prepareApiSkyTargets`. A translucent API dome cannot simply fill behind the original clouds. The dome needs a texture. `rtx.skyBrightness` affects primary and indirect sky sampling together. Keep the visible sky and its illumination independently measurable before tuning exposure.
