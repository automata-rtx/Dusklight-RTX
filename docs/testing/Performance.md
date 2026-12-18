# Four-scene performance benchmark

[Acceptance checks](Acceptance.md) · [Measurements](PerformanceBaseline.csv) · [Runner](../../scripts/performance/run.py)

Use this for a warm, stock-content comparison at a fixed output resolution. Startup, room loading, cold shader caches and long traversal require separate measurements. Avoid concurrent builds and overlays.

## Reproduce

Use Windows x64, Python 3.11+, NVIDIA's nvidia-smi on PATH and an x64 Visual Studio developer shell. Start at the umbrella root. Use a fresh scratch output directory for each build. The example uses the local MSVC/Ninja RelWithDebInfo tree. The build needs compile_commands.json, the retained linker response file (Ninja -d keeprsp), the runtime DLLs and both configuration files in the game folder. Rebuild the game normally before relinking if its sources changed.

~~~powershell
$game = "../.remix-build/game"
$out = "../.remix-build/bench-v1"
$config = "../.remix-build/actor-ab/profile/config.json" # or a local profile with backend.isoPath
python -B scripts/performance/build.py $game $out
foreach ($batch in "a","b") {
    python -B scripts/performance/run.py $out $config $batch field lake faron camp
    if ($LASTEXITCODE) { throw "Inspect the failed run before continuing" }
    python -B scripts/performance/report.py "$out/$batch/field" "$out/$batch/lake" "$out/$batch/faron" "$out/$batch/camp"
    if ($LASTEXITCODE) { throw "Inspect the rejected sample" }
}
~~~

Each batch requires a new alphanumeric name. The probe compiles temporary copies of five translation units and links them with the existing game objects. Hooks check expected source text. Review them when a pin changes. The benchmark executable requires the runner. Keep it separate from playable builds. No save is loaded. Only the disc path is read from the supplied profile. Keep local configs and logs private.

## What runs

The runner requests unlimited game interpolation, no autosave, muted audio and a windowed 3440×1417 output. Remix uses the copied configs. The recorded setup used Custom graphics, DLSS Quality, Ray Reconstruction F and frame generation off. Effective presentation was FIFO even with the game VSync preference disabled. Check the effective runtime settings and compare file hashes before interpreting a regression. Profiles, game logs, process CPU samples, GPU samples, raw frame records and summaries stay under the batch folder.

| Scene | Stage, room, spawn, layer | Clock | Workload |
| --- | --- | --- | --- |
| Hyrule Field | F_SP121,0,8,0 | Noon | Open terrain and distance |
| Lake Hylia | F_SP115,0,0,0 | Noon | [Full lake](../rendering/Water.md), reflections and transmission |
| Faron Woods | F_SP108,0,3,0 | Noon | Forest and cutout vegetation |
| Bulblin Camp | F_SP118,1,1,0 | 22:00 | Fire, enemies and particles. Infinite hearts keeps combat from ending the run |

Blank progression clears the three Twilight regions and sets the Faron day-two flag where relevant. The clock is held to within a simulation step. After the current launch logs the applied Ray Reconstruction override, the probe allows six seconds to settle. Each phase uses elapsed time and excludes intervals crossing its boundaries.

| Seconds | Phase |
| --- | --- |
| 6–16 | Fixed camera, live simulation |
| 16–28 | Two six-second translation and pan loops through the same view |
| 28–30 | Return to the game camera. Excluded from scores |
| 30–38 | Native follow camera. Full forward and reverse stick input alternating every two seconds |

Camera sweeps isolate view changes. The player phase can look in a different direction and includes simulation, collisions and combat. Actor AI, particles and weather can vary. Compare the same phase across runs. Check the measured camera and player spans, room, clock, draw counts and active effects. The report rejects invalid presentation status, unexpected stage state, stalled simulation, missing movement or absent lake/camp workloads. For a new route confirm framing in game as well.

## Reading the data

- Frame time is the QPC interval between consecutive entries to Aurora's PresentEx call. It includes application pacing and waits. It does not measure displayed frames, input latency or individual GPU passes. The probe buffers frame records in memory until the route finishes.
- FPS uses total intervals divided by elapsed time. The 1% low is 1000 divided by the mean duration in milliseconds of the slowest ceil(N/100) intervals. Percentiles use inclusive linear interpolation. over16 and over33 count intervals above 1/60 and 1/30 second respectively.
- GPU is median device utilization sampled at 500 ms. Peak memory covers the whole device. CPU is process CPU seconds per second sampled at 250 ms, expressed in logical cores. Neither counter attributes a bottleneck to a particular thread or shader.
- Draws count queued Aurora draws before filtering. Particles count particle vertex submissions and water counts matched water surfaces. These columns report phase medians. Camera and player spans are horizontal bounding-box diagonals in game units.

## Baseline at umbrella 864c6bc

GZ2E01 revision 0, Ryzen 7 7800X3D, RTX 5090, driver 621.47. The [CSV](PerformanceBaseline.csv) contains 27 phase summaries from two accepted launches per scene plus a third camp check. Excluded an exploratory drained-lake viewpoint on the full layer and a camp run where Link failed to move. SHA-256 prefixes for the measured inputs were `bb3551db76f4ef05` (rtx.conf), `2a00c54dda4203fc` (user.conf) and `5e5d756d56ab7f81` (d3d9.dll).

Bulblin Camp slowed around seconds 32–34. In all three player runs, queued draws rose from roughly 350 to 950 and GPU utilization fell while frame time rose. During seconds 33–34 the probe logged 56, 56 and 51 presents. Across the three eight-second player phases, 316 of 1,684 intervals exceeded 16.67 ms. Faron stayed near 99% GPU utilization. Use these short runs as comparison points.

## Bulblin Camp CPU profile

At the same pins, the dominant measured cost was the small-mesh CPU branch of [RtxGeometryUtils::dispatchSkinning](../../projects/dxvk-remix/src/dxvk/rtx_render/rtx_geometry_utils.cpp). Aurora sends indexed vertex blending to D3D9. Remix independently chooses CPU skinning for eligible mapped geometry of at most 256 vertices with no pending GPU writes. Its loop calls [writeToBuffer](../../projects/dxvk-remix/src/dxvk/dxvk_context.cpp) separately for every position and normal. Each small aligned write goes through updateBuffer, which includes resource and barrier bookkeeping and records [vkCmdUpdateBuffer](../../projects/dxvk-remix/src/dxvk/dxvk_cmdlist.h). These are command recordings, not individual queue submissions.

Means in two one-second windows of the same instrumented run, in milliseconds per frame unless stated. Time zero is the start of warmup. These windows cover the second and fourth seconds of player input.

| Measurement | 31–32 s | 33–34 s |
| --- | ---: | ---: |
| Application frame interval | 11.25 | 18.26 |
| Application waiting for GX completion and texture trim | 2.17 | 4.36 |
| Aurora D3D9 replay | 1.28 | 2.74 |
| Reflex sleep | 6.34 | 0.04 |
| Frame latency fence plus previous present synchronization | 0.18 | 9.21 |
| Remix command thread geometry commit | 7.70 | 16.33 |
| Of which CPU skinning loop and setup | 6.39 | 13.65 |
| CPU-skinned batches | 206 | 400 |
| CPU-skinned vertices | 12,955 | 26,987 |
| Two-colour draw commits, inclusive | 0.18 | 0.44 |

The application and Remix command threads overlap. Adding their durations would count time twice. Command thread work was grouped at RTX injection by QPC time, including only groups with geometry commits. The previous present waits can cover earlier work. In the slow window, 54 application presents and 55 populated command groups landed inside the boundaries. A rotating 1-in-32 sample of vertices gave about 504 ns for the pair of write calls versus 39 ns for the math. Treat that ratio as approximate because timer reads affect short spans. No per-pass GPU times were measured.

Five passes gave 17.27–18.33 ms application intervals during the slow second. The first timed the game with the original DLL. Four additional runs used isolated, temporary runtime probes around PresentImage, commitGeometryToRT, scene preparation and finally dispatchSkinning. Even the coarse command timer without per-vertex sampling measured 15.31 ms of geometry commits. The stock-runtime baseline and profiled runs agree on where the slowdown occurs. AI and camera motion cause greater variation later in combat.

### Are stationary objects driving the spike?

Aurora's `d3d9_decode.cpp` keeps single-matrix draws rigid. Multiple GX matrix slots can describe pieces that move independently even when each vertex uses just one matrix. Remix's `finalizeSkinningData` also collapses single-bone draws. On an existing entry, `processGeometryInfo` can reuse geometry when position, index, vertex shader and bone hashes match. The bone hash compares exact matrix bytes, so a changed hash alone says little about actual movement.

Two additional diagnostic runs compared CPU outputs at 33–34 s. In the first, 99.71% of processed vertices belonged to batches where only the bone hash changed among those four inputs. All 21,532 consecutive matches changed at least one output position. Matches required the same cache entry, input position and index hashes, vertex count and adjacent device frames.

The second run checked distances from every vertex to four vertices sampled at quarter intervals within its batch. A rigid transform preserves these distances. In 14,362 of 20,730 CPU batches, at least one distance changed by more than 0.1 game units (1 mm at the benchmark scale). Those batches accounted for 72.2% of CPU-skinned vertices. Every batch in that second used distinct matrices with one full-weight influence per vertex. Several independently moving rigid parts can produce this result. The test cannot identify individual actors or prove the remaining batches are static. Avoid inferring rigidity from a brief pause. These temporary probes add overhead and are excluded from timing baselines.

### Which actors account for the CPU work?

Each complete Bulblin body added 19 CPU batches and 1,369 vertices. The first pose capture averaged 6 bodies at 31–32 s and 15.24 at 33–34 s. Bodies alone explain 90.1% of the additional CPU-skinned vertices. These are submissions, including any actors obscured by other objects. The camera and combat AI change the precise count between launches.

| Actor and archive resource | CPU batches at 31–32 s | CPU batches at 33–34 s | Vertices at 33–34 s |
| --- | ---: | ---: | ---: |
| E_RD Bulblin body, `rd.bmd` #68 | 114 | 289.57 | 20,865 |
| E_RD separate bow, `rd_bow.bmd` #71 | 0 | 5.24 | 377 |
| E_WB boar, `wb.bmd` #46 | 0 | 13 | 1,010 |
| ALINK, Bmdl `bl.bmd`, `al_face.bmd`, `bl_head.bmd` | 92 | 92 | 4,741 |
| **Mean per populated command group** | **206** | **399.81** | **26,993** |

The original timed run had 55 groups in the slow second. The same breakdown reproduces its exact totals of 375, 395 and 415 calls with 14, 15 and 16 bodies, respectively, and 4, 5 and 6 bows. The pose captures recorded 21,590 and 20,730 CPU batches in this window. All matched by source position hash and vertex count. Identical outfit geometry can alias across archives. A separate live trace confirmed the specific outfit and actor IDs.

**Verification method.** In an isolated build, record the actor at `fopAc_Draw` and associate it with `J3DModel::entry`. Retain the association through interpolated frames. Resolve model data from `dRes_info_c::loadResource`. Carry the shape ID from `drawTaggedShape` through the FIFO, Aurora palette and D3D9 command capture to `dispatchSkinning`. All 529,031 CPU dispatches matched submitted draw IDs, indexed vertex counts and first/last position X bits. Group counts and vertex totals agreed with separate runtime counters. Independently decoding the disc's shape groups and reproducing Aurora's split yielded matching position hashes. The temporary actor trace measured 12–15 bodies during the slow second, averaging 8.91 ms of 11.54 ms inside CPU loops, up from 3.98 ms of 5.99 ms with six bodies. Per-body cost was about 0.65 ms on this system. These probe timings exclude other actor costs.

**Why 19 calls?** The body's 11 mixed GX groups include four using nine matrix slots. [Aurora's eight-slot split](../../projects/dusklight/extern/aurora/lib/gx/d3d9_decode.cpp) produces 20 batches and adds only two vertices. One 510-vertex group becomes 216, 278, 15 and 3 vertices. Only the 278-vertex batch stays above Remix's CPU threshold. Splitting shifts 234 vertices of this group onto the CPU. Across all 19 CPU batches, 637 of 1,369 vertex entries reference multi-joint envelopes in the original SHP1/DRW1/EVP1 data, with at least one in every batch. Resolve retained `0xffff` slots before counting. A single full-weight GX selector can reference an already blended matrix. Treating these batches as rigid props would lose animation.

### Repeat the application profile

Use the same build prerequisites as above, a separate output folder and the normal Remix DLL.

~~~powershell
$cpu = "../.remix-build/bench-cpu"
python -B scripts/performance/build.py $game $cpu --cpu
python -B scripts/performance/run.py $cpu $config check camp
python -B scripts/performance/stage_report.py "$cpu/check/camp"
~~~

[stage_report.py](../../scripts/performance/stage_report.py) checks that the wall-time breakdown agrees with the recorded PresentEx intervals, then writes stage_summary.csv. Columns from previous_present_ms through overlay_ms partition one main-thread interval. The event bucket includes polling, frame setup and UI. Drain includes end-of-frame preparation up to replay. The draw-group timers are nested within replay, and submit timings are nested within each group. Palette batches can turn one queued draw into multiple calls. A single missing or changed hook should be reviewed against the build pins. The application probe cannot see time inside the asynchronous Remix command thread. The runtime timings above were collected separately.

### Compute skinning result

The [project preset](../../config/rtx.conf) sets `rtx.forceGpuSkinning = True`. This routes the small draws through Remix's existing compute path. The general runtime still defaults to its original heuristic. Toggle only this setting for the comparison, restart, and keep the original eight-matrix palette. These measurements used the same game executable for both GPU trials, with pose logging off. The baseline pools three Camp runs. Frame counts below use the measured intervals, without generated frames.

| Bulblin Camp | Baseline | Compute 1 | Compute 2 |
| --- | ---: | ---: | ---: |
| 33–34 s FPS | 53.9 | 84.2 | 84.4 |
| 33–34 s p95 ms | 22.59 | 14.98 | 14.12 |
| Intervals over 16.67 ms | 119/160 | 2/83 | 1/84 |
| Median queued draws | 957 | 954 | 946 |
| 30–38 s FPS | 70.3 | 85.8 | 88.1 |
| 30–38 s p95 ms | 19.12 | 14.06 | 13.71 |

GPU utilization in the slow second rose from 70% to 98–99%. Expect less benefit on GPU-limited hardware. A single movement cross-check gave Field 102.3 → 108.3, Faron 80.5 → 82.1 and Lake 89.3 → 88.2 FPS. Lake p95 grew from 13.08 to 13.93 ms. Repeat those scenes before interpreting small changes.

A separate trial with the [ten-matrix option](../rendering/Identity.md) and compute enabled reached 84.8 FPS in the slow second. It used a different executable and the player and camera travelled less over the full movement window. No independent performance benefit established. Leave the option off for existing captures. The capture experiment separately verified ten active slots on nine meshes.
