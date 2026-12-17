# GX distance fog

The DX9 → Remix implementation targets opaque and alpha-tested camera hits plus [water with a paired MA06 colour layer](Water.md#twilight-water). **Visible fog and improved edge stability verified in Twilight Hyrule Field with DLAA and DLSS Quality.**

## First live comparison

The [Twilight reference cameras](Twilight.md#phase-1-reference-captures) loaded room 0, layer and environment 14 with Twilight active. At 1280×720 with DLAA, switching GX fog on produced no discernible distance haze in the Remix pairs. Faron Woods used 3,000–6,000, Lake Hylia 6,000–60,000 and Hyrule Field 9,000–60,000. These are environment inputs. Individual materials can differ.

At Hyrule Field frame 400 a diagnostic build reported 252 of 255 reordered surfaces carrying fog data, a 291-word table and an enabled shader flag. The display pass ran, but even a diagnostic colour write was invisible. The [G-buffer](../../projects/dxvk-remix/src/dxvk/rtx_render/rtx_pathtracer_gbuffer.cpp) bound slots 166 and 167 without declaring them in its managed shader parameter list. Both declarations were added after the captures. Keep the shader declarations, managed slots and dispatch bindings in sync. The standalone Vulkan test below supplies its own descriptors and cannot catch this omission.

## Hyrule Field retest

One corrected run matched the saved F_SP121 room 0 Twilight camera, 53° FOV, tick 300, fog RGB (158, 120, 160), distances 9,000–60,000 and bloom inputs. All three Remix traces had 215 world candidates in the first sampled frame. In the 1280×720 PNGs the distant ridge (x=283, y=213, 210×31, sampled every second pixel) averaged RGB (70, 59, 47) with fog off and before the fix, (255, 249, 180) after it and (255, 248, 180) in the original. This patch clips red. It verifies visible haze, not the full curve. The near ground (310, 510, 208×90) stayed at (108, 82, 58) across Remix captures. A dark wedge at the left skyline remains unexplained. The trace lists fog disabled for aa_Snow_lowMt_v, but does not identify which pixels it covers.

Andrew observed edge jitter around buildings during the retest. The original composite sampled the jittered mask at fixed pixel centres after ray reconstruction. A single capture cannot establish whether this accounts for all of the motion.

**Other Twilight cameras.** One 1280×720 DLAA capture each with the temporal correction verified warm haze in the Faron Woods passage (tick 155) and across the Lake Hylia cliffs (tick 300) against the earlier fog-off views. The Faron clearing remains dark with a bright barrier. The initial pass missed Lake Hylia's water. See the [water retest](Water.md#twilight-water). These stills do not test motion stability.

## Temporal stability

The [fog resolve](../../projects/dxvk-remix/src/dxvk/shaders/rtx/pass/bloom/dusklight_fog.comp.slang) runs in the existing pre-bloom dispatch. For DLAA and DLSS with or without Ray Reconstruction, use the same camera jitter as the upscaler. Following [Remix TAA](../../projects/dxvk-remix/src/dxvk/shaders/rtx/pass/temporal_aa/temporal_aa.comp.slang), add jitter divided by **render** dimensions to the output pixel's normalized centre. This also applies to TAAU and XeSS. The non-temporal path uses the current mask directly.

[History](../../projects/dxvk-remix/src/dxvk/rtx_render/rtx_bloom.cpp) stores only premultiplied fog RGB and coverage in two output-sized RGBA8 images (8 bytes per output pixel). Reproject with the dense primary motion vector in render pixels. Do not add jitter again. Limit history to the current neighbourhood, reduce its weight on moving edges with conflicting coverage and reject offscreen samples. Cuts, upscaler changes, input or output resizing, gaps and runtime resets invalidate history. Motion for reflections and newly revealed geometry can disagree with the first camera hit.

**Offline regression.** A local Vulkan harness fed the compiled shader a binary slanted edge with 64-phase Halton jitter, using 127×73 output and 127×73, 85×49, 64×37 and 43×25 inputs. Mean absolute frame-to-frame coverage change within 2.5 output pixels of the stationary edge fell by about 94% at each ratio after warmup. Mean coverage error against the reference edge also decreased at 0.25 and 1.5 output pixels of motion per frame. This exercises the mask resolve with synthetic motion, outside NGX.

**Live regression.** Compare the binding fix alone with the temporal correction, GX fog enabled in both. Use the Field camera above at 1920×1080 with Ray Reconstruction, bloom size held at 57 and 160 consecutive frames per run. For ticks 316–379, measure absolute changes in displayed luma (0–255) between frames. Use the same 1,909 gate pixels in all runs, selected in (1450, 330, 310×105) by gradient magnitude ≥8 on the median of the four temporal medians.

| Mode | Mean edge change, before → after | Mean FPS, before → after | GPU interval p95, before → after |
| --- | --- | --- | --- |
| DLAA | 4.25 → 0.55 | 103.1 → 103.4 | 10.33 → 10.27 ms |
| DLSS Quality | 4.48 → 0.60 | 159.7 → 161.2 | 6.88 → 6.93 ms |

Pan by adding 2 per frame to the target X up to +80, hold for 16 frames, then return by 5 per frame. At seven matching offsets (+10 through +70), the mean absolute difference 2–7 pixels outside the wall and tower dropped from 0.94 to 0.57 with DLAA and 1.47 to 0.55 with Quality. No visible duplicate outlines or persistent trails appeared on reversal or stopping. Camera cuts, resolution switches and independently moving silhouettes still need live checks.

Timings came from separate uncapped 2560×1200 runs with normal bloom animation and no frame readback. Sample 660 renders after 250 warmup renders, using CPU frame intervals and GPU timestamps around scene rendering. One run per build and mode supports a check for large regressions only.

## What the artists control

- [Stage data](../../projects/dusklight/include/d/d_stage.h) supplies RGB bytes and floating-point start and end distances in game units. These distances are separate from the camera clip planes. Follow [room and layer selection](Twilight.md#establish-a-reference) through the weather or scripted pattern to the palette. Sky colour and bloom have separate entries.
- [Environment code](../../projects/dusklight/src/d/d_kankyo.cpp) and the [pinned game](../../references/tp/src/d/d_kankyo.cpp) select time endpoints using 11 schedule intervals. `setLight` interpolates within each of two palette pairs, then across the room or pattern transition. Colour has integer rounding, additive tint, scaling and clamping. Distances can blend towards overrides. Actors and backgrounds can have their own room and transition state in `dKy_tevstr_c`.
- Camera immersion selects entries 8 or 9 except in D_MN08D and D_MN01A. Wolf Senses can force black with its own ranges. The [Lost Woods tag](../../projects/dusklight/src/d/actor/d_a_kytag01.cpp) blends towards −2,000 to 200 depending on position and view direction. [Sun visibility and lightning](../../projects/dusklight/src/d/d_kankyo_rain.cpp) modulate colour.
- `mFogDensity` is cloud shadow strength. Keep [sky haze](Sky.md), textured Moya layers (`drawCloudShadow`), MA11 mist, gameplay clearing effects and water absorption separate. Some can also receive GX fog.

On GZ2E01 revision 0, pattern 0, all 61 sampled room entries mapping layer 14 to environment 14 had constant fog across the first six time slots. **Nine room entries** start below zero and **five** end beyond 65,504. There are 36 unique fog combinations without bloom. With the same direct mapping check for layer 0, 77 of 144 entries vary with time. Lake Hylia room 0 includes a −50,000 start and a 200,000 end in different slots. Preserve signed values and full precision. These counts include potentially unreachable entries.

## Which draws receive it

[J3D](../../projects/dusklight/libs/JSystem/src/J3DGraphBase/J3DMatBlock.cpp) can write or patch the fog block. A block omitting fog writes can inherit state. Background [draw order](../../projects/dusklight/src/d/actor/d_a_bg.cpp) matters. Ordinary material setup skips type 0, changes 7 to black linear and colours 6 white. Later `dKy_bg_MAxx_proc` can set modes 6 or 7 again. [Ganon wall](../../projects/dusklight/src/d/actor/d_a_obj_ganonwall.cpp) sets black with 1,000 to 250,000. [Grass](../../projects/dusklight/src/d/actor/d_grass.inc) uses GF, flowers use GX and [particle groups](../../projects/dusklight/src/d/d_particle.cpp) differ. The [sky](../../projects/dusklight/src/d/actor/d_a_vrbox.cpp) requests GX fog but skips the forced material loop on PC. Check final state before inferring participation.

Offline check using [stage archive helpers](../../scripts/survey_terrain.py) on that disc. For each J3D2bmd3 stage member follow the MAT3 remap to the 0x14C initializer, read the big-endian fog index at +0x144 and resolve it through the table at MAT3 +0x68 (0x2C per record, type byte first). See [newFog](../../projects/dusklight/libs/JSystem/src/J3DGraphLoader/J3DMaterialFactory.cpp). Of 6,038 material entries across 746 models, 5,504 specified perspective linear and 534 disabled. 21 models contained both. F_SP121 R00_00.arc model.bmd has 27 linear entries including `aa_MA00_DethMtnWall_v` and four disabled including `aa_Snow_lowMt_v` and `bb_DM_enkei_v`. These are initial settings, not draw counts or screen coverage.

## Pixel reference

[GX](../../references/tp/libs/dolphin/src/gx/GXPixel.c), [J3D display lists](../../projects/dusklight/libs/JSystem/src/J3DGraphBase/J3DGD.cpp) and [GF](../../projects/dusklight/libs/dolphin/src/gf/GFPixel.cpp) converge at [Aurora BP registers 0xE8–0xF2](../../projects/dusklight/extern/aurora/lib/gx/regs.cpp). Use the [Aurora shader](../../projects/dusklight/extern/aurora/lib/gx/shader.cpp) as the PC reference. Register encoding alone cannot establish exact console pixel arithmetic.

1. Undo reversed depth where applicable. Evaluate perspective `a / (b − z)` or orthographic `a × z` using decoded coefficients and the original projected depth.
2. Multiply by the optional [horizontal range correction](../../projects/dusklight/extern/aurora/lib/gx/command_processor.cpp) before subtracting `c`. Aurora accounts for the viewport and centre, swaps adjacent table entries, divides by 64 and interpolates. With [table 0](../../projects/dusklight/src/d/d_kankyo_data.cpp) centred at logical X 320 in a 640-wide viewport, the factor rises from 1 at centre to about 1.030 at the edge.
3. Clamp to [0,1], apply linear, exponential, squared exponential or their reverse exponential variants. Blend the TEV result towards the fog RGB, keeping alpha, before framebuffer blending and [bloom](Bloom.md). For matching perspective projection and nondegenerate linear fog the approximate weight is `clamp((forwardDepth × correction − start) / (end − start), 0, 1)`. Use the writer's degenerate coefficients for equal endpoints.

## DX9 and Remix

[DX9 replay](../../projects/dusklight/extern/aurora/lib/d3d9/device.cpp) disables D3D fog. [Remix](../../projects/dxvk-remix/src/dxvk/rtx_render/rtx_scene_manager.cpp) selects the first unreplaced fog per frame. Its [depth path](../../projects/dxvk-remix/src/dxvk/shaders/rtx/pass/composite/composite.comp.slang) uses ray distance in HDR and yields to physical volumes. [Defaults](../../projects/dxvk-remix/src/dxvk/rtx_render/rtx_composite.h) scale colour by 0.25 and [drop fog beyond 65,504](../../projects/dxvk-remix/src/dxvk/shaders/rtx/pass/composite/composite.slangh).

The Dusklight runtime defaults to `rtx.dusklight.enableGxFog = True`. Set it to `False` for the control run. This also disables the Twilight water display tint, so use dry surfaces to isolate atmospheric changes. Keep D3D9 fog off. No stock fog or volumetric setting is required.

1. [Aurora](../../projects/dusklight/extern/aurora/lib/gx/d3d9_fog.cpp) captures the final register state for decoded draws before batching and reordering. It skips sky, orthographic, disabled, unsupported and degenerate cases. Only a confirmed MA06 murk layer can supply fog for merged water. It folds the original projection and viewport into the depth coefficients to avoid precision loss from subtracting nearly equal projected depths. A frame-local index travels with each draw.
2. Replay updates the optional [DusklightFogV1 export](../../projects/dxvk-remix/src/dxvk/rtx_render/rtx_remix_api.cpp) when that index changes. A null pointer clears the active state. The registered device copies the [72-byte record](../../projects/dxvk-remix/src/dxvk/rtx_render/rtx_dusklight_fog.h) synchronously. Missing SDK registration or export leaves ordinary DX9 replay available.
3. The [instance manager](../../projects/dxvk-remix/src/dxvk/rtx_render/rtx_instance_manager.cpp) uses the first main-camera draw for each instance this frame. Multiple draws merged into one instance therefore share fog. Retained instances without a current draw receive none. The [acceleration manager](../../projects/dxvk-remix/src/dxvk/rtx_render/rtx_accel_manager.cpp) deduplicates records in a separate table indexed by final surface order, outside geometry and material hashes.
4. The [primary hit shader](../../projects/dxvk-remix/src/dxvk/shaders/rtx/algorithm/geometry_resolver.slangh) evaluates the five GX perspective curves using forward view depth and range adjustment. It writes premultiplied display RGB and weight to a render-resolution RGBA8 image. Misses and excluded hits get zero. Shared surface indices can be overwritten for ray reconstruction, so the blend uses this dedicated image.
5. [RTX context](../../projects/dxvk-remix/src/dxvk/rtx_render/rtx_context.cpp) resolves and blends the mask after tone mapping, before game bloom extraction, even with glow off. It uses the same gamma convention as game bloom, preserves alpha and leaves raster HUD and indirect light transport alone. Watch for soft edges, banding and fog from underlying opaque surfaces affecting already-composited translucent layers.

## Collecting evidence

For a DX9 trace, set these process environment variables before launch. Choose a **new** CSV path with an existing parent. The defaults for first frame and frame count are both 1. Use an interval containing settled gameplay.

```powershell
$env:AURORA_D3D9_FOG_TRACE = Join-Path $PWD 'field-fog.csv'
$env:AURORA_D3D9_FOG_FIRST = '300'
$env:AURORA_D3D9_FOG_COUNT = '3'
```

After the run, use [check_fog.py](../../scripts/check_fog.py) from the umbrella root. Clear the three variables before normal play.

```powershell
python scripts/check_fog.py $env:AURORA_D3D9_FOG_TRACE --material aa_Snow_lowMt_v --material bb_DM_enkei_v --material aa_MA00_DethMtnWall_v
```

The trace counts successfully decoded and texture-bound GX draws before replay filtering. It includes original registers even for exclusions. `world` and `murk` indicate candidates for Remix. A skipped murk draw can supply the index for a different draw in its group. The index is local to a frame. J3D labels are optional, and these draw ordinals cannot be matched directly to Remix's post-batching draw ordinals. Compare the three reference cameras, Field mountain materials, negative starts, Senses and a daylight transition. Check silhouettes under DLAA and DLSS RR, motion, ultrawide FOV, bloom response, replacement hashes and GPU cost.

**Offline checks.** Aurora's `gx_fifo_tests --gtest_filter=*Fog*` includes a synthetic Field room 10 example. Use the trace variables with the single `*Fog_FinalRegisters*` case at frame 1 for a CSV smoke check. Remix's `test_dusklight_fog_transport` checks layout, validity, table offsets and frame changes. A separate local Vulkan test ran the extracted fog function and the compiled display filter on 4,550 synthetic pixels across five curves and disabled fog. Maximum display-channel error was 0.879/255. This test bypassed live hit selection, draw transport and upscaling.
