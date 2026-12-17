# Twilight in Remix

The Phase 1 reference captures below use the original D3D12 renderer and DX9 with Remix before game bloom integration. The rendering changes proposed later in this guide were disabled or absent during capture. The existing [exterior film fix](Effects.md#twilight-film-in-hyrule-field) covers seeing a boundary from outside.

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

- **World distance fog.** Read the valid resolved `fog_col`, `mFogNear` and `mFogFar` from [d_kankyo.cpp](../../projects/dusklight/src/d/d_kankyo.cpp) after palette mixing. Respect skipped palette updates, signed starts, scene changes and Wolf Senses. `mFogDensity` comes from cloud shadow density. Preserve the separate [sky haze layers](Sky.md) and local mist.
- **Test DX9 first.** Aurora's `lib/d3d9/device.cpp` disables fog. Test one consistent linear fog state on perspective world draws. [Remix](../../projects/dxvk-remix/src/dxvk/rtx_render/rtx_scene_manager.cpp) picks the first unreplaced fog each frame. In a temporary test profile compare normal settings against `rtx.volumetrics.enable = False` with `rtx.enableFog = True`. Active physical volumes bypass ordinary depth fog and fog remapping defaults off. The depth path scales colour by 0.25 and drops fog entirely past `rtx.maxFogDistance` (65,504 by default). Check distant cutouts, alpha layers and camera turns. Restore settings afterwards.
- **If needed**, feed the resolved range and colour to the existing [Remix composite](../../projects/dxvk-remix/src/dxvk/shaders/rtx/pass/composite/composite.comp.slang). Compare camera-axis depth with ray distance near ultrawide edges. Avoid duplicate extinction, preserve sky misses, handle transparent surfaces at their own depth and exclude raster UI. Check the result under DLSS RR.
- **Lighting.** Keep the game's celestial suppression and existing actor lights. Inspect the sky probe first. F_SP121 room 0's two `LGTe` lights sit at Y = −99,999. Treat them as artistic cues. `dKy_twilight_camelight_set` and `dKy_twi_wolflight_set` supply a separate blue camera-relative light (alpha marker 254) when eligible, with exclusions including the Palace and Wolf Senses. If the foreground lacks separation, test restrained diffuse fill without a moving shadow or specular highlight.

## Bloom and colour

See [Bloom and post-processing](Bloom.md) for the source equations, exceptions, resolution test and Remix integration. Common Twilight presets combine a red-channel wash, a reduced base image and animated gold glow. Extract glow from the untouched capture. Compare the wash alone, glow alone and both at fixed exposure using the three scenes above. The reference captures use Dusklight's renderer, whose default Dusk filter scales differently from Classic.

## Floating squares and local effects

[wether_move_housi](../../projects/dusklight/src/d/d_kankyo_wether.cpp) normally seeds 200 squares from `Always` resource 0x5E. [d_kankyo_rain.cpp](../../projects/dusklight/src/d/d_kankyo_rain.cpp) batches upright rotating quads, with black colour endpoints and a distance alpha ramp from 800 to 1,625. Preserve the simulation, exclusions and depth. Check Palace rooms 0 and 11 against room 1 and check seasonal petals at the Fishing Hole.

Capture the actual texture hash and check other users before testing a particle tag. Verify opacity, water intersections and albedo independently. The default `vertexColorIsBakedLighting` normalization in [the material shader](../../projects/dxvk-remix/src/dxvk/shaders/rtx/concept/surface_material/opaque_surface_material_interaction.slangh) can turn black diffuse RGB white. If observed, test a black DX9 texture factor for proven equal-black endpoints, retaining the original texture and vertex alpha. Avoid a global setting change.

Keep the animated gate (`d_a_obj_twGate`), portal (`d_a_kytag04`), Faron clearing emitters (`d_a_kytag08`), purple MA11 materials and Palace transformation mist (`d_a_kytag12`, `dalkmist_influence`) independent. Check the Palace mist as the player disperses it. A global fog pass cannot reproduce its gameplay boundaries.
