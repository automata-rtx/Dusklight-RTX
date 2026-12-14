# Source map and known pitfalls

Start at `projects/dusklight` for the game, `extern/aurora` within it for GX and `projects/dxvk-remix` for the runtime. Compare original intent in `references/tp`. Search literal identifiers, including typos. The [earlier terminology guide](https://github.com/automata-rtx/dusklight-mods/blob/3dee0c0a7dac7c16f4c44a11e705912d010fc458/docs/japanese-naming.md) is a useful vocabulary list from another revision. Check meanings against calls and data flow.

| Topic | Starting points | Common trap |
| --- | --- | --- |
| Startup and backend | `src/m_Do/m_Do_main.cpp`, `ResolveDesiredBackend`, `aurora_initialize`, `mods_init` | The [launcher](../architecture/Renderer.md) can run before mods. Verify [factory choice and SDK registration](../integration/Runtime.md#hybrid-device-path) together. |
| Pass markers | Dusklight `include/d/d_com_inf_game.h:2172–2196` declares noinline sky, background, opaque, translucent and shadow wrappers. | Pair a list marker with the [actual target and draw](../rendering/DrawHandling.md#hud-and-ordering). A wrapper can contain several effects. |
| Models and palettes | JSystem `J3DModelData.h`, `J3DMtxBuffer.cpp`, `J3DShapeMtx.cpp`, `J3DPacket.cpp`, `J3DShape.cpp` | A material packet can draw several shapes. A matrix slot can be reused. Preserve original influences before weighting. |
| Command ownership | Aurora `lib/dolphin/gx/GXDispList.cpp`, `lib/gx/fifo.cpp`, `command_processor.cpp`, `shader.cpp`, `pipeline.cpp` | A caller-side flag can expire before the FIFO worker reads it. Trace [indexed draws and merged neighbours](../rendering/FixedFunction.md#where-to-intercept). |
| Queue tests | Aurora `tests/gx_fifo_test.cpp`, `gfx_recording_test.cpp`, `render_worker_test.cpp` | Use existing ordering and resource lifetime tests as starting points. Add coverage for DX9 replay when available. |
| Face | `src/d/actor/d_a_alink.cpp`, `setEyeMove`, `setFaceBtp`, `setFaceBtk` | A stable mesh still needs changing textures and transforms. |
| Terrain and shadows | `dKy_bg_MAxx_proc`, `dDlst_shadowControl_c`, `drawCloudShadow` | Similar visual effects have different owners. See [effect controls](../rendering/Effects.md). |
| Environment | `kankyo` (environment), `wether` and `weather`, `kumo` (cloud), `moya` (mist), `kasumi` (haze) | Check mode, draw state and consumers before translating a name into a rule. |
| HUD | `src/d/d_attention.cpp`, `m_Do_graphic.cpp`, runtime `src/d3d9/d3d9_rtx.cpp` | A category like WorldUI cannot request a raster boundary. |
| Identity and capture | `d3d9_rtx_geometry.cpp`, `rtx_hashing.cpp`, `rtx_game_capturer.cpp`, `rtx_scene_manager.cpp` | Compare the live replacement key with the exported mesh. A stable API mesh hash alone does not ensure export. |

[Technical index](../KnowledgeIndex.md) · [Acceptance checks](../testing/Acceptance.md)
