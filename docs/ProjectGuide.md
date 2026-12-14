# Dusklight RTX engineering guide

Build a Windows x64 renderer whose original assets produce repeatable, editable RTX Remix captures. A modder should be able to replace a character, its materials or a road through Remix tools. Establish the [original-asset baseline](testing/Acceptance.md) before production art.

[Current work](Roadmap.md) · [Feature index](KnowledgeIndex.md) · [Workspace](Workspace.md) · [Baseline decision](decisions/WindowsBaseline.md)

## Rendering path

Dusklight supplies game intent and resolved environmental data. Aurora converts GX draws to fixed-function D3D9. Remix consumes those draws and explicit API data in the same frame. Keep the original renderer as the visual control. Use the x64 DLL directly, without the bridge.

Trace the proposed path through [Windows startup and presentation](architecture/Renderer.md), [GX translation](rendering/FixedFunction.md), [identity and animation](rendering/Identity.md), [draw handling](rendering/DrawHandling.md) and [the runtime interface](integration/Runtime.md). Recovered DLL behaviour is documented [separately](history/README.md).

## Where to intervene

Choose the smallest change that has the necessary information, produces correct output and meets measured cost. For equally reliable and efficient solutions, prefer reusable Aurora translation over changes to TP-derived code. Keep game-specific meaning in Dusklight.

| Owner | Responsibility | When to move the decision |
| --- | --- | --- |
| Aurora | Selectable D3D9 backend, GX state, texture conversion, matrix palettes, draw order and batching | Ask the game for a fact when unrelated effects arrive with identical GX state. |
| Dusklight | Renderer selection, game policy, model and pass identity, environment snapshots and SDK feature requests | If a fact disappears inside J3D or an effect is expensive to generate, add a narrow hook at its source. Coordinate SDK lifetime with Aurora's device owner. |
| TP-derived code in Dusklight | Expose original intent or skip verified redundant work behind a capability check | Prefer one explicit registration check over a large downstream classifier. Preserve simulation, counters, state restoration and the original renderer. |
| General Remix | Reusable D3D9 translation, capture and API fixes | Reproduce with a game-independent test. Keep scene names and game rules out of this branch. |
| Dusklight runtime extension | Missing path-tracing capabilities such as an artist-driven sky | First show which required input or result the standard API cannot represent. |

Trace **producer → J3D shape/group → GX command → Aurora batch → D3D9 draw → Remix classification → capture**. Record where information disappears. Prefer direct intent, then unambiguous state translation. Use texture tags for diagnosis or a documented, scoped exception with a negative control. A shared texture can serve different purposes.

## Keeping this guide current

Update the [roadmap](Roadmap.md) and the relevant feature guide when evidence changes. Keep the detailed trace in the linked specialist guide. Distinguish recollection, source inspection, build, captured result and in-game verification. Replace superseded conclusions and move obsolete detail into [history](history/README.md).

When tracing game intent, search literal spellings and variants such as `kankyo`, `wether` and `weather`. Confirm meaning through callers and writes in both game trees. Check the port for PC-specific differences before placing a hook.

For each decision record **feature · owner and hook · inputs and lifetime · reason · fallback · negative control · measured cost · revisions and evidence · remaining risk**. For each upstream update repeat the [general merge checks](https://github.com/automata-rtx/dxvk-remix/blob/d70d39c9c8fa5e6006af4cf4bfa38e351e0ce3ec/documentation/GeneralRemix.md#upstream-merge-checklist), compare saved identities and captures, and rerun affected scenes before updating pins.
