# Windows workspace

Use Git for Windows and PowerShell 7. Choose a short local path to leave room for generated build and shader files. From a clone of [Dusklight RTX](https://github.com/automata-rtx/Dusklight-RTX), run:

```powershell
pwsh -File scripts/setup.ps1
pwsh -File scripts/validate.ps1
```

Setup checks out the recorded commits, including nested dependencies. The first run downloads several large graphics libraries. Retry an interrupted setup with the same command. On an existing checkout, inspect work in progress first. Setup can detach a child branch when the recorded commit changes. It does not force a checkout. A fresh clone is the safest way to reproduce another revision while developing.

## Working copies

| Path | Development branch in the owner's fork | Purpose |
| --- | --- | --- |
| `projects/dusklight` | [remix-dev](https://github.com/automata-rtx/dusklight/tree/remix-dev) | Windows port, TP-derived behaviour, policy, SDK client |
| `projects/dusklight/extern/aurora` | [remix-dx9](https://github.com/automata-rtx/aurora/tree/remix-dx9) | GX translation and D3D9 backend |
| `projects/dxvk-remix` | [codex/remix-dusklight](https://github.com/automata-rtx/dxvk-remix/tree/codex/remix-dusklight) | Integration runtime derived from [general Remix](https://github.com/automata-rtx/dxvk-remix/tree/codex/remix-general) |
| `references/tp` | Pinned comparison only | The exact game source merged into Dusklight |
| `references/dusklight-mods` | Pinned comparison only | [Earlier graphics mods](integration/NativeMods.md) and terminology |

Dusklight owns the Aurora, Borealis, cosmetics and randomizer pins. There is one Aurora checkout. The umbrella owns the game, runtime and research pins. The Git tree records exact revisions. Branches are publication destinations and can move. Use `git submodule status --recursive` for the current inventory.

A new clone has detached submodule HEADs by design. Before editing, create a local topic branch from the recorded commit in each affected repository, for example `git -C projects/dusklight switch -c work/frame-trace`. If resuming an existing branch, compare it with the pin first. Keep local builds, logs and captures under `.artifacts/` or outside the tree. Keep game data and saves outside version control.

## Coordinated changes

1. Start from the [technical index](KnowledgeIndex.md). Test each changed component and the boundary it shares with its neighbours. See [game build instructions](https://github.com/automata-rtx/dusklight/blob/remix-dev/docs/building.md) and the [runtime build guide](https://github.com/automata-rtx/dxvk-remix/blob/codex/remix-dusklight/README.md). Build the game as its own CMake project to retain the top-level mod targets. Target Windows x64. There is no combined game build yet.
2. Commit in the owning repository. For a shared checkpoint, publish the reviewed child revision to its fork branch first. Check `git remote -v` in that child. A changed Aurora pin is staged in Dusklight with `git -C projects/dusklight add extern/aurora`. Commit and publish Dusklight before staging it here.
3. Stage changed project paths and relevant documentation here. Review `git diff --cached --submodule=short`. Run `pwsh -File scripts/validate.ps1 -Published` for a **synchronised checkpoint**. This extra check requires the three fork branch tips to equal the pins. A newer published branch can legitimately differ from an older workspace.
4. Commit and publish the umbrella last. Repeat setup in a clean clone for release checks. For a historical checkpoint use ordinary validation, which is offline and compares checkouts with the index. Inspect any dirty worktrees separately. Neither check proves runtime behaviour.

When moving an existing clone to changed submodule URLs, check any local URL overrides before using `git submodule sync --recursive`. Avoid blanket remote updates. Keep the selected [Windows baseline](decisions/WindowsBaseline.md) until there is a concrete reason to revisit it.
