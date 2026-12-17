# The Gilded Raven: Studio hand-off

The fixed tavern (stair foot clear, 4 inn rooms 14.25 × 9.6, 5 working swing doors) with the gothic polish round:
stone gabled dormers, flush tower masonry, matte dormer glass. Regenerated from `GildedRaven.fbx` after `8a8faa7`.

**What changed since the `7eddab3` package (already in the place):**
- Building GLBs are now **5** (`gildedraven_00..04`): the new dormer glass material pushed one mesh over the
  100k-tris-per-file packing, so the interior Wood mesh got its own small file. Fit all five the same way.
- **Colliders: identical** (same 197 boxes, positions, sizes, yaws). The stone dormers are on the roof, so they get none.
- **Doors and hinges: identical**; the 5 `door_*_00.glb` files are unchanged from `7eddab3`.
- **Lights: 77 -> 69.** The 5 old timber dormers each had a lit window (a `win` + a `spill` light, 10 lights). Now only
  the middle front dormer is lit, dimly (2 lights at x 32): removed `win`/`spill` at x 14, 50 (north) and x 20, 44
  (south) and the old x 32 pair; added the new x 32 pair. Every other light is unchanged.
- New material `WindowDarkMatte` (unlit dormer glass, roughness ~0.65): maps embedded, listed in `materials.json`.

**Stage and front door (2026-12-17, matches Atlas's live fix, place save v31 / `tavern_stage_move.patch`):**
- Bard stage moved from x 39.5-49.5 (next to the stair foot) to x 9-19, west of the front door. Its card table moved
  to the hall centre (31, 29). The door -> stair-foot strip (x 36-53.8, y 37.5-48.5) touches no collider.
- Front door `open_yaw_deg` 78 -> **-78**: it swings out onto the street, not into the stair route.
- The 197 colliders are the same, except the 6 stage boxes, which moved 30.5 studs west with the stage. Lights are unchanged (69).
  The 5 door GLBs are unchanged, and only the front door's hinge yaw in the JSON changed.

**Bar keg, no jack-o'-lantern face (2026-12-17, Atlas run 828 shot 9 / "dark fantasy, not Halloween"):**
- The keg on the bar (`props.bar_counter`, Roblox-local ~(21.6, 4.4, -14.9), world ~(30, 11.5, 139)) had two brass
  taps (`Gold`, Studio Metal #D49E40) under two upright wood handles on its ROOM-side head. In Studio they caught the
  warm light and read as two glowing eye slots. Now the room-side head is plain wood in its iron rim, and the keg has
  one short dark `Iron` tap with a lever on the barkeep side.
- **Re-upload only `gildedraven_00` (Gold, Iron) and `gildedraven_04` (Wood).** `_03` changed bytes but is the same
  geometry as the place's copy: its only difference from `0be8710` is the card table + stools at mid-hall (31, -29),
  which Atlas already applied with `glb_move_pieces.py` (v46). `build_tavern.py` has had that move since `b7715be`, and
  this export is the first one with it, so `_00`/`_04` carry the table move too (same as the place). `_01`, `_02` and
  the 5 door GLBs are byte-identical.
- The bboxes of all 5 GLBs are unchanged, so the `fit_glb.luau` numbers stay the same. Doors are identical. The JSON's
  colliders #174-178 and the table candle light are now at mid-hall (+17 x, +16 z), matching Atlas's `village_assets.json`
  fix. door_check: 7/7 clear. verify_glbs: 0 bbox mismatches.
- Render: `art/town/renders/tavern/KegFix_before_after.png` (the shipped GLBs vs the new ones, from the room side,
  the hall, and behind the bar).

**Window z-fighting and darker interior (2026-12-17, Preston's report / plan item 2):**
- Every window pane (`kit.window`: ground and upper lancets, tower, dormers incl. the lit one) is inset 0.14 from
  its opening and has no edge faces, so it no longer lies on the wall reveal. It sits 0.03-0.07 behind the frame
  plane. The lead came is 0.05 in front of the glass and the narrow iron mullion is 0.06 in front. Bar bottles
  are sunk 0.01 into the shelf. Measured on the built tavern: **0 glass faces within 0.03 stud of a parallel
  overlapping face** (was 732 at 0.02).
- Interior albedo is darker: Plaster 68 -> 43, Wood 65 -> 44, Planks 53 -> 39 (mean sRGB of the colour maps). The
  roughness maps are unchanged, except Wood's, which is wider (sd 0.03 -> 0.06). StoneAtlas, Timber and Mortar are
  shared with the outside, so they are unchanged.
- Changed GLBs: `gildedraven_00`, `_03`, `_04` (`_01`, `_02` and the 5 door GLBs are byte-identical). Colliders (197),
  lights (69) and doors are unchanged.

Ready to upload. No Blender step is left.

## Files

| File | What | Size |
|---|---|---|
| `gildedraven_00.glb` | props, iron, glass, flames, moss | 9.37 MB |
| `gildedraven_01.glb` | slate roof | 6.95 MB |
| `gildedraven_02.glb` | stone walls A | 6.66 MB |
| `gildedraven_03.glb` | stone walls B, timber, windows | 7.16 MB |
| `gildedraven_04.glb` | wood (interior) | 1.02 MB |
| `door_FrontDoor_00.glb`, `door_InnDoor1..4_00.glb` | the 5 swing doors, modelled closed | 0.7 MB each |
| `GildedRaven_studio.json` | frame, GLB bboxes, 197 colliders, 69 lights, 5 doors with hinges, 7 doorway probes | |
| `shots/tavern_plan.png`, `shots/tavern_iso.png` | GLBs re-imported, with colliders (red) and doorway probes (green) drawn over them | |

Every GLB has ≤100k tris and is ≤20 MB. Maps are JPEG, max 1024, embedded (`fbx_to_glb.py` route, `materials.json`).

## Frame (read this first)

All positions in the JSON are in the **tavern's Roblox-local frame**: origin = SW outside corner at hall-floor level,
+X east, +Y up, +Z south. Roblox (x, y, z) = Blender (x, z, -y). **Not raw Blender coordinates.** The front door faces -Z.
World = `Origin * CFrame.Angles(0, yaw, 0) * localPos`. Last placement: origin (8, 7, 152), yaw 0.

Each GLB's `min`/`max` in the JSON is in the same frame. Fit each GLB with `fit_glb.luau` against its bbox
(relative to the origin). Colliders, lights, door hinges and doorways then land with no extra offset.

## Import

1. Upload the 5 building GLBs and 5 door GLBs as Models, insert them, and run `fit_glb.luau` on each. Expect err 0.
2. Visual MeshParts: CanCollide off, Box fidelity. Use the plain materials from `TAVERN_IMPORT.md` step 3 (Flame/Ember Neon, etc.).
3. Colliders: each entry is an invisible, anchored, CanCollide Part (`pos` = centre, `size`, `yaw_deg` about +Y).
   Walls are cut around every opening. There is no whole-wall slab.
4. Lights: PointLights at `pos` with the given `range`/`brightness`/`color`.
5. Doors: tag each door Model `SwingDoor`, set `OpenYaw`/`StartOpen`, and set `HingeOffset` on its DoorPlanks MeshPart
   from `doors[]`. `DoorService` (in `c4ca6ce`) gives each door the Open/Close prompt.

## Checks run

- **Doorways: 7/7 have a clear 4×7-stud path through the colliders** (`python tools/door_check.py GildedRaven_studio.json`):
  front door, the 4 inn doors, the stair foot and the stair top. Each probe passes through the full wall depth plus 2 studs
  on each side. The checker does catch real blockages: a probe moved onto the wall beside the front door hits 4 colliders.
- **Re-import** (`tools/verify_glbs.py`): every GLB opens in a clean Blender. Its bbox matches the JSON to 0.000 stud.
  Every textured material still carries its maps. The only plain materials are Ale, BottleGlass, Ember, Flame, Gold and
  Moss, which are plain on purpose.
- **Not tested:** a Studio playtest of the doors and stairs. That needs the place.
