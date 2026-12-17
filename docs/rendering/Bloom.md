# Bloom and post-processing

**DX9 + Remix.** Use F1 → Settings → Video → Post-Processing → Bloom. Off disables the game wash and glow. Classic uses the GameCube filter. Dusklight uses the enhanced filter at a fixed reference height. Keep Bloom Brightness at 100% for initial comparisons. At 0% both filters retain their first glow pass.

For a disposable Eldin Field test, use a separate Dusklight user directory with a valid disc configured. Launch with `--backend d3d9 --stage F_SP121,0,8,-1 --cvar game.autoSave=false`. The [stage request](../../projects/dusklight/src/d/d_s_logo.cpp) starts from blank progress. [Automatic layer selection](../../projects/dusklight/src/d/d_com_inf_game.cpp) can then select layer 14. Human Link is possible. This is a lighting test, not a recreation of story progression. The previous [Twilight captures](Twilight.md#phase-1-reference-captures) used explicit transformation bits and fixed cameras.

## What the game asks for

The [presets and schedules](../../projects/dusklight/src/d/d_kankyo_data.cpp) belong to environment palettes. The [original resolver](../../references/tp/src/d/d_kankyo.cpp) and [Dusklight resolver](../../projects/dusklight/src/d/d_kankyo.cpp) mix two times across two environment patterns. The standard schedule holds slot 2 from 09:00 to 16:00 and slot 5 from 20:00 to 05:00, with transitions through the other slots. Boss rooms have a separate schedule.

| Preset | Threshold / size / density | Glow RGB | Base weight / mono alpha | Blend |
| --- | --- | --- | --- | --- |
| 4, 5 morning | 64 / 80 / 64 → 100 / 80 / 80 | 134,131,150 → 255,215,150 | 255 / 0 | Soft |
| 6 afternoon | 160 / 48 / 200 | 129,119,111 | 255 / 0 | Soft |
| 7, 8 evening | 100 / 64 / 96 → 96 / 94 / 96 | 255,96,0 → 105,134,165 | 255 / 0 | Soft |
| 9 night | 64 / 96 / 110 | 88,165,140 | 255 / 0 | Soft |
| 1 Twilight | 40 / 70 / 135 | 207,177,56 | 210 / 96 | Clear |
| 2 Twilight weak | 45 / 70 / 115 | 207,177,56 | 210 / 96 | Clear |
| 3 Wolf Senses | 0 / 64 / 48 | 96,186,236 | 255 / 0 | Clear |
| 11 Palace | 48 / 64 / 128 | 60,183,160 | 255 / 0 | Soft |

**Disc check.** Follow the [stage table procedure](Twilight.md#establish-a-reference) for GZ2E01 revision 0, pattern 0, reading the [palette byte at 0x30](../../references/tp/include/d/d_stage.h). Normal layer 0 at Faron room 0 uses 4/5/6/7/8/9. Lake and Field room 0 use 4/5/6/7/7/9. Faron room 5 uses 9 throughout. Palace rooms 0 and 1 use 2 and 11 respectively.

Among 61 valid room records mapping layer 14 to environment 14, all six slots agreed within each record. 47 used preset 2, 11 used 1, two used 16 (`F_SP112` room 1 and `F_SP113` room 0) and one used 7 (`F_SP104` room 1). These are authored entries. Gameplay reachability, weather and overrides can change the observed distribution.

- Wolf Senses selects 3. A subsequent scripted override can replace the end entries and blend ratio. The resolver restores the original ratio before mixing mono. Any nonzero soft preset among the four endpoints selects Soft. Threshold 255 normally disables glow. The [PC debug override](../../projects/dusklight/src/dusk/imgui/ImGuiBloomWindow.cpp) runs last.
- Active Twilight varies blur size by about ±20% using a sine with an irregular phase advance. Retain the game's result. Rechecking 25 consecutive samples per scene in the [paired logs](Twilight.md#phase-1-reference-captures) gave identical game inputs between renderers. Size ranged from 57–80 in Faron, 57–82 at Lake and 57–83 in the Field. Tint and mono stayed fixed. This checks the producer up to the DX9 early return.
- In the original, the starting room's `pselect_id[64]` gates scratch allocation. Glow requires both enable and a buffer. PC Classic checks a sentinel that persists across `remove()` on PC. Dusk checks enable alone. Mono can operate independently of glow. Off bypasses both.

## Source image and order

Compare [GameCube painter and bloom_c::draw](../../references/tp/src/m_Do/m_Do_graphic.cpp) with [Dusklight painter, draw and draw2](../../projects/dusklight/src/m_Do/m_Do_graphic.cpp).

1. The painter runs optional `motionBlure` and `drawDepth2` before the later filter and particle draws. The usual `retry_captue_frame` after fog and Darkworld particles provides the bloom source **C**.
2. More screen and indirect draws can change the live destination **D**. `F_SP124` refreshes C after the indirect list. Underwater or in `D_MN08`, an active glow or mono request refreshes C again. The copy skips paused frames.
3. Bloom modifies D before the final 3D list, 2D game particles, trimming, fades and HUD. The debug timer labelled “saturation add filter” does not establish another grading pass.

For bounded RGB values, approximate the GX texture combiner and blend units as follows. Divide byte colours including alpha by 255. Sample each image at the appropriate scale. Clamp intermediate results where the original clips.

```text
weight = saturate((C.r + C.g + 2*C.b) / 4 - threshold/255)
seed   = C.rgb * weight
base   = lerp(D.rgb, C.rrr * mono.rgb, mono.a)
glow   = filter(seed, size, density) * blend.rgb
factor = (mode == Soft) ? 1 - base : 1
result = glowEnabled ? saturate(base * blend.a + glow * factor) : base
```

The mono draw happens first on D, but the bright pass reads **untouched C**. Common Twilight mono is white at 96/255. A red surface brightens the green and blue channels during the wash. A blue surface loses blue during the wash yet contributes strongly to extraction. The 210/255 alpha then scales the underlying scene. Avoid substituting ordinary desaturation or applying the wash to the extraction input. These equations approximate the [dithered GameCube framebuffer](../../references/tp/libs/JSystem/src/JFramework/JFWDisplay.cpp), RGBA8 copies and fixed-point arithmetic.

## Filter comparison

| Path | Capture and extraction | Blur and reconstruction |
| --- | --- | --- |
| GameCube | Full frame 608×448, capture and seed 304×224 | Downsample to 152×112. Sum centre plus seven ring samples. Reduce to 76×56 and apply the same kernel while drawing back to 152×112. Mix this result into the first with alpha 64/255. |
| Dusklight Classic | Full mapped scene copy, fixed 608×448 offscreen workspace, 304×224 seed | Same two rings and grid. Second mix alpha becomes floor(64 × multiplier)/255. Horizontal UV offsets account for aspect. |
| Dusklight Dusk, default | Full mapped copy, half internal resolution seed | Five eight-tap rings without a centre, at 1/4 through 1/64. Four weighted additive upscales to 1/4, then composite. |

The original saves and restores part of the framebuffer for scratch work. Its `getZbufferTex()` storage holds colour during bloom. No depth read is required for that filter. Aurora [maps main-target copies](../../projects/dusklight/extern/aurora/lib/dolphin/gx/GXFrameBuffer.cpp) and keeps [offscreen dimensions](../../projects/dusklight/extern/aurora/lib/gx/gx.cpp) literal. Its DX9 copy path records a revision without supplying this image.

- GameCube and Classic use angle steps of 0x2492 in a 65536-unit turn. Each tap contributes density/255. Preset 1's eight taps can amplify a uniform patch by 4.24 before clipping in the first pass. Keep the clipping and the second ring.
- Dusk uses steps of 0x2000. Tap gain is `floor(255 × (16 × density/255)^(1/5) / 8) / 255`. The contribution from level i to i−1 is weighted by `floor(255 × (0.25 × multiplier)^(1/(i−1))) / 255` for i from 6 down to 3. The [brightness control](../../projects/dusklight/src/dusk/ui/graphics_tuner.cpp) at 0% leaves the first quarter-size glow in both modes. Use Off for a baseline.

## Resolution test

Vertical ring radius in UV is `size / 6400` on GameCube and Classic. Dusk multiplies it by `448 / internalHeight`. PC additionally scales X by approximately `(608/448) / viewportAspect`. At size 70 the Classic radius is 15.75 pixels at 1440p. Dusk's radius is 4.9 internal pixels. These describe tap positions. The whole glow also depends on filtering, clipping and level sizes.

**Numerical edge model, no GPU capture.** Measured mean distance into black where untinted glow falls to 0.10, in pixels and as a fraction of picture height. Dusk assumes internal height equals output height.

| Height | GameCube kernel | Dusk |
| --- | --- | --- |
| 720 | 18.4 px · 2.55% | 33.9 px · 4.71% |
| 1080 | 27.5 px · 2.55% | 30.0 px · 2.78% |
| 1440 | 36.7 px · 2.55% | 32.7 px · 2.27% |
| 2160 | 55.1 px · 2.55% | 30.9 px · 1.43% |

To reproduce, use a horizontal white-to-black step with edge heights `0.4 + 0.2 × (j+0.5)/128`, j = 0…127. Seed each half-size row with its white coverage before thresholding. Use preset 1 at size 70 and multiplier 1. Project each ring onto Y, linearly sample at texel centres with edge clamp, floor halved sizes and clamp sums to [0,1]. Interpolate the quarter-size result to find the crossing. This idealises the capture filter and omits framebuffer quantisation. Edge alignment affects individual results.

## Remix path

1. [Dusklight](../../projects/dusklight/src/m_Do/m_Do_graphic.cpp) samples the resolved game and user settings at `bloom_c::draw`. [Aurora](../../projects/dusklight/extern/aurora/lib/dolphin/gx/GXAurora.cpp) serialises the values into GX command 0x003F. [Replay](../../projects/dusklight/extern/aurora/lib/d3d9/device.cpp) submits the last snapshot after the FIFO drains and before the first draw can [trigger injection](DrawHandling.md#hud-and-ordering). Missing snapshots send Unset. Registration failure or a missing export leaves ordinary DX9 replay intact.
2. The optional [DusklightBloomV1 export](../../projects/dxvk-remix/src/dxvk/rtx_render/rtx_remix_api.cpp) takes the registered device, mode (0 Unset, 1 Off, 2 Classic, 3 Dusklight), packed parameters, blend and mono colours as 0xRRGGBBAA, and a float multiplier from 0 to 1. Parameter bytes from low to high are threshold, size, density and flags (bit 24 Soft, bit 25 glow enabled). The command stream copies this [state](../../projects/dxvk-remix/src/dxvk/rtx_render/rtx_dusklight_bloom.h) by value. The context checks frame ID and clears it after fallback injection so camera retries can use the same request.
3. [RTX context](../../projects/dxvk-remix/src/dxvk/rtx_render/rtx_context.cpp) suppresses stock HDR bloom for every valid request including Off. Missing requests restore stock behaviour. The game pass runs after final tone mapping and before lens effects, output conversion and HUD. It skips debug views and global tuning or disabled global tone mapping. Neither user.conf nor exposure settings are rewritten. Removing stock HDR bloom can change adaptation.
4. [Extraction](../../projects/dxvk-remix/src/dxvk/shaders/rtx/pass/bloom/dusklight_bloom_extract.comp.slang) averages the covered output pixels in display values before thresholding. [Filtering and composition](../../projects/dxvk-remix/src/dxvk/shaders/rtx/pass/bloom/dusklight_bloom.comp.slang) use the same reconstructed scene for C and D, including full-resolution red for mono. This approximates the original separation of capture and late screen draws. The pass returns linear display RGB with original alpha. Glow and mono are independent.
5. [Filter resources](../../projects/dxvk-remix/src/dxvk/rtx_render/rtx_bloom.cpp) are allocated on demand. Classic uses 224/112/56 rows. Enhanced anchors Dusk to a virtual 1080p image (540-row seed, then 270/135/67/33/16). Both grids track output aspect independently of DLSS input. The numerical Dusk column above describes the original PC implementation before this adjustment.

## Verification

The Aurora FIFO suite checked packet bytes and following-command alignment. Standalone Vulkan tests on an RTX 5090 ran the compiled shaders without the game. A centred horizontal step in 64-pixel-wide strips at 720/1440/2160 rows gave Classic widths of 20/40/60 pixels and enhanced widths of 17/33/50 at the 0.10 cutoff. These use preset 1 extraction, white tint, no wash and a single alignment. At 3440×1440 with preset 2 extraction the widths were 37 and 33. Solid-colour tests covered mono alone, both blend modes and reconstruction multipliers. Maximum absolute linear RGB error against the float calculation was below 0.0017 and alpha was preserved.

**Twilight comparisons.** Repeated the [three Phase 1 scenes](Twilight.md#phase-1-reference-captures) with Classic and Dusklight at 100%, GT7 and DLAA, using the previous exposure settings. All six retained runs matched the earlier Remix game inputs over 25 consecutive samples ending at capture. Checked the mode, parameters and successful DLL submission on each sample. Retry on a different blur phase even if the frame number matches. The earlier Remix control includes stock HDR bloom. It differs from selecting Off now.

- Hyrule Field regained a warm horizon, but the sky lost colour variation. In the 640×85 region at (320,62), red and green both reached at least 250/255 in 99.6% of Classic pixels and 99.4% of enhanced pixels, versus 25.1% in the original renderer. Distant geometry still lacks haze.
- Lake Hylia's rear wall stayed much darker than the reference with either kernel. Faron's bright barrier gained a strong gold halo while the clearing stayed dark. Check the underlying illumination, fog and barrier visibility before changing global glow strength.

**Remaining checks.** Lock exposure and compare Off, Classic and Dusklight directly. Check pause, transitions, normal morning/noon/night, Senses, Palace rooms 0/1 and underwater. Vary DLSS at fixed output, then check adaptation and measure GPU cost.

## Other effects

- **Focus blur.** `drawDepth2` responds to targeting, events and scripted focus. Classic uses paired diagonal offsets with a depth mask. Dusk offers a multiscale blur. DX9 skips the composite. Keep this conditional and before bloom.
- **Afterimages.** `motionBlure` samples a prior capture using a game matrix and alpha. [Actors](../../projects/dusklight/src/d/actor/d_a_b_bq.cpp) can animate the strength. A velocity blur cannot reconstruct that history. Keep it separate from ordinary camera motion.
- **Screen distortion.** The [underwater filter](../../projects/dusklight/src/d/d_kankyo.cpp) varies animation with camera movement. [Senses scent and certain mist effects](../../projects/dusklight/src/d/d_kankyo_rain.cpp) sample the projected framebuffer. [Particle resources](../../projects/dusklight/src/d/d_particle.cpp) can bind it as `dummy`. Test these individually before adding more scene copies.
- **Atmosphere.** [Floating squares and sun flare](../../projects/dusklight/src/d/d_kankyo_wether.cpp) are drawn packets. Distance fog, local mist and particles shape the image that reaches bloom. Restore them independently so glow strength does not compensate for missing haze.
