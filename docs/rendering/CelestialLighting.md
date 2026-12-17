# Sun and moon

[Effects](Effects.md#environment-fog-and-lights) · [Device and light tests](../integration/Runtime.md#hybrid-device-path)

## Sunlight and moonlight in Remix

Use **Alt+X → Developer Settings Menu → Game Setup → Step 2: Parameter Tuning → Light Translation → Distant Light settings → Fixed Intensity**. Start at **5** (`rtx.lightConversionDistantLightFixedIntensity`). This multiplies both converted D3D9 directional lights. It leaves API lights alone.

1. Dusklight's `dKy_setLight` reads both bodies before the sky lists, subject to `dKy_SunMoon_Light_Check`. Subtract camera zero's eye from the sun only. Normalize and negate each offset to get the direction of travel. Keep the original orbits, independent of the visible disc positions, moon phase and alpha.
2. Clamp each global `dungeonlight_col[0..1]` channel to 0–255, divide by 255 and apply `bg_light_influence`. Scale the moon by **0.2** before the shared Remix intensity. This preserves the palette's hue while keeping night darker. It is a calibration choice, independent of the sun's brightness.
3. Fade each source independently with smoothstep from zero at the horizon to full at normalized height 0.2 (11.54°). Their orbits overlap at dawn and dusk. Switching one light between them would flip shadow direction instantly. Skip black, below-horizon and missing sources.
4. Aurora resets both slots at `begin_frame`. On the Remix device, `replay` sets slot 0 (sun) and slot 1 (moon) before geometry, disabling each omitted slot. Native fixed-function lighting stays off. The isolated SDK sphere test excludes both submissions.

The [starter config](../../config/rtx.conf) disables the fallback (`rtx.fallbackLightMode = 0`) and prevents old directions from accumulating after time jumps (`rtx.suppressLightKeeping = True`). Keep future converted local lights updated while present. The [sky lighting tests](SkyLighting.md) show measurable fill and strong nighttime adaptation. Exposure tuning remains open. [Active Twilight](Twilight.md#live-room-lighting-and-vertex-colour) has its own room lights and camera fill while celestial slots stay disabled.

**Moon obstruction.** Keep the disc and halo in `rtx.skyBoxTextures`. Both quads from `dKyr_drawSun` can sit between the scene and the distant light. The [DX9 sky pass](Sky.md#rendering-contract) now binds the disc image, coverage mask and phase mask together. The halo uses `mpResBall`, also referenced by lens effects. Recheck the hashes and any shared uses when texture translation changes. Leave the game's visibility and phase simulation intact.

## Which values describe the scene?

The game maintains two potential light sources, a separate shadow reference, and independently drawn discs. **Check eligibility before treating any RGB or position as celestial.** The D3D9 backend disables native lighting. The measurements below describe the game's inputs to GX, before any path tracing.

| Question | Read in Dusklight | Interpretation |
| --- | --- | --- |
| Is celestial lighting active? | `src/d/d_kankyo.cpp` → `dKy_SunMoon_Light_Check` | Requires `mSunInitialized`, no dark world, and excludes D_MN07*, D_MN09* and F_SP200. `d_kankyo_wether.cpp::wether_move_sun` checks sky visibility, room flags and world state during setup. Disabled slots can contain unrelated room lights. |
| Where are the sources? | `setSunpos`, `dKy_setLight_nowroom_common`, `dKy_setLight_nowroom_actor` | Ordinary directions toward the bodies are normalized `sun_pos − eye` and normalized `moon_pos`. Use the eye that wrote the sun. Both positions can be active at once as GX light 2 and 3 respectively. |
| What affects surfaces? | `setLight`, `setLight_bg`, `setLight_actor` and the room and material paths above | Compare resolved global `dungeonlight_col[0..1]` to room and actor `mLights[0..1]` and the channel masks. `src/d/actor/d_grass.inc` explicitly enables both slots. |
| Which source guides shadows? | `SetBaseLight`, `mLightPosWorld` and `src/d/d_drawlist.cpp::setShadowRealMtx` | The eligible base uses the cached sun strictly between 04:30 and 19:30 and the moon otherwise. Its white RGB and zero power do not encode scene illumination. Actors can smooth or substitute this reference. Real-shadow projection raises low directions to at least 53.13° and can further shrink the horizontal component. |
| What is visible in the sky? | `src/d/actor/d_a_vrbox2.cpp`, `src/d/d_kankyo_rain.cpp::dKyr_sun_move` and `dKyr_drawSun` | The sky model draws the sun. Despite its name, `dKyr_drawSun` handles the moon quads. Their colors, visibility, phase and halos are separate from the light slots. |

## Orbit

Time advances through 360 units per day, 15 per hour. Use the resolved `daytime`. Time control tags, event state, room rules and Twilight can change or stop progression. In `setSunpos`, take the clock value for the sun and add 180 modulo 360 for the moon **before** the angular remap.

```text
90 ≤ t ≤ 270     θ = 105 + (t − 90) × 5/6
otherwise        θ = 255 + ((t + 90) mod 360) × 7/6
eye offset       80000 × (sin θ, −cos θ, −0.6 cos θ)     [degrees]
```

The offset is in the plane Z = 0.6 Y. A camera looking along +Z with no roll can project the track as a horizontal line. Elevation varies, peaking at 59.04°. From 11:00 to 13:00 azimuth sweeps +20.28° to −20.28° while elevation stays above 57°. Azimuth here starts at +Z and increases toward +X. No compass north is assumed.

The mathematical sun rises near 05:09 and sets near 18:51. The moon follows twelve hours later. Both are above the horizon around 06:00 and 18:00. The sun alpha target normally requires 05:10–19:00, rain below 20 and stage checks. Moon alpha rises after 19:00 or before 04:30 using squared sun height, with separate phase logic. These are fade targets, not hard visibility cutoffs.

Ordon (F_SP103) places the visible night moon at eye + (3900, 8052, −9072), even as its lighting direction moves. In F_SP200 layer 0 the moon position can be absolute, set by `d_a_obj_tmoon.cpp`. A forced visible moon there does not turn on the celestial pair. The optional shadow mod separately computes an orbit in `mods/shadow_mod/src/mod.cpp`. Changing the stock formula alone would leave these paths inconsistent.

## Color and strength

Stage environment tables select a color pattern and six palette anchors. `src/d/d_kankyo_data.cpp::l_time_attribute` defines the usual schedule. Bosses have a second schedule. The game interpolates `plight_col[0..1]` within each pattern, blends patterns, adds offsets, applies global and path-specific ratios, then clamps. Integer truncation matters. Sky RGB is a separate VRB entry. Weather and local transitions change palette selection. Looking toward an unobstructed sun can also change global color ratios. Avoid calling the palette selector again to inspect it because it advances blend state.

US GameCube Hyrule Field room 0, layer 0, pattern 0. Columns show global RGB before the room influence scale.

| Game time | Sun RGB | Moon RGB | Background influence |
| --- | --- | --- | ---: |
| 06:00 | 140, 101, 77 | 18, 19, 33 | 100% |
| 07:00 | 120, 106, 82 | 8, 12, 12 | 100% |
| 09:00–16:00 | 107, 97, 96 | 32, 23, 12 | 100% |
| 17:00–18:00 | 220, 120, 60 | 18, 14, 24 | 60% |
| 19:00 | 209, 138, 120 | 15, 25, 31 | 75% |
| 20:00–05:00 | 10, 20, 30 | 35, 55, 75 | 100% |

At 17:00 room slots measured (131, 71, 35) and (10, 8, 14). Actor scaling can differ. At noon the other two Field patterns have sun RGB (130, 130, 130) and (102, 100, 98) with 68% and 76% background influence. In both, the midnight sun entry is black. The game can also retain nonzero RGB below the horizon. Blindly assigning both slots to distant emitters would risk lighting terrain from below.

GX uses distant positions, reference distance 10,000, brightness 0.99999, steep attenuation and no spotlight. At 80,000 units this yields about 0.99936 transmission when distance attenuation is used. Most strength variation comes from RGB, scales, masks, normals and materials. There is no calibrated physical intensity here. Preserve RGB magnitude independently of any later treatment of hue, sky fill or direct radiance.

## Verification and capture

Checked Dusklight `4b04c2fc` against TP `def29adb`. The orbit, base selection, eligibility, room setup and integer color blend functions match. A temporary diagnostic build stepped the clock in half-hour increments, holding each for ten simulation updates and sampling the end of each interval after `drawKankyo` set up the room. These were accelerated state checks. They do not measure natural weather transitions, final pixels or every material.

- Compared all 48 times in Ordon and Eldin Field against the formula. Confirmed all six global anchors against the US stage archives. Ordon noon produced (100, 80, 80) and (12, 16, 12).
- In F_SP121 room 0 the blank profile entered Twilight. Direction and global RGB still cycled but room slots stayed (80, 135, 206) and black. With only Eldin's clear flag set in memory the normal celestial pair returned. Record effective world state and room alongside every test.
- On the first draw after a daytime jump the base could still use the preceding sun. `drawKankyo` calls `setSunpos` then `SetBaseLight`. Later `m_Do_graphic.cpp` calls `dKy_setLight` to refresh `sun_light_pos` before the sky lists. Observe the resolved view and its source tick. The mod scene-begin callback runs after the sky lists.

### Direct light regression

Use a fixed view in F_SP121 room 0, layer 0 with Eldin cleared. Hold each clock value for 38 simulation updates. Read back both D3D9 slots and compare the rendered shadow at a fixed exposure. The test build used an isolated profile, an in-memory clear flag and a temporary clock override. With Eldin uncleared, Twilight kept both slots disabled at every sample. None of these overrides belong in the playable build.

| Time | Sun elevation | Sun diffuse RGB before intensity |
| --- | ---: | --- |
| 06:00 | 14.82° | 0.549, 0.396, 0.302 |
| 08:00 | 36.85° | 0.447, 0.400, 0.349 |
| 12:00 | 59.04° | 0.420, 0.380, 0.376 |
| 16:00 | 36.85° | 0.420, 0.380, 0.376 |
| 17:30 | 20.74° | 0.518, 0.282, 0.141 |
| 18:30 | 6.24° | 0.319, 0.191, 0.134 |
| 19:00 and midnight | Below horizon | Disabled |

| Time | Moon elevation | Moon diffuse RGB before intensity |
| --- | ---: | --- |
| 17:30 | 6.24° | 0.005, 0.004, 0.006 |
| 18:30 | 20.74° | 0.009, 0.010, 0.014 |
| 19:00 | 26.42° | 0.009, 0.015, 0.018 |
| 20:00 | 36.85° | 0.027, 0.043, 0.059 |
| Midnight | 59.04° | 0.027, 0.043, 0.059 |
| 05:30 | 20.74° | 0.021, 0.029, 0.042 |
| 07:00 and noon | Below horizon | Disabled |

**Obstruction check.** With unscaled moonlight at midnight, toggling the two moon quads changed mean red in the lower center from about 24 to 100 (8-bit, HUD hidden). Classifying both as sky kept it at 102–103 with either state. At 0.2 strength, midnight measured 51 against 96 at noon. Compare under the same exposure and view. These pixel values depend on terrain and material color.

**Gameplay checks.** Repeated the time sweep with normal Remix exposure in Field and Ordon. Ordon slot 1 followed the moving orbit despite the fixed night disc. At 05:00 both views had dark foregrounds with the moon still enabled and its palette unchanged. Test sky fill and adaptation in these views before raising the global light level. The stepped clock tests do not establish how exposure settles during a natural day.

In the measured view the rider's shadow moved from screen left at 08:00 to right at 16:00. At 17:30 the distant ridge stayed warm while the foreground fell into shadow. At fixed noon, changing the live multiplier 5 → 2.5 → 5 dimmed and restored the scene. With automatic exposure and tone mapping off, separate settled runs at 5 and 2.5 gave approximately 0.184 and 0.095 mean gamma-decoded red in the lower center. This is a relative screen measurement including indirect light and UI.
