# Hollowmere town kit + The Gilded Raven

Made by script in Blender 5.2: every mesh is custom geometry. The surfaces are levelled CC0 photo scans
(credits below) plus procedural maps for the things no scan covers (flame, amber glass, grime, felt).
1 Blender unit = 1 stud, Z up, and the scale is true: a character is 5.5–6 studs, doors are 8x5 and ceilings
are 12–14 (1 stud ≈ 0.3 m).

## Photoreal pass (December 2026)

- **Stone and cobbles:** natural grey-brown fieldstone from rock scans. Each stone picks one of 16 atlas cells,
  so no two neighbours repeat. Stones near the ground use the damp, mossy cells, and moss sits only in the
  joints and at the base. Grime darkens the stone edges. Every stone is a separate bevelled block.
- **Mortar, slate, terracotta:** natural tones. The mortar comes from a mud scan, so it isn't flat grey.
- **Timber, plaster, planks:** old-plank and worn-plaster scans with wide roughness ranges. Alpha decals add
  dirt at the base of every timber storey and water streaks under each window and the head plate
  (`GrimeBase`, `GrimeStreak`).
- **Hearth:** four bark logs with charred end grain and an ember bed of 70 lumps. The flames are 17 crossed,
  leaning emissive cards (`FlameCard`, an RGBA sheet of 4 flames) in a soot-black firebox, with two warm lights.
- **Glass:** amber leaded glass (`AmberGlass` maps) shared by `WindowGlow` (emission 0.85) and `LampGlass`
  (1.6). It is still a separate material, so Roblox can make it Neon or swap it.
- **Caps:** the mushroom cap is a lumpy, asymmetric cap with a curled lip, 96 gills, veil scales and a cracked
  fungal skin with subsurface. The witch-hat cap is in slate.
- **Props:** `Prop_Crates` (battened, braced crate stack) and `Prop_Cart` (spoked, iron-tyred hand cart).

## Rebuild

```
blender -b --factory-startup --python-exit-code 1 -P textures/fetch_scans.py   # once: CC0 scans + HDRI -> textures/src (gitignored)
python textures/make_textures.py      # PBR sets -> textures/*.png + texture_report.json
python textures/make_manifest.py      # -> materials.json
blender -b --factory-startup --python-exit-code 1 -P build_kit.py      # kit/*.fbx|json, Kit.blend, renders/kit  (KIT_SAMPLES, KIT_ONLY)
blender -b --factory-startup --python-exit-code 1 -P build_tavern.py   # tavern/*, renders/tavern  (TAV_SAMPLES, TAV_SHOTS, TAV_EXP_EXT, TAV_EXP_INT)
python compose_sheets.py [ref.png photo.jpg "credit"]                  # KitSheet.png, TavernSheet.png (+ _compare/, gitignored)
```

`fetch_scans.py` uses only urllib, so plain Python can run it too. Both build scripts run a validation pass
before export: every MeshPart under 20,000 tris, no NaN verts or UVs, normals recalculated outward per
closed shell (Roblox culls back faces).

## Render-only context

The renders show the assets in a night street that is **not** exported:

- a violet-graded night HDRI (Poly Haven `qwantani_night_puresky`, CC0) with a moon key light and a textured
  moon disc;
- a wet street: a dirt slab and cobble tiles with puddles, plus a ring of dark hills;
- render-only clutter around the tavern: crate stacks, a cart and barrels;
- a thin mist volume outside and a smoke volume in the hall for interior shots.

In-game, use the Roblox lighting, atmosphere and the exported kit pieces (cobbles, crates, cart, lanterns) to
build the same scene. The `win` lights (just inside each window) are exported for Roblox but skipped in the
renders.

## Layout

| Path | What |
|---|---|
| `lib/hm.py` | mesh core: chamfered slabs, panels with holes, lathe, tube; one mesh per material; materials; FBX export; collider and light JSON |
| `lib/kit.py` | building parts: fieldstone walls, voussoir arches, windows, doors, timber storey with grime decals, roofs, gable ends, dormers, chimneys, witch-hat and mushroom caps, round tower, cobbles, lantern post |
| `lib/props.py` | furniture and clutter: tables, benches, card table, bar, back bar, kegs, chandelier, sconce, hearth with fire, stage, stairs, railing, bed, chest, crates, cart |
| `lib/nightrender.py` | night render setup (Cycles): HDRI, moon, street, puddles, hills, volumes |
| `kit/` | 20 pieces: `<Piece>.fbx` + `<Piece>.json` (tris, MeshParts, size, colliders, lights), `Kit.blend` |
| `tavern/` | `GildedRaven.fbx/.json/.blend` |
| `renders/` | `kit/*.png`, `kit/KitSheet.png`, `tavern/*.png`, `tavern/TavernSheet.png` |
| `materials.json` | material name -> texture files (or the material it borrows maps from), studs per tile, emissive and alpha flags, Roblox notes |

## Importing into Roblox

Studio was not reachable from this build, so nothing is in `Workspace.Town` yet. Every file is ready to
import:

1. **Import the FBX.** Use the 3D Importer with the scale left at 1, since the FBX is already in studs.
   Each object becomes a MeshPart named `<Asset>_<Material>[_n]`.
2. **Add the surfaces.** Give each MeshPart a SurfaceAppearance using the maps that `materials.json`
   lists under its material suffix.
   - `maps_from` means the material borrows another set's maps (`WindowGlow` and `LampGlass` use `AmberGlass`).
   - `alpha: true` materials (`FlameCard`, `GrimeStreak`, `GrimeBase`) need `AlphaMode = Transparency`.
   - Emissive materials follow their `roblox` note: the amber glass keeps its SurfaceAppearance with a
     PointLight inside, and `FlameCard` pairs with a Fire or ParticleEmitter at the hearth for motion.
   - Plain materials take the Roblox setup given in `materials.json` (`Ember` Neon, `BottleGlass` Glass,
     `Gold` Metal).
3. **Set up collision.**
   - Set the visual MeshParts to `CanCollide = false`, `CollisionFidelity = Box`.
   - Build invisible anchored Parts from the `colliders` list in the JSON. Each entry has a centre, a
     size and a yaw in Blender coordinates. Convert to Roblox with (x, z, −y).
   - The stairs have one collider per step.
4. **Add the lights.** Place a PointLight at each entry in `lights`, using the given `roblox_range` and
   `brightness`.
   - `kind: "int"` is interior light: shadows on, but only for the few largest lights.
   - `kind: "spill"` is the warm pool outside a window: shadows off.
   - `kind: "win"` sits just inside a window so the glass glows: shadows off.
   - Keep around 20 lights active per room and stream the rest.
5. **Place the tavern.** The tavern origin is the SW outside corner at floor level. The front door faces
   Roblox −Z.

## Sizes

- **Tavern:** footprint 64x52, inside hall 60x48, ground storey 16 high, eave 28, ridge about 57.
- **Tavern interior:** hearth, L-shaped bar with a back bar, 6 long tables with benches, 2 card tables,
  bard stage, 25-stud stair to the gallery, 5 inn rooms off the gallery, 3 candle chandeliers.
- **Tavern totals:** TAVERN_TOTALS
- **Kit pieces:** sizes are in each `kit/<Piece>.json`.

## Texture sources (CC0, no attribution required; listed anyway)

All from Poly Haven (polyhaven.com): surface scans and the night HDRI, levelled into the game palette. Full list
with links: `textures/SCANS_CC0.json`. No third-party models are used anywhere.
