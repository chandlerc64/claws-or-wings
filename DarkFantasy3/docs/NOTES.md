# Dark Fantasy 3: notes

Place: Dark Fantasy 3, placeId 81079930569057 (universe 10789125052, Team Create). Game folder: `DarkFantasy3/` inside
the claws-or-wings repo (that old game is shelved). Design: `docs/WORLD.md`.

## State (2026-12-17, session 1)
- Scaffolded with RobloxKit (`new.js`, taste preston). `node tools/check.js` passes.
- MusicConfig: first dark-fantasy playlist (Main = town night, Calm = tavern, Chase = dungeon); APM/DistroKid tracks.
- Studio, in the place (saved, v5):
  - Terrain: Hollowmere valley from `tools/worldgen/terrain_hollowmere.luau`, also stored as `ServerStorage.DF3_TerrainGen`.
    Rerun it with `require(...).run(z0, z1)` in bands. It covers x -1000..1200 and z -1280..640.
    River Mire runs W->E (water y=0); the falls are at x=-650 with an 80-stud drop to the plateau; the town terrace is on the
    south bank (square y~8); north cliffs and peaks; Ravencrest crag at (950, 676, -1050).
  - `Workspace.Blockout`: translucent footprints for the tavern, 5 shops, mill, chapel ruin, watchtower and dungeon gate +
    party pads; 2 bridges, a falls sheet, the castle silhouette with lit windows, and 12 lantern lights along the main lane.
    Cobblestone terrain paints the lanes. The spawn is in the market square.
  - Night lighting: ClockTime 0.3, violet ambient, Atmosphere, Bloom, ColorCorrection `DF3_Grade`, 5000 stars and a big
    moon. DepthOfField and SunRays were removed.
- CameraController + CameraConfig: first person by default, V / R3 toggles third person (Input Action System).
  Written and checked, NOT pushed yet (see gotchas).

## Gotchas
- The script push needs Game Settings > Security > **Allow HTTP Requests** ON. Neither MCP plugin can toggle HttpEnabled,
  and the built-in Assistant MCP blocks localhost entirely. After it is on, run the PUSH.md snippet through the
  `robloxstudio` MCP without the toggle lines.
- `Lighting.Technology` can't be set from MCP: set it to **Future** in Properties by hand.
- During session 1 the Studio viewport rendered nothing (blank even for a red test part at noon). Both screenshot tools
  returned an empty frame. The terrain was verified by raycasts instead.
- The Obsidian vault (`C:/RobloxVault`) isn't on this PC: the vault junction/card is still TODO.

## TODO
- Chandler: turn on HTTP + Technology Future, then push the scripts.
- Forge: town kit + Gilded Raven tavern (`art/town/`). Rook: Voidcrystal Knight + Ironbound armor (`art/armor/`).
- Next: replace the blockouts with Forge's models; sky textures (violet nebula + big moon); falls mist / fireflies / chimney
  embers; ambience audio; then gameplay (dungeon generator, classes/attributes, loot, parties, trading).

## 2026-12-16 Gilded Raven layout fix (Forge)
- Chandler: the stage blocked the stair foot, the inn rooms were too small for their doors, and the open door couldn't be closed.
- Stage 10 x 7 at x 39.5-49.5 (4.3 clear to the stair rail). Stair rail on the hall side. Gallery railing runs up to the stair.
- Long tables 6 -> 4 (rows y 24.5 / 34): the old rows' benches overlapped, no aisle.
- Inn rooms 5 (11.4 x 8.5, bed right behind each door) -> 4 rooms 14.25 x 9.6. Door 1.2 from the west divider swings
  90 deg flat against it; furniture kept out of the swing; a candle sconce per room.
- Doors are separate FBX (`tavern/GildedRaven_FrontDoor`, `_InnDoor1-4`), modelled closed. The json `doors` list has hinge,
  open_yaw_deg, start_open, hinge_from_center. `DoorService` + `DoorConfig` (tag SwingDoor, ProximityPrompt Open/Close).
- Clearance check over the collider boxes (stair foot, stair headroom, walkway, door swings, doorways, aisles, front door): all clear.
- TODO in Studio: re-import GildedRaven.fbx + the 5 door FBX, tag the doors SwingDoor with their attributes.

## 2026-12-17 Crypt enemy bodies (Forge, plan item 4)

- `art/enemies/`: CryptGhoul (19.4k tris), BoneArcher (18.8k), CryptWraith (13.8k). Each is rigid R15-named parts on
  Motor6Ds, with one baked 1024 atlas, 6 animations, `<Name>Data.luau`, and `studio/EnemyRigBuilder.luau` for the
  import. See `art/enemies/README.md`.
- Gotcha: smart UV on decimated metaball meshes fragments into hundreds of islands at 60 deg. 80 deg works.
- Gotcha: bake cage extrusion over 0.03 reaches through thin cones (claws, teeth) and leaves speckles in the normal map.
- Gotcha: snap animation key times to whole frames. A key at 13.5 frames rounded differently in the keyframing and
  in the JSON check.
- TODO (Atlas): EnemyService breaks the joints at once, so the death animation needs a delay. The Arrow part should
  show only from `nock` to `release`.

## 2026-12-17 Sunken Crypt dungeon gate (Forge, plan item 9, first half)

- `art/town/village/DungeonGate/studio/`: a barrow mouth at world (-170..-130, 100..140), yaw -90, facing the square,
  opening at z 120. One GLB of 85.7k tris (largest mesh 19.9k), 105 colliders, 8 lights. door_check 11/11.
  verify_glbs is clean.
- Colliders `PortalTrigger` (tag Portal, PortalId CryptGate, Target CryptArrival) and `GateArrival` (return pad) are
  CanCollide false. door_check now ignores can_collide=false boxes.
- TODO (Atlas): import it, carve the terrain (`info.terrain_carve` to Air), and wire PortalService. The old
  placeholder gate at (-90, 6.75, 120) can go.
- The Gilded Raven card table + 4 stools are moved to mid-hall (31, 29) in `build_tavern.py`, to match Atlas's v46
  Studio fix. The tavern package was not regenerated (Studio already has the fix).
- Gotcha: the kit lantern's light sits inside the opaque LampGlass, so Cycles renders it black. The gate lowers those
  lights 1.1 under the glass.
- Gotcha: GrimeStreak drip decals read as icicles on a big flat facade. Dropped for the gate.

## 2026-12-17 Crypt death anims + combat props (Forge, plan items 4 and 14)

- CryptGhoul and CryptWraith `death` keyframes are lifted (162e412): the lowest point over a 30 fps replay is
  ghoul -0.031 (standing soles at t=0) and wraith +0.023. Atlas re-uploads those 2 anims. BoneArcher's death still
  dips a foot 0.26 under at t=0.43 (not in scope).
- `build_enemies.py` can be imported as a library with `ENEMY_LIB=1` (no folder, no main()).
- `art/props/combat/`: TrainingDummy (8.0k tris, Base/Torso/Head rig + idle/hit), IronboundLongsword (8.7k),
  WizardStaff (3.4k, crystal-only emissive mask), RogueDagger (3.2k, clone for the left hand). Each weapon GLB has
  an empty `Grip` (fist centre, +Y up the blade); the README holds the weld C0/C1. verify_glbs is clean on all four.
- TODO (Atlas): import them, swap the placeholder dummy near spawn (keep tags TrainingDummy + Enemy, Humanoid),
  and weld the weapons per class.
- Gotcha: `blender --factory-startup` scenes still hold the default Cube. Scripted render scenes must clear it.
- Gotcha: AgX washes a bright violet emission to near-white. A dim crystal needs a look-dev strength of ~0.2.

## 2026-12-17 (Forge): second dungeon kit, the Drowned Ossuary (plan item 9)
- `art/dungeon/drowned/`: 28 parts, 11 assemblies, a placed proof source (`glb/source`, 13 models) and kit.json.
  It uses the crypt kit's contract: 16-stud cells, edge-midpoint ports, south-edge authoring, Descent S high / N low,
  a 3x3 Sanctum with its port S at X=24.
- The proof repeats the crypt sample cell for cell, so DungeonConfig.Rooms, Arrival, ClimbOut, Spawns and Boss.At all
  carry over. Only Source changes (`dungeon_config.luau`: Folder DrownedOssuary, Origin 100 studs under the crypt).
- Checks: `layout.py` covers port pairing, cell ownership of every centre and the lane result. The build runs the
  12-stud lane test. `package.sh` runs verify_glbs (0 bbox mismatches), and check_frame passes on all three eye-level
  renders.
- TODO (Atlas): import glb/source into Workspace.DrownedOssuary at the Origin, add colliders from
  `dungeon_colliders.json` and lights from `dungeon_lights.json`, then add the kit entry.
- Gotcha: the lane test caught the shared stone_wall plinth and cornice standing 0.9 proud of a T=1.6 wall. Walls are
  now T=1.0 so every face stays inside the 2-stud edge band.
- Gotcha: a south-edge "dressing" part reused on the opposite wall by a q=2 turn flips its y. Anything that follows
  the stair height (cressets) has to be authored per wall.
- Gotcha (renders): under AgX, flame cards above an emission of ~0.3 blow out to white. In interiors, check_frame's
  black share comes from crevices, which Cycles fast GI (ADD, 6-stud AO) lifts the way Studio's Ambient does.

## 2026-12-17 (Forge): Drowned Ossuary enemies (DrownedThrall, OssuaryCrawler, Bellwarden boss)
- `art/enemies/<Name>/`: the same package as the crypt enemies (GLB, Data.luau, rig/anims json, maps, blend,
  checks.json, Ossuary renders). Built by `art/enemies/build_ossuary.py`. README section "Drowned Ossuary enemies"
  has HipHeight (2.3 / 0.55 / 3.7), timings and the flail parts.
- The Bellwarden's flail is Haft, then Chain1, Chain2, Clapper on Motor6Ds. At `strike` the clapper is on the floor:
  spawn the slam there.
- TODO (Atlas): import into `ServerStorage.DF3_EnemyBodies`, add EnemyConfig entries (windup 1.0 / 0.5 / 1.2 s), and
  save the KeyframeSequences.
- Gotcha: a stale action assigned to a part overrides hand-set pose rotations at the next depsgraph update. Clear
  `animation_data.action` before any IK or chain solve, or the left-side IK silently misses.
- Gotcha: long rigid cloth (mantle, loin strips) goes through the floor when a body kneels. Shorten it or clamp its
  hem above the kneel height. A settle lift would leave the body floating instead.
- `build_drowned.py -- scene` saves `build/drowned_scene.blend` (gitignored), which `render_ossuary.py` renders in.

## 2026-12-17 (Forge): Ossuary enemies, pass 2 (DrownedThrall look, Bellwarden iron clapper)
- The thrall was remodelled as a drowned corpse, with empty sockets, a slack gape, flat burial wraps, weed, barnacles and mussels.
  The rig, the six animations, the timings and HipHeight 2.3 are unchanged. It is 19,870 tris.
- The Bellwarden's flail now ends in a heavy iron clapper with bronze shards. Its low point is 0.05 at `strike`. It is 28,408 tris.
- Gotcha: a 4-segment `K.tube` has a rhombus cross-section that smooth-shades round, so a "bandage" made from one reads as a rope.
  Build cloth bands as `K.grid_surface` sheets.
- Gotcha: `pbr`/`drowned_skin` colours are LINEAR. 0.1 is already a mid grey, close to the 0.16 R15, and in the
  Ossuary it reads pale lilac. The dungeon walls bake to about 0.03 linear, so keep creature skin in the 0.02-0.06 range.
- Gotcha: build_drowned's upward bounce fill sits at z 4. For creature renders it sat inside the bodies and lit the heads
  from a stud away. render_ossuary now puts it at z 0.08. OssuaryCrawler's pass-1 renders still used the old z 4.
- `strip()` in build_ossuary is shared by the crawler (rweed) and the Bellwarden (mweed). Change it only if you mean to change all three.

## Session 22h (2026-12-17): tavern bar keg (Forge), branch `forge/tavern-keg`
- The keg on the bar read as a jack-o'-lantern in Studio (run 828 shot 9): two brass taps under upright handles on
  the room-side head. `art/town/lib/props.py` `bar_counter` now gives it a plain room-side head and one dark iron tap
  on the barkeep side. The tavern was rebuilt (`build_tavern.py -- norender`) and re-split (`fbx_to_glb.py`).
- **TODO (Atlas):** re-upload `art/town/tavern/studio/gildedraven_00.glb` and `gildedraven_04.glb` as Chandler, swap
  them in (same fit numbers), and record the new ids. `_03` needs no re-upload (its only change is the card-table move
  already in the place). Details: `art/town/tavern/studio/README.md`. Render: `art/town/renders/tavern/KegFix_before_after.png`.

