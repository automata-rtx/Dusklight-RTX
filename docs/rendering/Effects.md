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
| FireWood2 standard | 18 | 20 |
| Burning Obj_maki woodpile, including the roast | 85 | 1000 |
| FireWood2 alternate (flame type 1) | 10 | 100 |
| Lv1 (both types), Lv2, Lv3, TvCdlst and Po candles | 5 | 20 |
| Player lantern at its live flame | 5 | 42 |
| Special chest opening through demo frame 151 | 12 | 80 |

[Campfires](../../projects/dusklight/src/d/actor/d_a_obj_maki.cpp) use the model state rather than instantaneous particle size. The burning model owns five effects (0x8204–0x8208). Its vanilla point is cut immediately and is never created for the Bulblin camp. Centre one sphere 94 units above the pile, with the authored (175,93,0) colour approximately linearised relative to red. Drop it on destruction. Exclude the buried Cldst00 on switch 2 in Gerudo Desert. Match the extra inverse-alpha stage on the burning wood before allowing masked emission. The extinguished model shares both names. Leave flame size and smoke alone.

For repeatable comparisons start near 22:00. Gerudo Desert `F_SP124,0,1,0` looks from (3350,−515,24810) to (3615,−640,25308). Bulblin Camp `F_SP118,1,1,0` looks from (4440,441,−2840) to (4785,347,−3177). Match the BRK phase across captures. At power 240, radius 85 spread the light over the sand and roast more evenly than radius 38. At radius 85, comparisons of power 500, 750 and 1000 favoured 1000 for its reach in both scenes, with brighter highlights on the logs. The ember gain stays independent of sphere power.

In both views the original flames sit low between dark logs. In Remix the sphere lights the logs bright yellow, reducing contrast. Zeroing the sphere reveals the orange particles. Disabling the ember mask removes the red flecks on the wood. A local 4× test on the additive parent draws retained more colour than 10×, which produced white cores. Both left the flame height unchanged. The selected baseline is 10×. See [fire balance](#kakariko-torch-balance).

Power is a tuning scale. SDK radiance per channel is `power × actor strength × (channel / 188) × (10 / radius)²`. This keeps total output steady when adjusting shadow softness. Radius describes the emitter surface. No extra flicker is synthesized.

[Aurora](../../projects/dusklight/extern/aurora/lib/d3d9/local_lights.hpp) copies the snapshot and reconciles [retained spheres](../integration/Runtime.md) before draw replay. Scene ID, actor ID and emitter role define identity. Only changed properties trigger updates. A skipped sample retains existing lights. An empty snapshot clears them, including on play scene deletion. Collection requires a registered Remix device with all three light functions. The isolated SDK test build disables collection.

**Verified in Remix.** Kakariko `R_SP109,2,1,0` had three lights. Compare with the snapshot suppressed at fixed exposure from eye (-1540,840,-1280) toward (-1200,880,-1860). Check spill on both stone walls and the floor. The SDK stopped receiving changes once the fade finished. `D_SB01` room 1 had four steady lights. In an isolated `D_MN10` room 1 run, driving only the two animated candles' switch inputs gave 80–100% pulses, a fade and both removals. The [mock tests](../../projects/dusklight/extern/aurora/tests/d3d9_local_lights_test.cpp) cover handle lifetime, scene changes and retries. Still check lantern movement, chest colour keys, time gates and actual room transitions in gameplay.

### Solid emitters

Use the existing texture on the legacy opaque material. Dusklight picks the shape by model and material, Aurora checks live GX state, and Remix applies the [optional marker](../integration/Runtime.md#hybrid-device-path) after replacement lookup. This path uses no helper lights or texture hash lists. Gains below are starting points in the current runtime. They do not reproduce the original TEV output scale.

| Family | Emission input | Gain | Important exclusions |
|---|---|---|---|
| Goron Mines and cave lava | Intensity mask × live C1 | 1.8 | Seven depth-writing bases on GZ2E01 rev 0. Skip the additive layer, sides, rock and no-depth-write variant. Indirect distortion and low red endpoint are approximated away. |
| Snowpeak windows | Unlit vertex RGB × texture | 6 | Four vertical backings. Exclude grilles, lit walls and sloping white shells. |
| Temple of Time, Darknut Arena | Unlit vertex RGB × texture | 12 | Arch and overhead skylight share one backing. Keep the grille separate. |
| Shadow enemy markings | C2 × texture, alpha ≥ 128 | 0.4 | Keep the game's cutout, pulsing colour and original mesh. No blended markings. |
| Beamos eyes | C2 × texture | 1 | Both eye recipes. Keep the chassis dark even when it shares the atlas. Ignore hidden shapes. |
| Dodongo and ignited Bombling eyes | C2 × texture | 0.25 | Bombling switches to eye02 on ignition. Leave eye01 alone. |
| Heart Piece and Container cores | C1 × texture | 0.45 | Skip frames and glass. Both field and presentation models match. |
| Larger Sol asset | K1 × texture | 1 | Recognized on disc. No confirmed live spawn. |

Two-colour ramps use their bright endpoint for the marked texture factor. Keep zero modulation when a pulse reaches black. Do not reuse the previous lit material. The matched Snowpeak, Temple, lava, Beamos and Shadow Beast draws were checked in game. Heart and smaller enemy eye cases were checked against assets and synthetic draws only.

Tune architectural emitters against the surfaces they light at fixed exposure. The Darknut Arena relies heavily on the arch and skylight. Check floor detail, the silhouette against the floor and the shadowed alcoves with Dusklight bloom on. Use `D_MN06B,51,0,-1` from (800,235,1520) toward (0,80,-880) at floor level or (-480,480,1120) toward (0,515,-1450) for the arch. Gain 32 washed out the floor, while 8 left the Darknut almost silhouetted. At 12 the central floor stayed bright and the alcoves remained shadowed. Leave small gameplay emitters at their own gains.

Repeat with the camera settings below. Use `D_MN04,3,0,-1` from (-175,-575,5890) toward (-1240,-1490,4780) for lava and `D_MN11,13,0,-1` from (2200,320,-7180) toward (2200,350,-7950) for Snowpeak. Check the grille and wall separately. With bloom off, increasing lava gain from 0.18 to 1.8 raised mean display RGB on the left rock face from 53/24/14 to 95/42/22. Snowpeak gain 0.32 to 6 raised the central wall from 24/24/20 to 45/43/35. These measurements use display RGB at fixed exposure. In `D_MN06,7,0,-1` the eye pulses through black. Room 2 begins with the eye hidden even if the beam is visible.

#### Palace solid emitters

Only the opaque cores emit. Dusklight checks the exact two-material model, then Aurora checks a single unblended, depth-writing texture × KONST stage. Both textures are named HIKARI. Never classify them by texture name alone.

| Core | Companion left unchanged | Live input |
|---|---|---|
| Palace light switch `cc_LB_v` | `cc_LBSW_dodai_v` pedestal | `d_a_obj_swLight.cpp` K0 fades with charge. Black disables emission. |
| Carryable Sol `aa_hikari` | `cc_ball` shell | `d_a_obj_carry.cpp` K1 supplies the current colour, e.g. RGB 140/210/255 in room 0. |

Use [the optional material marker](../integration/Runtime.md#hybrid-device-path) and the original texture with 1× gain for each. Higher gains washed out both centres at the test exposure. Let the surface illuminate nearby geometry without spawning an SDK light. No dependency on realm or room IDs.

For a repeatable check, use an isolated no-save profile, 1280×720 DLAA, GT7 fixed exposure 3, local contrast enabled, shadows 1.25 and both blooms off. Compare with and without the marker at frame 150. Hold the actor state constant. These cameras use a 53° vertical field of view.

* `D_MN08,11,20,-1` from (0,250,100) toward (0,90,800). Hold switch 0xE0 charged and leave its neighbour off. The stone beneath the left globe changed from mean display RGB 21/12/17 to 78/72/49. Check the floor by the inactive switch stays similar. Let the timer expire separately and verify the marker clears at black.
* `D_MN08,0,1,-1` from (-4700,-460,11900) toward (-4700,-555,11600). Set event 0x2640 in the test profile to place the Sol. The pedestal immediately in front changed from 64/42/62 to 76/78/105. Recheck with game bloom enabled separately. The Palace's gold bloom can obscure the blue core.

### Particle coverage masks

JPA mode 5 uses primary RGB and texture alpha × primary alpha. Multiplying RGB by an intensity mask as well darkens soft edges twice. Aurora's [coverage_mask](../../projects/dusklight/extern/aurora/lib/gx/d3d9_decode.cpp) recognises the single-stage direct sample with depth test, no depth writes, and source-alpha blending to ONE or INVSRCALPHA. Register draws use C0/A0. Batched unlit draws use COLOR0 and the existing Remix vertex-colour override without room gain. Preserve texture 0 for alpha and replacements. This changes neither emission nor particle classification.

Checked at fixed exposure in Zora's Domain (`F_SP113,1,7,0`, mist) and City in the Sky (`D_MN07,4,0,-1`, fan wind). Confirm that batched RGB selects diffuse alone and the same masks stay bound, including `0xe1e823fb27702f90` in both scenes. The wind change is subtle. [Twilight squares](Twilight.md#floating-squares-and-local-effects) use a different producer.

### Two-colour particles

JPA mode 3 supplies two live colours. In [JPAResource.cpp](../../projects/dusklight/libs/JSystem/src/JParticle/JPAResource.cpp) a batch can evaluate the two halves in separate TEV stages. This matters on flames such as `0x03AF` and `0x85BB`. The glows `0x03AE` and `0x85BC` animate the second red component. Keep `0x85A7` smoke separate. Match the operations and inputs, never these example IDs.

1. Aurora sends a fixed-function texture LERP with primary and secondary vertex colours. The alpha equation stays independent. Unmasked ramps work without the private extension.
2. For compatible masks Aurora caches the static inputs. Remix samples them at the original UV and moves only the primary sample. A batched flame uses `saturate(C0 × displaced + C1 × (1 − direct)) × mask`. Register ramps use the displaced sample for both colours. An unsupported helper leaves the direct ramp intact. See [sender](../../projects/dusklight/extern/aurora/docs/RemixTwilight.md#particle-colour) and [receiver](../../projects/dxvk-remix/documentation/DusklightTwilight.md#two-colour-particles).

The existing additive emission override uses the evaluated colour. It can contribute to lighting alongside the SDK torch. No extra sphere, texture tags or global emission gain are required. Ordinary alpha blending alone does not opt a material into emission.

Check `R_SP109,2,1,0` at fixed exposure. Three torches gave six direct glow draws (`9ee4883fdeeb8478`, `438629bbed708bae`) and three masked flame draws (`cb7805a0601989c5`, helper `67375ad69f4f0573`) at frame 150. Verify live colours, stride 40, normalization off and displacement scale `0.09375 / 32`. Compare ramp off, ramp only and both stages. To isolate emitted light, disable actor and fallback lights and both bloom passes, then compare zero and default additive emission at the same frame. A bright wall behind a flame can conceal the difference. Check replacement overrides, smoke and reflections separately before extending the matcher.

#### Kakariko torch balance

[Effect creation](../../projects/dusklight/src/d/d_particle.cpp) selects the standard and alternate flame families, burning woodpiles, candle flames and Poe candle glow/fire by full effect ID, including the room-pack bit. Shared effects such as fire on a stick inherit the same gain without a light or a per-frame actor lookup. JPA clears the flag on emitter reuse and [brackets parent draws](../../projects/dusklight/libs/JSystem/src/JParticle/JPAResource.cpp). Smoke 0x85A7 and heat haze 0x0103 are outside the list.

Aurora requires additive two-colour particles. The 10× factor multiplies the user's override (0.2 to 2.0 at defaults). The global setting, particle size, child draws, alpha-blended smoke, solid embers and SDK lights stay independent. At frame 150 the Kakariko test submitted nine marked draws, Bulblin Camp 18 and Gerudo Desert 31 across the scene. Both campfires retained a separate ember draw. Other fire families still need visual checks.

At the actor-light camera above, frame 150, DLAA and fixed exposure, varying radius from 5 to 20 at power 100 softened shadows but changed foreground flame green by less than one 8-bit step. The scoped power 20, radius 18 and 10× result reproduced the global test within one step per channel (mean RGB 252/226/179, 30 × 65 at 550,175 on 1280 × 720).

Additive blending selects unordered rendering. [Aurora](../../projects/dusklight/extern/aurora/include/aurora/dl.hpp) emits ABC CDA. [Remix](../../projects/dxvk-remix/src/dxvk/rtx_render/rtx_instance_manager.cpp) rotates only the local second triangle for two-colour recognition. All 61 quads in nine draws qualified for procedural intersections (mask 1 instead of 5). Primary rays normally use triangles. Explicit particle tags alone did not fix recognition. No speedup has been measured.

### Orbit and sky

**Missing orbit data.** `setSunpos` skips its normal writes when the camera is missing or the stage is `F_SP200` (Dusklight 1674, TP 1643). Preserve a valid actor override separately. The reference Celestial Orbit mod hooks this function and cannot establish the final disc position on its own.

**Duplicate light control.** `d3d9_rtx.cpp:436–449` sends enabled D3D9 lights on a dirty state update through `rtx_context.cpp:1067–1071` to the scene manager. A GX light used to tint one material can become a scene light. Compare D3D-only, API-only, both and neither for one source. The directional, point and spot game-light filters in `rtx_light_manager.cpp:631–641` can help isolate contributions. Check nearby unrelated objects as well as the intended subject.

Test the [standard sky and light paths](../integration/Runtime.md#what-belongs-on-the-api) before extending the runtime. Switch each original contribution only with a working replacement and check loss of capability. Keep cloud shade, sky illumination, visible discs and exposure independently observable.

The [older atmosphere](../history/recovery/DusklightAtmosphere.md) and [lighting](../history/recovery/DusklightLighting.md) notes document candidate inputs. The [current general runtime](https://github.com/automata-rtx/dxvk-remix/blob/d70d39c9c8fa5e6006af4cf4bfa38e351e0ce3ec/documentation/GeneralRemix.md) owns exposure and tone mapping.
