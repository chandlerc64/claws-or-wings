# Hollowmere town kit + The Gilded Raven

Made by script in Blender 5.2: every mesh is custom geometry. The surfaces are recoloured CC0 photo scans
(credits below) plus procedural maps. 1 Blender unit = 1 stud, Z up, and the scale is true: a character is
5.5–6 studs, doors are 8x5 and ceilings are 12–14 (1 stud ≈ 0.3 m).

## Rebuild

```
blender -b --factory-startup --python-exit-code 1 -P textures/fetch_scans.py   # once: CC0 scans -> textures/src (gitignored)
python textures/make_textures.py      # PBR sets -> textures/*.png + texture_report.json
python textures/make_manifest.py      # -> materials.json
blender -b --factory-startup --python-exit-code 1 -P build_kit.py      # kit/*.fbx|json, Kit.blend, renders/kit
blender -b --factory-startup --python-exit-code 1 -P build_tavern.py   # tavern/*, renders/tavern  (TAV_SAMPLES, TAV_SHOTS)
```

`fetch_scans.py` uses only urllib, so plain Python can run it too. Both build scripts run a validation pass
before export: every MeshPart under 20,000 tris, no NaN verts or UVs, normals recalculated outward per
closed shell (Roblox culls back faces).

## Layout

| Path | What |
|---|---|
| `lib/hm.py` | mesh core: chamfered slabs, panels with holes, lathe, tube; one mesh per material; FBX export; collider and light JSON |
| `lib/kit.py` | building parts: fieldstone walls with mossy joints, voussoir arches, windows, doors, timber storey, roofs, gable ends, dormers, chimneys, witch-hat and mushroom caps, round tower, cobbles, lantern post |
| `lib/props.py` | tavern furniture: tables, benches, card table, bar, back bar, kegs, chandelier, sconce, hearth, stage, stairs, railing, bed, chest |
| `lib/nightrender.py` | violet moonlit night render setup (Cycles) |
| `kit/` | 18 pieces: `<Piece>.fbx` + `<Piece>.json` (tris, MeshParts, size, colliders, lights), `Kit.blend` |
| `tavern/` | `GildedRaven.fbx/.json/.blend` |
| `renders/` | `kit/*.png`, `kit/KitSheet.png`, `tavern/*.png`, `tavern/TavernSheet.png` |
| `materials.json` | material name -> texture files or plain Roblox setup |

## Importing into Roblox

Studio was not reachable from this build, so nothing is in `Workspace.Town` yet. Every file is ready to
import:

1. **Import the FBX.** Use the 3D Importer with the scale left at 1, since the FBX is already in studs.
   Each object becomes a MeshPart named `<Asset>_<Material>[_n]`.
2. **Add the surfaces.** Give each MeshPart a SurfaceAppearance using the maps that `materials.json`
   lists under its material suffix.
   - Plain materials take the Roblox setup given in `materials.json`: `WindowGlow`, `Flame` and `Ember`
     are Neon, `BottleGlass` is Glass and `Gold` is Metal.
3. **Set up collision.**
   - Set the visual MeshParts to `CanCollide = false`, `CollisionFidelity = Box`.
   - Build invisible anchored Parts from the `colliders` list in the JSON. Each entry has a centre, a
     size and a yaw in Blender coordinates. Convert to Roblox with (x, z, −y).
   - The stairs have one collider per step.
4. **Add the lights.** Place a PointLight at each entry in `lights`, using the given `roblox_range` and
   `brightness`.
   - `kind: "int"` is interior light: shadows on, but only for the few largest lights.
   - `kind: "spill"` is the warm pool outside a window: shadows off.
   - Keep around 20 lights active per room and stream the rest.
5. **Place the tavern.** The tavern origin is the SW outside corner at floor level. The front door faces
   Roblox −Z.

## Sizes

- **Tavern:** footprint 64x52, inside hall 60x48, ground storey 16 high, eave 28, ridge about 57.
- **Tavern interior:** hearth, L-shaped bar with a back bar, 6 long tables with benches, 2 card tables,
  bard stage, 25-stud stair to the gallery, 5 inn rooms off the gallery, 3 candle chandeliers.
- **Tavern totals:** 266k tris across 30 MeshParts (largest 19,950), 160 colliders, 114 lights.
- **Kit pieces:** sizes are in each `kit/<Piece>.json`.

## Texture sources (CC0, no attribution required; listed anyway)

All from Poly Haven (polyhaven.com), surfaces only, recoloured and levelled into the game palette. Full list
with links: `textures/SCANS_CC0.json`. No third-party models are used anywhere.
