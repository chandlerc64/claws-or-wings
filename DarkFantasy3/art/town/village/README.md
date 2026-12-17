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

**Materials.** Non-metal materials have the GLB metalness channel zeroed (`tools/glb_zero_metal.py`, Atlas's fix);
Iron and Gold stay metal. Plain (no-map) materials are deliberate: Flame, Ember, Moss, BottleGlass, Ale, Gold, MagicGlow.

**Doors.** The apothecary front door is a swing door (own GLB, modelled closed, starts open outward -78 like the tavern's).
House doors are shut, part of the house mesh, with a collider; each house has an approach probe in front of the door.

**Rebuild one building:** `blender -b --factory-startup -P build_village.py -- <Name>` then
`bash village/tools/package.sh <Name>` (fbx_to_glb, zero-metal, door rename, handoff, door_check, verify_glbs).
Renders: `renders/village/<Name>_*.png`, graded to the DF3 target (violet night, blood-red moon, few warm practicals).
