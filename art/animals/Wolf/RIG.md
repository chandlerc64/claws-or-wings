# Wolf rig (tier 4)

Same part names, parents and pose set as the Fox (`models/Fox/fox_rig.json`), so Rook's quadruped animations transfer:

| Part | Parent | Pivot (studs, +Y forward, +X = wolf's left, +Z up) |
|---|---|---|
| Body1 | WolfRig | (0, 0.51, 1.45) |
| Body2 | Body1 | (0, -0.22, 1.45) |
| Head | Body1 | (0, 1.02, 1.77) |
| EarL / EarR | Head | (±0.16, 1.25, 2.29) |
| LegFL / LegFR | Body1 | (±0.25, 0.73, 1.16) |
| LegBL / LegBR | Body2 | (±0.26, -0.87, 1.22) |
| Tail1 / Tail2 / Tail3 | Body2 / Tail1 / Tail2 | (0, -1.247, 1.537) / (0, -1.636, 1.167) / (0, -2.025, 0.798): a low, nearly straight tail line |

Every pivot is the Fox's × 1.45 except Tail2/Tail3, which follow the wolf's lower tail line. Exact values: `wolf_rig.json`.
Tail joints are the Fox's ball joints: each child starts 0.10 back inside its parent (rings at 0.45r, 0.80r, 1.0r), and the parent ends in a dome of 0.99r at 0/45/80°. Every face is smooth-shaded. Leg tops are sunk deep in the chest and hips.
