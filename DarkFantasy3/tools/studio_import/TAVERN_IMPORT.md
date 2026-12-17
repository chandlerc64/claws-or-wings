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

## v2 (2026-12-17): stairs, rooms and swing doors (Forge `forge/town-photoreal` @ c4ca6ce), place save v24
Same route and origin (8, 7, 152). The old tavern is parked in `ServerStorage.GildedRaven_v1`.
- GLBs from `Corex/df3_export/town_v2/` (that folder is approved for Open Cloud uploads; other folders are refused).
  `fbx_to_glb.py` now matches a door mesh `GildedRaven_FrontDoor_DoorPlanks` to the material `DoorPlanks`
  (last name segment) when the part after the first `_` isn't a material.
- JSON frame unchanged: colliders, lights and door hinges are tavern-local Roblox (x, y, z), world = origin + pos,
  collider yaw = `CFrame.Angles(0, rad(yaw), 0)`. 197 colliders, 76 lights (one 0-range light skipped), the 8
  strongest interior lights cast shadows.
- Doors: `Workspace.Town.GildedRaven.Doors/<FrontDoor|InnDoor1..4>`, Models tagged `SwingDoor`, PrimaryPart =
  DoorPlanks, attributes OpenYaw / StartOpen / HingeOffset. InnDoor2-4 are clones of InnDoor1 shifted +14.25 x.
  **HingeOffset is NOT the json `hinge_from_center` as-is:** the imported parts carry the GLB importer's 180 deg Y
  turn, so the offset in the part's own frame flips x and z. Compute it as
  `planks.CFrame:PointToObjectSpace(origin + hinge)` (front door: (-4, -6.35, 0.16), inn doors (2, -4, 0.16)).
- Checked in a playtest (blocky R15, Humanoid:MoveTo): square -> front door -> hall; aisles between the table rows;
  around the bard stage to the stair foot, up the stairs to the gallery (y 23) and along it to room 1; each inn door
  blocks when closed, opens inward to lie 0.5-1 stud off the room's side wall, and the player walks into the room;
  a re-closed door blocks again; the closed front door stops the player at z 101. Doors were driven through their
  `SwingAlpha` value: Studio's window focus blocks simulated key presses, so the prompt itself wasn't pressed. All
  5 prompts exist and are enabled on the client.

| GLB | Asset id |
|---|---|
| gr_00 | 93566950533089 |
| gr_01 | 74561986833951 |
| gr_02 | 101628167829745 |
| gr_03 | 85731518635036 |
| FrontDoor | 75945712622023 |
| InnDoor (x4) | 129447620715293 |

## v3 (2026-12-17): stair access (Chandler: "the stairs access is still blocked")
Place save v31. Two blockers between the front door and the stair foot (stair foot = x 54-60, z -48.5..-44 local):
1. **Bard stage** sat on the north wall at x 39.5-49.5, so the stair foot was only reachable through a 4-stud slot
   between the stage and the stair rail, round the bench ends. Moved to x 9-19 (west of the door); the card table
   that stood there went to the hall centre (31, -29 local). Rebuilt with Forge's `build_tavern.py` + the 2-line change
   in `tavern_stage_move.patch` (applies on forge/town-photoreal), GLBs in `Corex/df3_export/town_v3/`. Only gr_00,
   gr_01, gr_03 changed (gr_02 identical); 9 colliders and 3 lights moved in place.
2. **Front door** swung inward (OpenYaw 78): the open leaf stood 8 studs into the hall at the doorway's east edge and
   walled off the route east to the stairs. Now `OpenYaw = -78` (swings out onto the street, clear of the buttresses).
Checked in a playtest (blocky R15, Humanoid:MoveTo): street -> through the open door -> straight along the north wall
-> stair foot -> up the stairs -> gallery (feet at y 16); hall -> stair foot; door -> bar both sides of the card table;
onto the stage by its steps; front door still closes in its frame. A box sweep of the collider json passes the same
routes, and fails both stair routes on the v2 layout.

| GLB | Asset id |
|---|---|
| gr_00 v3 | 83999415304138 |
| gr_01 v3 | 75319749075320 |
| gr_03 v3 | 104824877601932 |
| gr_02 | 101628167829745 (unchanged) |
The v2 pieces are parked in `ServerStorage.GildedRaven_v2_parts`.
