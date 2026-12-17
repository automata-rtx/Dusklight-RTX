# What the original sky lights

[Sky material path](Sky.md) · [Direct lighting](CelestialLighting.md) · [Runtime boundary](../integration/Runtime.md#what-belongs-on-the-api)

**Keep the game sky as the baseline.** It gives reflections a directional image and contributes colored light to diffuse surfaces and interiors. Daylight at the current sun setting dominates much of the field. Increasing the entire sky to fill a deep shadow can wash out the sky and reflections. Set exposure targets before deciding whether to replace the sky.

## Ownership in Remix

The [Dusklight profile](../../config/rtx.conf) selects GT7 for local tone mapping (`rtx.localtonemap.tonemapOperator = 3`). The general runtime keeps its own defaults. Leave exposure and grading adjustable. The older measurements below predate the switch. For sky comparisons lock exposure and keep the operator, shadow and highlight levels fixed. Check the visible gradient, reflected sky and shaded ground separately.

In [Sky Tuning](https://github.com/automata-rtx/dxvk-remix/blob/c3073527bbf630339a3fa60bd86d749cbd54ef25/documentation/GeneralRemix.md#sky-tuning), **Sky Brightness** (`rtx.skyBrightness`) sets the visible sky and the base for lighting. **Sky Lighting Multiplier** (`rtx.sky.lightingMultiplier`) scales this base for lighting and reflections together. Both default to 1. Search under `src/dxvk`.

| Path | Consumer |
| --- | --- |
| Visible background | `rtx_render/rtx_composite.cpp` fills `compositeArgs.skyBrightness`. In `shaders/rtx/pass/composite/composite.comp.slang`, `applySkyContribution` uses it for the screen matte or directional probe, including foreground fades. |
| Rays leaving the scene | `rtx_render/rtx_context.cpp` fills the ray constants. `shaders/rtx/algorithm/integrator_indirect.slangh` multiplies the directional probe by that brightness on a miss. Also check `geometry_resolver.slangh` for reflections and cache updates and `concept/light/environment_light.slangh` for volumetric sampling. |
| Display response | `rtx.tonemappingMode` selects global (0) or local (1). `rtx.autoExposure.enabled` changes adaptation. Global exposure bias in `rtx_tone_mapping.cpp` is in stops. `rtx.skyUseProbeForPrimaryRays` changes the visible sample source while retaining the multiplier. |

The early experiments below used a temporary split. The shipped code path in general commit `b0cd2645` and integration commit `c3073527` uses the same two constant buffers without a shader change. At fixed noon and global exposure, moving the multiplier from 1 to 4 kept visible sky near 0.156 and moved the sky mirror from 0.055 to 0.201. Master 0.5 with multiplier 2 gave 0.080 and 0.055. Verified both primary modes, config startup and live changes. One late background dip did not reproduce. Compare repeated steady intervals.

## Twilight

The Dusklight branch takes the game's actual [sky layers and palettes](Sky.md) and [active Twilight flag](Twilight.md#establish-a-reference). Use **Sky Tuning** in Remix. There are no stage-specific multipliers. Preserve the original colour of each cloud, haze layer and dome, including the unusual Palace palette. Keep the general controls at 1 when comparing defaults.

| Control | Default | Effect before exposure |
| --- | ---: | --- |
| Twilight Sky Brightness (`rtx.dusklight.twilightSkyVisible`) | 0.45 | Visible background × master brightness × 0.45 |
| Twilight Sky Lighting (`rtx.dusklight.twilightSkyLighting`) | 1 | Sky misses × master brightness × general lighting multiplier × 1, including reflections |

The two Twilight scales are independent. Changing the visible control needs no compensation on the lighting control. Exposure and bloom can still affect the displayed result. [Empty Twilight sky lists](../integration/Runtime.md#hybrid-device-path) suppress both signals, including in the inn. The defaults leave normal-world gains alone. Complete cloud coverage can change outdoor lighting in either world.

**Coverage.** Fixed views in Hyrule Field, Faron Woods, Lake Hylia, Kakariko Village and Zora’s Domain reported an active sky on layer 14 with environment 14. The Palace entrance used environment 0 on layer 14, including reflected clouds. Its lit floor remains too warm and the central glow clips. The inn reported empty sky despite a valid palette. Normal daytime Field retained its sky with both Twilight gains at zero. These were separate launches. Verify transitions and moving cameras separately.

### Reproducing the comparison

Use the [Twilight cameras and synthetic story state](Twilight.md#establish-a-reference). Confirm active Twilight, the resolved environment layer and camera before sampling. Remix used 1280×720 DLAA, fixed GT7 exposure 3, local contrast on, shadows 1.25, GX fog and bloom size held at 62. D3D12 used its animated bloom. These are comparison conditions. Keep player settings intact.

* Look up from the Field camera to (13950, 2120, 18100) at tick 300. The dark opening at x640 y100, 95×54, measured 121 in D3D12. Visible gains 0.40, 0.45, 0.50 and 0.65 gave about 105, 118, 129 and 163. These are weighted **display byte** means. The brightest horizon still clips. Check the dark mountain silhouettes separately.
* Return to the normal Field camera. At x796 y471, 125×47, full clouds raised the ground from 93 to 120. In the lake view the same region rose from 57 to 74. Lowering lighting to 0.72 brought the lake to 61 but also darkened Kakariko. Preserve shadow detail and reflection headroom while the materials lack authored PBR properties. The village skyline and shaded buildings still need investigation.
* In the upward Field view, individual and batched full clouds had 548 median sky vertices and 89 versus 8 median sky draws at ticks 110–289. Seven sampled display luma means differed by less than one level. Timing the CPU submission alone cannot establish GPU cost.

## Fixed-view tests

US GameCube, Dusklight `7880118970`, Aurora `26d13ad`, 1280×720, [Field camera and palette](Sky.md#regression-checks). Use the starter config, distant fixed intensity 5, no fallback or light retention, and skip post-injection HUD for sampling. Hold noon, log the actual camera and palette, and vary brightness via `SetConfigVariable` in a disposable profile. Keep the angle, cover and visible sky region matched. The screenshots and the harness are local test outputs.

All tables use **display-relative luminance**. Decode 8-bit backbuffer RGB with the sRGB transfer function, weight by (0.2126, 0.7152, 0.0722) and average the pixels over five presentations four frames apart. White is 1. These values include tone mapping and temporal history. Do not convert differences into physical irradiance or percentages of path energy.

### Sun on, fixed global exposure

Temporary Remix SDK meshes from left to right were a rough neutral sphere, a polished metal sphere, an exposed gray panel and an identical panel in a five-sided recess. A variable reflected sky is easy to see even when diffuse changes are small.

| Sky brightness | Sky | Reflected sky | Exposed panel | Recess | Foreground |
| --- | ---: | ---: | ---: | ---: | ---: |
| 0 | 0.0009 | 0.0138 | 0.2645 | 0.0260 | 0.2541 |
| 1 | 0.1558 | 0.0760 | 0.2635 | 0.0253 | 0.2616 |
| 4 | 0.4904 | 0.2009 | 0.2639 | 0.0298 | 0.2693 |

The recess returned to 0.0291 at 1 after the bright step. Its small changes are comparable to run history. At 4, 17% of the visible sky sample had a channel at or above 253. With local tone mapping and automatic exposure the recess went from 0.0251 at 1 to 0.0214 at 4 and back to 0.0260 at 1. The brighter sky can make shadows appear darker.

### Separate visible and secondary brightness

With the temporary split, moving secondary brightness from 1 to 4 held the noon sky near RGB (89,110,146). The reflected patch went from 0.0777 to 0.2081. At 16 the recess reached 0.0407 while 74% of the reflected patch hit the near-clipping threshold. A split still scales reflections along with diffuse lighting.

For a second pass disable both directional slots while keeping the sky geometry, clock and palette. Hold each setting longer to reduce history. These patches stayed in the same view.

| Secondary brightness | Upper matte sphere | Lower matte sphere | Exposed panel | Recess | Foreground |
| --- | ---: | ---: | ---: | ---: | ---: |
| 0 | 0.0068 | 0.0044 | 0.0042 | 0.0030 | 0.0070 |
| 1 | 0.0149 | 0.0064 | 0.0094 | 0.0039 | 0.0168 |
| 4 | 0.0372 | 0.0144 | 0.0249 | 0.0078 | 0.0477 |

At 1 the upper sphere averaged RGB (30,32,45) and the underside (20,18,21). In a separate direct-light-off time sweep the reflected sky changed from blue at noon to warm at 17:00 and dim at midnight. The upper sphere followed the color shift. The test establishes directional contrast and palette response. It cannot establish atmospheric accuracy or isolate the contribution of the visible sun disc.

### Reflected sky versus brighter surroundings

Repeat at fixed noon with the temporary split. Replace the two panels at x = 755 and 985 with the polished sphere material, tilt them −45° and +45° about camera X, and sample their centers using the rectangles below. The first sees open sky and the second sees ground. Keep global exposure fixed. Hold each step for 53 updates and average presentations 31, 35, 39, 43 and 47. The camera and resolved palette stayed stable.

| Secondary brightness | Sun | Visible sky | Sky mirror | Ground mirror | Foreground |
| --- | --- | ---: | ---: | ---: | ---: |
| 1 | On | 0.1555 | 0.0553 | 0.4425 | 0.2669 |
| 4 | On | 0.1554 | 0.2022 | 0.4603 | 0.2858 |
| 1 | Off | 0.1553 | 0.0547 | 0.0289 | 0.0205 |
| 4 | Off | 0.1559 | 0.2089 | 0.0705 | 0.0461 |

Both effects occur. A reflection ray escaping to the sky samples the scaled probe directly. A reflected object responds to its own lighting, including sky bounce. Switching off sunlight at 1 reduced the ground reflection by 93% while the sky reflection changed by about 1%. The two gains share a sky input, not a final reflection multiplier. Neither flat mirror experiment establishes an ideal exposure or the gain for rough materials. Recheck these controls before introducing a separate diffuse adjustment.

### Interior and exposure checks

- **Link's house**, `R_SP01,4,0,0`, noon, no test meshes. The game's celestial eligibility check was false. Five sky draws still reached Remix. With fixed global exposure, the lower screen region measured 0.0012, 0.0079, 0.0204 and 0.0013 at shared brightness 0, 1, 4 and 0. This confirms sensitivity in this room. The controlled recess isolates cover better than an assumption about a specific window or light leak.
- **Field without test meshes**, original lights active. At midnight global fixed exposure gave 0.0402 on the foreground. Global automatic exposure gave 0.2054. Local fixed and automatic gave 0.0403 and 0.2167. At 17:00 the global fixed and automatic readings were 0.0691 and 0.1609. About 58% of the sampled sky approached clipping with global automatic exposure at 17:00. Check adaptation across transitions before choosing settings.

### Repeat the comparison

- Put the test objects 155 game units in front of the camera. Project centers to x = 295, 525, 755, 985 and y = 335. Radius or half-width is 80 pixels at that depth. Recess walls extend 1.45 half-widths toward the viewer. Use gray albedo 0.5 and roughness 0.95, or metal albedo 0.95, metallic 1 and roughness 0.025. Use independent mesh handles and destroy them before SDK shutdown.
- Sample rectangles given as (center x, center y, width, height). Sky (832,74,384,92), reflected sky (525,301,36,18), upper and lower matte (295,285 and 295,385, each 34×24), exposed (755,335,50,50), recess (985,335,36,36), foreground (655,591,870,110).
- For the shared test sample presentations 31–47 of 52 updates per step. For the extended no-direct test sample 47–63 of each 69-update block. The rows above use blocks 3, 6 and 8, after holding 0 for three blocks, 1 for three and 4 for two. Discard later windows if the idle camera moves. Check live transforms and cloud coverage on every rerun. The dark baseline can keep fading for several blocks.

## Next decision

Leave both gains at 1 for now. When revisiting the sky, check exposure at night, dawn and sunset. Check polished and rough reflections, diffuse fill and a covered receiver together. If the desired fill still requires excessive reflections, investigate the probe's angular distribution, dynamic range and indirect sampling before replacing the visible sky. Any scattering prototype should use the [resolved game inputs](Sky.md#where-the-colors-come-from), preserve special environments and keep a reversible comparison against the original layers.
