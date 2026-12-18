# Replacing a skinned character in RTX Remix

[Identity and animation](Identity.md) · [Link's replaceable parts](Link.md) · [Technical index](../KnowledgeIndex.md)

**Status.** Original Bulblin bodies and independent animations verified in OpenUSD and Bforartists. A loose USD mod now drives whole-body replacements in the Dusklight fork. Toolkit round-trip testing remains open. The Toolkit source review uses `6b89a02`.

**Goal.** Select a Bulblin body once in a capture, replace it with a differently modelled and weighted mesh, and see every Bulblin play its own game animation with its own equipment. Artists should be able to use their normal modelling tools and the standard Toolkit.

## Capture an editable Bulblin body

The [game hook](../../projects/dusklight/src/d/actor/d_a_e_rd.cpp) records original world-space joints for ordinary E_RD bodies at simulation submissions. The [reader](../../scripts/characters/j3d.py) recovers the matching static mesh from the local game disc. The [exporter](../../scripts/characters/capture.py) combines these offline. This avoids inferring joints from per-draw palette numbers. No GPU readback or runtime mesh merging is required. The standard Remix capture remains separate.

From the umbrella root, use a Python environment with NumPy and usd-core (verified with OpenUSD 26.11). Use a fresh private directory outside version control. Replace the disc path with the one used for play. Use an unmodified USA disc and model for this proof. The script does not reconcile model replacements with the disc.

~~~powershell
$game = (Resolve-Path ../.remix-build/game).Path
$disc = "D:/Games/GZ2E01.iso"
$work = (New-Item -ItemType Directory "../.remix-build/camp-rig").FullName
$poses = "$work/poses.jsonl"
$env:DUSKLIGHT_BULBLIN_POSES = $poses
try {
    Push-Location $game
    try { & ./dusklight.exe | Out-Host } finally { Pop-Location }
} finally { Remove-Item Env:DUSKLIGHT_BULBLIN_POSES }
python -B scripts/characters/tracks.py $poses --minimum 60
~~~

Enter Bulblin Camp, keep two regular bodies in view, then exit. Recording requires a new file and flushes every submission. Keep it off for performance tests. The proof used interpolation off, 30 simulation ticks per second and replacement assets disabled. Select two overlapping actor intervals in one epoch from [tracks.py](../../scripts/characters/tracks.py). Actor IDs are per session. These example IDs and ticks only apply to the measured recording.

~~~powershell
$source = @("--disc", $disc, "--nod", "$game/nod.dll", "--poses", $poses)
python -B scripts/characters/capture.py @source --actors 143 144 --start 810 --frames 240 --out $work
python -B scripts/characters/verify.py @source --scene "$work/Camp.usdc" --reference "$work/check.npz"
$bfa = "C:/Program Files/Bforartists/5.1.0/bforartists.exe"
& $bfa --background --factory-startup --disable-autoexec --python-exit-code 5 --python scripts/characters/verify_blender.py -- $work "$work/check.npz"
~~~

- **Bulblin.usdc** is the neutral modelling reference. Use the original parent hierarchy and bind space. The exact bind locals come from EVP1. JNT1 angles are quantized, so their original local transforms are retained separately in `dusklight:jnt1Rest`. The model uses centimeters and Y up.
- **Camp.usdc** contains independently editable bodies with 30 Hz motion. Each actor has a SkelRoot, a direct `skel` child, a bound mesh and its own action. Initial placement and uniform scale are factored out once. The root carries subsequent motion. Descendants use the inverse of their actual parent. Missing ticks, duplicate samples, epoch changes and unsupported scales fail export.
- **Camp.blend** is written by [the Blender check](../../scripts/characters/verify_blender.py). Use a fresh directory because another verification replaces it. Append `--reopen` to check the saved file again. Direct USD import in Bforartists 5.1 retained the default scene rate of 24 fps. Set 30 fps and apply unit conversion or use the verified blend. The local background build sometimes crashed on shutdown, so the verification sessions exited explicitly after saving and flushing results.
- **Scope.** The body includes the eye section and `rd_bow` material. The separately animated weapon, other actor variants, textures, animated material effects, environment and controllers are outside this export. The four slots use neutral preview materials. Keep captures, game data and the optional check array local.

### Validation evidence

Bulblin Camp, stage `F_SP118`, actors 143 and 144, ticks 810–1049. Each rig has 26 named joints. All 41 envelopes are recovered. The 856 GX vertex combinations share 622 original positions and 1,097 triangles. Keeping UVs and normals per face corner preserves those seams without splitting editable positions. Rigid points start in joint space and require a bind transform. Weighted points already use model space.

[OpenUSD verification](../../scripts/characters/verify.py) evaluated both meshes on every frame against the recorded joints, original weights and inverse binds. Maximum position error was 0.000087 cm. Bforartists imported independent armatures, actions, modifiers and groups. The initial import and reopened file passed topology, material assignment, UV, normal, weight and all-frame position checks within 0.011 mm. A separate 35 degree forearm edit on the neutral rig moved 70 vertices and reverted cleanly.

A one-frame geometry-only Remix diagnostic capture from the same run matched tick 939. The experimental ten-slot setting retained eleven mixed fragments per body. Stock USD playback of these fragments differed from the source poses by up to 4.22 cm. Substituting the matching live joint and envelope matrices for the saved palettes brought every fragment vertex within 0.0003 cm of a reconstructed body point. The eight eye vertices are outside those mixed draws. This isolates a discrepancy in the saved palette transforms, without establishing a live rendering error. Do not use the estimated per-draw skeletons as the modelling reference.

## Live body replacement

See the [J3D packet contract](../../projects/dusklight/docs/RemixCharacters.md), [Aurora replay](../../projects/dusklight/extern/aurora/docs/RemixCharacters.md) and [runtime readiness checks](../../projects/dxvk-remix/documentation/DusklightCharacters.md) when changing the live path.

The Dusklight-specific runtime consumes a standard loose USD mod generated by [package_bulblin.py](../../scripts/characters/package_bulblin.py). This path requires the coordinated game, Aurora and native x64 DLL. It does not require a Toolkit plug-in. The Toolkit's own automatic grouped capture, ingestion and USDG packaging remain unverified.

1. Import the untouched `Bulblin.usdc` from the capture above. Leave its skeleton, parent paths and local bind space intact. A replacement can use new topology. Keep one bound body with the four original material slots and UV set `st`. Normalize weights, preferably with four or fewer influences.
2. In Bforartists, save a working copy with modifiers intact. Apply any topology modifiers to an export copy before the Armature modifier. Bforartists 5.1's rigged USD export ignored the live subdivision modifier even with tessellation selected. Check the actual face count. Export the armature, triangulated mesh, normals, UVs and materials to USD. Use the original model-local coordinates and identity geometry bind transform. Do not bake placement into the mesh.
3. Package the whole body once from the umbrella root. Use the neutral reference from the local disc, never an edited copy as the reference. Pick a new mod folder to avoid replacing existing work.

~~~powershell
$mod = "$game/rtx-remix/mods/Bulblin/mod.usda"
python -B scripts/characters/package_bulblin.py "$work/Bulblin.usdc" "$work/Bulblin-SubD.usdc" $mod
~~~

4. Start with enhanced assets and mesh replacements enabled. Use Remix's mesh replacement toggle for comparison. To remove only this mod, move its directory outside the mods folder while the game is closed. Keep the generated files local.

The packager checks joint paths and bind matrices against the neutral rig and remaps mesh indices into the original J3D order. It combines duplicate weights, retains up to four strongest influences, reports losses and normalizes. Corner UVs and normals survive the material split. The mod deliberately omits preview material bindings so each section inherits its own live game texture. The separate equipped bow continues to use its own game animation.

| Slot | Material | Reserved mesh key |
| --- | --- | --- |
| 0 | eye | `4455534B52440100` |
| 1 | rd_skin | `4455534B52440101` |
| 2 | rd_suso | `4455534B52440102` |
| 3 | rd_bow | `4455534B52440103` |

The [actor](../../projects/dusklight/src/d/actor/d_a_e_rd.cpp) marks ordinary E_RD #68 shape packets after validating the source rig. [J3D](../../projects/dusklight/libs/JSystem/src/J3DGraphBase/J3DPacket.cpp) multiplies each presentation joint by its inverse bind. [Aurora](../../projects/dusklight/extern/aurora/lib/d3d9/device.cpp) owns the pose through FIFO and deferred replay. [The native extension](../../projects/dxvk-remix/src/dxvk/rtx_render/rtx_remix_api.cpp) brackets the D3D9 submission on the command stream. The game skips the pose work without a complete replacement set.

[SceneManager](../../projects/dxvk-remix/src/dxvk/rtx_render/rtx_scene_manager.cpp) checks readiness for all four keys before suppressing fragments. It submits a section only once per actor per frame, with all 26 world-space skin matrices and identity object placement. The actor ID identifies a live instance and never enters the shared asset key. Ordinary per-draw behavior continues without a ready group. The four reserved keys must belong to one compatible mod. Avoid simultaneously enabling competing body packages.

### Subdivision proof

Bforartists 5.1, one Catmull-Clark level ahead of the armature. Crease 1.0 on non-manifold and boundary edges and dihedral angles of at least 65 degrees (448 edges total). Preserve UV interpolation and custom normals. No weighted-normal modifier. Applying the modifier to the export copy produced 3,416 positions and 6,582 triangles (24 eye, 5,928 skin, 342 hem, 288 body bow). Verified packed positions, UVs and normals per triangle against the exported USD. Three vertices needed five influences. Keeping four displaced them by at most 0.794 cm over the previous 480 actor poses.

A separate instrumented game run at F_SP118 with interpolation and DLAA enabled recorded 6,568 complete actor-frame groups from ten distinct actor IDs. Each had one successful instance for each of the four sections with one shared pose hash per actor and no instance pointers shared between actors in a frame. Archers 79 and 148 each retained a distinct skin instance while drawing, aiming and firing. The replacement-disabled comparison used the same camera path. Animation timing varied. The isolated test build recorded extra telemetry and left the play profile unchanged.

## Longer-term Toolkit workflow

1. Generate an editable reference rig from the user's local game data. Include a neutral mesh, original joint hierarchy, unique stable joint names, bind pose, units, orientation and attachment points. Preserve source IDs in a mapping if USD ordering or names differ. A captured action pose is a preview.
2. Model and weight the replacement on that rig. Topology and materials can change. Keep mesh coordinates in the reference bind space, with placement applied once. Aim for one to four normalized joint influences per vertex. New joints need an explicit driver or a deliberate mapping to existing joints.
3. Start with a rigged USD using UsdSkel. Test the same content through GLB and FBX before recommending either exporter preset. The [Toolkit importer](https://github.com/NVIDIAGameWorks/toolkit-remix/blob/6b89a023a4e11942374b040d617cb64bb78ce43c/source/extensions/omni.flux.asset_importer.core/omni/flux/asset_importer/core/data_models/constants.py#L20-L42) accepts all three formats. Check the [ingested USD](https://docs.omniverse.nvidia.com/kit/docs/rtx_remix/latest/docs/howto/learning-ingestion.html) for preserved bindings, transforms, normals and weight arrays.
4. [Capture with enhanced assets disabled](https://docs.omniverse.nvidia.com/kit/docs/rtx_remix/latest/docs/gettingstarted/learning-runtimesetup.html#capturing-the-scene). Open the composed capture, select the body and replace it. Check **Stage Manager → Skeletons → Remap Joint Indices** and apply any corrections. Confirm that the original body disappears and independent equipment remains. Verify live play after packaging.

## What actually drives the replacement

| Boundary | Verified behaviour and implications |
| --- | --- |
| Game to Remix | Aurora's [GX decoder](../../projects/dusklight/extern/aurora/lib/gx/d3d9_decode.cpp) chooses a small local palette by first reference. Each vertex selects one matrix, which may already combine several joints. The Bulblin body's 26 original joints and 41 weighted envelopes cannot be inferred from one draw. Eleven mixed groups produce twenty batches at eight slots and eleven at ten slots. |
| Capture | [GameCapturer](../../projects/dxvk-remix/src/dxvk/rtx_render/rtx_game_capturer.cpp) reads source positions, normals, indices, weights and matrices for skinned geometry, regardless of where Remix evaluates the pose. [GameExporter](../../projects/dxvk-remix/src/lssusd/game_exporter.cpp) estimates bind translations from vertices and generates a root with sibling joints per mesh. Those joint numbers refer to the draw's palette. |
| Toolkit | The [replacement hook](https://github.com/NVIDIAGameWorks/toolkit-remix/blob/6b89a023a4e11942374b040d617cb64bb78ce43c/source/extensions/lightspeed.trex.asset_replacements.core.shared/lightspeed/trex/asset_replacements/core/shared/setup.py#L1033-L1108) looks for a captured SkelRoot with a direct Skeleton child named `skel`. Supply UsdSkelBindingAPI, explicit mesh-level `skel:joints`, `primvars:skel:jointIndices` and `primvars:skel:jointWeights` on each bound replacement mesh. |
| Mapping | [Joint remapping](https://github.com/NVIDIAGameWorks/toolkit-remix/blob/6b89a023a4e11942374b040d617cb64bb78ce43c/source/extensions/lightspeed.trex.asset_replacements.core.shared/lightspeed/trex/asset_replacements/core/shared/skeleton.py#L435-L522) uses final path names and can fall back to array order, clamping extra entries to the last joint. Duplicate names, a missing joint or a matching prefix can silently produce a wrong mapping. Check the actual rewritten indices. [NVIDIA's workflow](https://docs.omniverse.nvidia.com/kit/docs/rtx_remix/latest/docs/howto/learning-assets.html#handling-animated-assets) assumes compatible skeletons. |
| Runtime | [SceneManager](../../projects/dxvk-remix/src/dxvk/rtx_render/rtx_scene_manager.cpp) normally matches each source draw by asset hash. Multiple replacement meshes can inherit that draw's pose. [Raw USD import](../../projects/dxvk-remix/src/lssusd/usd_mesh_importer.cpp) packs byte indices and stores all but the last weight. [Skinning](../../projects/dxvk-remix/src/dxvk/shaders/rtx/pass/skinning.h) reconstructs the remainder and indexes live matrices directly. Validate indices against the actual palette, matched element sizes and finite nonnegative weights summing to one. The raw importer defaults to four influences and can reduce extras. [Baked USDG uses another reader](../../projects/dxvk-remix/src/dxvk/rtx_render/rtx_mod_usd.cpp). |

**SDK caveat.** The public API accepts weights and up to 256 pose matrices, but `GameCapturer::captureInstances` skips external draws. `SceneManager::submitExternalDraw` resolves replacement materials and bypasses ordinary geometry replacement lookup. Keep the legacy D3D9 draws and carry source rig information alongside them. Switching characters entirely to SDK meshes would require additional capture and lookup work.

## Remaining native capture integration

The loose mod already receives a complete presentation pose through the original draws. The remaining capture work is to expose one editable body in the standard Remix scene capture and preserve its four replacement slots through Toolkit ingestion.

Cache the [source rig](Identity.md#preserve-the-source-rig) and bind geometry once per model. Export rigid vertices in shared bind space, preserve visibility and attachment information, and map the four section keys to one body. Choose one owner for actor placement when converting the live world-space matrices to local animation. Verify normals separately under nonuniform scaling. Keep the Toolkit unmodified for the first round trip.

The [historical group lookup](https://github.com/automata-rtx/dxvk-remix/blob/bf917eabe9f8d780e5e23ca221b10bc0b455887f/src/dxvk/rtx_render/rtx_scene_manager.cpp#L632-L663) is a useful precedent. Its [capture merge](https://github.com/automata-rtx/dxvk-remix/blob/bf917eabe9f8d780e5e23ca221b10bc0b455887f/src/dxvk/rtx_render/rtx_game_capturer.cpp#L1694-L1715) draws pose data from shared meshes. Its [exporter](https://github.com/automata-rtx/dxvk-remix/blob/bf917eabe9f8d780e5e23ca221b10bc0b455887f/src/lssusd/game_exporter.cpp#L94-L113) still computes every non-root pose relative to the root. For a true [UsdSkel hierarchy](https://openusd.org/release/api/_usd_skel__schemas.html), emit parents before children and compute rest and animation transforms relative to each actual parent. Sample bone changes independently of object movement. The pinned capturer gates later pose samples on object transform updates, which can miss a stationary gesture.

## Remaining replacement proof

Use two Bulblins with distinct poses. Compare reconstructed bind and animated positions with the original displayed mesh, including an elbow, a rigid joint and a joint several levels deep. Capture a stationary gesture and movement. Check that reordering actors, hiding a section, crossing paths and reloading preserve the body key and independent poses.

For Toolkit testing, round-trip the original geometry and then try a different weighted mesh with multiple materials and a reordered joint list. Inspect the ingested mapping and test both live and packaged mods. Check attachment movement, actor placement, lighting normals, motion history, fallback on failed load and restoration after disabling the mod. Measure CPU and GPU time separately. Expand to [Link](Link.md) only after the simpler body and separate weapon work.
