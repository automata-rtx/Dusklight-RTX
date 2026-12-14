# Dusklight recovery notes

Use the [reconstruction guide](recovery/DusklightRebase.md#reconstruction-baseline)
for the historical pins. These are leads from the runtime fork. Only the DLL
side of the old interface survives here. A test report cannot establish
what a rebuilt game will do.

- [GX, materials, HUD and geometry](Renderer.md)
- [Bridge, sky, shadows and lights](Game.md)

## Scope

The [audited guides](recovery/DusklightRebase.md) preserve the earlier DLL at `b9a32e44`, game v2.0.3 and Aurora `3227d76`. The new integration starts from [different revisions](../decisions/WindowsBaseline.md). Old protocols, metadata channels, branch names and test claims apply to those earlier trees. The project plan was reorganised from the local documentation commit `b0d90715` on top of [the published recovery audit](https://github.com/automata-rtx/dxvk-remix/tree/547ec49d/documentation).

## Finding the originals

The review covered 197 distinct versions of nine Markdown files reachable
from the fetched branches after `a80811b3`. That includes older commits
behind the documentation cut at `6a44c7b6` and the divergent branches.
Use a full fetch of the fork if a revision is missing locally.

| Revision | Where to look |
| :-- | :-- |
| `d5a4524d` | Before the earlier cut. Search `CLAUDE.md`, `documentation/DusklightAtmosphere.md` and `documentation/DusklightOverlay.md` for symbols in the linked notes. |
| `b9a32e44` | Runtime baseline and active guides before both audits. |
| `bb4947d4` | Pinned-source audit immediately before this history cleanup. |

The active guides’ cleanup footers record deletions from `bb4947d4` to `2727daf4`,
including replaced lines. Later edits are outside those counts. Historical timings, cost models,
session instructions and unsupported visual claims remain recoverable in Git.
For example, use these commands from the runtime repository.

```powershell
git show bb4947d4:documentation/ToneMappingExposureNotes.md
git show d5a4524d:documentation/DusklightAtmosphere.md
git log --all --oneline -- documentation/DusklightHair.md
git branch -r --contains bf917eab
```
