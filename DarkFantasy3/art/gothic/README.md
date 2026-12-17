# Hollowmere gothic dressing set

A small dressing kit for the gothic pass, for the break-up, dressing and clutter layers of ART_DIRECTION v2
section 2.

- Made by script in Blender 5.2 on the town kit's mesh core (`../town/lib/hm.py`, `kit.py`, `kitrun.py`). Every
  mesh is our own geometry.
- Surfaces are levelled CC0 Poly Haven scans or procedural maps, with the scan AO baked into the colour and
  roughness that is never flat (sd 0.036 to 0.10, see `textures/texture_report.json`).
- 1 Blender unit = 1 stud. Every render has the 5.8-stud hooded figure beside the piece.
- Per the art direction (7b, as relayed): no skulls, bones, cobwebs or gravestones.

## Pieces

| Piece | Builder | Tris | What |
|---|---|---|---|
| `Pillar_Broken` | `pillar_broken(A, seed)` | 2212 | clustered column snapped at about 10, ragged break, fallen drum, chips, moss at the base |
| `Ruin_WallEnd` | `ruin_wall_end(A, seed, L=12, T=4, H=14)` | 7566 | ruined ashlar wall end stepping down to about 2: spalled, chipped stones along the break, rubble core and moss on each step, lancet springer stub, rubble at the foot |
| `Rubble_Pile` | `rubble_pile(A, seed, r=4.5, cx, cy, n=55)` | 2174 | broken masonry on a dirt mound, a moulding fragment and a voussoir, moss on the settled edge |
| `Fence_Iron` | `fence_iron(A, L=12, seed)` | 2114 | wrought-iron spear railing on a stone curb, one bent bar and one missing, rust bleed |
| `Gate_Iron` | `gate_iron(A, seed)` | 3374 | double iron gate between ashlar piers (10 high, 9-stud opening), one leaf ajar |
| `Brazier` | `brazier(A, seed)` | 2166 | iron tripod brazier, coal and ember bed, 12 crossed flame-card tongues, rising sparks, warm light |
| `Lantern_Bracket` | `lantern_bracket(A, seed, mount=8.5)` | 700 | scrolled wall bracket with a caged amber lantern; origin on the wall face at ground level |
| `Banner_Tattered` | `banner_tattered(A, seed, w=3.6, L=8, reach=3.2, mount=12.5)` | 1230 | torn, faded oxblood wool banner in heavy pleats with a worn gold-thread raven (alpha hem) on a wall rod; origin on the wall face at ground level |
| `Clutter_Stores` | `clutter_stores(A, seed)` | 3344 | barrels, crates, burlap sacks, a twine-bound hay bale, loose straw |
| `Candle_Group` | `candle_group(A, seed, n=4)` | 1148 | 3 to 5 tallow candles on a stone ledge, long drips, a wax pool running over the edge |

Helpers for scattering clutter: `rough_block` (a loose stone or chip), `sack`, `moss_tuft`.

`SootStain` is an RGBA decal for the wall behind a brazier or lantern (`kit.decal(A, "SootStain", ...)`).

`Display_Wall` is a render-only backdrop for the wall-mounted pieces and is not part of the set.

## Rebuild

```
python textures/make_textures_gothic.py    # Limestone, Moss, SootStain (RGBA), Sacking, Hay, Banner (RGBA), WaxOld (needs ../town/textures/src scans)
blender -b --factory-startup --python-exit-code 1 -P build_gothic.py    # kit/*.fbx|json, GothicKit.blend, renders/*.png  (GOTH_SAMPLES, GOTH_ONLY)
python compose_sheet.py                    # renders/GothicKitSheet.png (town gothic pieces + this set); strips PNG text chunks
```

Each piece is validated before export: MeshParts under 20,000 tris, no part over 2048 studs, UVs present, and
no NaN.

## Importing into Roblox

Import works the same way as the town kit (see `../town/README.md`):

1. Use the FBX importer at scale 1.
2. Give each `<Piece>_<Material>` MeshPart a SurfaceAppearance from the maps in `textures/` (the
   town-kit materials use `../town/textures/`).
3. Build the colliders and lights from each `kit/<Piece>.json`.

Material notes:

- `Banner`: AlphaMode Transparency, DoubleSided.
- `Moss`: CanCollide off.
- `SootStain`: AlphaMode Transparency, CastShadow off.
- `Flame` / `Ember`: Neon.
- `FlameCard`: Transparency, plus a Fire or ParticleEmitter for motion.

## Texture sources

All CC0 from Poly Haven (polyhaven.com):

- `rock_face_03` (Limestone)
- `mossy_rock` (Moss)

The procedural sets use no third-party images. The full town scan list is in `../town/textures/SCANS_CC0.json`.
