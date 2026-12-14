# Separating overlapping effects

Trace one effect at a time with original content. Source inspection establishes where state is written. Capture the actual GX operations, D3D9 stages and final image before deciding what to disable.

## Terrain shade and underwater state

The [Effect Remover experiment](https://github.com/automata-rtx/dusklight-mods/blob/3dee0c0a7dac7c16f4c44a11e705912d010fc458/mods/effect_remover/src/mod.cpp#L269-L382) suggests changing the red channel of TEV constant colour 1 for scrolling shade. The original mod targeted a different build.

- In both [Dusklight](https://github.com/automata-rtx/dusklight/blob/cc279a3f3098c91caedced0031e3462bdfa2373b/src/d/d_kankyo.cpp#L11447-L11473) and [TP](https://github.com/zeldaret/tp/blob/def29adbab12886082cd2d543d3cf71a7990894a/src/d/d_kankyo.cpp#L11387-L11413), `dKy_bg_MAxx_proc` tests the material name at byte 3. MA00, MA01, MA04 and MA16 share a colour write with red derived from `mFogDensity`.
- MA01 changes the alpha component, alpha comparison and depth writes when the camera enters water. Preserve those fields when isolating red. Test above water, through the transition and below it. Compare coverage and depth as well as colour.
- The write alone cannot prove that a given road uses this layer, or that a red value of 255 is neutral for its TEV stages. Trace a moving shade patch separately from the [road surface](DrawHandling.md#hyrule-field-roads). Check MA06 water and MA11 projection as controls.

## Mist, shadows and vertex colours

- `drawCloudShadow` in `src/d/d_kankyo_rain.cpp` branches on `mMoyaMode`. The path below 50 disables depth testing and selects additive or alpha blending. Inspect mist cards separately from scrolling terrain shade. Compare ordinary haze, additive weather and modes at or above 50.
- In `src/d/d_drawlist.cpp`, isolate simple discs from real-shadow generation and projection. Test 1, 4 and 5 casters, texture copies and framebuffer restoration. Skipping the entire controller can affect both paths. See [the earlier source trace](../history/recovery/DusklightRebase.md#shadow-suppression).
- Effect Remover also edits vertex colours when loading models. Before changing any stream, distinguish baked illumination from intentional tint, masks and alpha. Compare a forest floor, foliage and an animated model. Retain the original data for the renderer control.

## Environment, fog and lights

In both game trees, `dScnKy_env_light_c::setSunpos` in `src/d/d_kankyo.cpp` adds the camera eye to `sun_pos` and writes an offset to `moon_pos`. Subtract the eye only from the sun when deriving directions. Check validity for a missing camera and stage `F_SP200`, where updates can be skipped. Verify directions under pure camera translation and across dawn and dusk.

Capture the resolved palette after game overrides. Separate sky, cloud, haze, fog, local lights and exposure. Toggle each original contribution only when its replacement is active. Check room-light slot substitution by the sun or moon and particle lifetime before creating API lights. Compare missing and restored connections with the [runtime interface](../integration/Runtime.md).

The [older atmosphere](../history/recovery/DusklightAtmosphere.md) and [lighting](../history/recovery/DusklightLighting.md) notes document candidate inputs. The [current general runtime](https://github.com/automata-rtx/dxvk-remix/blob/d70d39c9c8fa5e6006af4cf4bfa38e351e0ce3ec/documentation/GeneralRemix.md) owns exposure and tone mapping.
