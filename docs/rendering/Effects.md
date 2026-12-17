# Separating overlapping effects

Trace one effect at a time with original content. Source inspection establishes where state is written. Capture the actual GX operations, D3D9 stages and final image before deciding what to disable.

## Twilight Film in Hyrule Field

The large wall at upper left in the [Field view](Sky.md#regression-checks) is intentional. The original D3D12 image shows gold haze and dark scrolling masks. See `src/d/actor/d_a_kytag09.cpp`, `daKytag09_Draw` and `assets/GZ2E01/res/Object/Kytag09.h`. The actor selects a model using dark-clear flags and advances its BTK texture animation. The controlled view clears Eldin only. Leave progression, the separate Twilight Gate actor and the sky lists alone.

Two faults overlapped. In Aurora, `blended_tint` in `lib/gx/d3d9_decode.cpp` recognizes untextured constant × raster colour, constant black, equal colour endpoints and selected masked blends. `lib/d3d9/device.cpp` carries colour through the D3D9 texture factor independently of coverage. Using white for the masks loses the film. Restoring the tint alone leaves bright vertical bands.

In Remix, [blended meshes normally become two-sided](https://github.com/automata-rtx/dxvk-remix/blob/908dadfb3138969ac80045d993e00d2afc0f8368/documentation/GeneralRemix.md#one-sided-blended-geometry). The inward shell and outward masks intersected the same camera rays at matching depths with opposite winding. The [starter config](../../config/rtx.conf) preserves the original face culling for the untextured inner mesh `0x597094847d48632c` only. Do not ignore it or globally change foliage and particle culling. Verify each additional film variant separately.

**Regression check.** At fixed noon in `F_SP121,0,0,0`, remove only `rtx.preserveBlendCullingGeometries` and relaunch. The broken bands should return. Restoring the setting cleared them. Among 225 shared mesh hashes in the two samples, only the inner mesh changed Vulkan instance flags (11 to 10). It was absent from the Ordon control. The result remains darker than the original. The three-stage coverage and additive two-mask blend are approximated with the first scrolling sample. Check the interior, other story variants and close approaches before extending the fix.

## Terrain shade and underwater state

The [Effect Remover experiment](https://github.com/automata-rtx/dusklight-mods/blob/3dee0c0a7dac7c16f4c44a11e705912d010fc458/mods/effect_remover/src/mod.cpp#L269-L382) suggests changing the red channel of TEV constant colour 1 for scrolling shade. The original mod targeted a different build.

- In both [Dusklight](https://github.com/automata-rtx/dusklight/blob/cc279a3f3098c91caedced0031e3462bdfa2373b/src/d/d_kankyo.cpp#L11447-L11473) and [TP](https://github.com/zeldaret/tp/blob/def29adbab12886082cd2d543d3cf71a7990894a/src/d/d_kankyo.cpp#L11387-L11413), `dKy_bg_MAxx_proc` tests the material name at byte 3. MA00, MA01, MA04 and MA16 share a colour write with red derived from `mFogDensity`.
- A second path in Dusklight `d_kankyo.cpp:4487–4520,4559–4560` and TP `:4435–4508` routes `Type & 0x20` through `dKy_cloudshadow_scroll`. Check MA00 K1 red and texture matrix 1 translation from the cloud packet separately. Despite its name, the unsigned `mFogDensity` at `:2418–2424` comes from cloud-shadow density and becomes 255 during wolf power-up. Trace both writers to the final draw.
- MA01 changes the alpha component, alpha comparison and depth writes when the camera enters water. Preserve those fields when isolating red. Test above water, through the transition and below it. Compare coverage and depth as well as colour.
- The write alone cannot prove that a given road uses this layer, or that a red value of 255 is neutral for its TEV stages. Trace a moving shade patch separately from the [road surface](DrawHandling.md#hyrule-field-roads). Check MA06 water and MA11 projection as controls.

## Mist, shadows and vertex colours

### DX9 ground shadows

- **Shared disc.** `daItemBase_c::setShadow` passes `getSimpleTex()` for ordinary drops. Dusklight rejects this texture by object identity in `dDlst_shadowControl_c::setSimple` before matrix recording, queue insertion, volume draws or the seal texture bind. This also affects other users of the stock disc. Preserve custom textures, volume-only calls and real-shadow casters.
- **Hyrule Field trees.** The USA `F_SP121` room models contain a separate `ee_MA00_KiKage_v_x` material using `I_KiKage` (room 6 material 20, shape 12 and room 10 material 18, shape 8). `daBg_c::draw` hides the matching shape after the visibility reset each frame. `J3DJoint::entryIn` then skips its packet. The exact name is the selector, independent of room indices. The tree meshes and the shared cloud texture stay available.

Both filters depend on the active D3D9 backend. [Regression checks](D3D9.md#ground-shadow-checks) cover native submission. Check texture use elsewhere before drawing conclusions about the entire Remix texture list.

### Separate passes

- `drawCloudShadow` in `src/d/d_kankyo_rain.cpp` branches on `mMoyaMode`. The path below 50 disables depth testing and selects additive or alpha blending. Inspect mist cards separately from scrolling terrain shade. Compare ordinary haze, additive weather and modes at or above 50.
- In Dusklight `src/d/d_drawlist.cpp:1587–1629,1693–1700`, isolate simple discs from real-shadow generation and projection. Four active casters fill one RGB5A3 copy, with the fourth using alpha-only writes. Five cause **two offscreen starts and one restore**. Aurora `lib/gfx/recording.cpp:981–998` replaces an active offscreen pass while keeping the original framebuffer suspended. Test 0, 1, 4 and 5 casters, including partial copies and channel masks. Preserve caster geometry. Check [receiver filtering](DrawHandling.md#conversion-and-raster-fallback) before disabling any pass.
- Effect Remover also edits vertex colours when loading models. Before changing any stream, distinguish baked illumination from intentional tint, masks and alpha. Compare a forest floor, foliage and an animated model. Retain the original data for the renderer control.

## Environment, fog and lights

See [sky inputs and rendering tests](Sky.md) for the layer breakdown and [sun and moon](CelestialLighting.md) for the measured orbit, palette schedule, shadow constraints and the paired Eldin Twilight test.

**Proposed publication point.** Track resolved inputs and their writer, source tick and validity as game code prepares a view. Freeze a presentation snapshot after view and light setup, before either sky list in `m_Do_graphic.cpp:2332–2339`. Kankyo opts into interpolation draws (`d_kankyo.cpp:8277`, `f_pc_leaf.cpp:21–31`). Match the [consumed lists](../architecture/Renderer.md#one-presentation-can-span-several-ticks), including zero-tick frames. Invalidate on loss of camera or scene. Compare against actual submitted materials wherever a later draw can override a field.

| Input | Source evidence in Dusklight | Test or decision |
| --- | --- | --- |
| Palette | `src/d/d_kankyo.cpp:2672` onward blends previous and next sky palettes with time, transitions and additive adjustments. `include/d/d_kankyo.h:340` onward stores signed GX colours. `d_a_vrbox.cpp` consumes sky and inner haze. `d_a_vrbox2.cpp` consumes cloud colours and outer haze, with per-material alpha choices. | Preserve original signed values and alpha alongside clock, stage, layer, weather and transition state. Compare final TEV writes with the snapshot. Measure colour conversion against the original renderer before calibrating radiance or tone mapping. |
| Sun and moon | `drawKankyo` runs `setSunpos` then `SetBaseLight`. The latter can read `sun_light_pos` before `dKy_setLight` copies `sun_pos`. The regular sun position includes the eye and the regular moon is an offset. | Keep disc direction, effective base light and eligibility (`dKy_SunMoon_Light_Check`) independent. Translate the camera without rotating and check dawn, dusk, Twilight and interiors. Never subtract the eye twice. |
| Moon exceptions | In **both** game trees `d_a_obj_tmoon.cpp::draw` can write actor position. `d_kankyo_rain.cpp` (Dusklight 2521–2582, TP 2328–2383) forces moon alpha in `F_SP200`, uses absolute position on layer 0 and overrides nighttime `F_SP103` with eye-relative (3900, 8052, −9072). | A hook on `setSunpos` alone misses these changes. Record final disc placement and alpha. A visible disc need not imply a directional light. |
| Weather and visibility | `d_kankyo_rain.cpp:323–442` uses five delayed depth samples, updates visibility and changes colour ratios. | Keep simulation alive when hiding sprites. Separate weather, sun alpha and occlusion. Test [depth feedback](FixedFunction.md#copies-and-depth-feedback), camera cuts and a sun near the widescreen edge. |
| Fog | The palette sentinel 0xff in `d_kankyo.cpp:2354–2364` skips normal palette writes. Global and per-actor fog reach `GXSetFog` around 9434 and 9469. Remix `rtx_scene_manager.cpp:872–895` selects the first unreplaced fog. | Mark stale fields invalid. Compare both producers, draw order and final medium through room and underwater transitions. |
| Local lights | In `d_kankyo.cpp` temporary lights fill spare room slots and can receive a Y offset of 200 or `field_0x127c`. | Compare stay-room sources before substitution with effective slots after it. Avoid duplicating celestial or temporary sources. Check despawn, particle lifetime, scene scale and measured falloff. Remix `rtx_options.h:306,1525` uses 100 × sceneScale world units per metre. |

### Actor lights

For a narrow or angular pool of light on a flat wall, check [planar wall normals](Identity.md#planar-wall-normals) before adjusting power or radius.

[Dusklight](../../projects/dusklight/src/dusk/actor_lights.hpp) samples active actors at painter entry, including off-screen sources. Use the requested profile (`fopAcM_GetProfName`) before casting. The copied name of `fireWd2` aliases a candle. The vanilla light registry mixes physical and gameplay lights such as magnetic boots, and GX slot selection uses `mPow` as a distance clue. Each supported actor supplies its own activation, world position, colour and relative animation. Temporary fire paths use the original warm (188,102,66) tint and fade. A flame using two vanilla paths still gets one sphere.

| Source | Radius in game units | Reference power |
| --- | ---: | ---: |
| FireWood, TimeFire, KtOnFire | 7 | 100 |
| FireWood2 | 10 | 100 |
| Lv1 (both types), Lv2, Lv3, TvCdlst and Po candles | 5 | 20 |
| Player lantern at its live flame | 5 | 42 |
| Special chest opening through demo frame 151 | 12 | 80 |

Power is a tuning scale. SDK radiance per channel is `power × actor strength × (channel / 188) × (10 / radius)²`. This keeps total output steady when adjusting shadow softness. Radius describes the emitter surface. No extra flicker is synthesized.

[Aurora](../../projects/dusklight/extern/aurora/lib/d3d9/local_lights.hpp) copies the snapshot and reconciles [retained spheres](../integration/Runtime.md) before draw replay. Scene ID, actor ID and emitter role define identity. Only changed properties trigger updates. A skipped sample retains existing lights. An empty snapshot clears them, including on play scene deletion. Collection requires a registered Remix device with all three light functions. The isolated SDK test build disables collection.

**Verified in Remix.** Kakariko `R_SP109,2,1,0` had three lights. Compare with the snapshot suppressed at fixed exposure from eye (-1540,840,-1280) toward (-1200,880,-1860). Check spill on both stone walls and the floor. The SDK stopped receiving changes once the fade finished. `D_SB01` room 1 had four steady lights. In an isolated `D_MN10` room 1 run, driving only the two animated candles' switch inputs gave 80–100% pulses, a fade and both removals. The [mock tests](../../projects/dusklight/extern/aurora/tests/d3d9_local_lights_test.cpp) cover handle lifetime, scene changes and retries. Still check lantern movement, chest colour keys, time gates and actual room transitions in gameplay.

### Particle and emissive research

- Check live particle routing before extending Remix. In `JPAResource.cpp`, batched mode 3 interpolates two per-particle colours by texture RGB. Flames 0x03AF and 0x85BB also multiply a second mask and use indirect UVs. Glows 0x03AE and 0x85BC animate the second red component from 255 to zero. Keep 0x85A7 smoke separate. Aurora's DX9 decode selects one raster RGB channel. Remix takes only COLOR0 and lacks the matching three-input LERP translation. A precise fix must cover both triangles and billboard resolve. Preserve texture 0 for replacements and distinguish any new marker during material reuse.
- For a solid control, `Obj_l8sw0.arc` material `cc_LB_v` multiplies HIKARI by K0. `d_a_obj_swLight.cpp` animates K0 and registers a dark mist influence. Apply activation once and leave `cc_LBSW_dodai_v` alone. Verify the signal before assigning any physical light.
- Compare emission and the single SDK sphere independently and together at fixed exposure with bloom off. Check adjacent stone, smoke, reflections, replacement overrides and frame time. Indirect particle visibility is global and the lighting cache can sample emission independently.

### Orbit and sky

**Missing orbit data.** `setSunpos` skips its normal writes when the camera is missing or the stage is `F_SP200` (Dusklight 1674, TP 1643). Preserve a valid actor override separately. The reference Celestial Orbit mod hooks this function and cannot establish the final disc position on its own.

**Duplicate light control.** `d3d9_rtx.cpp:436–449` sends enabled D3D9 lights on a dirty state update through `rtx_context.cpp:1067–1071` to the scene manager. A GX light used to tint one material can become a scene light. Compare D3D-only, API-only, both and neither for one source. The directional, point and spot game-light filters in `rtx_light_manager.cpp:631–641` can help isolate contributions. Check nearby unrelated objects as well as the intended subject.

Test the [standard sky and light paths](../integration/Runtime.md#what-belongs-on-the-api) before extending the runtime. Switch each original contribution only with a working replacement and check loss of capability. Keep cloud shade, sky illumination, visible discs and exposure independently observable.

The [older atmosphere](../history/recovery/DusklightAtmosphere.md) and [lighting](../history/recovery/DusklightLighting.md) notes document candidate inputs. The [current general runtime](https://github.com/automata-rtx/dxvk-remix/blob/d70d39c9c8fa5e6006af4cf4bfa38e351e0ce3ec/documentation/GeneralRemix.md) owns exposure and tone mapping.
