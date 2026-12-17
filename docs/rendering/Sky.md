# Sky color and rendering

[Environment effects](Effects.md#environment-fog-and-lights) · [Sun and moon](CelestialLighting.md) · [Runtime](../integration/Runtime.md#what-belongs-on-the-api)

**The original sky runs through fixed-function DX9.** Dusklight marks its two sky lists. Aurora translates the materials and submits them to Remix. There is no second sky simulation, SDK sky layer or custom sky shader.

## Rendering contract

- In `m_Do_graphic.cpp`, bracket `dComIfGd_drawOpaListSky` and `dComIfGd_drawXluListSky` on DX9. The FIFO consumes `GX_AURORA_SET_SKY` in order, including display lists. End the bracket before the scene callback. Carry the resolved Twilight state through the bracket even when both lists are empty. Debug group names and draw indices are unreliable.
- Aurora `lib/gx/d3d9_decode.cpp` reads the TEV registers at draw time. The dome and outer haze pass C0 through input A. Inner haze multiplies C0 by texture RGB. Haze coverage comes from A0 times raster alpha, independently of texture alpha.
- The two model cloud materials blend shadow C0 toward K0 using the product of two RGB samples. Opacity is `A0 × saturate(weight × (alpha0 + alpha1))`, where weight is A1 or one. Keep the four wind-driven transforms separate from the vertex streams and texture contents. The moon's disc uses base RGB plus C0 and two masks multiplied by A0. The halo and direct light remain separate.
- In `d_kankyo_rain.cpp`, `drawVrkumo` supplies all active weather clouds for the Remix colour pass, including those outside the camera frustum. Keep each mirror immediately after its source. Pack the original TEV colour and opacity as vertex RGBA for up to three batches, one per texture. Preserve the camera cull for the sun depth pass and for renderers without a Remix probe. This applies in daylight too. The original dome and haze still follow the game.
- In Aurora `lib/d3d9/device.cpp`, only sky lists with Remix loaded use reusable dynamic vertex and index buffers. Each slot uses DISCARD, grows on demand and is released on reset and shutdown. Upload failure falls back to UP. Native DX9 retains UP and the game's viewport.
- For Remix, set the far depth range [1,1] only on marked color draws with depth disabled or read-only LEQUAL. This signals sky in `rtx_types.cpp` before the geometry hash is available. Preserve depth-only tests and actual depth writers. Never apply the rule to arbitrary translucent draws. Keep the starter hash tags as fallback pending broader stage tests.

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

### Regression checks

Use a temporary diagnostic build with a fixed clock and the same stage, layer and camera near (13950, 1783.29, 19343.43). Hold each time for 38 updates. Sample presentation 24 at 1280×720, x in [640,1024), y in [28,120). Verify the resolved palette first. For Remix use global tone mapping, automatic exposure off and post-injection HUD skipped. These controls are test-only.

| Field sky region | Original D3D12 RGB | Native DX9 RGB |
| --- | --- | --- |
| 06:00 | 225,206,183 | 200,170,130 |
| 07:00 | 243,242,220 | 182,203,185 |
| Noon | 89,112,149 | 89,111,148 |
| 17:00 | 255,224,164 | 248,207,163 |
| 19:00 | 77,51,43 | 77,51,43 |
| Midnight | 28,35,33 | 28,35,33 |

D3D12 samples are from the presentation source and DX9 samples from the backbuffer. Matching palettes do not lock cloud positions, glare or post-processing. Morning brightness remains different. Check actual cloud coverage before adjusting the palette. A separate noon Remix run with a cloud across the sample reached (128,139,153).

- **Submission.** On the previous Aurora `5f879c5`, changing only the inner haze (`0xa6a7a11fe903c30e`) from UP to bound geometry lifted a nearly black region from (3,3,3) to (66,78,87). Remix rerasterizes the sky in `rtx_context.cpp`. The exact cause inside the UP path remains unproven.
- **Early classification.** With the corrected materials and bound buffers, alternating the far-plane signal on the sky lists over three noon pairs changed the visible matte from about (66,79,88) to (87,108,143). The early signal alone had failed on UP. With `rtx.skyUseProbeForPrimaryRays = True`, the environment probe measured about (89,110,146). This does not measure indirect light on a surface.
- **Identity and motion.** In eight sampled frames each of F_SP121 and F_SP103, the sky draws used bound buffers, prepare flags 3 and no shaders. Both cloud samplers retained their texture identities. Ordon offsets advanced at approximately 1, 1.75, 4.4 and 2.2 times the first rate, matching `d_a_vrbox2.cpp`. The star batch changed triangle count during the time jump. The recorded pool peaked at 16 slots in the field and village and 26 on the title sequence. In six title frames all 57 nonempty sky calls were converted with flags 3. The upper sample was warm orange during the ride. Recheck performance in heavy weather.
- **Tests.** Aurora `gx_fifo_tests` includes `D3D9Decode.Sky*` for dome, haze, cloud weights, texture matrices, lunar masks and rejection of unrelated patterns.

## What to preserve and test next

1. Extend the [reflection, diffuse and exposure tests](SkyLighting.md) to weather transitions. Keep the original eye-relative geometry and its 9% height correction. Verify dawn with matched coverage before tuning exposure.
2. Keep `d_kankyo_wether.cpp` simulation running. `d_kankyo_rain.cpp::drawVrkumo` blends top and bottom by distance with separate particle opacity. It can draw alpha-tested depth before color when the sun is in view. `dKyr_sun_move` checks five delayed depth samples and alters flare, sky, fog and surface ratios. Aurora's DX9 command processor currently skips depth snapshot requests. Verify feedback before reusing view-dependent color changes for global illumination. `drawCloudShadow` is a separate screen effect. `mFogDensity` receives cloud shadow density.
3. Keep visible discs and stars independent of direct lights. Check Ordon's fixed moon, F_SP102 sun placement, F_SP127 reflections, the 13 authored `hokuto_position` stars and the moon exclusion region. Test weather transitions, lightning, Twilight, an interior and a camera cut before deleting any sky draw.
4. Try the standard API only for a demonstrated gap. The first API sky layer clears **both** game targets each frame in `prepareApiSkyTargets`. A translucent API dome cannot simply fill behind the original clouds. The dome needs a texture. `rtx.skyBrightness` affects primary and indirect sky sampling together. Use [Sky Lighting Multiplier](SkyLighting.md#ownership-in-remix) to change indirect sky and reflections together while holding the background fixed before exposure.
