# Human Link replacement boundaries

[Identity and animation](Identity.md) · [Measured hand keys](LinkHandKeys.csv) · [Test setup](../testing/Acceptance.md#identity-regression)

**Keep the two hands independently replaceable, including the A poses stored in the body.** Use one authoring rig for the body and fit each hand to the same wrist seam and attachment frame. Preserve the game's choice of visible parts. A single body replacement containing permanent hands would double up or lose the intended grips.

## Source parts

Checked against the USA GameCube archives, Dusklight and its pinned TP source. Numbers below are zero-based. BMD shape counts describe authored parts. A shape can produce multiple Remix keys through matrix groups and palette splits.

| Hero model in Kmdl | Authored structure | Replacement guidance |
| --- | --- | --- |
| `al.bmd` | 35 joints, 110 weighted envelopes, 18 shapes including the two A hands. Separate upper body, inner clothing, skirt, belts, pants, arms, boots and accessories. | Keep the body rig and material sections together for editing. Preserve equipment visibility switches. Test one weighted section before combining draws. |
| `al_hands.bmd` | Root and two wrist attachments, 11 rigid shapes, zero envelopes. | Author a family of poses per side. Reuse matching shapes across outfits where intended. |
| `al_head.bmd` | Separate hair and cap shapes, ten joints. Follows body joint 4. | Preserve secondary motion and outfit changes. |
| `al_face.bmd` | Five joints and five shapes. Slots 0/1 are eyes, 2/3 eyeballs, 4 the deforming face. Also follows body joint 4. | Keep eye textures, UV motion and expressions independent. Demo face and tongue models can take over. |

Heavy boots, equipment and held objects have their own draw paths. Wolf form has a different rig. Check the status preview and cutscenes separately from gameplay.

## How the hands switch

In [Dusklight](https://github.com/automata-rtx/dusklight/blob/4b04c2fce085bc0037f6927a0ac68dff55f6db06/src/d/actor/d_a_alink.cpp) and [TP](https://github.com/zeldaret/tp/blob/def29adbab12886082cd2d543d3cf71a7990894a/src/d/actor/d_a_alink.cpp), trace `setHandIndex` → `setDrawHand` → `modelDraw`. The animation table supplies defaults. Action and inventory overrides can change either side. The previous shapes are hidden and the resolved material slots select shapes. Slot numbers and shape indices can differ.

| Side | Body pose with selector `0xFE` | Alternate material selectors | Animated attachment |
| --- | --- | --- | --- |
| Left | LA | 0–4 → LB, LC, LE, LF, LG | Body joint 9 → hand joint 1 |
| Right | RA | 5–10 → RB, RC, RD, RE, RF, RG | Body joint 14 → hand joint 2 |

All thirteen shapes each use one rigid matrix. Fingers retain the authored pose while the wrist animates. Dusklight refreshes both attachments for interpolation. Selector `0xFB` hides the ordinary shape and allows a separate demo hand with optional BCK animation. Preserve that path.

Use the resolved choice for diagnostics. The 414 human animation defaults omit RD and RE. [Bow draw](https://github.com/automata-rtx/dusklight/blob/4b04c2fce085bc0037f6927a0ac68dff55f6db06/src/d/actor/d_a_alink_bow.inc#L246) requests RD and [reeling](https://github.com/automata-rtx/dusklight/blob/4b04c2fce085bc0037f6927a0ac68dff55f6db06/src/d/actor/d_a_alink_canoe.inc#L147) requests RE. Climbing defaults include LF/RF. The status preview can select LB and RC independently.

## Outfit sharing

[Human model setup](https://github.com/automata-rtx/dusklight/blob/4b04c2fce085bc0037f6927a0ac68dff55f6db06/src/d/actor/d_a_alink_wolf.inc#L319) and [archive selection](https://github.com/automata-rtx/dusklight/blob/4b04c2fce085bc0037f6927a0ac68dff55f6db06/src/d/actor/d_a_alink_swindow.inc#L14) determine the active assets.

| Outfit | Body / left and right A material slots | Alternate hands | Hair or cap | Face |
| --- | --- | --- | --- | --- |
| Hero Kmdl | al / 11, 12 | al_hands | al_head | al_face |
| Ordon Bmdl | bl / 3, 4 | bl_hands | bl_head | al_face |
| Zora Zmdl | zl / 4, 5 | al_hands | zl_head | zl_face |
| Magic Mmdl | ml / 4, 5 | al_hands | ml_head | al_face |
| Sumo alSumou | bls / 4, 5 | bls_hands | bls_head | Loaded separately |

**Live key evidence.** A temporary test executable cycled the resolved pairs AA, BB, CC, AD, EE, FF, GG every nine calls in Ordon. Each pair recurred in at least three full visible sets per tested outfit. The left F draw (404 vertices) identifies the side and E draws (750 indices) identify the sequence. Each side/pose returned to its original key. The [CSV](LinkHandKeys.csv) records the resulting 29 distinct full keys across 52 outfit/pose combinations under the [project config](../../config/rtx.conf). Recheck after changing assets, submission or hash rules. The test forced selection and did not install a replacement.

- Hero, Zora and Magic share all 11 alternate keys. Zora also shares LA with Hero. Each has a distinct RA. A mesh-only replacement for a shared key reaches every matching outfit.
- Ordon shares 12 geometry components with Hero, all except RE. All 13 full keys differ because material identity contributes to lookup. Sumo's alternate hand file matched Ordon byte for byte. Sumo runtime keys remain untested.
- In a separate Ordon control, hiding just face slots 0/1 removed the two 20-vertex, 36-index draws that swapped texture together. The eyeball shapes have 24 and 22 vertices with 42 indices each. Keep the original face active during body tests. See [eye material translation](D3D9.md#shaded-albedo-and-eye-highlights) for the iris, shade and glint.

## First replacement test

1. Replace one rigid hand temporarily. Cycle back to it after another grip. Check the opposite hand, cuff seam, shared outfits, status preview and demo takeover.
2. Test one weighted body section against [the original joint and envelope data](Identity.md#preserve-the-source-rig). Verify idle motion with a stationary root, movement, fractional frames and reimport. Stable geometry alone cannot establish that the exported rig is editable.
3. Track model, material, shape, matrix group, palette remap and full replacement key together. Confirm the body stays stable across grip changes and blinking. If artists need different gloves on outfits sharing a key, test a scoped variant before changing global hashing.
