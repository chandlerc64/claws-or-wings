# Boar rig (new, tier 4)

Same part names, parents, order and pose set as the Fox (`../Fox/fox_rig.json`), so quadruped animations transfer.
The pivots are the Boar's own (`boar_rig.json`). The body is a wedge: 3.79 studs from nose to rump, and the highest point
of the back (2.11 studs, mane included) sits over the front legs. Behind that the rump is lower and smaller, the chest
is deep (its bottom at about 0.42), and the legs are short.

| Part | Parent | Pivot (x, y, z) | Notes |
|---|---|---|---|
| Body1 | BoarRig | 0, 0.40, 1.08 | tall shoulders and deep chest, with the mane ridge over the shoulders |
| Body2 | Body1 | 0, -0.20, 1.02 | smaller, lower rump; its mane continuation starts inside Body1's mane; domed rear |
| Head | Body1 | 0, 1.15, 1.15 | wedge head; the snout disc, both tusks and both eyes are shells inside this part |
| EarL / EarR | Head | ±0.20, 1.30, 1.45 | small, thick, facing forward and out |
| LegFL / LegFR | Body1 | ±0.28, 0.55, 0.62 | under the shoulder mass; sink ring 0.48 above the pivot (rule 6), limb_root fillet into the chest, knee bulge |
| LegBL / LegBR | Body2 | ±0.28, -0.90, 0.64 | near the rump end; limb_root fillet, narrowed across x, so the ham blends into the rump (rule 7) |
| Tail1 | Body2 | 0, -0.72, 1.08 | root 0.86 inside the rump (gives tailUp enough lift); only about 0.26 of tail shows |
| Tail2 / Tail3 | Tail1 / Tail2 | along the tail line | ball joints (0.82× the radius, rule 5), thin, ending in a small round dark tuft (rule 8) |

Axes: +Y forward, +X = the animal's left, +Z up, in studs, with the origin on the ground. Every part is a closed,
all-quad mesh with its origin at its pivot.
