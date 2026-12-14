# Working on Dusklight RTX

Use [the technical index](docs/KnowledgeIndex.md) to find the guides for the task.
Read across repository boundaries when an input, lifetime or rendering decision
crosses them. A small local change usually needs only the relevant entry.
[Workspace](docs/Workspace.md) covers setup, branches and verification.

- Target Windows x64. Keep the original renderer available for comparison.
  Prioritise reliable captures, editable assets and stable performance with original content.
- Choose the smallest intervention with enough information. Prefer reusable GX
  translation in Aurora when equivalent. A narrow game hook is often clearer and
  cheaper than reconstructing intent later. Keep general runtime fixes reusable.
- Trace affected producers and consumers at the actual pins. Old notes are leads.
  Distinguish inspection, compilation, automated tests and in-game results.
  Pick a check that could expose the failure and say what remains untested.
- Keep cross-project decisions and regression evidence with the relevant feature
  guide. Link to local implementation details. Correct stale guidance when found.
  These are defaults. New evidence can justify a better approach.
- Work in the owner's forks. Leave upstream repositories and reference checkouts
  untouched unless explicitly requested. Preserve unrelated work. For a coordinated
  update, publish the child commits before recording their pins in the parent.

Keep this file short. Put changing versions, work plans and temporary workarounds in the guides.
