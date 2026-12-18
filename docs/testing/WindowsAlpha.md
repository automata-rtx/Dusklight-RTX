# Windows x64 public alpha

**Deferred.** This is a draft based on the [emissive checkpoint](https://github.com/automata-rtx/Dusklight-RTX/commit/54583e4541e2a3d81fea3da85f81f21c8f090be4). No release date or scope is fixed. When work resumes, compare the then-current pins, builds, driver behaviour, licensing and open gameplay issues with this checklist. Retire obsolete work and revise the release criteria before packaging.

Provisional order for a first `v0.1.0 Alpha` preview

1. Reproduce the Windows build, audit dependencies and automate packaging.
2. Separate the fork's user data and support channels, select safe startup defaults and provide recovery.
3. Test ordinary progression from a fresh installation. Prioritise crashes, data integrity and playability over visual completeness.
4. Publish only after reviewing the candidate archive, its limitations and issue-reporting instructions.

Scope the first release as a playable rendering preview for people with their own game disc dump. Record the tested game revisions and hardware. Test ordinary progression separately from stage warps. Keep the broader [renderer acceptance tests](Acceptance.md) for development.

## Build and package

1. Start with a clean [pinned checkout](../Workspace.md). Give the release a unique version visible in the menu and logs. Keep a manifest of the umbrella, Dusklight, Aurora and runtime revisions, build options, dependency versions and archive SHA-256. Keep matching debug symbols privately.
2. Build the game and integration runtime for Windows x64 from those pins, regenerating shaders. Verify `AURORA_ENABLE_D3D9`, the matching `public/include/remix/remix_c.h` at configure time and `AURORA_REMIX_SDK` on Aurora's device translation unit. Disable the light test, draw diagnostics and experimental capture hooks. Run the GX, local light and runtime emission tests. The development DLL at the emissive checkpoint reused DebugOptimized objects and shader outputs outside the pinned checkout. Verify a clean build before distributing binaries.
3. Stage into an empty writable directory from an explicit file list. Include the game, `res/`, SDL3, nod, Dawn and its dependencies, the matching x64 integration `d3d9.dll` beside the EXE, runtime dependencies including USD plugin metadata under `usd/`, [rtx.conf](../../config/rtx.conf), launch instructions and notices. No bridge. Check the runtime's Meson install rules as well as PE imports. Libraries loaded at runtime can escape an import scan. Dusklight's DLL glob alone misses configuration and subdirectories. Decide which bundled mods are supported and build those deliberately.
4. Exclude game data, saves, personal `user.conf`, profiles, test launchers, local mods, captures, logs, caches, symbols and build outputs. Review each shipped component's redistribution terms and notices, including fonts, the runtime's LICENSE, LICENSE-MIT and ThirdPartyLicenses.txt, [RTX SDK terms](https://github.com/NVIDIAGameWorks/dxvk-remix/blob/main/ThirdPartyLicenses.txt) and [CUDA components](https://docs.nvidia.com/cuda/eula/index.html). Match terms to the shipped versions. Resolve unclear permissions before bundling. Document the [x64 Visual C++ runtime](https://learn.microsoft.com/en-us/cpp/windows/latest-supported-vc-redist/) and a suitable Vulkan graphics driver.

## First launch and recovery

- Make the RTX entry point explicit. Set the working directory to the package root and select `--backend d3d9`. Auto normally bypasses DX9. Verify the local DLL path, Remix export, SDK registration and visible path tracing. Give a clear error or status for fallback. Provide a separate recovery path using `--backend auto`.
- Give this fork a distinct profile and cache by default, including when launching the EXE directly. Review legacy migration in `src/dusk/data.cpp`. A separate `--user-dir` bypasses migration for that launch and moves settings, memory cards and user mods. Borealis still uses the preference path for logs and mod cache. The executable's own `mods/` is scanned separately. Test alongside a disposable existing profile and verify it stays unchanged. Document backups and opt-in import of copied saves.
- Identify the fork and route support to it. Check the update prompt in `src/dusk/ui/prelaunch.cpp` and the GitHub target in `src/dusk/app_info.hpp`. Disable upstream release prompts or point them at matching fork releases. Keep crash uploads disabled unless separately configured and disclosed.
- Start with frame generation off for the alpha. The local workaround `rtx.dlfg.enable = False` is absent from the tracked config at the emissive checkpoint. Confirm the effective value in the log with a fresh profile. See [startup evidence](Acceptance.md). Keep comparison-only exposure and DLAA overrides out of defaults.

## Test the downloaded archive

Use the actual extracted ZIP outside the build tree on a second Windows installation without development tools or inherited game settings. Record OS, GPU, driver, resolution, disc ID and revision, settings, and any installed mods. Start with GameCube USA GZ2E01 revision 0. Limit compatibility claims to verified combinations.

- Cold start twice from a path containing spaces. Exercise missing or invalid disc recovery and first-time disc selection without `--dvd`, then relaunch. Confirm menus, input, F1 and Remix settings work. Test a missing runtime and a clean fallback separately.
- Start a new game normally. Check dialogue, targeting, inventory, map, cutscenes, transitions, save, exit, relaunch and reload. Test an interior, outdoor area, water and Twilight. Include a dark room and a progression-critical interaction. Verify resize, fullscreen, Alt-Tab and exit. Record stability and frame times on a second GPU if available.
- Stop for data loss, repeated crashes, inaccessible controls, unreadable required prompts, an impassably dark route or silent loss of RTX. Disclose visual defects that leave the game playable, such as [item-wheel background issues](../rendering/DrawHandling.md), foliage lighting flicker, approximated materials and incomplete emitter coverage. Avoid claims of full game or character replacement support.
- Publish setup, rollback and known issues with a short report template. Ask for the build ID, hardware, settings, location and reproduction steps. Ask users to redact personal paths from logs and keep game data out of reports.
