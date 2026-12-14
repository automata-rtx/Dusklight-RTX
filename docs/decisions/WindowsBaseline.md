# Windows baseline decision

**2026-12-14 · accepted for initial development.** Use [Dusklight cc279a3f30](https://github.com/TwilitRealm/dusklight/commit/cc279a3f3098c91caedced0031e3462bdfa2373b) and its [Aurora backport f5a0dd4](https://github.com/encounter/aurora/commit/f5a0dd4a593ddb100f99e36492f67d0110923d50). The two `remix-base` branches preserve these starting points. The first fork commits add guidance and connect the dependency. No renderer implementation is implied.

## Why move past the release

The [comparison from v2.0.3](https://github.com/TwilitRealm/dusklight/compare/v2.0.3...cc279a3f3098c91caedced0031e3462bdfa2373b) covers 25 commits including 10 merges. The [upstream checks](https://github.com/TwilitRealm/dusklight/commit/cc279a3f3098c91caedced0031e3462bdfa2373b/checks) passed Windows MSVC x64. Android failed. Windows x64 is the only target. This evidence covers the upstream sources only.

| Changes | Decision |
| --- | --- |
| `7c2bfb2d1a` | Aurora advances two commits from `3227d76`. They define `TARGET_PC=1` consistently and avoid a Windows time-zone crash in `OSTime.cpp`. No GX changes in this delta. |
| `59dc6cf16c`, `77705f8bb9` | Correct an out-of-bounds NPC model lookup in `daNpc_grO_c::CreateHeap` and skip the unnecessary PC COPYDATE request. |
| `cc279a3f30` | Adds a reversible visibility diagnostic for actors, grass and flowers. See below. |
| `593ecd0591`, `a07478f601`, `a4691e6372` | Accept C++23, the loader overload, endian changes and placement-delete support as one upstream-tested tree. Check the Windows compiler and game-linked mods on the first local build. |
| Other changes | Music replacements, optional gameplay settings, documentation, spelling and CI adjustments accompany the pin. Keep optional cheats off for comparisons. The mod guide moved online, so consult the pinned SDK and service implementation for exact behaviour. |

Preserving the tested revision avoids creating an untested mix of cherry-picks. Revisit if a regression appears in our own build. Compare against [v2.0.3](https://github.com/TwilitRealm/dusklight/releases/tag/v2.0.3) with its original Aurora.

## Visibility control

`game.noActorDistanceCull` defaults to false. The setting is called **Increased Draw Distance**. In `src/f_op/f_op_actor_mng.cpp` it returns early from `fopAcM_cullingCheck`, bypassing the box and sphere tests too. The grass and flower draw loops separately ignore certain clipped flags. Other visibility decisions can still apply.

Start with the default. Then repeat a Hyrule Field camera turn with the option on. Check offscreen casters, popping, hash changes when neighbours appear, submitted geometry, CPU time and acceleration structure work. An improvement is a clue to which draws are missing. Choose a narrower policy if the extra work proves expensive.

## Dependencies

- Borealis stays at `4ac5e7052a`. [The TP merge](https://github.com/TwilitRealm/dusklight/commit/7ba789fdc56403e70473a89a589f6b60aac64521) still identifies `def29adbab` as the TP parent. No later TP merge occurred in the reviewed range.
- The game runtime starts at [general Remix d70d39c9](https://github.com/automata-rtx/dxvk-remix/blob/d70d39c9c8fa5e6006af4cf4bfa38e351e0ce3ec/documentation/GeneralRemix.md). Evaluate runtime updates separately. Keep game and graphics pins stable unless a clear benefit warrants another review.
- The [older DLL audit](../history/README.md) and [graphics mods](../integration/NativeMods.md) describe different source combinations. Revalidate their assumptions before reuse.
