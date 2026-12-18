# Translating GX draws for DX9 and Remix

[Frame ownership and source pins](../architecture/Renderer.md) · [Identity](Identity.md) · [Draw decisions](DrawHandling.md)

The [D3D9 implementation and fixed-function reference](D3D9.md) describes the current code paths and gaps. The source trace below also covers requirements that remain open. Prioritise reliable Remix inputs and usable native rendering.

## Where to intercept

| Boundary | Evidence at the pins | Information to retain |
| --- | --- | --- |
| Dusklight JSystem, `libs/JSystem/src/J3DGraphBase` | `J3DShapeDraw.cpp:164–176` optimizes display lists at construction. `J3DShape.cpp:322–383` draws matrix groups through normal, NoMtx, simple and cached paths. Material packets can span shapes. | Cache model, shape, material slot and original rig at load. Bracket each group submission in FIFO order, including paths without a fresh matrix load. Carry instance, pass and variant separately. Immediate GX draws need a defined unmarked path. |
| Aurora `lib/gx/dl.cpp:117–137,299–350`, `lib/dolphin/gx/GXDispList.cpp:49–62` | Compatible primitives can become a triangle stream or `GX_AURORA_DRAW_INDEXED` with host-endian indices. The list bytes are copied and published. | Use the authored group as a candidate replacement unit. Original primitive boundaries may already be gone. If finer parts prove necessary, preserve them before optimization. |
| `lib/gx/command_processor.cpp:216–299,495–553,724–749` | Register and indexed XF loads change state in stream order. Sized and ordinary primitives reach `draw_prim`. Indexed draws push their own indices and vertices. A subsequent ordinary draw can extend a previous range and return before another `push_gx_draw`. | Validate packet lengths on **both** paths, route before the first buffer push or merge, and resolve state at consumption. A hook only at `push_gx_draw` misses merged parts. |
| Aurora to device | FIFO bytes can reference mutable arrays, palettes and copy destinations. | Own vertex and index data or pin immutable revisions. Snapshot attribute layout, matrices, lights, texgen, TEV, samplers, target, viewport, scissor, depth, blend, masks and provenance. Order copies, clears and target transitions with draws. Release references after the last consumer. |

Start with merging disabled across part, pass, pose and resource changes. Exercise ordinary → indexed and indexed → ordinary with identical GX state, different parts, one unmarked neighbour, a skipped draw and reused array storage. Compare FIFO threaded and synchronous modes. Require the same visible parts, bytes and receiver keys. Then measure safe batching within a part.

## Fixed-function coverage

1. Reuse `lib/gx/gx.cpp::populate_pipeline_config` and `shader_info.cpp::build_shader_info` as the reference for attribute layout, TEV register dependencies, sampled maps and indirect inputs. Resolve direct and indexed attributes with their actual stride, format and byte order. In `shader.cpp:697–698` a raw PN matrix selector is divided by three. The current fallback in `regs.cpp:584,758` is already divided. Resolve slots at the draw.
2. Trace final RGB and alpha separately back through stages, swaps, constants, raster colour and texture coordinates. Start with untextured colour, single base texture, modulation, cutout, then scrolling and projected coordinates. Cache a translation by structural state. Keep animated values and texture versions live. Count indirect offsets, multi-register arithmetic, unsupported lighting and other approximations by signature. Give each a reference image and an explicit fallback.
3. Compare the combined GX alpha predicates over all 256 byte values to a candidate single D3D9 test. Preserve compare order, depth updates and blending. Disjoint intervals may be impossible to express directly. Aurora `shader.cpp:1604–1630` rounds clamped alpha to a byte. Remix `opaque_surface_material_blending.slangh:27–81` compares floats. Also test filtered cutout edges near the threshold, including zero alpha.
4. Preserve raster-only lines, points and screen elements where they belong. Inventory world draws that fail conversion. Splitting one material into extra passes can create duplicate scene geometry. Verify the receiver before accepting that approximation.

For [opaque ground](TerrainSurvey.md#opaque-ground-blends), preserve both diffuse textures and UV streams. Alpha selects between colours. Verify native DX9 and the path-traced result separately.

## What the receiver actually reads

Paths here are in DXVK-Remix `src/d3d9` unless indicated.

- `d3d9_rtx.cpp::processTextures` filters stages including tagged lightmaps, bins candidates by the low three coordinate-index bits, allows two per bin and retains up to two overall. Projected camera textures have extra rules. The first selected stage supplies operation and coordinate state. An empty image hash in slot zero can exclude a draw. Log TEV map → D3D stage → selected slot → actual image hash.
- `d3d9_rtx_utils.cpp:40–145` defaults unsupported ops to modulation and maps CURRENT like DIFFUSE. Test camera-space position and normal generation, projected COUNT3 and COUNT4 with the last component as divisor, and a nonzero UV set. Reflection-vector and sphere-map generation need separate handling.
- At lines 146–171 the colour sources depend on the declaration, transformed position, lighting, COLORVERTEX and material-source states. Compare a vertex-tinted material and an alpha mask with lighting on and off. Log the receiver's diffuse and specular sources. Check [unintended scene lights](Effects.md#environment-fog-and-lights) before translating GX light slots literally.
- A second texture has specialized consumers, including portal masks and eye interaction (`rtx_materials.cpp:170–200`, `opaque_surface_material_interaction.slangh:498–526`). Its presence cannot establish that arbitrary two-stage TEV arithmetic or Link's gaze works. Test shared UVs, reversed stage order and live palette changes against [material identity](Identity.md).

## Copies and depth feedback

Treat a copy as a producer. Aurora `lib/dolphin/gx/GXFrameBuffer.cpp:36–66` maps logical rectangles, scales destinations and tracks format and revision. `lib/gfx/recording.cpp:826–875` handles partial clears and channel masks. Preserve copy-before-clear order, colour, alpha and depth independently. Invalidate dynamic palettes on either source revision or TLUT version (`lib/gx/texture.cpp:403–427`). Test repeated writes to the same address, subrectangles, scaled targets and feedback after resize.

- **Sampled depth.** Dusklight `m_Do_graphic.cpp:1131–1175` copies half-size Z16 and colour before the PC depth-of-field off return. Aurora `lib/gfx/tex_copy_conv.cpp:253–261` maps the high 16 bits of GX depth to IA8 with high byte in intensity and low byte in alpha. Verify the bytes and later consumers with the effect disabled.
- **CPU visibility.** `f_pc_manager.cpp` services queued peeks. `d_drawlist.cpp:1831–1852` limits requests to 64 and coordinates to 608 × 448. Aurora `GXCpu2Efb.cpp::GXPeekZ` uses the latest available depth or zero and requests another snapshot. `lib/gfx/recording.cpp:1164–1169` marks the final pass and `depth_peek.cpp:31,326–358` limits snapshots to 30 Hz. The DX9 path currently drops `GX_AURORA_REQUEST_DEPTH_SNAPSHOT` in `lib/gx/command_processor.cpp`. A missing sample returns zero. Preserve asynchronous 24-bit feedback. Test the sun, insects and lantern against the original latency under a camera cut and widescreen. If converted world draws no longer populate raster depth, measure that gap before choosing a depth-only replay or a runtime depth source.

[Pass order](DrawHandling.md#hud-and-ordering) · [Acceptance checks](../testing/Acceptance.md)
