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

## Session 2 (2026-12-17): PHOTO REALISM, everything in Blender
Chandler: "we are going for photo realism ... build all things in blender using rooks building rules, the map, the assets, the
environment". The Studio terrain and `Workspace.Blockout` from session 1 are now placeholders: delete them once the Blender
map is imported (both were made by Atlas).
- `art/map/`, Blender 5.3.1 headless, run as `blender -b --factory-startup --python-exit-code 1 -P build_valley.py -- out render <shots>`:
  - `valley_core.py`: valley shape + masks in numpy (the same layout as WORLD.md). The falls are now a horseshoe in a gorge
    (a south ridge closes the valley west of x=-430).
  - `build_valley.py`: hero terrain (1.5-stud grid, 588k verts) + backdrop ring (8-stud grid). It has a scanned-texture layer
    shader: leafy_grass, forest_ground_04, brown_mud_leaves_01, river_small_rocks, rock_face_04, mossy_rock and
    mossy_cobblestone are height-blended by mask attributes (M1 = rock/bank/path/forest, M2 = bed/moss), with anti-tiling,
    macro variation and wet banks. Also: river water (fresnel glossy/transparent), falls sheet, 8 displaced boulder meshes
    (140 placed), a night world from the qwantani_night_puresky HDRI pushed violet, a moon light + moon disc, and distance haze
    in-shader.
  - `trees.py`: custom pines (pine_bark scan trunk + crossed needle cards drawn in the shader); 3,200 placed by slope/clump
    masks, keeping out of the town, lanes and banks.
  - Textures live outside the repo (`C:/Users/Chandler/df3_dl/ph`, fetched with `ph_get.py`, all CC0 Poly Haven).
- Renders: `art/map/out/shot_*.png` (overview, falls, north, town).
- Next (the Roblox side): export the terrain in chunks to Studio. Test two ways on one chunk and compare in Studio:
  - (a) a unique Cycles-baked colour/normal/roughness map per chunk;
  - (b) region-split MeshParts with tiled UVs + MaterialVariants of the same scans.
  Then pines as alpha-card MeshParts, rocks as instanced MeshParts, the sky cut into 6 faces (realism.md convention), and the
  river as a water sheet. Uploads go through Open Cloud (asset:write; they create permanent assets on Chandler's account).

## Session 3 (2026-12-17): photoreal + the dark fantasy vibe back
Chandler: "I like the photo realism but still want to retain that dark fantasy vibe from our original references".
The session-2 renders were real but read as a grey-brown dusk valley. The fix is palette, light and silhouette;
the materials stay real.
- `art/map/mood.py`, called from `build_valley.py`:
  - **Sky:** a procedural violet-to-indigo gradient with a magenta horizon glow, nebula wisps with dust lanes, two
    voronoi star layers and a faint violet-tinted milky way from the HDRI. Camera and glossy rays see the full sky;
    the scene is lit by a smooth violet-teal dome, so the stars don't add noise.
  - **Moon:** the NASA LRO colour map (public domain, `C:/Users/Chandler/df3_dl/moon/moon_color.jpg`) on an emissive
    sphere 14k studs out. It's re-aimed per shot to sit in frame (`MOON` in `build_valley.py`: screen x/y, size,
    key-light yaw). The cool key light is yawed off the moon so slopes get side light; a weak violet fill keeps the
    shadows off black.
  - **Mist:** a low valley mist volume and a dense falls-mist volume.
  - **Wisps:** 260 tiny cyan/violet emissive motes over the river and banks, kept 45 studs from cameras.
  - **Lanterns:** 41 iron lantern posts along the lanes and on the square corners, each with a 2700K point light.
  - **Violet trees:** 170 gnarled violet-canopy broadleaf trees on the south bank and meadow, sparse in the town plots.
  - **Ravencrest:** the gothic castle on the crag (curtain wall, 7 spired towers, keep with turrets and a great spire,
    chapel, lit lancet windows, courtyard firelight, rocky footing).
  - **Post:** bloom, violet shadow lift and vignette, run in numpy on the linear EXR, then AgX on save.
- Material tints moved to WORLD.md's palette: teal moss, cooler stone, blue-green grass. The water has a faint blue
  glow in its ripples (ref 4), the falls are lit blue-white, and the haze is violet-indigo.
- New shots: `castle` (river bank to Ravencrest under the moon) and `lane` (the lantern lane west). Renders are in
  `art/map/renders/df_*.jpg`.
- Roblox mapping (for the import step): the sky becomes 6 faces baked from this world shader. The moon is a sky
  texture, or a BillboardGui on a far part. Lanterns get a PointLight (2700K) + Neon core; the wisps become
  ParticleEmitters; the mist becomes Atmosphere density + falls particles; the bloom becomes Lighting.Bloom. The
  castle is a MeshPart set, and its windows get a Neon or emissive SurfaceAppearance.
- Taste: keep the realism lane, and get the fantasy from the night palette, the big moon, warm-against-cool light
  and gothic silhouettes. Never from stylised textures.

## Session 4 (2026-12-17): hyperreal dark fantasy, explorable
Chandler: "amp up the dark fantasy vibe even more ... a hyperrealistic dark fantasy world you can explore, hang out in,
and play our core gameplay loop in". 4 new refs: mushroom-capped towers on a cliff under a dense violet starfield,
a black gothic castle under a blood moon with purple mist, a glowing blue flower meadow with a castle in the mist, a
forest trail to a dolomite spire.
- **Real scanned vegetation** (`hyper.py`, Poly Haven CC0 glTF via `ph_models.py` into `C:/Users/Chandler/df3_dl/models`
  (1k) and `models2k`): `fir_tree_01` replaces the procedural card pines (3,600 instanced), `jacaranda_tree` graded deep
  violet replaces the card violet trees, plus grass_medium_01/02, fern_02, periwinkle, rock_moss sets, boulder_01,
  roots / stumps / dead trunks. Materials get `grade_material` (hue/sat/value + multiply) and `add_fog` (alpha-weighted
  haze, so leaf cards stay cut out in the distance; the old `fog_out` turned distant card pines into foggy squares).
- **Ground cover with Geometry Nodes** on the hero terrain mesh: per-vertex density attributes (`d_grass`, `d_fern`,
  `d_glow`, `d_peri`, `d_rock`) from the masks, faded by distance to each camera (radius per shot). Instanced, so it is
  cheap in Cycles. For Roblox this becomes a near-player grass system, not baked geometry.
- **Bioluminescent flower drifts** (ref 3): tiny emissive bell clusters, saturated blue to violet, strength 0.8-4.5,
  `emission_sampling = NONE`. Higher strength blooms them to white "snow" patches: keep them saturated.
- **Jagged peaks** (`valley_core.PEAKS`): massif + ridged spires + broken-rock noise beyond ~520 studs from the river,
  kept clear of Ravencrest's crag (radius 330). The far ring is now a 3-stud grid. Frost / pale rock on high ledges
  catches the moon. A 5-8 stud grid made the spires look like folded paper.
- **Cliffside hamlet** (`hamlet.py`, ref 1): a promontory at `V.HAMLET` (280, -400, top 172) with a sheer south wall,
  6 round fieldstone towers with broad mushroom caps (shingle courses + glowing pink/amber lichen dots), lit lancets,
  a parapet, and 26 scanned cliff faces (mountainside / namaqualand drone scans, 2k, graded cool grey) set into the wall.
- **Ravencrest**: needle spires (x1.55) with flared skirts and corner pinnacles, a second great tower and 5 stair
  turrets. Violet crag mist and a far-valley mist bank.
- **Sky**: a richer violet gradient, nebula x1.9, a third dense faint star layer. Per shot: `Blood` / `CloudAmt`
  (the ref-2 blood moon: crimson sky, red moon, lit cloud banks), set via `MOON[shot][4]`.
- **Lanes** are cobbled only in town (`M2.z` town mask); beyond that they are dirt trails. The north trail was extended
  up the slope.
- Trees are cleared from each camera's spot and its near view cone (`clear_views`).
- New shots: `meadow`, `trail`, `hamlet`, `blood` (+ castle, lane, town). Renders: `art/map/renders/df4_*.jpg`, with a
  ref-vs-render sheet in `df4_refs.jpg`. Preview with `DF3_RES=800x450 DF3_SAMPLES=48` (about 10 s a shot on 2x 4070).
- Roblox reality check: fir_tree_01 is 2.3M tris per variant and the jacaranda is 3.9M. These are the look target;
  the Studio versions need decimated LODs (about 5-20k tris, alpha-card canopies baked from these scans).

## Session 5 (2026-12-17): dark fantasy, not Halloween + glitch pass
Chandler: "there are a lot of visual glitches and issues with this new art direction ... feels too much like a halloween
game, it's a fine line between halloween and dark fantasy". Session 4 hit every Halloween cue at once. Fixed in place
(same scene, same scans), lined up with `docs/ART_DIRECTION.md` (violet under ~5% of a frame, cool moonlight key):
- **Palette:** the sky is cold slate-indigo (no magenta horizon), the nebula is faint, there are fewer and fainter stars,
  and torn cloud sits in every shot (`DF3_CLOUDS`, default 0.75). Haze, mist, fill light and the post shadow lift went
  from violet to cold blue-grey. Post saturation 1.25 -> 0.92, bloom 0.35 -> 0.22.
- **Moon:** about 4 deg (was 6.5-9: a sticker moon is the loudest Halloween cue), cold and less blotchy (gamma 1.9 ->
  1.25). The blood moon is a dim wine red in a dark red-brown sky (it was pumpkin orange on magenta: purple + orange
  = Halloween).
- **Ravencrest:** heavy, not witch-hat. Spires x0.95 (were x1.55 needles), 2 of 3 curtain towers end in battlements,
  stepped buttresses on the curtain wall, flying buttresses on the hall, fewer and stouter stair turrets. About 22% of
  the windows are lit (was 45%), at a fifth of the brightness and warmer candle colour. Windows now sit proud of the
  battered tower wall (some were buried, so the lit ones floated in the dark with no wall around them).
- **Peaks:** broad eroded massifs with sharp ridgelines (`rid**2.4`, was `rid**4.5` fang needles that looked crumpled).
- **Hamlet:** bell-cast conical slate roofs instead of broad mushroom caps, no glowing pink/amber dots
  (`DF3_CAPGLOW`=0), 35% of the windows lit. The cliff scans are seated into the wall on the cliff arc only
  (34 of them, rooted 12 studs below the foot, no random lift): in session 4 they floated as loose slabs.
- **Lanterns:** a small flame instead of a glowing cube (the cube made the blown-out square), flame 28 -> 6, light
  2200 -> 1100 W.
- **Flowers:** sparse cold-blue bioluminescence (density x0.4, strength 0.25-1.6): no more snow carpet.
  **Jacaranda canopies:** dark desaturated plum instead of party purple. **Wisps:** 110, pale cyan.
- Rule for this game: check every shot against the Halloween cues (orange on purple, big moon, needles, candy glow,
  everything lit) and for floating or intersecting geometry before showing it.

## Gotchas
- The script push needs Game Settings > Security > **Allow HTTP Requests** ON. Neither MCP plugin can toggle HttpEnabled,
  and the built-in Assistant MCP blocks localhost entirely. After it is on, run the PUSH.md snippet through the
  `robloxstudio` MCP without the toggle lines.
- `Lighting.Technology` can't be set from MCP: set it to **Future** in Properties by hand.
- During session 1 the Studio viewport rendered nothing (blank even for a red test part at noon). Both screenshot tools
  returned an empty frame. The terrain was verified by raycasts instead.
- Hamlet tower windows (`art/map/hamlet.py`, `spaced_angles`): every window in a row gets its own 120° slot, with a
  random start and jitter only inside the slot, so there are always >= 2 studs of wall between windows. The old
  independent `uniform(0, 2π)` draws put 4 pairs on top of each other with seed 404, including a lit/dark clip on the
  bottom row of tower 5 (reported by Codex, run 716). Never place repeated wall details with independent random angles.
- The Obsidian vault (`C:/RobloxVault`) isn't on this PC: the vault junction/card is still TODO.

## TODO
- Chandler: turn on HTTP + Technology Future, then push the scripts.
- Forge: town kit + Gilded Raven tavern (`art/town/`). Rook: Voidcrystal Knight + Ironbound armor (`art/armor/`).
- Next: replace the blockouts with Forge's models; sky textures (violet nebula + big moon); falls mist / fireflies / chimney
  embers; ambience audio; then gameplay (dungeon generator, classes/attributes, loot, parties, trading).

## Session 5 (2026-12-17): souls-like gothic direction
- Chandler: "to the level of a dark souls game same visual art density same dark gothic vibe with our dark fantasy
  vibe". Art bible: `docs/ART_DIRECTION.md` (identity rule, 5 density layers with numbers, gothic architecture, wear,
  palette/light, armour shape language, 8-point review checklist). It overrides WORLD.md's "storybook-gothic" wording.
- Density target scene: `art/vignette/vignette.py` -> `art/vignette/renders/vig_{cloister,courtyard,shrine}.jpg`
  (ruined cloister walk, collapsed vault bay, niche saints, candle clusters, braziers, cage, moonlit graveyard,
  violet tree, big moon). Reuses `art/map/build_valley.py` (NT, reset) and `art/map/mood.py` (sky, moon, post).
  New CC0 scans in `df3_dl/ph`: castle_wall_slates, stone_block_wall, cobblestone_floor_13, dry_decay_leaves,
  rusty_metal_02, weathered_planks, quatrefoil_jacquard_fabric, roof_slates_02 (+ a few unused).
- Weak: the saint statue is blocky (needs a sculpted asset); grave/ground textures in the courtyard are flat.
- Gotcha: call `bpy.context.view_layer.update()` after placing a camera and before `mood.aim_moon` (it reads
  `matrix_world`; stale = moon and key light aimed from the wrong direction).
- Handed off: Forge (gothic town kit + dressing kit), Rook (souls-like armour pass), Codex (gothic photo pack +
  real-world density counts).

## Session 6 (2026-12-17): getting Blender kits into Studio
Chandler: the class sets wait for Rook's avatar-fit method ("he has extensive training on it"). My job meanwhile is
getting finished work into the real Studio place.
- What's in Studio now: `Workspace.Map` is the session-2 valley import (71 terrain chunks, 6,400 pines, 149 rocks, water;
  6,621 SurfaceAppearances). The later mood/hyper/not-Halloween map passes (castle, hamlet, lanterns, massifs, sky)
  are NOT in Studio yet.
- New route, `tools/studio_import/` (README): bundle FBX in Blender -> upload the textures once -> upload the bundle ->
  insert -> `apply_import.luau` (rescale from the manifest, SurfaceAppearance by material suffix, anchor, pivot).
  Proved on the crypt corridor: `Workspace.DF3_ImportTest.Crypt_Straight` (at y=600, out of the way).
- Gotcha: the FBX importer rescaled the bundle by 1/0.0117 (a 24-stud wall came in 2048 tall). Always rescale from
  the manifest.
- Queued: the full Sunken Crypt import after Codex's third pass, and the tavern + gothic set after Forge's fix pass is
  accepted.

## Session 7 (2026-12-17): current valley in Studio
Chandler: "yes you should be updating the studio as pieces get finished".
- `Workspace.Map` is now the session-5 valley: 71 re-baked terrain chunks (hero ones PreciseConvexDecomposition),
  Ravencrest + crag, the cliff hamlet + its 34 scan cliffs, 47 lane lanterns (warm PointLights), 3 castle + 3 hamlet
  window glows, 3,182 pines + 143 rocks on the new ground, the old water, and a darker night sky
  (`DF3_SKY_EXP=-1.8`; the default rendered a bright slate ground half). Place saved as version 18.
- The session-2 map is kept at `ServerStorage.DF3_OldMap` (delete once nobody misses it).
- Templates + placement kit: `ServerStorage.DF3_V2Templates` (FitGlb, PlaceKit, Zero/*, DF3_Placements).
- Asset ids + route: `tools/studio_import/README.md`.
- Not in yet: the scanned firs and ground cover (procedural pines stand in), the town buildings (Forge), the crypt
  (Codex third pass). The castle atlas is dark and low-density: fine at range, re-bake with bigger UV islands if a
  close shot is needed.

## Session 8 (2026-12-17): tavern door fix
Chandler: "I cant even enter the tavern".
- Cause: `art/town/lib/kit.py` `stone_wall()` (line ~189) and `timber_storey()` (~455) each add one coarse
  collider for the WHOLE wall; the builder then adds the cut-out `wall_colliders()` segments on top, but the coarse
  box was never removed. So every door and window in `GildedRaven.json` was sealed by an invisible slab.
- Studio fix (place v21): removed the 5 whole-wall slabs (4 ground walls + the inn-room partition) from
  `Workspace.Town.GildedRaven.Colliders` (213 left). They are parked in `ServerStorage.GildedRaven_RemovedColliders`.
  The cut-out segments still cover the solid wall. Found by flagging any collider that fully contains 2+ others.
- Checked: playtest walk from the square (40, 90) through the front door to the hall (40, 124) and back out.
- Source fix still needed in Forge's kit: drop the coarse `A.collider` when the builder supplies `wall_colliders`,
  or the next tavern/shop export brings the slabs back. Until then, re-run the containment check after each import.

## Gotcha (2026-12-17): tavern window "z-fighting" = two taverns stacked
- Preston saw z-fighting on the Gilded Raven windows. Cause: the re-import staged as `Workspace.GR_v2_Staging`
  sits on top of the live `Workspace.Town.GildedRaven`, ~0.0003 studs off, same glass meshes and maps.
  With both shown, the amber glass gets vertical streaks; with the staging copy hidden the windows are clean.
- The window build itself (glass panel at `yg`, lead came 0.055 in front, stone frame through it) has no coplanar faces.
- Rule: never leave a staged re-import overlapping the live model. Stage it offset (or Parent=nil / ServerStorage)
  and swap in one step: delete the old, move the new into place.

## Blocky R15 for every player (2026-12-16, Rook)

- **Decision (Preston, 2026-12-16):** every player spawns on the default blocky R15 body, so armour is built for ONE
  body. `AvatarService` + `AvatarConfig` (keeps the player's colours, face, shirt/pants, hats/hair; replaces body
  parts and scales; default animations). The body to build for: `art/avatar_fit/reference/` (README + measured json).
- **Gotcha:** the reference = a fresh HumanoidDescription's default scales (BodyTypeScale 0.3, ProportionScale 1).
  Zeroing them gives a different body (torso 2.0 x 1.6, hip 2.0).
- **TODO:** push to the place (81079930569057) and playtest a spawn + death respawn. Game Settings > Avatar must be
  R15 (the service warns at start if not). Not tested in DF3 yet: only the description build was checked in Studio.

## Avatar fit (2026-12-16, Rook)

- **Decision (Chandler, 2026-12-16):** every piece of clothing and armour is built for real Roblox avatars, so it
  fits any player's body and any NPC. The method lives in `art/avatar_fit/README.md`.
- **Pipeline:**
  1. model on any body;
  2. retarget onto Roblox's Combined Template body by cage;
  3. package each group as a layered accessory (≤ 4k tris, 1024 PBR bake, `_InnerCage` / `_OuterCage`, R15 skin,
     `_Att`);
  4. validate;
  5. preview it on the Rthro, Slender and Classic bodies.
- **Ironbound:** done. 6 layered items, 23,221 tris for the whole set. Every check passes except one: the
  Sabatons sit 0.007 studs inside the foot cage at a toe crease. The Gambeson also has open neck, wrist and ankle
  edges.
- **TODO:**
  - Voidcrystal: layered plates, plus rigid Accessories for the halo, shards and back crystals.
  - Wizard and Rogue (Atlas): same commands.
  - Studio import test: needs an upload go-ahead.
  - Cap the Gambeson's openings.
  - Material pass: the bakes read darker and flatter than the Blender originals.

## Souls-like armour vs 7b (2026-12-17, Rook)

- The first souls pass (370d89e) failed ART_DIRECTION 7b: the Voidcrystal Knight read as neon violet (seven crystal
  wounds, violet rune bands everywhere, a flat violet visor). Now there are three wounds (chest hero, right pauldron,
  gauntlet), one desaturated violet at low emission, and a dark visor slot. Violet is under 1.1 % of every render.
  Check: `art/armor/souls/CHECKLIST.md`.
- **Gotcha:** Blender stamps the local `.blend` path into every PNG's text chunk by default. `souls_stage.render()`
  turns it off; run `art/armor/souls/strip_png_meta.py <folder>` on any render folder before a push.
- **TODO:** bake the armour materials to texture sets before the Studio import; Ironbound helm reads too clean up close.

## Wizard + Rogue rebuilt on the blocky R15 (2026-12-16, Atlas)

- **Decision (Rook's brief for Preston, "vortex armour quality"):** hard outfits are no longer layered clothing. Each
  mesh is rigid to ONE blocky R15 part (custom property `part`) and split at every joint, at most 10k tris, no
  decimation. Files: `art/classes/blocky/` (`ClassesBlocky.blend`, re-runnable `build_blocky.py`, README).
  Collections `Wizard` (WZ_*) and `Rogue` (RG_*). Not imported into Studio yet.
- **Check:** `build_blocky.py -- check` runs the RobloxKit art check once per body region (each region's boxes joined
  into one `Main@Body` host, pieces named `<Piece>@Body`), then a garment-vs-garment z-fight pass. Both classes PASS.
- **Gotchas (art check on clothing):**
  - The kit counts two faces of different meshes as z-fighting when they face the same way within 0.02 (neighbouring
    buckets too). Every overlapping layer keeps both of its faces 0.02 or more off the other layer's faces. With a
    fold `grow`, add the fold amplitude to that margin.
  - A limb's body-side (or between-the-legs) wall goes wholly inside the box (`inset`), or is left open
    (`u_section`, as for the trousers and boot shafts). A wall on the box face z-fights the torso garments, the other
    leg and the box.
  - A strap or belt round a leg runs its inner side inside the box (`leg_strap`), or it crosses x=0 and meets the
    other leg's strap. Keep strap tops and bottoms off box tops: the LowerLeg box top is at z 1.6425, inside the
    UpperLeg box.
  - `strap_path` builds outward from its points: the points are the strap's back face. Put them mid-wall.
  - Boots: the upper flares into a lip, and the shaft starts inside it. A shaft that overlaps a straight boot top
    always shares its walls.
  - Group-less `Part` names fail "group off its parent" in the kit. Use `X@Body`.
  - Cloth grime is a fixed 0.9-stud band up from the hem (`HEM`). As a share of piece height, short pieces went black.
- **TODO:** Studio import, through the rigid-accessory path, per part; bake the materials to texture sets first.
  The hoods are boxy because the head is a box: a softer hood crown is the next visual step.

## Rigid class outfits in the place (2026-12-17, Atlas, run 769)

- **In the place (saved v47):** `ServerStorage.ClassOutfits/<Set>` (Ironbound 17, Voidcrystal 24, Wizard 16, Rogue 16
  MeshParts; each has its GLB's SurfaceAppearance, Massless, no collide/query/touch, attributes `Part`, `Offset`,
  `AssetId`). `Workspace.ClassOutfitMannequins` = 4 blocky-R15 mannequins at x 8 / 12.5 / 17 / 21.5, z 12 (off the
  SpawnLocation), facing the spawn, each piece welded to its body part with C0 = `Offset`. The layered set and its
  mannequins are parked as `ServerStorage.ClassOutfits_LayeredOld` / `ClassOutfitMannequins_LayeredOld` (delete when
  Chandler says). Class selection is NOT wired to players yet.
- **Ids:** `art/armor/blocky/export/roblox_ids.json` (73 Model assets, all Approved, creator = Chandler).
  Route: `tools/studio_import/build_outfits.luau` + `outfit_data.luau` (generated from the json), `glb_bbox.py`.
- **Gotcha - importer half turn:** every GLB came in turned 180 deg about Y and recentred. Offset =
  `Ry(pi) * importedCFrame` (= `CFrame(c_file) * Ry(pi)`); the script detects it per piece from the file bbox centre.
  Measured on all 73: position error <= 0.0001, size error 0.
- **Gotcha - screenshots:** with the Studio window minimized the viewport is 1x1; both `screen_capture` and
  robloxstudio `capture_screenshot` time out, and `ContentProvider:PreloadAsync` on the outfit maps hangs. The visual
  check (z-fighting, gaps, rotation, textures) needs the Studio window restored. No TexturePack errors in the console
  for the playtest that loaded the outfits.
