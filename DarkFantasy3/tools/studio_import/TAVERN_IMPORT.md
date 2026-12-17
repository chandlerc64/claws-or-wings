# Gilded Raven in Studio (2026-12-17)

Forge's gothic fix round (`forge/town-photoreal` @ 5add586), reviewed and accepted by Atlas, imported into
place 81079930569057 as `Workspace.Town.GildedRaven` (place save v20).

## Route
1. `fbx_to_glb.py` (Blender, headless): imports `art/town/tavern/GildedRaven.fbx`, builds one material per
   MeshPart suffix from `art/town/materials.json` (maps downsized to 1024, embedded as JPEG), splits into GLBs of
   at most 100k tris (`GLB_MAXTRIS`), and writes each GLB's Roblox bbox to `<out>.json`.
   - One 82 MB GLB with PNG maps was too big; 4 JPEG GLBs came to 7-10 MB each.
   - `Moss` has no maps in materials.json: it is a plain dark green (Grass, 26/40/30), not neon.
2. Upload each GLB as a Model, insert, `fit_glb.luau` with bbox + origin offset. All four: err 0.000.
3. Fix-ups in Studio: visual MeshParts CanCollide off + Box fidelity; plain materials per materials.json (Flame,
   Ember Neon; Gold Metal; BottleGlass Glass 0.35; Ale; FlameCard Neon 0.35; Sign wood); grime cards
   AlphaMode Transparency, no shadows.
4. `GildedRaven.json` colliders (218) and lights (76) are in the tavern's own Roblox-local frame (x, y, z from
   the SW floor corner) - NOT Blender coords as the town README says. 218/218 colliders land inside the mesh bbox
   read as-is, 31/218 read as Blender. World = origin + pos, yaw about +Y. 8 big interior lights cast shadows.

## Placement
Origin (SW outside corner, floor) at world (8, 7, 152): south edge of the market square (valley_core SQUARE
x -45..45, z 25..95), door facing the square (-Z), east of the south lane (x = 0). Ground there is y 6.5-7.1.
One stray valley rock/pine inside the footprint was removed.

## Asset ids
| GLB | Asset id |
|---|---|
| gildedraven_00 (props, iron, glass, wood...) | 123386174835202 |
| gildedraven_01 (slate roof) | 116156404773879 |
| gildedraven_02 (stone walls A) | 127323788613042 |
| gildedraven_03 (stone walls B, timber, windows) | 91300873313750 |
