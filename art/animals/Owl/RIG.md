# Owl: model + rig (Forge, new tier-4 flyer)

**Rig.** The Owl uses the Crow's rig, so bird animations transfer as-is:
- Parts: Body1 (root), Head, Tail1, LegL/LegR, WingL1-3 / WingR1-3.
- Parents and posesTested (rest, fold, foldPeck, upstroke, downstroke, including fold `_open`) are the same as the Crow's.
- Pivots are exactly the Crow's pivots × 1.3. The build's `same rig` check compares this against `models/Crow/crow_rig.json`.
- The wings are spread at rest. Flap is local Y and fold is local Z, the same as the Crow.
- The fold angles are the Crow's, unchanged, and pass Rook's fold spec on the Owl body.

**Measured** (`report.txt`):
- 2210 quads = 4420 tris (budget 4800). Every part is all-quad and closed, and the mirrors are exact.
- All 5 poses are sealed.
- Fold spec: max 0.087 studs outside the body (limit 0.10); wing min y -0.90 vs tail tip -1.27.
- foldPeck: the head's lowest point is 1.35 studs above the ground.
- Rest bounds: 5.39 wide (wings spread) × 2.50 long × 2.68 tall.
- Shading: everything is smooth-shaded (SmoothCreature strips the kit's sharp edges).

**Paint** (`paint_owl.py`, shared `kit/furpaint.py`):
- 1024 `Owl_Color.png` and `Owl_Roughness.png` (0.91–1.0, mean 0.95).
- No NaN, lum_min 0.039, 0 UV clashes, 0 out-of-bounds UVs.
- Markings:
  - tawny back with bars and pale speckles;
  - buff facial disc with a dark rim;
  - streaked pale chest, and a barred folded-wing hint on the body sides;
  - barred wings and tail, dark-tipped ear tufts;
  - amber eyes with a pupil and one highlight.

**Rook's rules:**
1. Each wing strip's root ring sits just behind its hinge, about 0.23 studs inside the previous strip's end, and is smaller (0.78 radius, 0.50 thickness), so it stays sealed in the flap poses.
2. Every open end closes through 3 shrinking rings to a 0.0045 cap. The start caps run along the shell's own axis, so the faces don't twist; a per-shell signed-volume check finds no inverted shells. All marks are in world space, so they run across the caps.
3. No flat pieces:
   - The wings are airfoils: a thick, rounded leading edge tapers to a thin trailing edge, with camber and a slight droop toward the tip; WingL2 and WingL3 have a scalloped trailing edge of feather tips.
   - The head is one round ball, a little wider than tall (su 1.14, sv 0.95), with only a gentle front flattening (0.86). The facial disc is painted, not modelled: a heart-shaped cream disc with a soft brown rim line, radial streaks and a brown wedge between the eyes. The eyes are beads set into the ball, and the beak is small and hooked.
   - The tail is a rounded fan of 4 overlapping feathers with domed tips, thick at the root and sunk in the rump, painted with bars.
   - The ear tufts are 0.8 deep-to-wide.
4. The leg, wing, neck and tail roots are sunk inside the body or head.
5. The wing-end domes are about 0.7–0.75× the next strip's radius at that point.
6. The wing roots and leg tops sit deep inside Body1.
7. The leg tops are buried in the belly; the widest leg ring is inside the body.
8. The ear tufts are round-ish (0.8).
