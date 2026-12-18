# Twilight in Remix

Start with [current lighting](#live-room-lighting-and-vertex-colour), [sky and reflections](SkyLighting.md#twilight) and [coverage](#room-coverage). Authored ambient is deferred. The Phase 1 reference captures below use the original D3D12 renderer and DX9 with Remix before game bloom integration. The rendering changes proposed later in this guide were disabled or absent during capture. The existing [exterior film fix](Effects.md#twilight-film-in-hyrule-field) covers seeing a boundary from outside.

## Establish a reference

Use an uncleared profile, request automatic layer selection (`-1` in game code) and log the actual room, layer, environment layer, `dKy_darkworld_check()`, fog and bloom. Forcing layer 0 can suppress the sun and moon while loading the normal palette. The earlier [Eldin light check](CelestialLighting.md) established light eligibility only.

In Dusklight, [d_s_play.cpp](../../projects/dusklight/src/d/d_s_play.cpp) sets world state. Only 1 passes `dKy_darkworld_check()`. State 2 also describes places capable of Twilight. `d_com_inf_game.cpp::getLayerNo_common_common` normally selects layer 14 for active Twilight. Story events can override it. `d_stage.cpp` maps each room and layer through `EVLY` before loading environment tables.

**Raw examples.** GZ2E01 revision 0, weather pattern 0. These are table values before interpolation, overrides and display processing. Distances are game units.

| Stage and room | Layer → environment | Fog RGB | Start → end | Bloom entry |
| --- | --- | --- | --- | --- |
| Faron Woods F_SP108 / 0 | 14 → 14 | 155, 115, 141 | 3,000 → 6,000 | 1 |
| Faron Woods F_SP108 / 5 | 14 → 14 | 158, 120, 160 | 500 → 9,500 | 2 |
| Lake Hylia F_SP115 / 0 | 14 → 14 | 196, 110, 41 | 6,000 → 60,000 | 2 |
| Hyrule Field F_SP121 / 10 | 14 → 14 | 182, 120, 88 | −3,000 → 60,000 | 2 |
| Zora's Domain F_SP113 / 0 | 14 → 14 | 199, 118, 97 | 1,000 → 8,000 | 16 |
| Palace D_MN08 / 0 | 0 → 0 | 0, 0, 45 | 3,000 → 23,000 | 2 |
| Palace D_MN08 / 1 | 0 → 0 | 44, 50, 54 | 0 → 15,000 | 11 |

To reproduce, read `STG_00.arc/stage.dzs` with [files and members](../../scripts/survey_terrain.py). Follow `EVLY[room][layer]` → `Env#[room].pselect_id[0]` → `Col#.palette_id[0..5]` → `PAL#`. See [d_stage.h](../../projects/dusklight/include/d/d_stage.h). Across 61 valid room entries in 18 stages mapping layer 14 to environment 14, all six time slots agreed within each entry. There were 37 different combinations of fog RGB, range and bloom ID. Nine had negative starts and five ended beyond 65,504. This counts authored data, including potentially unreachable entries.

## Phase 1 reference captures

Use a separate no-save test profile for each run. In a diagnostic build immediately after the blank save initialization in `d_s_logo.cpp`, set the province's transformation bit with `dComIfGs_onTransformLV` and clear earlier provinces using `dComIfGs_onDarkClearLV`. Faron also needs the Ordon day 2 event bit `0x4510`. These are minimal synthetic story states for comparing environments. Leave the active province uncleared and let the game choose both layers. A blank profile alone can leave Link human.

| Stage, room, point, requested layer | Transform bit | Eye → target | Sample | Resolved fog RGB and range |
| --- | --- | --- | --- | --- |
| `F_SP108,0,3,-1` | 0 | (−15750,420,1150) → (−15760,150,−200) | 155 | 155,115,141 at 3000–6000 |
| `F_SP115,0,6,-1` | 2 | (−108170,−23140,49230) → (−106520,−23360,46550) | 300 | 196,110,41 at 6000–60000 |
| `F_SP121,0,8,-1` | 1 | (13950,1783,19343) → (13950,1590,18100) | 300 | 158,120,160 at 9000–60000 |

Use 1280×720 and a fixed 53° vertical FOV. Count calls at `bloom_c::draw` once the camera has that FOV, the fog end is positive, bloom is enabled and the particle count is nonzero. Field point 0 produced black frames with the correct layer flags but uninitialized environment values. Point 8 at the same location worked. Faron is letterboxed during the encounter. Capture before the enemy lands in front of the camera. Lake uses the drained basin.

**Verified in both renderers.** Across the 25 samples ending at each capture, logged game inputs matched within each pair. Both layers resolved to 14, world state was 1, celestial lighting was off and the game requested 200 squares. Fog matched the table. At capture, bloom threshold / radius / ratio were 40/60/135 in Faron, 45/82/115 at Lake and 45/57/115 in the Field. These values describe the game at the DX9 early return. They do not establish which effects reach the final image. The Remix tests used GT7, DLAA and frame generation off. Reject incomplete frames even when the game inputs match. One Lake attempt showed only UI and one Field process exited with an access violation after capture. Both retries exited cleanly.

## Haze and lighting

- **World distance fog.** Remix uses each surface's GX state. The [fog guide](Fog.md#temporal-stability) records the gate-edge motion test under DLAA and DLSS Quality. Check the per-draw trace when a surface differs from the room palette.
- **Lake Hylia water.** The drained basin uses the active Twilight palette and MA06 mask. See [water comparisons](Water.md#twilight-water) for the isolated colour and fog checks. Disabling GX fog also disables the display tint. For a daylight control, clear the province and verify layer 0, environment 0 and `dKy_darkworld_check() == 0`. Forcing layer 0 alone can leave the Twilight tint active.
- **Lighting.** Keep the game's celestial suppression and existing actor lights. The sky can light open spaces, but occlusion limits its contribution inside buildings. Keep sky illumination, distant lights, local fixtures and camera fill independent when testing them.

### Authored lighting inputs

Twilight disables celestial lighting. The game still combines ambient colours, room lights and a camera-relative light. Read the resolved values in `d_kankyo.cpp` at the active stage, room, layer, weather and time. `dKy_setLight` reads room light vectors. Check `dKy_lightswitch_check`, resolved `dungeonlight_col`, background influence and the actor/background-specific TEV path before treating these as physical sources. Ambient colours vary by receiver. They are useful artistic references, not calibrated radiometric values.

The following are the first two room entries in the diagnostic scenes. Positive elevations are above the target. RGB precedes the background influence factor.

| Room | Light 0 RGB and elevation | Light 1 RGB and elevation | Influence |
| --- | --- | --- | --- |
| Faron F_SP108 room 0 | 75/11/2 at −17° | 57/7/0 at −18° | 0.75 |
| Lake F_SP115 room 0 | 44/24/32 at +48° | 107/66/57 at −41° | 1 |
| Field F_SP121 room 0 | 50/13/7 at −41° | Black | 1 |
| Inn R_SP109 room 2 | 37/22/9 at +34° | 20/20/20 at −36° | 1 |

For the indoor control use `R_SP109,2,0,-1`, Wolf Link, Twilight layer and environment 14, automatic camera. At tick 300 eye was (−1265.7,180,−351.6), target (−1265.7,90,−531.6), FOV 53°, fog (14,29,32) from 1000 to 1800. The inn has additional palette entries including 72/39/0, 144/63/0 and 37/99/99. Avoid promoting every local entry to an infinite light or double-counting actor lights.

Useful controls from the original renderer trials include suppressing `dKy_twilight_camelight_set` alone and masking light palette slots 0–1 or 2–5 independently across the background and actor colour paths. Check the resolved colours at capture. On Remix isolate sky illumination at 0, 1 and 4 with fixed exposure. Do not infer missing illumination from a black raw material.

### Live room lighting and vertex colour

Implementation notes live with [the game](../../projects/dusklight/docs/RemixTwilight.md), [Aurora](../../projects/dusklight/extern/aurora/docs/RemixTwilight.md) and [the receiver](../../projects/dxvk-remix/documentation/DusklightTwilight.md). Use the matching pins together.

The paired [runtime](../integration/Runtime.md#hybrid-device-path) uses the following rules in active Twilight. Earlier comparison builds below are historical controls.

* [Dusklight](../../projects/dusklight/src/d/d_kankyo.cpp) reads up to six LGT records from the current room and resolved environment. Keep palette indices intact. Skip switched-off and black entries. Senses suppresses these lights. RGB starts at clamped live dungeon colour × background influence / 255.
* [Aurora](../../projects/dusklight/extern/aurora/lib/d3d9/twilight_lights.hpp) retains six handles, removes omitted slots at replay and releases all before SDK shutdown. The [runtime shader](../../projects/dxvk-remix/src/dxvk/shaders/rtx/concept/light/distant_light.slangh) changes distant surface samples only. Short reach permits leakage through distant blockers, including walls. Volume sampling and ordinary celestial lights keep their existing paths.

[Classification](../../projects/dusklight/src/dusk/twilight_lighting.hpp) uses the mean room spawn as an anchor. With no spawns, use the camera target for elevation and skip tests requiring anchor distance. Distant travel follows source to target. Positional lights follow the source per receiver. Evaluate these rules top to bottom.

| Source | Gain | Full diameter | Shadow reach |
| --- | ---: | ---: | ---: |
| Active spot with cutoff in (0°, 90°] | 0.10 / 0.12², SDK sphere falloff | Authored cutoff from axis | Normal |
| GX half-distance in (0, 100000) or within 10000 of anchor | 0.85 / (1 + (distance / D50)²) | 50° | 24 |
| Outdoor above room anchor | 0.065 | 26° | Normal |
| Outdoor below, GX_DA_STEEP within four authored radii | 2.40 / (1 + (distance / radius)²) | 45° | 24 |
| Other outdoor below | 0.85 | 70° | 24 |
| Indoor either direction | 0.85 | 50° | 24 |

Solve the GX distance polynomial at half intensity with reference brightness 0.99999. For a nearby light with no qualifying curve, use max(anchor distance, 500) as D50. This fits one point of gentle and medium attenuation. Spotlights use the authored axis, approximate cone softness and a sphere radius of 0.12 × clamp(positive GX half-distance or anchor distance, 100, 2500). The 45° case uses the raw radius as a tuned exception for broad lower lights.

The [camera fill](../../projects/dusklight/src/dusk/actor_lights.hpp) reads the active alpha-254 slot. Its sphere radius is 0.16 D and its power is gain × D² / 100. Outside, use gain 0.065 and cap the player distance used for compensation at 2,500. Inside, use 0.10 and bring the light to 155–170 units along the same vector to clear ceilings.

Rigid room shapes carry a scoped FIFO flag sampled at submission. [Aurora's classifier](../../projects/dusklight/extern/aurora/lib/gx/d3d9_decode.cpp) requires opaque lit vertex colour, texture × raster, the C2 cloud term and the 4× combine, optionally followed by the alpha tint. Water, overlays, skinned draws, dual UV blends and cutouts are excluded. On a successful draw mark, Aurora triples each vertex RGB channel with saturation and preserves alpha. Remix skips baked-light normalization for that draw. Restore the previous material immediately. No global option or texture changes are needed.

**Earlier two-slot checks.** Faron, Field, inn and lake submitted 2/1/2/2 room lights and marked 14/12/0/18 draws respectively. Counts describe these views only. The inn's one-stage wood is a negative control. At Lake Hylia, the upper cliff, lower wall and foreground mean display luma matched the targeted 3× trial within 0.1 on a 0–255 scale in the sampled rectangles. Check moving cameras, room transitions, missing spawn data and modded materials separately. Faron's clearing remains dark and the gold fence was visible before lighting. The Field horizon also clips with the comparison exposure.

**Isolation check.** With lighting fixed, disabling the vertex path changed mean luma by at most 0.5 in Faron and 8 in the Field across full 32×32 tiles at 1280×720. In the lake view 110 tiles darkened by more than 10 when enabled. The live build matched the earlier lake trial over rectangles (550,60)–(976,205), (550,260)–(976,337) and (796,471)–(921,518), excluding right and bottom edges. Use the matched GT7 settings below and hold the Remix bloom size at 62 for this comparison only. The game animates it normally.

### Room coverage

Run `python scripts/survey_twilight.py <disc> <nod.dll> <local.csv>` from the umbrella checkout. Default layer 14. Use `--layer 13` to inspect alternate tables. Story state, including the meteor event, can override layer selection. The [survey](../../scripts/survey_twilight.py) follows the pinned dark-world stage table, Field room filter, existing room archives and EVLY. The earlier 61-entry count used stage tables alone.

GZ2E01 rev 0 yielded 71 rooms in 21 stages. On layer 14, 57 resolve to environment 14 and 14 to environment 0. Of 202 records, 196 survive the six-slot cap (R_SP116 room 5 has 12). Four rooms have no records (F_SP108/14, F_SP122/16 and 17, R_SP109/0). Leave them empty. At first weather and time, 32 rooms have more than two nonblack slots. A separate compiled policy check with room spawn means classified the 196 as 59 distant, 94 positional and 43 spots before colour and switch gating. Across all 15 layer indices, counting each room/environment once, 508 records passed direction and parameter checks. This includes normal and potentially unreachable variants. Visual checks cover only selected rooms.

**In-game checks.** Synthetic no-save profiles as above, tick 300, 53° vertical FOV, 1280×720. Both Remix sides used DLAA, GT7 exposure 3, auto exposure off, local contrast on, shadows 1.25, sky gain 1, GX fog and bloom size held at 62. Disable room lights, camera fill and vertex correction together for the baseline. D3D12 animates bloom normally. All six views reported active Twilight and suppressed celestial lighting. Counts depend on the view.

| Stage, room, point, layer | Eye → target | Room lights / marked draws | Result |
| --- | --- | --- | --- |
| Kakariko Village `F_SP109,0,2,-1` | (−150,350,6050) → (−70,290,2350) | 2 / 14 | Better cliff separation. Street lacks the original golden highlights. |
| Zora's Domain `F_SP113,0,0,-1` | (−1100,340,270) → (−485,140,−1810) | 2 / 0 | Upward spot and warm positional source. Pillars brighter. Dark and discontinuous ice persists from baseline. |
| Palace `D_MN08,0,0,-1` | Automatic dialogue camera | 2 / 0 | Environment 0, no camera fill. Platform already too bright and further brightened. |
| Inn as above | Automatic | 5 / 0 | Two distant and three positional lights alongside three actor fixtures and camera fill. Check for overlap. |
| Death Mountain `F_SP110,0,2,-1` | Automatic | 5 / 9 | Three positional and two shaped spheres. |
| Lake as above | Fixed | 2 / 18 | Upper 26° and lower 45° retained. |

Use transform bits 1 for Eldin, 2 for Lanayru and 3 for the Palace test. Remaining checks include gameplay transitions, Senses, story overrides and overlap with actor fixtures.

## Earlier experiments

### Distant light experiment

Diagnostic builds only. At `dKy_setLight` in active Twilight, sample the first two switched-on candidates in room slots 0–1, omitting black colours. In these four rooms the distant entries are over 10,000 game units from the camera target. This is a test fixture, not a general classifier. Use normalized target minus source position for D3D9 light travel, and clamped `dungeonlight_col[i]` times `bg_light_influence / 255` for RGB. Keep the original elevations, including negative ones. The Field's second entry is black. No new ambient term, camera light, local room fixtures or per-light controls were added.

Both Remix columns use GT7 with local exposure factor 3, automatic exposure off, DLAA, sky gain 1, fallback off, game bloom and GX fog. Use the existing D3D9 directional slots with fixed intensity 0.85 and full diameter 160° (2.79253 radians). The wide cone lets part of a below-horizon source illuminate upward-facing surfaces. Separately, the test DLL placed each distant surface sample 24 units along its sampled direction instead of 100,000 in `distantLightSampleArea`. This lets light pass through farther blockers while retaining nearby occlusion. Volume samples kept the original distance.

The inn centre measured RGB (1.6,0.7,0.5) without the lights, (1.6,0.7,0.6) with ordinary visibility and (64,50,37) with shortened visibility. Faron gained light but shifted red. The Field changed modestly. Lake ground reached (246,198,112), losing the original cool foreground. Reducing the shared intensity to 0.12 at the lake brought the same patch to (83,66,48), still warm against the original (48,53,47). Test strength and colour balance before adding broad ambient fill.

Do not ship the experimental DLL. Its distance change applies to **all** distant surface samples, including ordinary daylight and indirect surface lighting. It can alter hit distances used downstream. Check motion, room transitions and contact shadows separately before adopting any scoped implementation.

### Directional shadows and the camera light

Further isolated trials used SDK distant lights. `angularDiameterDegrees` is the **full** cone angle. The outdoor test DLL kept the 100,000-unit sample distance for downward travel and used 24 for upward travel, classified by the centre direction before sampling. This restored shadow under Lake Hylia's platform. The inn used the short distance for both lights. These are experimental builds. The direction test has no knowledge of room type or light ownership. Keep ordinary daylight and unrelated lights out of any future implementation.

* The lake's initial distant-light control used 26° overhead, 70° below, shared gain 0.42. At the camera target the lower light is about 41° below the horizon, so a 35° half-angle cannot light a level floor there directly. Neither Faron nor the Field has a nonblack overhead entry in the test rooms. Preserve that distinction.
* For ordinary Twilight, `dKy_twi_wolflight_set` positions a light behind and above the camera. Read its live active slot in `field_0x0c18` with alpha 254. Keep the game gates, including Senses and Palace exceptions. Alpha 253 is a different effect. The measured lake RGB was 72/135/206 and the Field was 80/135/206. Game shading can further modify these per receiver.
* The trial used one SDK sphere with normal shadows. Let D be distance to the player pivot 60 units above the origin. Set radius to 0.16 D and pass power = gain × D² / 100 to `append_actor_light` with the live RGB. This keeps strength at the pivot roughly stable while adjusting softness. It approximates the game cone and attenuation. Test motion, occlusion and caps before adopting distance compensation. At the lake the original location spread the fill more evenly than moving it to 410 units. Gain 0.065 retained definition. At 0.18 the foreground glowed yellow after post-processing.
* With the same lights, exposure 3 and matching bloom parameters at the lake, GT7 Boost Local Contrast with Shadows 1.25 (default 2) changed the sampled ground from RGB (104,88,58) to (80,69,49). Check the dock and wolf as well as the sky before lowering shadows further. Avoid tuning global exposure from this lake view.

The 0.12 shadow comparison and the first two camera placements used different phases of animated bloom. Compare shadow shapes and coverage there. The 0.42 GT7 pair matched the full bloom payload. In the Field, dropping local exposure from 3 to 0.6 lost the ground while the horizon still clipped. Check the sky, distant geometry and bloom separately.

### Lake Hylia cliff lights

In the original renderer, disabling palette slot 0 darkened the ground and left the gold cliff highlights intact. Disabling slot 1 removed the highlights. At the reference camera, `F_SP115/R00_00.arc` → `room.dzr` → `LGTe` places the sources about 110,000 and 14,300 units from the look-at target respectively. Both have reference distance 10,000. The room path in `dKy_setLight_nowroom_actor` sets reference brightness 0.99999. Even with GX_DA_STEEP the light barely attenuates. Preserve the position when deriving incident direction. A physical point light with inverse-square falloff would change the brightness distribution.

At 1280×720, ray intersections against the room model alone predict a signed normal dot incoming light at (840,310) on `aa_MA16_TuchiKabe_v_x` of −0.69 for the fixed lower direction and +0.69 for the authored position. At (650,170) on `aa_MA16_IwaGake1_v` it changes from −0.21 to +0.92. The ground at (820,540) remains negative. These estimates use interpolated game normals before visibility or shading. Increasing a distant light's strength cannot recover a highlight where the entire cone is behind the face.

**Lake-only trial, no production runtime changes.** Keep the upper distant light at 26° and gain 0.065 with ordinary visibility. For the lower light use a 45° cone pointing toward the authored source from each surface, with 24 units of visibility. Retain the cone PDF and radiance normalization. Multiply the lower palette RGB / 255 by `2.40 / (1 + (distance / 10000)^2)`. This deliberately introduces more attenuation than GX to limit the upper cliff while lighting the nearer waterline. The test shader used a fixed source (−96027, −32812, 44523) and the sign of the original travel direction. A general implementation needs live source data and light identification. Leave volume samples unchanged.

Hold blue gain at 0.065, radius 0.16 D, GT7 exposure 3, automatic exposure off, Boost Local Contrast on, Shadows 1.25, sky gain 1, GX fog on and the same bloom payload (mode 3, params 02733e2d, multiplier 1). At tick 300 DLAA, mean display luma (0–255) at the upper cliff, wall above the water and foreground was 155 / 113 / 56 vs 98 / 48 / 71 for the distant control and 137 / 122 / 43 for the original renderer. Rectangles use x/y/w/h 540/54/435/148, 748/262/342/78 and 760/495/300/145. The original renderer used its own animated bloom. The wall's 5th–95th percentile spread improved from 14 to 73, still short of 122. Wolf and hut remain dark. Increasing lower diameter from 30° to 65° at gain 2.66 mostly affected the hut. Increasing upper diameter from 26° to 55° at gain 0.075 barely affected the cliffs. Verify motion and other viewpoints before generalizing.

### Lake Hylia vertex colour experiment

The lake's `aa_MA16_IwaGake1_v`, `aa_MA16_TuchiKabe_v_x` and `aa_MA16_tuchi_v_x` use lit GX vertex RGB. Their four-stage TEV sequence begins with texture × raster colour and includes a later 4× scale. Vertex alpha also feeds a colour mix. The matching Twilight palette has BG3 alpha 0 and the three base textures have opaque mip 0, so the mix should select the previous result here. Preserve alpha separately. Other palettes can differ.

Aurora passes the colour to D3D9 as diffuse. [Remix's opaque material shader](../../projects/dxvk-remix/src/dxvk/shaders/rtx/concept/surface_material/opaque_surface_material_interaction.slangh) normally divides RGB by its largest channel, then blends from white by `rtx.vertexColorStrength`. Strength 1 still loses brightness. Setting `rtx.vertexColorIsBakedLighting = False` bypasses both operations and applies the raw vertex multiplier before albedo gamma conversion. Debug 18 shows the colour **after** this choice. With normalization disabled, debug RGB at (650,170) and (910,163) matched the interpolated archive values (136,137,117) and (51,53,39). Debug 23 shows material albedo. Debug 32 precedes modulation.

With the two lights above unchanged, global raw RGB gave upper / lower / ground luma 80 / 73 / 23 and darkened the hut. A diagnostic applied `saturate(3 × RGB)` per vertex before interpolation, bypassing normalization only on the three materials and `aa_MA16_IwaGake1_v_x`. Luma was 131 / 117 / 57 and upper cliff spread rose from 67 to 77. Across 216 cliff patches, luma RMSE vs the original fell from 32 to 21 (11×11 windows, centres x=550..975 step 25, y=60..204 step 24 and 260..336 step 19). At 2.45×, luma was 121 / 112 / 50 and RMSE 23. This approximation clips bright vertex values. It does not reproduce the full TEV chain.

The scratch build matched four known packet sizes and used a spare render state to isolate them. The [live classifier](#live-room-lighting-and-vertex-colour) covers the three-stage Faron MA04 and Field MA00 variants. Field's IwaKusaBlend uses vertex alpha for a texture crossfade and the inn wood has one stage. Both remain outside the correction.

### Inn regression — texture upload ordering

Before judging indoor lighting, confirm wood grain on both the floor and counter of R_SP109 room 2. Both use the first opaque draw `aa_MA04_Ita_v`, texture `I_woodtile2`. Discard lighting comparisons where they are solid black in Remix raw albedo (debug view 32). Shading normals (16) were intact. The 128×128 CMPR texture decoded from the disc and the RGBA supplied to D3D9 both gave FNV-1a 32 `16f5f1e2`. Changing early draw order hid the failure. Changing it after load had no effect.

**Cause confirmed in the Remix runtime.** D3D9Initializer records a zero-clear on its own context. Unlock queues the pixel copy on the main context. With NGX initialization still pending at swapchain reset, the first geometry can complete deferred resolution setup. The failed queue trace captured `RtxContext::commitGeometryToRT → resetScreenResolution → Resources::onResize → RtxContext::flushCommandList`. This bypassed the ordering in `D3D9DeviceEx::Flush`. The submission queue received the wood copy before the clear for the same image, so the clear erased the uploaded pixels. The same executable also produced the reverse order and intact wood. The original successful launch had more time for NGX startup before reset. Its queue was not instrumented.

**Diagnostic builds only.** At frame 300, Twilight layer 14, 1280×720 DLAA, 160° diameter, gain 0.85, shortened shadows, no blue sphere, identical camera and bloom, the patch at (796,471) read RGB (20.7,17.7,14.6) when erased and (67.2,52.1,38.0) when intact. Submitting pending initializer work before `D3D9DeviceEx::EmitCsChunk` dispatched the batch restored the latter twice with unchanged draw order. No per-texture waits were needed. Both branches include the [general fix](../../projects/dxvk-remix/documentation/GeneralRemix.md#d3d9-resource-initialization) from `99b141b6`. Keep startup, resets and streaming workloads in regression checks.

## Bloom and colour

See [Bloom and post-processing](Bloom.md) for the source equations, exceptions, resolution test and Remix integration. Common Twilight presets combine a red-channel wash, a reduced base image and animated gold glow. Extract glow from the untouched capture. Compare the wash alone, glow alone and both at fixed exposure using the three scenes above. The reference captures use Dusklight's renderer, whose default Dusk filter scales differently from Classic.

## Floating squares and local effects

[wether_move_housi](../../projects/dusklight/src/d/d_kankyo_wether.cpp) normally seeds 200 squares from `Always` resource 0x5E. [d_kankyo_rain.cpp](../../projects/dusklight/src/d/d_kankyo_rain.cpp) batches upright rotating quads, with black colour endpoints and a distance alpha ramp from 800 to 1,625. Preserve the simulation, exclusions and depth. Check Palace rooms 0 and 11 against room 1 and check seasonal petals at the Fishing Hole.

**Black squares.** In the Lake Hylia capture the 200 quads arrived together (800 vertices, 1,200 indices) on texture `0x2164293a60d148ac`. This white mask is shared. A texture-wide particle tag also changes motion handling. Instead, `dKyr_drawHousi` uses C1 at both RGB endpoints where both colours are already black. Aurora translates that to a black texture factor, bypassing [baked vertex lighting normalization](../../projects/dxvk-remix/src/dxvk/shaders/rtx/concept/surface_material/opaque_surface_material_interaction.slangh) that could turn black white. Alpha stays TEXA × RASA. Leave the other colours alone.

**Motion check.** In an isolated `F_SP115,0,6,-1` layer 14 run, hold three opaque 12 px squares within the batch through frame 144, then move them horizontally by 2, 5 and 10 px/frame. Sample five central pixels at the old location. At 2 px/frame the first uncovered frame (148) differed from settled red by 25 → 1 levels with DLAA and 26 → 1 with DLSS Quality (8-bit). At 10 px/frame the Quality residual was still 9 levels. This controlled check measures a bright trail, not every source of temporal softness. Also check normal motion in the Field and keep the decoder regression `TwilightSquaresKeepBlackFactorAndIndependentVertexAlpha`.

Keep the animated gate (`d_a_obj_twGate`), portal (`d_a_kytag04`), Faron clearing emitters (`d_a_kytag08`), purple MA11 materials and Palace transformation mist (`d_a_kytag12`, `dalkmist_influence`) independent. Check the Palace mist as the player disperses it. A global fog pass cannot reproduce its gameplay boundaries.
