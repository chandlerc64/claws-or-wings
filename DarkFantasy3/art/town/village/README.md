# Hollowmere village packages (DF3 plan item 8)

Every building is a Studio package in `village/<Name>/studio/`, in the same format as the Gilded Raven:
`<name>_NN.glb` (+ `door_<Door>_00.glb`), `<Name>_studio.json` (glbs with bboxes, colliders, lights, doors, doorways,
**placement**), `preview/` (verify_glbs iso + plan with colliders in red and probes in green).

**Placement.** World CFrame = `CFrame.new(origin) * CFrame.Angles(0, math.rad(yaw_deg), 0)`. Every GLB bbox, collider,
light, door hinge and doorway in the JSON is in that building's local frame (origin = SW outside corner at floor level,
+X along the front, +Y up, the front faces local -Z). Fit each GLB with fit_glb.luau to its min/max, as with the tavern.
All footprints are inside VillageBounds (X -170..250, Z -40..320) and clear of the tavern, its tower, the spawn and
dummy, and the dungeon gate (`layout.py` asserts it).

| Building | origin (world) | yaw | world AABB x,z | GLBs | colliders | lights | door_check |
|---|---|---|---|---|---|---|---|
| Smithy | [-92.0, 6.62, 42.0] | -90 | [-92.0, 42.0] .. [-64.0, 78.0] | smithy_00.glb | 47 | 22 | 3/3 |
| Apothecary | [-48.0, 7.11, 128.0] | 0 | [-48.0, 102.0] .. [-16.0, 128.0] | apothecary_00.glb + door GLB | 63 | 25 | 3/3 |
| ChapelRuin | [160.0, 6.66, 84.0] | 90 | [112.0, 44.0] .. [160.0, 84.0] | chapelruin_00.glb, chapelruin_01.glb | 67 | 10 | 3/3 |
| House1 | [-16.0, 6.58, -14.0] | 180 | [-42.0, -14.0] .. [-16.0, 6.0] | house1_00.glb | 47 | 17 | 1/1 |
| House2 | [40.0, 6.53, -16.0] | 180 | [14.0, -16.0] .. [40.0, 4.0] | house2_00.glb | 35 | 13 | 1/1 |
| House3 | [84.0, 7.13, 128.0] | 0 | [84.0, 108.0] .. [110.0, 128.0] | house3_00.glb | 34 | 15 | 1/1 |
| House4 | [-132.0, 6.66, 48.0] | -90 | [-132.0, 48.0] .. [-112.0, 74.0] | house4_00.glb | 46 | 15 | 1/1 |
| Well | [-24.5, 6.38, 66.5] | 0 | [-24.5, 57.5] .. [-15.5, 66.5] | well_00.glb | 3 | 1 | 4/4 |
| NoticeBoard | [18.5, 6.26, 94.0] | 0 | [18.5, 91.0] .. [25.5, 94.0] | noticeboard_00.glb | 3 | 1 | 1/1 |
| DungeonGate | [-170.0, 7.36, 100.0] | -90 | [-170.0, 100.0] .. [-130.0, 140.0] | dungeongate_00.glb | 105 | 8 | 11/11 |

**Materials.** Non-metal materials have the GLB metalness channel zeroed (`tools/glb_zero_metal.py`, Atlas's fix);
Iron and Gold stay metal. Plain (no-map) materials are deliberate: Flame, Ember, Moss, BottleGlass, Ale, Gold, MagicGlow.

**Doors.** The apothecary front door is a swing door (own GLB, modelled closed, starts open outward -78 like the tavern's).
House doors are shut, part of the house mesh, with a collider; each house has an approach probe in front of the door.

**Rebuild one building:** `blender -b --factory-startup -P build_village.py -- <Name>` then
`bash village/tools/package.sh <Name>` (fbx_to_glb, zero-metal, door rename, handoff, door_check, verify_glbs).
Renders: `renders/village/<Name>_*.png`, graded to the DF3 target (violet night, blood-red moon, few warm practicals).

## DungeonGate (Sunken Crypt mouth, DF3 plan item 9)

A barrow mouth at the village west edge, facing east to the square, with the opening centred on world z 120. It has:
- a gothic facade (pointed arch, portcullis raised to 10.45, two knight-effigy relief panels, a frieze of mourners,
  and a gable with a wheel sigil) cut into a rocky earth mound (top about 40.6) with a dead tree on it;
- a forecourt with two front steps;
- seven 1-stud steps down to a landing 8 below the floor, where it fades to black;
- warm light from two cresset pillars, two braziers, two buttress lanterns and one stair-wall lantern, plus a weak violet
  fill in the tunnel.

**PortalService.** In the colliders list, by name:
- `PortalTrigger`: CanCollide false, local pos [20, 5, -22.4], size [9, 10, 5.2], on the top landing just inside the
  arch. Make it an invisible, anchored, CanCollide-false part. Tag it `Portal`, with PortalId `CryptGate` and Target
  `CryptArrival`.
- `GateArrival`: an 8x4 pad on the forecourt, top face at floor level, LookVector local -Z (out toward the square).
  Use it as the return target.
- Clear walk-in volume: 8 wide x 10 high through the wall (the door_check probe "Clear opening").

**Terrain.** The stairwell goes 8-9 studs below the village floor. Fill `info.terrain_carve`, Roblox-local pos
[20, -4.75, -17] size [14, 10.5, 22], with Air (transform it with the placement CFrame).

**Footprint vs visual extent.** The footprint is 40 x 40. The flank and shoulder boulders spill 5.7 studs past each
side: local x -5.7..46.4, world z 94.3..146.4, up to 29 high. Nothing in the layout is near either side.

**New materials:** `Limestone` (gothic limestone scan) and `MoundDirt` (dirt, open terrain sheet). materials.json is
regenerated.

Renders:
- `renders/village/DungeonGate_square.png`: eye level from the square's west edge, ~87 studs out.
- `DungeonGate_close.png`: the forecourt.
- `DungeonGate_int_stair.png`: down the stair.

check_frame passes for square and close. int_stair fails `not_black` (2.6%) because the stair foot is meant to read
as darkness. The render-only `AmbientBounce` area light stands in for Studio's violet ambient; it is not exported.
