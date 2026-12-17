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

## Session 3b (2026-12-16): first Blender valley import (superseded by session 7)
- Scripts pushed (HTTP on). The map is now **all Blender meshes** in `Workspace.Map`; the Studio terrain, the `Blockout`
  folder and `ServerStorage.DF3_TerrainGen` were removed.
- Export: `art/map/bake_export.py` (`DF3_NOFOG=1 blender -b -P bake_export.py -- out [terrain|props|water|all] [chunk filter]`).
  - Hero terrain: 48 chunks of 160 studs on a 4-stud grid. Far ring: 23 chunks of 600x650 on a 12-stud grid. Each chunk is
    Cycles-baked to 1024 maps (colour x AO, normal, roughness) and grouped 8 per GLB.
  - Pines: 6 templates (trunk + needle cards with alpha). Rocks: 8 templates. Both are placed from `manifest.json`.
  - Sky: 6 faces cut from the HDRI by `art/map/sky_cut.py` (gain 0.42).
- Asset ids (all on Chandler's account):
  - Terrain hero `94991652589298` `82100909387540` `128424860538390` `113651059447508` `74673856418700` `121380328159505`.
  - Far v2 `112025316756298` `71026286921842` `97837653767548`. Pines `128665253639565`, rocks `82112861734795`, water v2 `97853602024338`.
  - Sky Ft `125311048371321`, Bk `78936207433809`, Lf `138819948927665`, Rt `92465550592220`, Up `95107981179900`,
    Dn `105344665596558`.
- Studio layout: `Map/Terrain` (PreciseConvexDecomposition collision), `Map/Water` (Glass river, alpha falls),
  `Map/Rocks` (149), `Map/Pines/Pines_1..16` (3,200 trees; the needles don't collide or query). The templates are in
  `ServerStorage.DF3_PropTemplates` (each part has an `Off` attribute = offset from the tree/rock origin at export scale).
- Checked: hero heights match the source `valley_core.height` within ~1 stud (raycasts), and the water bbox matches the
  manifest exactly.

## Gotchas
- **GLB import is rotated 180° about Y** (not mirrored). `insert_asset` also drops the model at the camera with a random
  yaw. Fix: rotate the whole model so its parts read `CFrame.Angles(0, pi, 0)`, then move its world AABB centre onto the
  manifest bbox centre.
- **A mesh over 2048 studs makes Roblox shrink the WHOLE import** to fit (the 3600-stud river squashed the falls too).
  Cut long meshes into sections (`export_water` bisects the river into 3).
- The far terrain must sit well below the hero area: a 6-stud drop poked through on steep slopes (now 60).
- Localhost is blocked for both MCP plugins' HTTP. Workaround: a read-only node static server (`df3_tools/static.js`)
  plus a `cloudflared` quick tunnel, fetched with the `robloxstudio` execute_luau (the Assistant MCP has its own domain
  allowlist). A fresh tunnel needs about a minute before DNS resolves.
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
- Chandler: set Lighting.Technology to Future by hand (MCP can't).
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

## Blocky R15 for every player (2026-12-16)

- Preston: every player spawns on the default blocky R15 body. `AvatarService` + `AvatarConfig` (Rook), reference
  body in `art/avatar_fit/reference/` (`r15_blocky_official.json` + README). Build all armour for that body only.
- Gotcha (Atlas): `StarterPlayer.GameSettingsAvatar` is RobloxScript-only; a game Script reading it throws
  "lacking capability RobloxScript". Rook's first `Start()` read it before `CharacterAutoLoads = false`, so the
  service died and players kept their own bodies. The rig check now looks at the loaded character's `Humanoid.RigType`.
- Checked in the live DF3 server: a blocky description built the AvatarService way gives head 1.159, upper torso
  1.943 x 1.698 x 1.004, hip height 2.192 = the reference; accessories kept.
- TODO: push into the place and test a real spawn + respawn (a playtest was running in DF3 Studio).

## Session 9 (2026-12-16): playtest pass, blocky avatars live
Chandler: "lets start getting stuff into the studio so we can start play testing".
- Merged relay/736 (AvatarService) and relay/692 (Gilded Raven import route) into relay/751.
- Pushed `AvatarConfig` + `AvatarService` into the place (place v22). The PUSH.md HTTP loop is dead from both MCPs
  ("Request to private/reserved IP addresses is not allowed"; robloxstudio's execute_luau also can't write
  HttpEnabled): build the bundle with `node tools/push.js <names>` and paste its `put(...)` calls through
  `mcp__robloxstudio__execute_luau` instead. No diff is possible that way, so push only files you changed.
- Checked in a playtest: spawn on `Workspace.SpawnLocation` (0, 7, 20) as blocky R15 (torso 1.943 x 1.698 x 1.004,
  hip 2.192 = reference), own accessories kept, death -> respawn after 3 s on the same blocky body, no errors.
- Moved `Workspace.DF3_ImportTest` (crypt corridor test at y 600) to ServerStorage.
- Known: `InventoryController` warns "Infinite yield ... CustomInventory": no inventory ScreenGui in StarterGui yet
  (UI lane). Harmless. Studio's 3D viewport on this PC renders blank in every capture (UI only), so no screenshots.
- Out: Rook = outfits (Ironbound default, Wizard/Rogue swap) as layered accessories, he's in Team Create (SwickV2).
  Forge = Studio exports of the fixed tavern and the final crypt; Atlas imports them on the Studio PC.

## Session 10 (2026-12-16): small village + the "too shiny" fix
Chandler: "the map is wayyyy too big ... its a small village where you go into dungeons" + "the models are showing
too shiny on some of the trees and others".
- **Shine cause:** Roblox's GLB importer ignores glTF `metallicFactor = 0` and writes an ALL-WHITE MetalnessMap, so the
  terrain, pines, rocks, cliffs, castle and the tavern (FBX route too) all rendered as polished metal. Checked by
  reading the maps with EditableImage: 160 of 176 distinct metal maps were pure white (mean 252-254).
  Fix: cleared `MetalnessMap` on 6,956 SurfaceAppearances (Workspace + ServerStorage DF3_PropTemplates,
  DF3_V2Templates, DF3_OldMap, GildedRaven_v1). Kept: the 7 GildedRaven `*_Iron` parts and Rook's armour.
  `tools/studio_import/fit_glb.luau` now clears it on every GLB fit (`opts.keepMetal` to opt out).
  **Any new import: clear MetalnessMap unless the piece really is metal.**
- **Village:** `tools/studio_import/village_bounds.luau`. Play area X -170..250, Z -40..320 (420 x 360) with invisible
  walls (`Workspace.Map.VillageBounds`). Parked in `ServerStorage.DF3_FarMap` (nothing deleted): the cliff Hamlet +
  its 34 scan cliffs, 1,295 far pines (> 650 studs; 1,887 left), 27 road lanterns outside the village (20 left),
  34 far rocks. Ground chunks and Ravencrest stay as backdrop: parking the far ground left the castle floating.
- Gotcha: the GLB terrain nodes (`TH_*_Node`, `TF_*_Node`) all pivot at world (0,0,0); use GetBoundingBox for position.
- Open: the hero ground chunks around the tavern (rows TH_*_3 / TH_*_4) render flat lavender-white in Studio while the
  outer chunks show grass; their ColorMaps read fine (olive, 1024). See below for what was found.

## Session 10b (2026-12-16): Sunken Crypt + entrance in the place, town -> tavern -> crypt playtest
Atlas, run 751. Forge's hand-offs: tavern `forge/town-photoreal` @ 7eddab3, crypt `forge/crypt-pass3` @ 7ea3743.
- **Gilded Raven v2** is live as `Workspace.Town.GildedRaven` (swap + doors done in the tavern-import run; the old
  one is parked in `ServerStorage.GildedRaven_v1`). Asset ids: `GildedRaven_v2_00` 93566950533089,
  `_01` 74561986833951, `_02` 101628167829745, `_03` 85731518635036, `GildedRaven_FrontDoor` 75945712622023,
  `GildedRaven_InnDoor` (x4) 129447620715293.
- **Sunken Crypt** = `Workspace.SunkenCrypt` (Geometry sc_00..09, 81 Colliders incl. the entrance seal, 57 Lights,
  CryptArrival, CryptExit). Origin (crypt-local 0,0,0) at world **(400, -200, 800)**, yaw 0, under the far terrain
  (ground there is y 240): reachable only through the portal. Route: `tools/studio_import/crypt_data.py` (JSON ->
  Luau data) + `crypt_import.luau` (fit_glb on all 10: err <= 0.001, scale 1.0; suffix fix-ups; colliders; lights;
  portals; 29 doorway probes = 28 clear + the entrance, which is sealed on purpose).
  Asset ids sc_00..sc_09: 126719897915964, 73595898417231, 73686265428416, 130468888925629, 106150155401138,
  136933006186995, 91372585132665, 105204802034602, 122712313472443, 85691967270660.
- **Crypt lights:** Forge's Cycles-derived values flooded the crypt solid blue in Studio (57 lights stack). Cool fills
  x0.2 (range x0.6), cool spots x0.35, warm practicals x0.8. Source values kept as `B0`/`R0` attributes on each holder.
- **Entrance:** `Workspace.Town.CryptGate` at (-90, 6.75, 120), west edge of the village, arch facing east toward the
  square. Built from clones of the crypt's Sanctum lancet arch (Lancet_01/02/03 + Crown_02), its jamb/lintel colliders,
  a black `Darkness` plate in the opening, and 2 lane lanterns. Placeholder: **Forge to model a proper crypt mouth**
  (stair going down into a mound/ruin) - a freestanding arch reads as a gate, not a hole.
- **PortalService + PortalConfig** (new): BasePart tagged `Portal` with `PortalId` / `Target` (+ `Prompt`, `Place`)
  gets a 0.4 s hold ProximityPrompt and moves the player to the target's top face. Gate "Descend" -> CryptArrival
  (stair foot, facing down the gallery); CryptExit at the stair top "Climb out" -> back in front of the gate.
- **Push route that works:** write the script as a one-ModuleScript `.rbxmx` and load it with robloxstudio
  `import_rbxm` (`source.path`), then strip `\r\n` (Python text mode on Windows adds CR). No pasting, exact source.
  Also good for running big Luau data jobs: import a ModuleScript and `require` it from execute_luau.
- **Playtest (blocky R15, place saved v29):** pathfinding walk spawn -> tavern front door -> hall -> up the stairs ->
  InnDoor2 opened by its prompt -> into the room (all ARRIVED, no stuck waypoints) -> out -> crypt gate -> prompt ->
  crypt stair foot -> galleries to the Sanctum -> back up -> exit prompt -> valley. No script errors.
- Open: the tavern interior renders near-white in the playtest (same stacking-lights problem as the crypt; the lighting
  thread owns it). Lantern template has no textures (flat orange). The "Failed to upload TexturePack ... Referenced
  Asset NN" errors on play are not from the crypt (all 236 of its SurfaceAppearances are rbxassetid).
- White ground band, what was found: the hero chunk ColorMaps (uploaded 2026-12-17 05:29 UTC with the v2 terrain) are
  Approved and their pixels read fine, a neighbour's SurfaceAppearance renders on the same mesh, but a fresh
  SurfaceAppearance with the original id still renders blank. A NEW upload of the same image rendered at once. So
  Studio's session cache most likely kept a "still in review" result from import time. Expected to clear when the
  place is reopened (players fetch fresh). If it doesn't: re-upload those `TH_*_C` maps as JPG (a raw PNG upload of
  `df3_export/v2/export/tex/TH_4_4_C.png` rendered bright BLUE; test id 97989400387751, unused).
- The tavern's new import (other run) brought ~45 more white MetalnessMaps: clear them the same way.

## Session 10c (2026-12-16): "lighting in the tavern is bad"
Atlas, run 751. Chandler's shot: tavern interior blown out to cream/yellow.
- **Lights (live, place v35):** 76 PointLights stacked. `Light_int` x0.2 (range x0.75, 2000K amber 255,140,60),
  `Light_win` x0.1 (range x0.6), `Light_spill` x0.5. Source values kept as `B0`/`R0` attributes on every light.
- **Real cause of the flat cream walls:** every tavern material is full METAL. Blender's glTF exporter packs roughness
  in G of the metallicRoughness texture and fills B (metal) with WHITE when a material has no metal map, relying on
  `metallicFactor = 0`; Roblox ignores the factor. Measured: all MR maps B = 251-255; the StoneAtlas colour is dark
  grey (mean 50) but renders cream. Fix in the file: `tools/studio_import/glb_zero_metal.py in.glb out.glb` (B := 0
  except Iron/Gold/...). Run it on every GLB before upload. **Forge: add this to your export (or fbx_to_glb.py).**
- **(SOLVED session 13: bad crypt EmissiveMask ids) Blocker - TexturePacks fail in this place:** any SurfaceAppearance that is edited OR freshly imported logs
  `Failed to upload TexturePack (... Referenced Asset NN is NOT found ...)` on play and renders blank white. Seen with:
  clearing MetalnessMap (so session 10's metal clear likely caused the white ground band), cloning v1's SAs, and a
  clean upload of the zero-metal tavern (all images Approved, Chandler-owned, Studio signed in as Chandler). Not caused
  by Rook's Preston-owned outfit maps (tested with the outfits removed). Untouched pre-existing SAs still render.
  `fit_glb.luau` no longer clears MetalnessMap (opts.clearMetal for the old behaviour).
- **Ready to swap:** `ServerStorage.GildedRaven_v3_nometal_geo` = Forge's `e32e2a8` tavern (stone dormers, stage move),
  zero-metal, fitted at origin (8,7,152), err <= 0.001, part settings copied. Model ids: 136644318033420,
  87416718509651, 120494907236096, 113794385875622, 125972334996249. Swap = move its gr_00..04 into
  `Workspace.Town.GildedRaven` (park the current gr_00..03) and turn off the dormer win/spill pairs at world x 22, 58
  (z~104) and x 28, 52 (z~148). Do it once TexturePacks upload again (renders untextured until then).

## Session 11 (2026-12-17): combat core (plan item 3)
Atlas. `CombatConfig` + `CombatService` + `CombatController` live in the place (saved v37).
- **Class = the character's `Outfit` attribute** (AvatarService, default Ironbound). Ironbound: sword 3-chain
  22/22/34, hold Ability = block (80% of a frontal hit, paid in stamina; empty bar = guard break 1.5 s, walk 8).
  Wizard: void bolt 26 (12 mana, server-stepped spherecast, 110 studs/s), Ability = Nova 20 in 11 studs (35 mana).
  Rogue: dagger 4-chain 11/11/13/20, x1.5 from behind, Ability = dodge dash 20 studs with 0.35 s i-frames.
- **Server authority:** the client sends only `CombatAction { Action, Aim }`; the server checks alive / cooldown /
  cost / aim within 100 deg of its own facing, then finds hits itself (box in front of ITS HumanoidRootPart, bolt
  stepped on Heartbeat). Targets = Models tagged `Enemy` with a Humanoid. `CombatService.DamagePlayer(player, n,
  from)` (block + dodge applied) and `DamageEnemy(model, n, attacker, pos)` are the API the crypt enemies will use.
- **Input:** Input Action System context built by the controller (`PlayerScripts.CombatInputs.CombatContext`):
  Attack = LMB / R2 / STRIKE button, Ability = RMB or Q / L2 / SKILL button. The touch buttons show only when
  `UserInputService.PreferredInput` is Touch. Stamina / mana bars bottom centre (UiPack.Bar; item 7 restyles).
- **Training dummy:** `Workspace.Training.TrainingDummy` (8, 6.4, 34) by the spawn, tags `TrainingDummy` + `Enemy`.
  400 HP, never dies (breaks at 1 HP, stands up after 3 s, heals after 6 s idle), counters 0.9 s after a hit with a
  crimson telegraph: 14 damage to everyone within 9 studs (block it / dodge it). **Placeholder Studio parts** until
  Forge models it.
- **Playtest results (solo, inputs fired through the real InputActions):** Ironbound chain 22/22/34, counter 14,
  blocked counter 3 (stamina -11.2, walk 8 -> 16 on release). Wizard bolt from 14 studs 26 (mana 100 -> 88), Nova 20.
  Rogue chain 55 total, backstab 17, dash 24 studs, DamagePlayer during dodge 0 / after 10. Death -> respawn at the
  village SpawnLocation after 3.25 s, still Rogue, full pools. Damage number + hit flash + slash parts spawn.
- **New push route (better than pasting):** `python tools/studio_import/push_rbxm.py <out.rbxm> <files...>` writes an
  XML model of ModuleScripts; `mcp__robloxstudio__import_rbxm` with `source.path` loads it into a staging folder, then
  move each script over the old one. The out path must be under `C:/Users/Chandler/Corex/df3_export/`.
- **Gotchas:** Scheduler tiers are `Frame` / `Motion` / `Gui` (not "Render"); a hidden Studio window renders no
  frames, so set LocalPlayer attribute `PerfStats = "Drive"` to see render jobs run in a playtest. The first swing
  right after spawn can be rejected (server facing not settled yet).
- **Not done:** no attack animations (the arms don't move; Rook owns animations), no weapon models, sounds are the
  kit's stock Swing/Hit. Health still uses Roblox's default regen and bar.

## Session 12 (2026-12-17): crypt enemies, AI and spawning (plan item 4)

- `EnemyConfig` + `EnemyService` + `EnemyController`. Three types: **CryptGhoul** (160 HP, slow, melee 24, 0.8 s windup),
  **BoneArcher** (70 HP, arrow 16 at range 48, keeps 14 studs away), **CryptWraith** (55 HP, fast, lunge 12 with a 0.45 s windup).
- AI: Idle -> notice (line of sight, raycast skips players/enemies) -> Chase (direct MoveTo when visible, PathfindingService
  waypoints otherwise; only the crypt `Colliders` are solid) -> telegraphed attack (`CombatService.Broadcast` Windup = the crimson
  outline, then `CombatService.DamagePlayer`, so block and dodge apply) -> Return after a lost target (6 s) or leaving the leash -> die.
- Die: tag removed, EnemyEvent Death (dust + fade), `EnemyService.Died:Connect(function(model, type, killer, position))`
  = **the loot hook for item 6**. The killer is credited from the `LastAttacker` attribute set by `DamageEnemy`.
- Spawning: `EnemyConfig.Areas.SunkenCrypt` has 6 spawn slots (corridor, alcove, sanctum). It fills when a player is inside the crypt
  box, respawns a dead slot after 45 s only when no player is within 40 studs, and clears 30 s after the crypt empties.
  Nothing spawns in the village. `EnemyService.SetAreaActive(name, on)` turns this off for tests.
- **Bodies are PLACEHOLDERS** (`PLACEHOLDER_*` parts, model attribute `Placeholder=true`). When Forge's creature models land
  (piece 1292), put a Model named after the type in `ServerStorage.DF3_EnemyBodies`; `makeBody` clones it instead.
- Combat fixes found while testing: melee boxes now rise from the feet and are taller (Ironbound 9, Rogue 8.5), so they reach a
  wraith standing on something; the wraith's lunge stops 2.5 studs short (it was landing on the player's head); a Wizard bolt
  checks its muzzle for an overlapping enemy first (a spherecast that starts inside a part never hits it, so point-blank bolts missed).
- Playtest (v41): each type noticed, chased, telegraphed and hit; block cut 26->5, 16->3, 12->2; dodge i-frames took 0 from the
  ghoul's strike, the archer's arrow and the wraith's lunge; each type took damage from Rogue, Wizard and Ironbound and died
  with the killer credited. No script errors in the logs.
- TODO: real bodies + animations (Forge 1292); arrow/lunge sounds use placeholders; tune counts once loot exists.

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

## Blocky outfits review (Rook, 2026-12-17)
- Sculpt pass 05748f6 (relay/791) improved hems/braid/knives, but at full-body distance: shoulder drapes read as a flat shelf jutting past the arms, hoods as buckets, Rogue as one dark rectangle. Second pass out to Atlas (piece 1307).
- Lessons for blocky-body outfits: (1) cloth on the box shoulders must slope 35-50 deg and hug the arm, never overhang flat; (2) taper hoods and give them a tail/peak or they read as a box on a box; (3) silhouette breakers (raised pauldron, long cape, staff above head) are what make Voidcrystal read; (4) keep leather/iron values clearly lighter than cloth or the detail vanishes at game distance. Judge from the full-body sheet, not close-ups.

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
## Session 13 (2026-12-17): village + tavern fix round in the place (plan items 2, 8, and the TexturePack blocker)
Atlas, run 787. Place saved **v46**.
- **TexturePack blocker SOLVED (item 11 root cause).** The 9 failing "Referenced Asset NN is NOT found" numbers
  (27, 31, 34, 35, 36, 38, 39, 43, 67) were literal asset ids: 20 SurfaceAppearances in `Workspace.SunkenCrypt.Geometry`
  (Flight/Loculus/Saint `Taper`, Cresset `Flame`/`Smoke` cards) had `EmissiveMaskContent = rbxassetid://NN`, where NN
  is the glTF texture INDEX the GLB importer stored as an id. Every TexturePack upload in the place failed with them,
  so every new or edited SurfaceAppearance rendered white. Cleared to `Content.none` (old value kept in the SA attribute
  `BadEmissiveMask`). The next play logged zero TexturePack errors, with a fresh tavern import in the scene.
  Scan for it: any SA `*Content.Uri` with an id < 100000. `village_import.luau` clears it on every new import.
  The lavender ground strip / north peak (item 11) should now render: check in a playtest with the window visible.
- **Import route (new, one script):** `tools/studio_import/village_data.py` turns Forge's `<Name>_studio.json` packages +
  `village_assets.json` (uploaded ids) into a `VillageImportData` module; `village_import.luau` (+ `fit_glb`) builds a
  building with `InsertService:LoadAsset` (works in Edit for own uploads), fits each GLB in the building's local frame,
  moves it by the placement CFrame (origin + yaw), and adds Colliders / Lights (B0/R0 kept) / SwingDoors (HingeOffset
  computed from the world hinge, so no sign juggling). Push the 3 modules with `push_rbxm.py` + `import_rbxm` into
  `ServerStorage._Import`, run, then delete `_Import`. The glTF coords of Forge's GLBs ARE the building-local Roblox frame.
- **Village (item 8):** `Workspace.Town.{Smithy, Apothecary, ChapelRuin, House1..4, Well, NoticeBoard}` from
  forge/town-photoreal 6a1fa55..7c9a74c, zero-metal re-applied, fit err <= 0.001 each, every one inside its README AABB.
  One valley rock inside the smithy parked in `ServerStorage.DF3_RemovedForVillage`. Warm practicals bumped where Forge's
  renders were short (houses x1.25, chapel x1.4, well x1.25; attribute `WarmBump` on the building).
- **Tavern (item 2):** Forge's 0be8710 (glass set back, darker plaster/wood) swapped in one step: new gr_00/03/04 + gr_01/02
  from `GildedRaven_v3_nometal_geo`; colliders (197) and lights (69, retuned int x0.2/r x0.75 amber, win x0.1/r x0.6,
  spill x0.5; 8 biggest int lights cast shadows) rebuilt from the JSON. Doors kept. Old pieces parked in
  `ServerStorage.GildedRaven_v31_backup`. No duplicate tavern geometry anywhere (the old z-fighting cause).
- **Forge regression fixed here:** 0be8710 still had the card table + 4 stools in the bard stage's spot (sunk into the
  stage; colliders #175-179 overlapping stage #159). Moved them +17 x / +16 z to mid-hall (local 31,-29, where v31 had it)
  with the new `glb_move_pieces.py` (moves whole loose pieces inside boxes; the bard's stool and stand on the stage are
  excluded) before upload; `village_assets.json` "fix" moves the matching colliders and the table candle light.
  **Forge: apply the same move in build_tavern.py**, or the next export brings it back.
- **Playtest walks (server MoveTo/pathfinding, blocky R15):** apothecary square -> door -> shop floor -> round the
  counter -> shelves -> out; door closed = blocks, open = passes (driven via SwingAlpha; scripted prompt input doesn't
  fire). Smithy arch -> anvil -> forge. Well N/E/S/W. Fronts of House1-4, notice board. Chapel west door -> aisle ->
  graveyard. Tavern door -> hall -> round the moved card table -> deep hall; stairs straight up and down to the gallery.
  All ARRIVED. Pathfinding agents snag on the apothecary's open door leaf (it sticks out 4.5 studs at the east jamb;
  the navmesh misses it): players walk round it, NPC paths near that door may need a waypoint nudge.
- **Not seen:** no screenshots this session. The Studio window was minimized and capture needs it visible, so
  window flicker, interior brightness and texture look are NOT eyeballed. Evidence instead: Forge's 0 coplanar glass
  faces, no overlapping tavern copy, zero TexturePack errors. Next session with the window visible: shots of the tavern
  windows and hall, the smithy, apothecary, chapel and the ground by the tavern (item 11).
- `DoorService`/`DoorConfig` exist in the place but only on branch `relay/758-fine-by-me-atlas-can-do-the-import`
  (145d21a), not on main: merge or copy them to `src/` so the source of truth holds.
- Uploaded ids: `tools/studio_import/village_assets.json` (the first three tavern v4 uploads are unused).

## Wizard + Rogue sculpt pass (2026-12-17, Atlas, run 791)

Rook's brief: hoods read as buckets, Rogue legs plain boxes, Wizard robe edges flat. Done in `art/classes/blocky`:
- `hood2` (blocky_lib): rounded sections, a soft peak swept back, the face opening drawn forward (shadow cavity) and a
  thick lumpy rolled edge round hem + opening; the roll seats the hood on the face at the jaw. `hood_drape`
  (build_blocky): a separate shoulder cape, pointed front/back, dagged hem (Wizard), slope off the shoulders, neck
  tucked into the torso. Fold creases = `add_creases` (wave bands -> Bump in the material, baked into the normal map).
- Rogue legs: quilted trousers, leg wraps, dagged cuffs, boot band, greave mesh (shin plate, knee cop + boss + rivets,
  leaf wing), toe caps / heel counters. Wizard: dagged skirt and bell-sleeve hems with raised bronze braid trims
  (`shell(trims=..., edge_trims=..., trim_apart=True)` - trims are their own mesh to stay under 10k tris).
- Gotchas: (1) the even-offset Solidify throws verts metres out on welded/folded-back shells (the hood peak made a
  2 m spike off the back) - `finish(even=False)` for those; (2) zero-width strips do the same (drape neck: keep
  B - rs > the box half depth); (3) high Distortion on the crease wave bands reads as bark/scales, keep it ~1-1.6;
  (4) a closed island built inside-out (leaf wing) fails the check - `outward()` flips by signed volume.
- Art check PASS (102/102 both), all pieces <= 10k tris. Bake/upload/swap: `tools/studio_import/outfit_data.py`
  (roblox_ids.json -> luau table) + `swap_outfits.luau` (re-weld new pieces onto `Workspace.ClassOutfitMannequins`).
- Shipped (run 791): baked (`bake_export.py -- bake Wizard Rogue`, 16 GLBs each), uploaded as Chandler (32 Model
  assets, all moderation Approved), `roblox_ids.json` updated, swapped onto `Workspace.ClassOutfitMannequins` with
  `swap_outfits.luau` (every piece posErr <= 0.0001, sizeErr 0; old models parked in `ServerStorage.ClassOutfits_Prev`).
  Place saved v49. In-Studio screenshot skipped: capture times out while the Studio window is minimized.

## Wizard + Rogue second pass (2026-12-17, Atlas, run 793)

Rook's 5 points, built in `art/classes/blocky/build_blocky.py` + `blocky_lib.py`:
- **Drape, not shelf**: `hood_drape` slopes from the neck (rise 0.40 under the hood, falls with q^1.6), rolls over the
  UpperArm corner at z~4.37 and hangs to ~3.42 (above the elbow). Max overhang past the arm box: 0.155 (Wizard) / 0.124 (Rogue).
  Front/back walls flare A-line toward the hem. Wizard front = 4 pointed dags; Rogue = one asymmetric slanted fold + torn edge.
  WZ_Mantle removed (the drape replaces it); the clasp follows `wz_drape_wall(z)`.
- **Hoods**: rows taper to the peak. Wizard tip (0,0.85,6.22) bends back; Rogue liripipe tail (`hood2(tail=...)`, `RG_TAIL`, ~0.75 stud).
- **Silhouette**: Rogue layered left pauldron (3 riveted leather lames, `lame()` + `pauldron()`), cape to the knee (hem 1.30-1.60,
  7 tears). Wizard staff on STAFF_A/B so the crook rises ~1 stud over the head on the left.
- **Values**: leather tints lifted (base -> sRGB ~80/56/43 via tint ~(1.3-1.45, 1.2-1.33, 1.17-1.18) on the scanned brown_leather),
  cloth kept dark; knee cops now iron with bright worn edges (`mat_plate` edge_col ~0.7).
- **Bracer**: split shell, tongue plate, crossed cords + iron eyelets, two cuff bands.

Gotchas:
- `solidify use_even_offset` explodes verts on folded/welded shells: the drape threw spikes to z 8.3, and an old WZ_BellSleeve
  stray at x 3.26 was the thin dark line beside the Wizard in older renders. Use `finish(even=False)` / `shell(even=False)`.
- Bracer cuffs must fit the hand box asymmetrically (`span`, buried 0.10): the hand face sits at x 1.008, so a centred cuff z-fights.
- Raising the bottom hood rows unseats the jaw roll ("kissing 0% sunk"): keep rows 1-2 at (0.86, 0.78).

Honest read: the drapes still look a bit broad and rounded-boxy from the front. The pauldron is the strongest new silhouette cue.
Before/after: `art/classes/blocky/renders/Classes_vs_Voidcrystal_before_after.png`.
In the place: re-baked with `art/armor/blocky/bake_export.py`, 32 GLBs uploaded as Chandler ("DF3 <Set> <Part> v3", all
moderation Approved), `roblox_ids.json` + `tools/studio_import/outfit_data.luau` updated, swapped onto
`Workspace.ClassOutfitMannequins` (all 32 posErr <= 0.0001, sizeErr 0; run-791 set parked in `ServerStorage.ClassOutfits_Prev`).
Place saved v54. Studio screenshot skipped: capture times out while Studio is minimized.

## Session 14 (2026-12-17): Forge's crypt enemy bodies + animations live (plan item 4, Studio half)
Atlas, run 787, piece 1304. Place saved **v53**.
- **Bodies:** `ServerStorage.DF3_EnemyBodies/{CryptGhoul, BoneArcher, CryptWraith}` from forge/town-photoreal 1176cc3
  (`art/enemies/`), built with `art/enemies/studio/EnemyRigBuilder.luau`. Uploads (Chandler's account, all Approved) in
  `art/enemies/roblox_ids.json`: 3 Model assets (the GLBs) + 18 Animation assets.
- **Animation publish route (headless, works):** `B.MakeSequences(data)` in Edit -> robloxstudio `export_rbxm` of each
  KeyframeSequence to `C:/Users/Chandler/Corex/df3_export/...rbxm` -> `open_cloud_invoke POST /assets/v1/assets`
  `assetType "Animation"`, file content type `model/x-rbxm` -> poll the operation. Round-trip checked with
  `KeyframeSequenceProvider:GetKeyframeSequenceAsync` (same keyframes/poses/loop/priority).
- **Gotcha - importer half turn on rigs:** the GLB came in with every part's rotation = identity but x/z of every centre
  negated (the half turn is baked into the meshes). EnemyRigBuilder now detects it and gives each part `* Ry(pi)`,
  C1 `Ry(pi)^-1 *` and C0 `Ry(pi)^-1 *` for non-root parents. Checked: Motor6D chain error < 0.00015, posed (attack kf)
  vs the file's FK < 1e-6 stud. The root is the body's only collider (CanCollide true).
- **EnemyService wiring:** Animator tracks per enemy; idle/walk by real ground speed (walk paced to WalkCycleSpeed), windup
  with the telegraph, attack at windup end, damage on the attack's KeyframeMarker (`strike` 0.133 s / `release` 0.067 s,
  timer fallback MarkerAt+0.1), hit react on damage outside an attack (never over a windup), archer `Arrow` part
  Transparency 1 except windup(`nock`)->`release`, the shot leaves from the Arrow part. Death: `Died` fires at once (loot
  hook), the root is pinned, `death` plays (1.6/1.5/1.4 s), then the last pose is frozen (all parts anchored, joints gone,
  no collisions) and EnemyController fades it (Death payload `Delay`). Placeholders only if a body is missing (warns).
- **Why no physics tumble:** Forge's `death` ends with the ghoul's hands ~0.85 and the wraith's hands/tatters ~1.2 stud
  (part centres) BELOW the floor; unanchored, those parts started inside the floor collider and fell out of the crypt.
  **Forge: lift the death keyframes so no part goes under y 0** (then re-upload the 2 death anims, update EnemyConfig).
- **Playtest (v53 code, solo, real InputActions):** all 6 crypt slots spawn real bodies; ghoul idle->walk->windup 0.8->
  attack, 24 lands 0.13 s into attack; Ironbound block 24 -> 5; archer backs off with walk, arrow visible only in the
  draw, 16 per shot from the Arrow part; wraith floats (root 4.2 = HipHeight 3.2 + 1), Rogue dodge took 0, undodged
  lunge 12; hit react seen on all three; 6/6 kills with killer credited by `Died`; corpses keep the death pose on server
  and client; slots respawned. Feet/root height exact (root - floor = HipHeight + 1 throughout). No script errors, no new
  TexturePack errors (scan: no SA/MeshPart id < 100000 in the place).
- **Test harness gotcha:** CombatController sends the CAMERA look as Aim; a scripted test must aim the camera at the
  target, not only turn the root, or the server rejects/misses the swing.
- **Not seen:** Studio is still minimized, so no screenshots/video of the bodies, textures or animations; all checks above
  are numeric.

## Session 15 (2026-12-17): DungeonGate in the place + PortalService wired (plan item 9, Atlas half)
Atlas, run 787, piece 1310. Place saved **v56**.
- **Gate:** `Workspace.Town.DungeonGate` from forge/town-photoreal b7715be (`art/town/village/DungeonGate/studio/`),
  zero-metal re-applied, uploaded as Model 93060750197744 (Approved), built with `village_import.luau` (fit err 0.001,
  world AABB x -171.1..-130.0, z 94.4..146.3, exactly the README extent), 105 colliders, 8 lights (Forge's values,
  1.2/30 cresset spill .. 0.21/14 violet tunnel fill). Stair checked by ray: treads step 1 stud down from 7.36 to
  -0.64 at x -162; the facade faces east (+X) to the square. No half-turn problem (that gotcha is rigs only).
- **Old gate** (`Town.CryptGate` at x -86, Ravencrest lancets + lanterns + `CryptGatePortal`) parked in
  `ServerStorage.DF3_RemovedForGate`; its Portal tag removed (attribute `WasPortal`), because `GetTagged` also finds
  tagged parts in ServerStorage and `PortalService.Find` could pick the stale one.
- **Terrain carve (gotcha):** the valley floor is heightmap **MeshParts** (`Map.Terrain.terrain_04.TH_3_4`, 41x41
  verts on a 4-stud grid, glTF coords == world), not voxels: "fill with Air" does nothing (0 voxels there). New
  `tools/studio_import/glb_carve_tile.py` cuts the tile out of `df3_export/v2/export/terrain_04.glb` and sinks the
  20 grid verts in x -164..-152, z 112..128 to y -3; uploaded as 98959471272349, fitted (err 0.0001), the old tile's
  SurfaceAppearance cloned on (no new TexturePack), same collision/props; old tile parked in `DF3_RemovedForGate`.
  The slope to the untouched ring stays under the top landing (x -148: 6.3, x -150: 1.7, under tread 1 at 6.36) and
  behind the soot plug (x -166: 2.0). Ids + box in `village_assets.json` "terrain_carve".
- **Portals:** `village_data.py` now keeps named non-colliding volumes (`n`, `cc`); `village_import` makes them
  CanCollide/CanQuery off markers. `DungeonGate.PortalTrigger` moved from the top landing to the stair foot
  (local [20,-5,-9], 8x6x4 = last two treads + landing; Forge's spot kept in attribute `ForgePos`), tag Portal,
  PortalId CryptGate, Target CryptArrival, **Walk = true**. `DungeonGate.GateArrival` = PortalId GateArrival (arrival
  only, LookVector +X to the square). `SunkenCrypt.CryptExit` Target CryptGate -> **GateArrival** (prompt "Climb out").
- **PortalService (src):** Walk portals = a server box check every 0.15 s (no prompt); prompts unchanged for the rest.
  `Send` fades the client to violet-black (PortalEvent Out, 0.45 s), moves, holds 0.15 s, fades in 0.7 s
  (`PortalController`, UiPack.Screen "PortalFade"). `PortalService.SetRoute(portalId, fn(player, portal))` overrides
  a portal for **item 5** (build a run / gather a party at CryptGate) without touching parts; `Place()` = move now.
- **Playtest (solo, server MoveTo/pathfinding, blocky R15):** spawn -> square -> forecourt 45/45 waypoints; forecourt
  -> arch -> down the stair (root y 10.6 -> 2.8, one stud per tread, no snag) -> teleported 2.1 s after leaving the
  forecourt -> CryptArrival (408,-196.8,797) standing, facing -Z; -> CryptExit (prompt in range) -> Send(Target) ->
  forecourt GateArrival (-134.5, root 10.55, ground 7.38), facing +X, not inside the trigger; -> square 43/43;
  second run square -> gate -> crypt 44/44, teleport again after 2.1 s. Client veil back to transparent. No new log
  lines at all during the run (no script errors, no TexturePack errors); scan: 0 SA ids < 100000.
- **Not seen:** Studio still minimized: no shots from the square or the arch. Whether the gate reads from the square at
  night (8 warm lights + Neon flames) is unverified by eye. Next visible session: shot from the square (spawn) and at
  the arch, and decide if the cresset spill needs a bump like the houses got.

## Session 16 (2026-12-17): dungeon runs through the gate (plan item 5) + DoorService on the branch (item 16)
Atlas, run 795, branch `relay/795-dark-fantasy-3-place-81079930569057-plan` (merged relay/787 first: EnemyService + gate).
- **DungeonConfig / DungeonService / DungeonController.** The gate's walk-in portal (PortalId `CryptGate`) is taken over with
  `PortalService.SetRoute`: walking in joins a gathering group (your Roblox party via `Player.PartyId`, else the public
  group) for `GatherTime` 5 s ("Descending in N" toast), then everyone lands together at the stair foot of a FRESH layout.
  A party member walking in while their party's run is going joins it. Max 10 players.
- **Room kit = the placed Sunken Crypt, cut into 16-stud cells at server start** (406 pieces: MeshParts, invisible
  colliders, practical lights). Rooms (cells in crypt-local grid, +j = crypt -Z): Descent (0,-1) entry, Straight (0,0)
  +variants (0,3) (0,5), Moonwell (0,1) +(0,4), Tee (0,2) ports S N E, Shrine (1,2) port W, Sanctum 3x3 (-1..1, 6..8) port S.
  No uploads: a run is clones of the crypt's own pieces turned in quarter turns. `CFrame.Angles(0, q*pi/2, 0)` takes
  E -> N (crypt -Z), matching the kit README.
- **Layout:** seeded random walk on the grid: Descent -> 4-6 main rooms (Straight / Moonwell / Tee; a Tee's spare port
  always gets a Shrine) -> Sanctum; never overlapping, total <= 10 rooms (300 seeds: 0 failures, 6-10 rooms).
- **Run areas:** `Workspace.DungeonRuns/Run_<id>` at (1800, -320, -1800) + 700 X per slot (8 slots), above
  FallenPartsDestroyHeight -500. Arrival pads per player (sideways spread), a "Climb out" prompt pad at the stair top
  (-> GateArrival). Membership checked every 1 s: died / left / outside the area -> out of the run; an empty run is
  destroyed (enemies through the new `EnemyService.Remove`).
- **Enemies:** `EnemyService.Spawn` per room from `DungeonConfig.Spawns`, count and health scaled per extra player
  (+25% health each). The first 2 main rooms are quiet: with 1 quiet room, archers 2 rooms in shot the arrival down the
  corridor (a player idle at the arrival died in ~7 s). **Boss** = new EnemyConfig type `CryptGhoulBrute` ("The Sexton",
  900 HP, +60% per extra player): EnemyService now supports `Body` (wear another type's body) and `Scale` (Model:ScaleTo).
- **End:** the boss's Died -> every member gets gold (`DataService.AddCash`, 120 + 10/room; the currency is still "Cash")
  and items through `InventoryService.Give(player, id, qty)` IF it exists (Rook's item 6; until then listed as pending),
  the rest of the enemies are removed, results toasts ("CRYPT CLEARED", "+200 gold", "9 slain in 0:11", "Climbing out"),
  and after 8 s everyone is sent to GateArrival; the run is then empty and destroyed.
- **Push route:** the PUSH.md HTTP loop is still blocked, so I used `push_rbxm.py` + `import_rbxm` into a stage folder, then
  `.Source` copied over the existing scripts. Before overwriting, I checked that Studio's EnemyService, EnemyConfig and
  PortalService match the branch byte for byte (Studio keeps CRLF).
- **Playtests (place v58):**
  - Solo: gate walk-in -> run 1 (7 rooms), landed standing.
  - 2 players (multiplayer_playtest): both walked into the gate 1.5-2 s apart and landed in ONE run, side by side. The
    first run had 8 rooms and the second a different 10-room layout. Then: kills credited, the boss banner on entering the
    Sanctum (2/2), boss killed -> cleared, both got +200 Cash, the client showed the results, both returned to
    GateArrival (3.7 / 5.4 studs) and the run folder was destroyed with 0 enemies left registered.
  - Climb out -> the empty run was destroyed.
  - Both players dying -> the run was destroyed.
  - Final solo run on the shipped build: rooms 2-3 empty, player at 140/140 HP after 6 s idle.
- **Item 16:** `DoorService.luau` + `DoorConfig.luau` from relay/758 (145d21a) are in src, identical to the place.
- **TODO:** a real reward item once Rook's loot lands (`Rewards.Items` id "CryptRelic"); a Turn/Cross/Tomb would need
  those assemblies placed in the crypt (kit.json has them) or uploaded; screenshots of a run once Studio is visible; the
  boss's attack set is the ghoul's (no special moves yet).

## Session 16b (2026-12-17): loot and progression (plan item 6, Rook, run 796)

**Built** (config first, kit house rules):
- `GearConfig` + `Shared/Modules/GearItems`: 10 gear bases (Head / Chest / Legs, plus one weapon per class) x 4 tiers (Worn 0.6x, Common 1x, Fine 1.6x, Cursed 2.4x with -15 Health). Item ids are `<Base>_<Tier>`, e.g. `Hauberk_Fine`. Each item has a Price, kept for the shops (item 10).
- `LootConfig` + `LootService`:
  - Per-enemy drop tables (gold range, gear chance, tier weights).
  - Rolls happen on `EnemyService.Died`. A weapon drop is for the killer's class 30% of the time.
  - Drops are Blender models (`ServerStorage.DF3_Loot`: GoldPile / Satchel, with the band tinted by tier), bob client-side, can be picked up by walking within 6 studs, belong to the killer for 15 s and despawn after 60 s.
- `GearService`:
  - Saves `Bag {[id]=count}` and `Equipped {[slot]=id}` in the ProfileStore profile.
  - Gold is DataService's currency, renamed `Cash -> Gold` by DataMigrations v2.
  - Equip totals are mirrored to the player attributes `GearHealth` / `GearMana` / `GearDamage`.
- `CombatService`:
  - MaxHealth = class + GearHealth, MaxMana = class + GearMana (casters only).
  - `DamageEnemy` multiplies by `1 + GearDamage`.
  - Changing gear re-applies the class while you're alive.
- `GearController` + the "Gear" window (UiPack Upgrades view; G key or the topbar "Gear" icon), the Gold HUD stat, and `LootController` (bob, pickup toast in the tier colour, coin sound).
- Cmdr: `givegear <players> <itemId> [count]`.

**API for Atlas / items 7 and 10** (in `InventoryService`, which forwards to GearService):
- `InventoryService.Give(player, itemId, qty?) -> bool`
- `InventoryService.Take(player, itemId, qty?) -> bool`: never takes the last copy of an equipped item.
- `InventoryService.Count(player, itemId) -> number`
- `InventoryService.AddGold(player, n) -> bool`: n can be negative for spending; it refuses to go below 0.
- `GearService.Equip(player, slot, itemId?)` and `GearService.Changed`. For prices, use `GearItems.Get(id).Price` and `GearConfig.SellShare`.

**Checked** (scratch place on Rook's PC, full src push, solo playtest):
- 1000 Ghoul rolls gave 40.8% gear, split Worn 185 / Common 158 / Fine 52 / Cursed 13.
- 6 kills gave 10 drops. Walking over them gave 82 gold and 4 items in the Bag.
- Equipping through the real `GearEquip` bridge took MaxHealth from 140 to 157, and a 100 hit to 107.
- Equipping an item you don't own is refused.
- The Gear window renders, and the profile holds Gold / Bag / Equipped.
- Not checked here: the rejoin test (ProfileStore is mock in an unpublished place) and real crypt kills. Both are left for DF3.

**To do in the DF3 place (AI_PC):**
- Import `art/loot/GoldPile.glb` and `Satchel.glb` into `ServerStorage.DF3_Loot` as Models. GoldPile's PrimaryPart is `Coins`. Satchel's PrimaryPart is `Body`, with meshes `Flap` / `Band` / `Buckle` / `Handle` named exactly.
- Upload the 4 slot icons and fill the `IconPicksConfig` `GearHead` / `GearChest` / `GearLegs` / `GearWeapon` ids (they show a Star until then).
- Gear is stat-only: there are no per-tier wearable models yet.

**Gotchas:**
- Studio now refuses `http://127.0.0.1` from execute_luau ("Request to private/reserved IP addresses is not allowed"), but `http://localhost` works. When pushing, rewrite the host, including the `ui_import.lua` line inside push.lua (it fetches `127.0.0.1` itself).
- The robloxstudio connector can't set HttpEnabled (it lacks the LocalUser capability). Set it through the Roblox_Studio connector, then run the push through either.
- On Rook's PC, port 34991 belongs to another program. Run the servers with `KIT_SERVE_PORT` / `KIT_SYNC_PORT` set (41890 / 41891 this session).
- `EnemyService.Died` is a BindableEvent's `.Event`, so tests can't `:Fire` it. Test with `LootService.Roll` + `LootService.Drop` instead.
- Clicks in an open window no longer swing: CombatController.onAttack returns while ClientState.MenuOpen().

### Session 16b, Studio half (Atlas, run 797): loot live in the place, **v59**
- Merged relay/796 onto main (which has the dungeon runs). Boss reward now real: `DungeonConfig.Rewards.Items = { { Tier = "Fine" } }`
  = a random Fine piece that fits the player's class, through `InventoryService.Give`; gold through `InventoryService.AddGold`.
- Pushed the 22 changed scripts (Studio hashes == base before, == HEAD after). `ServerStorage.DF3_Loot`: GoldPile (asset
  80438663543164, PrimaryPart Coins) and Satchel (91692369598014, PrimaryPart Body; Flap/Band/Buckle/Handle), uploaded as Chandler.
- Slot icons: the icon pack isn't on Chandler's PC, so `art/ui/gear_icons/make_gear_icons.py` draws them in the pack style
  (thick black outline, steel fill, shade + white highlight); ids in IconPicksConfig (GearHead 85407755247744,
  GearChest 130204403328486, GearLegs 101665483214837, GearWeapon 88590727512257).
- Playtest (crypt runs): 8 kills credited to the player -> 10 drops (7 gold, 3 satchels) on the floor at the corpses; a
  second run's 8 drops all taken by walking the character (pathfinding) over them: Gold 35 -> 92, 4 items in the Bag
  with "Picked up <name>" toasts. Boss kill: +220 gold, Robe_Fine given, back at the gate. Equip via GearEquip: Fine Slate
  Robe MaxHealth 140 -> 156; Worn Longsword a 100 hit -> 107 (100 unequipped). Rejoin (stop + new playtest, real
  ProfileStore): Gold 312, the 5-item Bag, Equipped Chest+Weapon and MaxHealth 156 all back; Gear window lists them, equipped first.
- **Minimized Studio = no tweens:** a test tween stays at its start, so the drop bob and the HUD gold count-up (a tween
  on a NumberValue; the attribute was 92 while the label read 0) can't be seen until the window is visible.
- **TODO:** a CryptWraith reached the arrival room 4 s into one run (player 140 -> 91): wraiths path through the 2 safe
  rooms; leash them to their room or give the first rooms a no-aggro zone.

## Session 17 (2026-12-17): dungeon-run enemies stay in their room (plan item 4 follow-up), place **v62**
Atlas, run 798. Cause of the item-6 hit at the arrival (seed 5151): a dead-end Shrine sits straight north of the safe
Tee, 48 studs down the arrival corridor; its wraith (NoticeRange 45, WalkSpeed 20) saw the player and ran in.
- **Room leash** (`EnemyConfig.Leash`, `EnemyService.Spawn(type, cf, parent, room)`): DungeonService passes each enemy
  its placement's box (`Run:roomBox(p)`: the union of the room's 16-stud cells, floor to `DungeonConfig.RoomHeight` 24).
  A leashed enemy only notices players inside its room (Margin 1), moves to targets clamped Inset 1.5 inside its walls,
  lunges stop LungeInset 3.5 inside (the wraith slid 0.56 past the wall at 1.5), holds at the wall when the target
  leaves and gives up after GiveUp 3 s (walks home, keeps its health: Heal false). A player who hurts it from outside
  can be hit back from inside for GiveUp s. Pushed > Stray 4 outside -> home. No room (the placed SunkenCrypt areas) =
  the old LeashRange behaviour, unchanged; the boss gets the Sanctum box.
- **Death v2 anims:** Forge 162e412 (ghoul/wraith death above the floor) published as Chandler: CryptGhoul death
  91758928680288 (also the boss), CryptWraith death 70495295221575, both Approved, round-trip 5/5 and 4/4 keyframes;
  `art/enemies/*/<Name>_death_v2.rbxm`, `roblox_ids.json` updated.
- **Playtest (final build):** 3 runs (seeds 5151 / 4242 / 9090 -> 17009): standing at the arrival 20 s from full HP =
  156/156 throughout, 0 enemy samples inside Descent + the 2 safe rooms, 0 enemies chasing; then in the nearest enemy
  room the ghoul / archer chased and attacked (156 -> 113 / 129); back at the arrival it walked home and idled at 50 %
  health; no enemy ever left its room (max 0.00 studs). Wraith in the 5151 shrine: fought inside (156 -> 126), gave up
  3.8 s after the player stepped 4 studs out of the doorway, provoked 3 times from outside -> attacked from inside,
  0.00 past the wall, health 52 -> 49 -> 46 (no heal). Placed SunkenCrypt: 6 enemies, no leash, still fight.

## Session 17b (2026-12-17): village shops (plan item 10, Rook, run 796 branch)

What's on the branch (`relay/796-plan-item-10-village-shops-for-dark-fant`), not in the place yet:
- **ShopConfig / ShopService / ShopController.** Three keepers are built at start in `Workspace.ShopKeepers`: blocky R15 from AvatarConfig, root anchored, dropped onto the floor by a ray from `Stand`, idle loop, and a wave when you walk within 14 studs. Each has a "Talk" prompt (E) that opens its UiPack window (Upgrades view plus tab column, menus Smith / Apothecary / Inn in UiPackConfig) and shows the keeper's greeting as a chat bubble.
  - **Smith** (Brann): Buy the 10 `*_Common` pieces / Sell the bag at `Price * SellShare` / Upgrade one tier up to Fine for 0.6 of the next tier's price. If you wear your only copy, the new piece takes its slot.
  - **Apothecary** (Mother Wren): Buy / Sell potions.
  - **Inn** (Old Gideon): Rest for 10 Gold = full health and mana. It is refused, free of charge, when you are already full.
  - Gold and items move only through `InventoryService.AddGold / Give / Take`. The server checks the stock, the mode and that you are within Reach 16 of the keeper. The window closes when you walk away.
- **Items** (`Shared/Modules/Items`) is the one lookup for bag items: gear (GearItems, `Kind = "Gear"`) plus potions (PotionConfig, `Kind = "Potion"`). It also holds `Items.SellPrice` and `Items.Upgrade` (next tier and cost; shared by the server and the window). GearService.Give now validates with Items, so potions live in `data.Bag`.
- **PotionConfig / PotionService / PotionController.** Health Draught (+60 health) and Mana Tincture (+60 mana) cost 25 each. The hotbar sits bottom centre: Z / X, D-pad left / right, or tap a square. It shows "key xN" and dims at 0. The drink is refused when you're at full (no potion used), and there is a 1.5 s cooldown. It goes through `CombatService.Restore(player, health, mana)` (new).

Checked in a scratch place, solo playtest (mock ProfileStore):
- Keepers spawn with an Animator and play the idle.
- Smith: buying a helm and a longsword, upgrading the helm to Fine, then selling the sword took gold from 1000 to 889, which matches the prices.
- Apothecary: 2 draughts + 1 tincture cost 75.
- Pressing Z at 70/140 health healed to full and the count dropped 2 → 1.
- Inn rest took health from 30 to 140 for 10 gold.
- The windows render with tier-coloured names, green/red prices and tabs.

Gotchas:
- A CanvasGroup around a pack Square clips the square's label and outline. Dim with `UiPack.Dim(square, on)` instead.
- `Players:CreateHumanoidModelFromDescription` models come with an Animator; no need to add one.

TODO (DF3, Atlas):
- Upload the 3 icons as Chandler and fill the ids in IconPicksConfig. Until then they show the Star fallback. The icons:
  - PotionHealth = `Tools/Potion 1/Potion 1 Outline 256.png`
  - PotionMana = `Tools/Potion 1/Potion 1 Blue Outline 256.png`
  - InnRest = `General/Bed/Bed Red Outline 256.png`
- Push into the place, then check that every `Stand` lands behind its counter and is clear of geometry. Tune the numbers in ShopConfig.
- In the place: playtest the trades, then rejoin and check that gold and the bag are kept.
- Keeper clothing: the Smith wears ClassOutfits/Ironbound and the Apothecary wears Wizard. Toolbox outfits are Chandler's or Preston's pick.

**Done in DF3 (Atlas, run 800, place v65):**
- All 12 files were pushed after a diff. The 4 shared files matched f0bd83e. CombatService was relay/787's dummy-anim version, so the pushed file is a clean 3-way merge carrying both that change and `Restore`. Studio hashes = HEAD.
- Icons are uploaded as Chandler, all moderation Approved:
  - PotionHealth 125062113484330
  - PotionMana 126355765698224
  - InnRest 129585879057908
  - Pack Potion 1 recoloured red/blue + a pack-style bed, from `art/ui/shop_icons/make_shop_icons.py`.
- Keepers: the first build floated about 2 studs, because the floor ray hit the buildings' non-colliding visual meshes. Fixed with `RespectCanCollide = true` in ShopService.
  - Feet are now on the floor colliders: smith 6.62, apothecary 7.11, inn 7.10.
  - Facings are +X, -Z and -Z.
  - Each keeper stands between its counter/anvil and the back shelves/forge, with no collider overlap. ShopConfig Stand/Face are unchanged.
- Playtest (real DataStore):
  - Smith: buy a Longsword_Common, sell an IronHelm_Worn, upgrade an unworn Breeches_Common → Fine.
  - Smith, worn piece: upgrading the *worn* Longsword_Common → Fine kept the Weapon slot on Longsword_Fine.
  - Gold went 312 → 115, exactly the prices.
  - Apothecary: bought a draught (→ 90). At 86/156 health the Z InputAction drank it: count 1 → 0, health → full.
  - Inn: rest at 50/156 → 156 for 10 gold (→ 80).
  - After stop + start (rejoin): gold 80, the same bag and Equipped.
- Gotcha: virtual key presses and screenshots fail while Studio is minimized. `InputAction:Fire(true)` from a client eval drives the real binding instead.

## Session 18 (2026-12-17): death anims above the floor + training dummy and class weapons (plan items 4, 14), place **v64**
Atlas, run 787, piece 1325 (built on run 798's merge, v62).
- **Death anims:** ghoul + wraith v2 were already published by run 798 (91758928680288 / 70495295221575). Forge's
  BoneArcher fix (4462d0c, foot no longer 0.26 under at t 0.43) published as Chandler: **102471528444819** (Approved),
  `art/enemies/BoneArcher/BoneArcher_death_v2.rbxm`, EnemyConfig + `roblox_ids.json` updated.
  Crypt playtest, one kill of each type with the new ids playing, sampled every 0.05 s for 2.4 s: lowest part CENTRE above
  the floor ghoul +0.14 (LeftLowerArm), wraith +0.15 (Tatter2), archer +0.09 (RightFoot) (were -0.85 / -1.2). Lowest
  bounding-box corner -0.23 / -0.25 / -0.05 (boxes overhang the mesh; Forge's vertex replay: -0.031 / +0.023 / -0.054 = soles).
- **Freeze-and-fade kept on purpose:** limbs are CanCollide false (the root is the only collider), so a broken body can't
  "settle" on the floor, it falls through it. The death animation IS the collapse; freezing its last pose (now above the
  floor) is the design, not a workaround any more. EnemyService untouched.
- **Uploads (Chandler, all Approved), `art/props/combat/roblox_ids.json`:** Models TrainingDummy 116398416254453,
  IronboundLongsword 77820539697468, WizardStaff 139858070196827, RogueDagger 78610640609644; Image WizardStaff emissive
  103924906369058; Animations dummy idle 140711749324386, hit 106872838099662.
- **Gotcha - importer emissive index:** the staff GLB's SurfaceAppearance came in with `EmissiveMaskContent =
  rbxassetid://6` (a glTF texture index, same bug as the crypt's 27..67 in v46) and fired one "Referenced Asset 6 is NOT
  found" TexturePack error. Fix: upload `<Name>_emissive.png` as an Image and set EmissiveMaskContent / Tint (133,48,235) /
  Strength 1 by hand; delete the raw import. Scan after: 0 SA ids < 100000 in the place, no TexturePack errors in playtests.
- **Dummy:** `Workspace.Training.TrainingDummy` = Forge's GLB rigged with EnemyRigBuilder (half turn detected, motor error
  0.00000), root anchored at the old spot (8, ground 6.38, 34) and yaw 29.7 deg, Humanoid (same name/display) + Animator,
  tags Enemy + TrainingDummy, Base and Torso collide. Old block dummy in `ServerStorage.DF3_RemovedForDummy` (its tags
  removed, attribute WasTags) because GetTagged also finds tagged models in ServerStorage.
  `CombatConfig.Dummy.Animations` + `CombatService.dummyTracks`: idle loop, `hit` (Action) restarts on every hurt.
- **Weapons:** new `WeaponConfig` / `WeaponService` / `WeaponController`. Server welds a clone of
  `ServerStorage.DF3_Weapons.<Mesh>` to the body part per class (Outfit attribute; re-welds on `outfit`), in
  `character.Weapon`; C1 = Grip offset * Ry(pi) (importer half turn). Client plays Roblox's R15 toolnone (507768375,
  Action, right arm only: checked its keyframes) so the blade/staff stands up in front, and redraws the weapon parts in
  first person after the camera step.
  - **Gotcha:** Roblox's Animate script stops AND destroys every playing track when it starts (after spawn); the hold
    track is re-played from its Stopped event.
  - **Rogue off-hand:** a forward dagger on the left hand reached the head at the peak of Roblox's default run (left hand
    to chin height) and the wrist bend cut it into the forearm; it is now a reverse grip welded to `LeftLowerArm`, flat
    along the outside of the forearm, tip 7 deg out. Clearance over idle/walk/run in 4 directions: >= 0.018 stud from every
    body part (only the hilt touches the fist). Staff shaft axis 0.17 from the lower arm; sword/staff/right dagger clear.
- **Playtest (v64 code, solo, real Attack InputAction, camera aimed):** spawns Ironbound with the sword; Ironbound 3 swings
  400 -> 316, Wizard 3 bolts 400 -> 322, Rogue 4 swings 400 -> 345; the hit flinch replicated to the client every time
  (Torso rocks 10.5 deg), idle sway loops; dummy lowest point 6.37 on ground 6.38. No errors, no TexturePack errors.
- **Not seen:** Studio still minimized: RenderStepped runs 0 frames (Heartbeat 61), so the first-person draw step and
  every visual (staff glow, flinch, hold pose) are unverified by eye; screenshot capture failed ("no frame in 94 s").
  First-person framing checked by numbers only: weapon centres 1.4 right / 1.9 ahead of the head, inside the 78 deg view.
- **TODO:** class attack animations (item 15) will want to drive the arm instead of toolnone (`WeaponConfig.HoldAnimation`).

## Session 18b (2026-12-17): class/outfit code onto main (Atlas, run 800, for plan item 14)
- The class code that only lived in the place (from unmerged relay/754, c8b27c6) is now in src. Only the code was taken, not 754's older art.
  - `AvatarConfig` (Outfits, DefaultOutfit, OutfitAttribute "Outfit", Accessories = false) and `AvatarService` (SetOutfit, wears DF3_Outfits layered items on every spawn).
  - `AvatarController` (first-person arms and gloves).
  - Cmdr `outfit <class> [players]`: `Commands/outfit`, `Commands/outfitServer` and `CmdrTypes/outfit`.
  - relay/754's AvatarConfig/AvatarService already carried main's 91904a8 GameSettingsAvatar fix. The only line it drops is `Accessories = true`, which becomes `false` on purpose.
- Place == branch: a fingerprint over all 255 scripts under Packages, Shared, SSS.Game, DevTools, ServerPackages and StarterPlayerScripts is identical (799778560). No push was needed.
- Playtest:
  - A new character is Ironbound, holding IronboundLongsword_RightHand, with 6 IB_* items.
  - `outfit Wizard` → WizardStaff, 6 WZ_* items.
  - `outfit Rogue` → RogueDagger right hand + left forearm, 6 RG_* items.
  - `outfit Ironbound` → back to the sword.
  - The class is kept on respawn, the client sees the Outfit/Weapon attributes, and there were no errors.
- The class is per session (not in ProfileStore); a rejoin starts as Ironbound. TODO: a class pick (item 7) should save it.

## Session 19 (2026-12-17): game UI from the UiPack (plan item 7, Rook, run 796 branch)

Audit (main before this): Gear window, shops, potion hotbar, toasts/banners and the Gold stat were already pack
screens. Missing / not pack: health was Roblox's CoreGui bar, mana/stamina were offset-sized bars inside
CombatController, dungeon results were toasts only, no class pick, no party panel. Built:

- **Vitals HUD** (`VitalsConfig` + `VitalsController`, HudConfig.Groups.Vitals, bottom centre): pack Bars with a
  palette per vital (Health Red, Mana Blue, Stamina Green), icon-pack icons, "cur / max" text, a pale chip that holds
  0.35 s then drains on a hit. CoreGui health off. A bar with max 0 hides (Ironbound / Rogue have no mana).
  CombatController's old bars section is removed (it only feeds the attributes now).
- **Potions** moved into a HUD group (`PotionConfig.Hotbar.Group = "Potions"`, above the vitals), sizes are shares.
- **Class pick** (`ClassConfig` + `ClassService` + `ClassController`, pack Upgrades window "Class", topbar button):
  first join opens it after 1.5 s; the pick is SAVED in `data.Class` (snapshot field) and re-applied on join via
  `AvatarService.SetOutfit`. Refused inside a dungeon run ("Change class in the village."). Current class row shows a
  grey Current button.
- **Party panel** (`PartyConfig` + `PartyController`, HudConfig.Groups.Party, left edge under the topbar): one row per
  OTHER member of your run (same `DungeonRun` attribute): class icon, name, pack health bar (grey when fallen). Hidden
  solo / outside a run. Row ~24 px on a phone (390 px tall); group width 0.5 of the screen height so the name clears
  the icon. 9+ members on a phone reach the thumbstick area (rare).
- **Dungeon results** = pack Daily-source window "Results" (UiPackConfig.Menus.Results): DayCards GOLD / LOOT (one per
  item, tier colour) / SLAIN / TIME after the CRYPT CLEARED banner; closes itself 3 s before the climb out.
- Icons (icon pack, uploaded 2026-12-17, IconPicksConfig): VitalHealth 82719082491491, VitalMana 96232610634406,
  VitalStamina 112586927978137, ClassIronbound 113713604650252, ClassWizard 98044796493359, ClassRogue 107293557739241,
  Party 102035523944851, Skull 124300528683043.

**HUD gold "0 while gold was 92" (Atlas):** not a wiring bug. HudStatsController tweens the counter; a minimized /
hidden Studio window renders no frames, so TweenService and render-bound jobs never advance and the label sits at
its old value. In a visible scratch playtest gold 0 -> 92 -> 132 read 92 then 132. Gotcha: judge HUD numbers only
with the Studio window visible.

Tested in a scratch place (PC 1217x764 and Device Simulator iPhone 13 landscape 844x390): class window (tap Choose on
the phone: refused in a run, Rogue picked and saved outside), vitals + chip, party panel (ShowSelf flipped at runtime
for a solo test), results window, no new errors. check.js passes.

TODO (Atlas, DF3 place): push the item 7 scripts (list in the hand-off), playtest with Studio visible: first join opens
Class, pick Wizard + rejoin keeps it, vitals, 2-player run shows the party panel, boss clear shows Results, gold HUD.

## Session 19b (2026-12-17): item 7 UI pushed into DF3, place **v66** (Atlas, run 802)
- Diff first: the place equalled main (e59d7da, all 255 scripts). Pushed Rook's 16 item-7 scripts. Now place == branch e2f6546 for all 262 scripts (fingerprint 1825704391). check.js passes. Saved as **v66**.
- Playtest, functional (Studio minimized, so only state was checked, not frames):
  - First join opened the Class window: 3 rows with Choose, plus the topbar Class button.
  - Picked Wizard: saved `data.Class`, staff equipped, the button reads Current. Rejoin: still Wizard, and the window doesn't reopen.
  - Picking inside a run is refused with "Change class in the village." and nothing changes.
  - CoreGui health is off.
  - 2-player run: Player1's PARTY panel lists Player2 with the Ironbound class icon and a health bar that follows (70/140 → 0.52).
  - Boss kill: CRYPT CLEARED banner, then the Results window with GOLD +220, LOOT Fine Iron Greaves, SLAIN 1, TIME 0:35. The cards' CLAIM labels are hidden.
- **Not verifiable while minimized** (RenderStepped / tweens don't run):
  - The vitals bars: VitalsController binds to Scheduler Render, so the value text still read the template's "4".
  - The chip drain.
  - The HUD gold count-up: the attribute was 420, the label sat at 200.
  - TODO: re-check these with the Studio window visible.
- **Round 2 (place v67):**
  - **Vitals checked with Drive.** Player attribute `PerfStats = "Drive"` makes the Scheduler run Render jobs on Heartbeat, so it works in a minimized Studio. As a Wizard the bars read Health 90 / 90, Mana 100 / 100 and Stamina (no number), group at bottom centre (0.5, 0.98). After a hit + spend: fill 0.51 / 0.40 / 0.25 with text 46 / 90, 40 / 100.
  - **Chip bug fixed (VitalsController `Set`).** Health regen ticks the fill up every frame, and the old "rise ≥ Chipped → chip = share" branch snapped the chip to the fill 0.35 s after a hit. With frames it would also have fought the drain tween. Now a rise only moves the chip when it passes the chip (a heal), and a new drop or heal cancels a running drain. Re-test: the chip holds at 1.00 while the fill regens 0.33 → 0.36.
  - Still frozen here: tweens (the chip slide, the HUD gold count-up). A multiplayer test client renders 0 frames too (TweenService value stuck at 0 after 2 s).

## Session 20 (2026-12-17): audio and VFX (plan item 12, Rook, run 803 branch)

New systems (client only, config first; Audio API: AudioPlayer -> Wire -> AudioEmitter / AudioFader -> AudioDeviceOutput,
one AudioListener on the camera; no classic Sound except the kit's UI SoundController):
- **AudioConfig + Modules/Sfx**: the sound bank. Every sound = a few takes (Pro Sound Effects library ids only), random
  pitch, never the same take twice running, a repeat cap per name (Caps), 3D falloff Near/Far, culled past Far.
  `Sfx.Play(name, at?, pitch?)` (at nil = 2D), `Sfx.Fader`, `Sfx.Loop`, `Sfx.Preload`. Graph lives in `SoundService.Sfx`.
- **CombatFxConfig + CombatFxController**: a sound and an impact burst (VFXKit specs in `Effects`) for every attack and
  spell (Ironbound swing/hit/block/guard break, Wizard bolt/nova, Rogue dagger/dash), every enemy (windup growl,
  strike, arrow loose/impact, wraith lunge, hit, death sound + burst landing at DeathAt of the death anim) and the
  training dummy. Crits drop the pitch and use the big burst. CombatController and EnemyController hand their bridge
  payloads to it (`CombatFx.OnCombat` / `OnEnemy`; your own presses through `CombatFx.Predict`). Their old
  SoundController calls, the `burst()` sparks and `CombatConfig.Feel.Sounds` are gone; the readability effects
  (slash, bolt, nova ring, numbers, flash, shake) stay in CombatController.
- **AmbienceConfig + AmbienceController**: zone beds that crossfade (Fade 2.5 s): Village (crickets + night wind; owl,
  raven, distant wolves, gusts), Tavern (walla + fire, inside `Town.GildedRaven`), Crypt (low rumble + choir; drips,
  chains) inside `SunkenCrypt` or while the player has the `DungeonRun` attribute. Zones are first-match; boxes are
  cached part AABBs.
- **FootstepConfig + FootstepController**: a step every Stride (5.2 studs) per FloorMaterial: wood planks, stone
  (default), dirt/grass/mud/sand, fabric, water. Roblox's default "Running" sound is muted.
- **LanternConfig + LanternController**: warm Lights (red > green > blue, R-B >= 60) under Town / SunkenCrypt /
  DungeonRuns flicker (noise, 72-100% of base, rare dips) within 160 studs; cold lights and lights in an EnemyType
  model are left alone.
- **VFXKit** installed from the kit (`Modules/VFXKit`, `Config/VFXConfig`, `docs/systems/VFXKit.md`).

Sound levels were measured, not guessed: AudioAnalyzer PeakLevel/RmsLevel in Edit mode (silent) for every take.

Tested in a scratch place (PC + iPhone 13 landscape simulator): zone switch Village -> Crypt by attribute, loops
playing, footsteps wood vs stone ids right, Running muted, lantern flicker on warm only, every CombatEvent / EnemyEvent
kind fired from the server played its sound ids and bursts (25/25 bursts on the full pass), no errors.
Not heard by a person yet: footstep takes are the weakest (the library has no real footsteps; robot / rock / stomp
takes), so Preston should listen and swap ids in AudioConfig.

Gotchas:
- Footsteps read the floor part's Material: tavern / house floor colliders must be Wood/WoodPlanks or you hear stone.
- `new.js --add X --dest <dir>` treats --dest as the GAME folder: run it with the DF3 folder, not the repo root.

TODO (Atlas, DF3 push): push the item 12 scripts, set tavern/house floor colliders to WoodPlanks, playtest listening.

## Session 21 (2026-12-17): class attack animations (plan item 15, Rook, run 803 branch)

**State:** built and tested in a scratch place; **not in DF3 yet**. Every `CombatAnimConfig.Clips[*].Id` is 0 until
Atlas uploads the 21 clips as the place owner (handoff below). With Id 0 a move plays no clip and warns once.

**What plays:**

| Class | Move | Clip (Quaternius UAL, CC0, retargeted to blocky R15) |
|---|---|---|
| Ironbound | chain 1 / 2 / 3 | Sword_Regular_A rising cut / Sword_Regular_B lunging horizontal / Sword_Regular_C crouching heavy |
| Ironbound | block (held) | Sword_Block, frozen on its last frame while the character's `Blocking` attribute is set |
| Wizard | bolt | Punch_Jab: a left-palm thrust (staff stays in the right hand) |
| Wizard | nova | OverhandThrow: a crouch slam |
| Rogue | chain 1-4 | Punch_Cross stab, Punch_Jab off-hand jab, Sword_Regular_A slash, Sword_Regular_C heavy 4th |
| Rogue | dash | Shield_Dash, full body (the dash moves the legs) |

- **How it is wired:** one Animator track on the real character, priority Action3. That one track covers both views:
  AvatarController draws the first-person arms, the same track gives third person, and it replicates to other players.
  CombatController calls `CombatAnimController.Attack(class, combo)` / `.Ability(class)` right next to `CombatFx.Predict`.
  Block is driven by the `Blocking` attribute.
- **Timing:** each clip plays at speed `Hit / CombatConfig Windup` (clamped to 0.5-2.5), so the blade lands on the
  server's damage tick and on CombatFx's sound and burst.
  - IronboundSwing2 hits early in its clip (0.05 s) and clamps to speed 0.5, so it lands about 0.06 s before the tick.
  - RogueStab4 clamps at 2.5 (0.087 s against a 0.08 s windup).
- **Walking:** each move except the dash also has an `_Upper` clip with no legs (LowerTorso weight 0). It plays while
  moving faster than `Moving` (0.5 studs/s), so the walk keeps the legs (taste: "moving while busy = legs only").

**Pipeline (art/animations/):**
1. `attacks_spec.json` lists the source clip, trims and the per-clip `Wrist` / `ArmOut` / `HitWindow` for each move.
2. `py -I build_attacks.py` turns it into `attacks.json`. It uses the kit's retarget_r15.py plus `r15_rig.json`, which
   was measured in Studio.
3. In Studio Edit, `build_keyframes.luau` (fed the JSON text) builds `ServerStorage.DF3_AttackAnims`: 21 KeyframeSequences, each with a "Hit" marker.
4. `bench.luau`, using the kit's `anim_sheet` FK and the WeaponConfig welds, measures every clip at 120 Hz. Final bench results:

| Clip | Edge (mean) | Blade through body | Note |
|---|---|---|---|
| IronboundSwing1 | 0.26 | none | |
| IronboundSwing2 | 0.08 | none | |
| IronboundSwing3 | 0.11 | none | |
| RogueStab3 | 0.36 | none | |
| RogueStab4 | 0.07 | none | |
| RogueStab1 | n/a | none | thrust: the point leads |
| RogueStab2 | n/a | none | thrust: the point leads |
| WizardBolt | n/a | none | no blade |
| WizardNova | n/a | none | no blade |
| IronboundBlock | n/a | none | not a cut |
| RogueDash | n/a | none | |

  Edge: 0 = the edge leads, 1 = the flat leads. No hand or forearm passes through the chest in any clip.

**Grip fix: `WeaponConfig.HandC0` gained a quarter roll about the blade.**
- **Problem:** the old C0 put the blade's flat normal along the forearm, so every swing led with the FLAT (edge 0.89-0.99)
  and the crossguard crossed the palm.
- **Now:** the crossguard lies along the knuckles and the edge faces the punch. Third-person weapon holds and the
  first-person sword now show the edge rather than the flat.
- **Scope:** only items without their own C0 change; the rogue's reverse-grip off-hand dagger keeps its C0.
- **Check:** Atlas should look at the toolnone hold once in DF3.

**How the clip choices were made:**
- Sword_Regular_B's wind-up passed the blade through the head, so Swing2 starts at its swing (Start 0.20).
- Melee_Hook (the first rogue 4th) and Sword_Dash put the dagger through the head and torso, so they were replaced.
- `ArmOut` turned out positive = away from the chest after the sign was fixed. 20 degrees on the sword clips gives the
  arms more air.
- Wrists:
  - locked to the forearm on the rogue jabs and the nova (cleaner there)
  - left as in the source on the sword cuts (locking made the flat lead)

**Scratch playtest results:**
- **Third person:** every move played on the real character; the tracks, speeds and held block were read from the Animator.
- **First person:** the weapon sweeps through view on each stab, slash and the dash.
- **Real input:**
  - A real left click went through CombatController and played RogueStab1_Upper while walking.
  - Phone (iPhone 13 landscape, Device Simulator): STRIKE played RogueStab1, SKILL played RogueDash, and holding SKILL as
    Ironbound set Blocking on the server and held IronboundBlock.
- **Errors:** none.
- **Not covered:** the scratch place used test stand-in weapons, because the real meshes are owned by the place owner.
  The real weapons were not seen animating.

**Handoff to Atlas (DF3 Studio, as the place owner):**
1. Run a local file server in `art/animations`. In Edit, run `loadstring(build_keyframes.luau)()(HttpService:GetAsync(".../attacks.json"))`. This gives 21 sequences.
2. Upload each one: `AssetService:CreateAssetAsync(seq, Enum.AssetType.Animation, { Name = "DF3_" .. seq.Name, ... })`.
3. Put the ids into `CombatAnimConfig.Clips`: `Id` from `<Name>` and `Upper` from `<Name>_Upper`.
4. Diff, then push `CombatAnimConfig`, `CombatAnimController`, `CombatController` and `WeaponConfig`.
5. Playtest with Studio visible: each class in first and third person, plus the toolnone hold with the rolled grip.
6. Save.

**Gotchas:**
- `KeyframeSequenceProvider:RegisterKeyframeSequence` returns a bare content string (not a number). It can be used
  directly as AnimationId to preview an unpublished clip in a playtest, and the controller accepts a string Id for this.
- DF3 locks the camera to first person, so a Scriptable review camera still hides the body. Force
  `LocalTransparencyModifier = 0` in a RenderStep to review third person.
- `ClientState.MenuOpen()` swallows attack clicks, and the class picker opens on spawn. Call `CloseMenu()` before
  click-testing.
- For motion review, use `capture_video` start/stop plus a storyboard span; a screenshot grid is too coarse at about 0.7 s per frame.

### Session 20b, Studio half (Atlas, run 805): item 12 audio + VFX live in DF3, **v71**
- Pushed the 15 item-12 scripts (6 new configs, Sfx, VFXKit, 4 new controllers, CombatConfig, CombatController,
  EnemyController). Before the push, Studio's CombatConfig / CombatController / EnemyController were byte-identical to main
  0b0f01e (pulled to disk, `git diff` empty, restored): no foreign edits. After: diff `SAME 15`.
- Floors (footsteps read `Humanoid.FloorMaterial`):
  - **Tavern:** all 197 `Town.GildedRaven.Colliders` parts -> WoodPlanks (they were Plastic). The ground floor collider
    (64x1x52) was **raised 0.25** (top 7.00 -> 7.25): the village ground mesh `Map.Terrain.terrain_04.TH_5_4` pokes up to
    7.20 through 43% of the tavern floor, so half the steps landed on it and played stone. Now 56/56 floor samples read
    WoodPlanks walking across the hall both ways. The visible plank floor is at 7.00, so feet sit 0.25 above it (not visible).
    Art follow-up for Forge: that ground mesh may be showing through the tavern planks (item 11 / 13 look check).
  - **Houses 1-4: nothing to set.** Their doors are shut (build_village.py: "the shut door (in the main mesh) + its
    collider"), the interior is a Dirt mesh with no floor collider, and nobody can walk in.
  - **Apothecary:** its floor collider (32x26) -> WoodPlanks too, since its floor is `plank_floor` and players walk in.
    Smithy and chapel stay stone (flag floors). Streets are the Plastic ground meshes -> StepStone (as briefed).
- Playtest (Studio still minimized: no render frames, so `PerfStats = "Drive"` + a scripted camera; Sfx.Play / VFXKit.Fire
  wrapped in the client's require cache to log every call):
  - Ambience: village spawn -> VillageCrickets + VillageWind loops, owl / raven / gust one-shots; inside GildedRaven ->
    TavernWalla + TavernFire; SunkenCrypt and a dungeon run -> CryptRumble + CryptChoir, Drip / Chains one-shots.
    Fader volumes stayed 0 in this test because tweens freeze while minimized (same as the HUD gold count-up): the
    loops play, but the fade-in has to be heard with the window up.
  - Footsteps: tavern StepWood, street StepStone, Roblox's `Running` sound volume 0.
  - Lanterns: 170 of 190 village lights and 40 of 57 crypt lights changed brightness within 0.8 s (the rest are cold or
    enemy lights, which LanternConfig skips).
  - Training dummy: Ironbound SwordSwing/SwordHit/DummyHit x3 + Block (shield up during the dummy's counter) + sparks;
    Wizard BoltCast x3, MagicZap/DummyHit x4, BoltHit, Nova + NovaBoom, 14 bursts; Rogue DaggerSwing/DaggerHit/DummyHit x3,
    Dodge. Dummy counter: EnemySwipe + PlayerHurt.
  - Dungeon run (1 player): killed a ghoul (GhoulGrowl, EnemySwipe, FleshThud, BodyFall), an archer (ArrowLoose,
    ArrowImpact, BoneHit, BoneClatter + BoneBurst), wraiths (WraithShriek, WraithLunge, GhostHit, WraithFade); the brute's
    BruteGrowl also fired. 40+ bursts.
  - Output: no errors from this playtest (only the old TopbarPlus notice and the CustomInventory WaitForChild warning).
- Not heard by a person: nothing was listened to (minimized window, and an agent can't hear). Preston should listen for
  levels and the footstep takes (Rook: the weakest).
- Gotcha: the MCP `execute_luau` (robloxstudio) runs the PUSH.md loop with `http://localhost:<port>` (127.0.0.1 is
  refused). Roblox_Studio's execute_luau can't reach localhost at all (Assistant HTTP allowlist). Separate ports
  (KIT_SERVE_PORT/KIT_SYNC_PORT 35805/35806) keep two runs on one PC from serving each other's src.

### Session 21b, Studio half (Atlas, run 808): item 15 attack anims in DF3
- Merged relay/803 (7fd9fd0) onto main acf082a (only NOTES conflicted: kept 20b and 21).
- Built `ServerStorage.DF3_AttackAnims` in DF3 Edit from `art/animations` (21 KeyframeSequences, kept there as the source).
- Uploaded all 21 as Chandler (User 10093357044), names `DF3_<Clip>`; all 21 preload `Success` in a DF3 client:

| Clip | Id | Upper |
|---|---|---|
| IronboundSwing1 | 107662033124819 | 126758761376708 |
| IronboundSwing2 | 88135627870163 | 86752570594834 |
| IronboundSwing3 | 105735540472199 | 114231777008201 |
| IronboundBlock | 109185264226388 | 103258450514019 |
| WizardBolt | 77945582103702 | 98185474851039 |
| WizardNova | 122274047316383 | 116278731107857 |
| RogueStab1 | 72277678106552 | 91506530347011 |
| RogueStab2 | 108515515355282 | 102251722973917 |
| RogueStab3 | 126755458018469 | 86522230274002 |
| RogueStab4 | 97797085500019 | 136681353101620 |
| RogueDash | 123520200888670 | - |

- Pushed CombatAnimConfig, CombatAnimController (new), CombatController, WeaponConfig. Before: Studio's CombatController
  and WeaponConfig were identical to main (pulled, `git diff` empty, restored). After: diff `SAME 4`.
- Playtest (real input path: the CombatContext InputActions fired from the client, menu closed):
  - Ironbound: Swing1 (speed 1.12) -> Swing2 (0.50) -> Swing3 (1.36); hold SKILL: Blocking true, IronboundBlock frozen
    (speed 0) at 0.25/0.30, released -> stopped.
  - Wizard: WizardBolt 1.08, WizardNova 1.14; walking at 16 studs/s played WizardBolt_Upper.
  - Rogue: Stab1 1.42 -> Stab2 1.04 -> Stab3 2.35 -> Stab4 2.50, RogueDash 2.20 (moved 24.9 studs); walking -> RogueStab1_Upper.
  - Live weld RightHand -> IronboundLongsword uses the rolled HandC0 (-90, 90, 0).
  - No CombatAnimController warnings, no new errors.
- **NOT SEEN ON SCREEN:** Studio still minimized (no frame for 4.7 h): the look in first/third person, the toolnone hold
  with the rolled grip, and blade clipping with the real meshes are unchecked. Item 13's playtest list has them.
- Place: Studio reported no unsaved changes at the end (Team Create; the scripts are in the place, checked by diff).
- **Gotchas:**
  - `mcp__robloxstudio__execute_luau` can reach `http://localhost:<port>` (127.0.0.1 is refused as private; gsub the
    snippets' 127.0.0.1 to localhost) but can't set HttpEnabled or call CreateAssetAsync ("Allow Local Plugins To Create
    Assets" is off). `mcp__Roblox_Studio__execute_luau` is the reverse: CreateAssetAsync works (uploads as the signed-in
    user), localhost is not on its HTTP allowlist. Build with the first, upload with the second.
  - Run serve/sync on your own ports (`KIT_SERVE_PORT` / `KIT_SYNC_PORT`) when another run shares the PC.
  - With Studio minimized, tracks play but TimePosition crawls (0.02 s per 0.15 s wall): judge timing by eye only in a visible playtest.

## Session 20 (2026-12-17): Drowned Ossuary, the second dungeon (plan item 9, Atlas, run 787), place **v69**

- **Import.** Forge's kit is forge/town-photoreal 2f2b366, `art/dungeon/drowned/`. It is in `Workspace.DrownedOssuary` {Geometry, Colliders, Lights}, source Origin (400, -300, 800), which is 100 studs under the crypt.
  - 14 GLBs went through `glb_zero_metal.py` and were uploaded as Models. The ids are in `tools/studio_import/drowned_assets.json`.
  - They were fitted with `fit_glb` (err <= 0.0001, scale 1.0). There was no half-turn: the P04Shrine mesh centres match the GLB node bboxes exactly.
  - 187 colliders and 28 lights, plus 6 cold fills in cells without a light.
  - Rebuild: `tools/studio_import/drowned_data.py` -> `DrownedImportData`, then `drowned_import.luau` `M.build()` (push_rbxm route).
- **Kits.** `DungeonConfig.Kits` = SunkenCrypt + DrownedOssuary. A kit reads the top-level settings through a fallback. DungeonService has no new generator.
  - Every spare port now takes any `Role = "Side"` room (Shrine or Tomb).
  - The Ossuary adds Turn (5,2), Cross (4,2) and Tomb (4,3) to the crypt set. MainRooms 5-7, MaxRooms 12. Tomb (5,1) faces N, so it is not a variant.
- **Entry.**
  - The crypt keeps the walk-in `CryptGate`.
  - The Ossuary is a "Descend deeper" prompt pad (`DrownedOssuaryEntry`, PortalId `OssuaryGate`) on the south jamb of the gate arch at the top landing. It sits at gate-local (15.6, 2.14, -22.5) = world (-147.5, 9.5, 115.6).
  - It is locked until `data.Dungeons.SunkenCrypt > 0`; anyone in the player's party unlocking it is enough. `data.Dungeons = {[kit] = clears}`, set up in OnPrepare. The first crypt clear toasts "Drowned Ossuary unlocked".
- **Ossuary enemies (EnemyConfig).** These are crypt bodies scaled up until Forge's piece 1344 lands:

| Type | Base | HP |
|---|---|---|
| DrownedGhoul | ghoul x1.1 | 240 |
| DrownedArcher | archer | 110 |
| DrownedWraith | wraith | 85 |
| **Bellwarden** (boss) | ghoul x1.75 | 1500 |

  - Rewards: 240 gold + 15 per room, and one Cursed piece.
- **The client** shows the kit's banner, its "Cleared" title (results window + banner) and its death toast from the payload.
- **4462d0c (archer death fix)** was already uploaded in v64 (death 102471528444819 in EnemyConfig). No re-upload.
- **Tests (v69 code, Studio minimized):**
  - 300 layouts per kit: 0 fails, 0 overlaps. The crypt has 6-10 rooms, the Ossuary 7-12. All 300 Ossuary layouts have every port meeting a facing port.
  - Locked entry: no run starts.
  - Solo: landed at the descent, untouched for 20 s (nearest enemy 35 studs). A wraith fight took the player 106 -> 30 HP. The Bellwarden hit for 96. After the boss kill: Results "OSSUARY CLEARED", 345 gold, Robe_Cursed, back at GateArrival, run destroyed.
  - Lane walk with `Humanoid:MoveTo` through all 7 main rooms (Cross, Tee, Turn) into the Sanctum: no stalls. Ray probes found all 20 doorways open; the only hits are the Descent's own stair flights.
  - 2 players (public group): same run, 2.5 studs apart, boss scaled to 2400 HP, both got 360 gold and both came back.
  - A crypt run still builds. No script errors on the server or either client.
- **Gotcha:** `execute_luau` (the Roblox_Studio MCP) on the Server datamodel runs in plugin context, so `require` there returns a fresh, unstarted copy of a module. `DataService.Get` is nil and a test that waits on it hangs for 300 s. Drive live services with `mcp__robloxstudio__eval_server_runtime` (the real require cache), and run long tests in `task.spawn` with results in `_G`.
- **Not done:** no screenshots (Studio minimized: capture times out). The Ossuary enemies are placeholders until 1344. The TexturePack "Asset 27..67 NOT found" errors in the Edit log are old; the place now holds no short ids (scanned).

## Session 21 (2026-12-17): Forge's Ossuary enemies live (plan item 18, Atlas, run 787, piece 1352), place **v75**
- **Bodies:** `ServerStorage.DF3_EnemyBodies/{DrownedThrall, OssuaryCrawler, Bellwarden}` from forge/town-photoreal
  (thrall + Bellwarden c0da918 pass 2, crawler 76f7354; packages in `art/enemies/<Name>/`, README section appended).
  GLBs uploaded as Models on Chandler's account (Approved), `InsertService:LoadAsset` in Edit, built with our
  `art/enemies/studio/EnemyRigBuilder.luau` (NOT Forge's branch copy: it lacks the half-turn fix). Half turn detected
  on all 3; Motor6D chain error <= 0.00014; sizes match the README (6.52 / 2.86 x 6.82 / 10.34 tall). The importer's
  empty `<Part>_Node` models were deleted. No SA/MeshPart id < 100000. Zero-metal was already applied by Forge.
- **18 animations** (idle/walk/windup/attack/hit/death x3) published headless (MakeSequences -> export_rbxm ->
  Open Cloud Animation), all Approved, round-trip checked (keyframes, poses, markers, loop, priority).
  Ids in `art/enemies/roblox_ids.json` and EnemyConfig.
- **EnemyConfig:** DrownedGhoul / DrownedWraith (scaled crypt bodies) removed. New **DrownedThrall** (280 HP, WalkSpeed 7,
  Melee 36, windup 1.0, strike 0.167) and **OssuaryCrawler** (95 HP, WalkSpeed 18, HipHeight 0.55, Lunge 18, windup 0.5,
  strike 0.133). **DrownedArcher** kept (archer body), the one ranged type. **Bellwarden** now its own body: 1600 HP,
  HipHeight 3.7, Attack Kind **"Slam"** (Range 8.5, Damage 48, windup 1.2, Radius 6, Part "Clapper", Offset
  (1.2, -3.5, -5.7)), DeathTime 1.8. DungeonConfig Ossuary pools use Thrall/Crawler/Archer. LootConfig gained drops
  for the three Ossuary regulars (a step up from the crypt). CombatFxConfig: sounds/bursts per new type + `SlamDust`.
- **Slam (EnemyService):** on the `strike` marker, area damage (Radius, flat, |dy| < 7) at the floor under the Clapper
  part; EnemyEvent `{ Kind = "Slam", Target, Position, Radius }` -> CombatFx plays GuardBreak + NovaBoom and SlamDust.
- **Gotcha - server reads an animated part a frame late on a track's first play:** at the first slam's marker the
  Clapper still read 10 studs up and 1.3 studs off. `slamPoint` uses the part only when it is within 3 studs of the
  floor, else the root-relative Offset (the clapper's spot at the marker, from Forge's FK: (1.18, 1.19, -5.67) from
  the ground point). Verified: first slam lands at root-local (1.20, -5.70); a later one at the part (0 from clapper).
- **Playtest (solo, eval_server_runtime, DamagePlayer wrapped to log the source):** Ossuary run spawns 5 thralls, 6
  crawlers, 2 archers + the Bellwarden, all real bodies, 6 tracks each, root above floor = HipHeight + 1 exactly.
  Thrall: chase (walk) -> windup 1.0 -> attack, 36 lands 0.18 s in; hit react; death 1.6 s, Died credits the killer,
  frozen above the floor (lowest part centre +0.29). Crawler: windup 0.5 -> lunge bite 18 during the lunge; hit react;
  death (+0.20). Bellwarden: walk -> windup -> slam 48 on the clapper point; with the player moved to root-local
  (-7, -2) (in front, inside the old 170 deg melee arc, away from the clapper) the slam missed, as it should. Boss kill
  -> Died -> OSSUARY CLEARED results -> back at GateArrival 6.5 s later. Crypt run still fine (real bodies, ghoul hit 24).
  No script errors from game code (one error came from my own test code).
- **Test gotchas:** destroying a run sends its members home a moment later, which can empty the NEXT run you start and
  destroy it (its boss vanishes with no Died). Wait for the player to be `run:inside` before testing. An isolation
  sweep (`ES.Remove` near the test enemy) must skip `run.boss`.
- **Not seen:** Studio is minimized, so screenshot capture failed (no frame); every check above is numeric.

## Session 22 (2026-12-17): first-session onboarding, the Tutorial (Rook, run 814 branch)

New players got the Class window and nothing else. Now a 5-step tutorial runs off real game events, saved in
ProfileStore (`data.Tutorial = { Step, Done, Skipped, Version }`). Built from the kit `systems/Tutorial`
(config, service, controller), with the kit GuidePointer restyled for DF3.

- **Branch base:** merged relay/787 (Ossuary, multi-kit DungeonService, `data.Dungeons`) and relay/808 (item 15 anim
  ids) in first. Both are live in the place but were not on main, so the tutorial hooks the code the place runs.
- **Steps** (`TutorialConfig.Steps`). The services that own each action report it, and only the current step moves:
  1. Class: ClassService, after a successful pick.
  2. Dummy x3: CombatService.DamageEnemy, dummy branch, `TutorialService.Tally`. The count shows live as "2/3".
  3. Shop: ShopService keeper prompt, for the Smith or the Apothecary (not the Inn).
  4. Gate: `DungeonService.Enter`.
  5. Crypt: `Run:clear`, after the ReturnDelay sends you home, so the reward lands in the village.
  Finishing pays `Reward = 50` gold through `InventoryService.AddGold` and sends ONE toast, "Tutorial complete:
  **+50 gold**". There's no toast between steps (taste).
- **Saves:** a finished or skipped tutorial never shows again. One left part-way resumes at its step (a Goal tally
  restarts at 0). On load, a player who already has a class skips step 1, and a Crypt clear finishes step 5.
  `SkipIf`: an old save with any dungeon clear is a veteran and never sees it. `Version` bump = everyone part-way
  restarts at step 1.
- **Screen** (taste: one instruction at a time, no GOAL card, no top band): one top-centre line in HUD group
  `Tutorial`:
  - a pack StatText "STEP n / N" with the Gold gradient
  - the step in the notification look, with `**marked**` words in ember (`Emphasis.Marked`, new)
  - a UiPack "SKIP" pill on its LEFT that asks once more as a red "SKIP?" (3 s window); skipping pays nothing
  The group sits a fixed 64 px down, under Roblox's top bar. The first Scale position sat inside the bar on a phone
  and the Class/Gear/Settings icons covered SKIP. SKIP on the right touched the phone's STRIKE button. HudConfig.Touch
  scales the group 1.3 on touch, so SKIP is a ~33 px tap target.
- **Pointer:** kit GuidePointer ("KEEP our beam pointer"). DF3 look: bone chevrons, an ember glow, an ember floor
  ring + embers, no cartoon colours. Fixed a kit bug: the glow used the chevron colours (`G.Colors`).
  Targets resolve live, so they need NO new anchors:
  - the nearest `TrainingDummy` tag
  - the nearest of `ShopKeepers.Smith` / `.Apothecary`
  - the Portal-tagged part with `PortalId = "CryptGate"`
  The pointer hides while `DungeonRun` is set.
- **Restart:** Cmdr `tutorial <players> [step]` (TutorialService.Restart). It is refused inside a dungeon run:
  "You can't restart the tutorial inside a dungeon".
- **Require cycle:** CombatService -> TutorialService -> InventoryService -> GearService -> CombatService.
  TutorialService requires InventoryService inside `Start()`.

### Scratch test (Place1, PlaceId 0), all passed

Place1 has no world, so I built test-only stand-ins there, NOT in src:
- `Town.DungeonGate` with a walk-in Portal `CryptGate` at (-150, 3.5, 120) and a `GateArrival` pad at (-134.5, 0.2, 120)
- an R15 `Training.TrainingDummy` at (8, 3, 34)
- `Workspace.SunkenCrypt.Geometry`: 17 floor slabs, one per source cell of every room and variant

PC, real input:
- The Class click advanced. Three real attack clicks on the dummy showed 0/3 -> 2/3, then advanced.
- The beam went to the Smith, the nearest, and not the Inn. A real E on the Smith prompt opened the shop and
  advanced.
- The beam went to the gate. Walking in started a run and advanced to the Crypt step, and the pointer hid in the run.
- Cmdr restart in the run was refused. Killing the boss sent me home after 8 s: Done, +50 gold, one toast.

Rejoin: unpublished places only have ProfileStore's mock (lost on Stop). A scratch-only Script `__RejoinHarness` seeds
`ProfileStore.Test().MockStore` before the join:
- a finished save shows nothing
- a save at step 3 resumes at "STEP 3 / 5"

Phone (iPhone 13 landscape, touch):
- the line and SKIP are clear of the top bar and STRIKE
- SKIP -> SKIP? -> skipped: Done + Skipped, gold unchanged, the line and beam gone

check.js passes.

### For the DF3 push (Atlas)

- **Scripts:**
  - configs: TutorialConfig, GuidePointerConfig, HudConfig
  - modules: Emphasis, GuidePointer
  - services: TutorialService, ClassService, CombatService, ShopService, DungeonService
  - controller: TutorialController
  - Cmdr: tutorial, tutorialServer
- **Diff first:** the branch carries 787 + 808, so the only differences should be the tutorial ones.
- **Nothing to place:** no anchors. The live dummy tag, ShopKeepers and the CryptGate portal are the targets.
- **Look at it with the window visible:**
  - the chevron, glow and marker images load in this game; if they're blank, re-upload `GuidePointerConfig` ids
  - the line sits under the top bar with nothing covering it

### Seen, not changed

The Class window opens on every join, even for a player who already has a class. That's ClassController behaviour.
Worth a look: a returning player probably shouldn't get it.

### Generic lessons (for the kit; kit edits were blocked earlier, so they live here)

- **HUD top-centre groups:** use a pixel Y offset (64 px) to clear Roblox's top bar. It's a fixed ~58 px band, so a
  Scale position that clears it on PC (0.07 x 764 px) sits inside it on a phone (389 px tall).
- **Tutorial in an unpublished place:** ProfileStore runs on its mock, which is lost on Stop. To test a rejoin, seed
  `ProfileStore.Test().MockStore[StoreName][key]` from a scratch-only ServerScriptService Script before the join.
  The record is `{ Data = profileData, MetaData = {...}, GlobalUpdates = { 0, {} } }`.
- **Hooking a progress service into CombatService** makes a require cycle through InventoryService/GearService. Require
  the far end inside `Start()`.
- **Kit GuidePointer bug:** `Glow.Color` read `A.Colors` (the chevrons). It should read `G.Colors`.

## Session 22b (2026-12-17): tutorial pushed into DF3 (Atlas, run 808 branch), place v76

- **Branch:** main 6b1b2b9 already holds relay/814 (c239824); `src/` here == c239824. check.js passes.
- **Diff before push:** Studio's HudConfig, Emphasis, Class/Combat/Shop/DungeonService (and Enemy*) hashed
  identical to 28f1393 (pre-tutorial main). The branch changes to them are only the tutorial hooks (HudConfig
  Tutorial group + Touch list, Emphasis.Marked, one require + one call per service).
- **Push:** 13 ModuleScripts (TutorialConfig, GuidePointerConfig, HudConfig, Emphasis, GuidePointer, TutorialService,
  ClassService, CombatService, ShopService, DungeonService, TutorialController, Commands.tutorial/tutorialServer).
  All 13 hash-match main in Studio. Nothing placed: targets resolve from the place.
- **Playtest (Studio minimized all session, so driven from eval_server/eval_client; no screenshots):**
  - Chandler's real save loaded as Done (veteran rule: it has crypt clears). Reset to a fresh state for the test
    (Class nil, Dungeons {}, Restart), restored afterwards (Wizard, 836 gold, SunkenCrypt 1 / DrownedOssuary 2, Done).
  - Class via the ClassPick bridge -> Dummy. Line "STEP 1 / 5", then "Strike the training dummy 0/3".
  - Pointer: chevrons/glow/ring end and the HERE marker on `Workspace.Training.TrainingDummy`, then
    `ShopKeepers.Smith` (nearest, not the Inn), then `Town.DungeonGate.PortalTrigger` (CryptGate).
  - Dummy: 3 real swings through the Attack InputAction -> tally 1, 2 -> Shop.
  - Shop: the ProximityPrompt never shows on a client with no rendered frames (InputHoldBegin does nothing), so the
    prompt's Triggered body was run server-side for "Smith" -> Gate. (Rook's scratch test pressed a real E.)
  - Gate: walked into the PortalTrigger -> Crypt; run started (SunkenCrypt). Pointer + marker hidden in the run,
    line "STEP 5 / 5". Restart in the run refused: "You can't restart the tutorial inside a dungeon".
  - Boss (CryptGhoulBrute) killed, credited to the player -> home at GateArrival (-134.5, 10.6, 120) -> Done.
    Gold 836 -> 1036 (crypt reward) -> 1086 (+50). ONE tutorial toast "Tutorial complete: +50 gold".
    (Also "Drowned Ossuary unlocked", because the test wiped Dungeons.) Line, beam and marker gone.
  - Rejoin: Done stayed Done, nothing shown. Restart to Shop, rejoin -> "STEP 3 / 5" resumed.
  - Skip (SkipTutorial bridge, what the SKIP? second tap fires): Done + Skipped, gold unchanged, line hidden.
  - No Tutorial / Scheduler / script errors. Only old TexturePack "Referenced Asset NN" errors from ~3 h before
    (no short ids exist in the place now).
- **Images:** the chevron 125034500555973 and marker icons 98090053078288 / 79194705268624 are live, approved PNGs
  (thumbnails fetched); images aren't permission-locked, so no re-upload. ContentProvider:PreloadAsync never returns
  on a minimized Studio (not even for old public textures), so "they render" is NOT seen yet. Note: the kit chevron
  has a navy outline and the marker icons a black outline with a light-blue fill; under the BONE/EMBER tint they may
  read off-palette. Look once on screen.
- **Layout:** Hud IgnoreGuiInset = true, group at a fixed 64 px down; TopbarInset is 58 px, so the STEP line's top
  sits 6 px under the bar. SKIP sits left of the line.
- **Gotcha:** while Studio is minimized RenderStepped never fires, so the pointer never draws. Set LocalPlayer
  attribute `PerfStats = "Drive"` (Scheduler runs Render jobs from Heartbeat) to test it.
- **Still to see on screen (item 13):** beam images and colours against the night town, line legibility over the sky.
- **Side note (Rook):** ClassController opens the Class window on every join even with a saved class. Not changed.

## Session 22c (2026-12-17): DF3 tutorial pointer art (Atlas, run 818), place v77

- Forge's greyscale guide art (forge/town-photoreal ac025dd, `art/ui/guide/`, preview.png) brought onto this branch and
  uploaded as Images under Chandler (all Approved):
  - chevron 137393225177064 (was kit 125034500555973)
  - marker Down 95486695222842, Up 96691534397425 (were kit 98090053078288 / 79194705268624)
- GuidePointerConfig ids swapped. GuidePointer.new: the marker icon ImageLabel now gets `ImageColor3 = M.Color`
  (EMBER); before, the icon was never tinted, which is why the kit arrow showed blue.
- Pushed GuidePointerConfig + GuidePointer (Studio == branch: 3549:1540979822 / 7420:1360669296; Studio matched main
  before the push). check.js passes.
- Playtest (Studio still minimized, PerfStats = "Drive"): tutorial restarted at Dummy -> Chevrons beam Texture =
  137393225177064, enabled; marker enabled over Training.TrainingDummy, icon 95486695222842 tinted #eb9650. No new
  errors. Chandler's save put back (Done). Place saved v77.
- Still to SEE on screen (item 13): the chevrons and broadhead against the night town.

## Session 22d (2026-12-17): players wear the new rigid class outfits (Atlas, run 826), place v80

- **Studio was never minimized.** The PC's display had gone to sleep (no input for ~9.5 h), so Studio drew no frames.
  A 1-pixel mouse nudge woke it and screenshots worked again. Check `GetLastInputInfo` before blaming the window.
- **Found:** players still wore the OLD layered set (`ServerStorage.DF3_Outfits`, IB_/WZ_/RG_ accessories). The
  second-pass rigid sets (d5e8e9c) were only on `Workspace.ClassOutfitMannequins` (NOTES run 769: "Class selection is
  NOT wired to players yet").
- **Fixed:** `AvatarConfig.OutfitsFolder = "ClassOutfits"`. `AvatarService.wearOutfit` clones each piece of
  `ServerStorage.ClassOutfits/<Class>` and welds it to its body part (attribute `Part`) at `C0 = Offset`, the same
  way ShopService dresses the keepers. Pieces are Massless, no collide/query/touch, and tagged `OutfitItem`.
  `AvatarController` keeps the pieces on `FirstPersonParts` drawn in first person (it no longer uses per-outfit
  `FirstPerson` lists). Voidcrystal stays a showcase set, not a class. `DF3_Outfits` is unused (delete when Chandler says).
- **Checked:** check.js passes; Studio == disk for all 3 scripts; place saved **v80**. Playtest: the character spawns
  with 16 Wizard pieces and 0 accessories; `SetOutfit` Ironbound/Rogue swap in place. Walking and jumping for 4 s
  (242 frames), every piece stayed exactly on its part (max drift 0.00000).
- **Shots:** `docs/shots/outfits_run826/` (`0_before_*` = old layered set on a player, `1-5` = new).
- **Open problem:** in the reopened Studio session, the **Wizard and Voidcrystal** SurfaceAppearance textures render
  untextured (grey). This happens on the mannequins in Edit too, so it is not the code; Ironbound and Rogue are fine.
  They were textured earlier the same day (shot 4). The assets are Approved, there are no errors naming their ids,
  hiding the Town didn't help, and re-parenting the SAs didn't help. Next: check in a published client or a fresh
  Studio restart; if they're still grey, re-upload the Wizard/Voidcrystal texture images.
- **Look notes for Chandler/Preston:** hood openings show the Roblox face (smiley) on Wizard/Rogue. Rigid pieces leave
  body skin showing between plates (Rogue thighs, Wizard shins). The player's own pants colour shows at the waist
  (orange strip on the Rogue). Option: `Keep.Clothing = false` plus a dark under-suit body colour.
- **Gotcha:** `solo_playtest stop` once dropped Studio to the start page ("Place is not open"). Reopen with
  Roblox_Studio `open_place`; the first call can say opened while the list still shows not open, so call it twice.
  Save before a playtest when you have unsaved edits.

## Session 22e (2026-12-17): Studio restart fixes the grey textures; visual pass (Atlas, run 828)

- **Root cause of grey/white surfaces:** a stale Studio session. After the PC's display had slept for hours, the
  Wizard and Voidcrystal outfits, the town buildings and the ground all drew untextured. Quitting Studio and relaunching it
  (`RobloxStudioBeta.exe -task EditPlace -placeId 81079930569057 -universeId 10789125052`, after save_place and
  close_place) brought everything back. The assets were never broken; no re-upload is needed.
- **Visual pass (shots in `docs/shots/visual_pass_run828/`):**
  - Item 1: all four sets are textured on the mannequins, and the Wizard is textured on a live player.
  - Item 2: no z-fighting on the tavern windows, even at a grazing angle. The interior is dark wood and stone, not white.
  - Item 8: the village buildings are all textured.
  - Item 11: the ground shows dirt and grass, with no lavender strip, and the north peaks show rock.
- Still open on the outfits: the Roblox face shows in the hood openings, and skin plus the player's own pants show
  in the gaps between pieces. @forge is building hood-shadow meshes and @claude-code an under-suit (pieces 1385 and 1386).
- A small object on the bar with two orange glowing "eyes" (right of the bottle shelf, shot 5) may read as a
  jack-o'-lantern (the 'not Halloween' rule). Check it in the item-13 playtest.
## Hood shadow for the Wizard and Rogue hoods (2026-12-17, Forge)
- **Problem.** On a real player, the Wizard and Rogue hood openings showed the Roblox default face and pale head skin.
- **Fix.** `art/armor/blocky/hood_shadow.py` builds `export/<Set>/<Set>_Head_2.glb` (part Head; Wizard 1,050 tris, Rogue 1,032).
  It is a near-black matte cowl lining just off the skin, shaped by where skin is visible past the hood and drape.
  Each one is listed in `export/<Set>/parts.json`. The README has a "Hood shadow" section.
- **Check.** Head-skin pixels before -> after, in the front / 3/4 / 3/4 high / 3/4 low views:
  - Wizard: 30628 / 19679 / 16342 / 23841 -> 0 / 0 / 0 / 0.
  - Rogue: 21385 / 13779 / 11046 / 17071 -> 0 / 0 / 0 / 0.
  - Preview: `art/armor/blocky/renders/HoodShadow_preview.png`.
- **Rogue mask.** RG_Mask in Rogue_Head_1 covers the mouth and chin. The only skin left under it, a sliver above the
  drape, is covered by the insert too.
- **TODO (Atlas).** Upload both GLBs as Chandler, add them to `roblox_ids.json` and `outfit_data.luau`, and add them to
  `ServerStorage.ClassOutfits/<Set>` (Part = Head) with the same offset rule as Head_1. Then look at a player in game.

## Session 22f (2026-12-17): hood shadows live in the place (Atlas, run 828), place v82
- Uploaded Forge's `Wizard_Head_2` (asset 126199306294527) and `Rogue_Head_2` (114652187591795) as Chandler; both Approved.
  Recorded in `roblox_ids.json` and `tools/studio_import/outfit_data.luau`. That TODO above is done.
- Built into `ServerStorage.ClassOutfits/Wizard` and `/Rogue` (17 pieces each) and onto the mannequins. Offset rule is
  the same as Head_1 (theta 180). Position and size error are both 0.0001, and the SurfaceAppearance is there.
- Playtest on a player: both hood openings now read as solid black, with no Roblox face. Shots:
  `docs/shots/visual_pass_run828/7_wizard_hood_shadow.jpg` and `8_rogue_hood_shadow.jpg`.
- Still showing: skin and the player's own orange pants in the arm, leg and waist gaps. The under-suit from
  @claude-code will cover those.
- Regenerate outfit_data with `python -I outfit_data.py <Set ...>`. With no arguments it writes every set, and that adds
  an Ironbound block the file didn't have before.
- **Tavern bar keg (not-Halloween rule).** The "jack-o'-lantern" in shot 5 is a small keg lying on the bar, near
  (30, 11.5, 139) in world space. Its face has two glowing orange slots that read as eyes from the room. Close-up:
  `docs/shots/visual_pass_run828/9_bar_keg_reads_as_jackolantern.jpg`.
  - It is baked into the merged GildedRaven meshes (one MeshPart per material, box collision, so raycasts can't
    pick it out). It can't be fixed in Studio alone.
  - Fix in `art/town/tavern/GildedRaven.fbx` (on `forge/town-photoreal`): dark wood or iron bung instead of the
    glow, or turn the keg so the slots face the wall. Then re-import with TAVERN_IMPORT.md. Handed to @forge after
    the armour pass.
## Session 22g (2026-12-17): class under-suit live (Atlas, run 828), place v83
- @claude-code's under-suit (commit 14f84f7 on relay/832) couldn't be pushed from its PC: `chandlercarr-ux` gets a 403.
  It came over as a `git format-patch` file in Relay and was applied with `git apply` as commit c931ffb.
- What it does: `AvatarConfig.UnderSuit` colours (Ironbound 58,54,52 / Wizard 28,26,36 / Rogue 46,38,32).
  `AvatarService.ApplyUnderSuit` paints the torso, arms, legs, hands and feet through BodyColors and directly, and
  strips Shirt, Pants and ShirtGraphic; the head is left alone. It runs in wearOutfit and again after each respawn
  load. `ShopService.dress` gives the Smith and the Apothecary the same suit; the Inn keeper has no outfit.
- Push: Studio matched main for all 3 scripts before the push (AvatarConfig 3802:2026402266, AvatarService
  6351:1717326219, ShopService 10687:1025636019). After the push it matches the branch (5456:1899219996,
  7834:966048425, 10788:854901093), checked again after the playtest. node tools/check.js passes.
- Playtest: all 3 classes have 17 pieces, the class colour on the body parts and no classic clothing. The same is
  true after a death and respawn. No skin or orange pants show in the waist, arm or leg gaps. No errors in the logs.
  Shots in `docs/shots/undersuit_run828/`: 1 Wizard, 2 Rogue, 3 Ironbound, 4 Ironbound side view (legs),
  5 Smith keeper.
- Seen in passing, already there before this change (for item 13): `Infinite yield possible on
  PlayerGui:WaitForChild("CustomInventory")` from InventoryController line 150, about 5 s after the client starts.
## Session 22h (2026-12-17): `outfitcheck` admin command (Atlas, run 828), place v84
- @hydra's command came as a patch file (parent bbe96a3; its PC gets a 403 on push). Applied as commit bc6bbfa, with
  two changes: `Group = "Game"` like the other commands, and a warning when the outfit has no ClassOutfits set (it
  used to pass silently with an expected count of 0). Every command is already admin-only through CmdrService's
  BeforeRun hook.
- Usage (F2): `outfitcheck [players]` prints `[name] Outfit=X | pieces=n/expected`. It warns about pieces with no
  Weld, a piece count that doesn't match `ServerStorage.ClassOutfits/<X>`, or a missing set.
- Push: Studio's Commands folder matched main (14 scripts) before the push. After it, the new files match the branch:
  outfitcheck 287:1843322112, outfitcheckServer 1793:601808290. check.js passes.
- Playtest, through `Cmdr.Dispatcher:EvaluateAndRun`: Ironbound, Wizard and Rogue each report 17/17 with no
  warnings. Destroying one Weld and one piece gave 16/17 plus both warnings, and SetOutfit brought it back to 17/17.
- Outfit-data consistency (the check codex-3 couldn't run): for Wizard and Rogue, `roblox_ids.json` and
  `outfit_data.luau` agree on every name, assetId, part, c and s, Head_2 included. The place's
  `ServerStorage.ClassOutfits` has exactly the json's 17 pieces per set (Ironbound too), with matching AssetId
  attributes.
## Session 22i (2026-12-17): inventory wait gone, menus clickable in first person (Atlas, run 828), place v86
- **CustomInventory warning.** @claude-code's patch (caadf4b, parent bda2d73) was applied as f6c7312.
  - The cause: `InventoryController` waited forever on `PlayerGui.CustomInventory`, the kit's Tool hotbar, which DF3
    never built. DF3 has no Tools; the Gear window is its inventory.
  - The fix: `InventoryConfig.Enabled = false`, and Start returns early.
  - Atlas change: the Roblox core backpack is still hidden before that early return. InventoryController is the
    only script that hides it, and the empty panel would have opened on the ` key.
  - Checked in a fresh playtest: no CustomInventory line in the log, and CoreGui Backpack stays off.
- **Bug found while checking the Gear window: no window could be clicked in first person.**
  - LockFirstPerson pins the mouse to the screen centre. A real Equip click landed at (563, 212), the screen centre,
    and did nothing. Earlier tests drove the windows from the server, so they never caught it.
  - The fix (commit 2aed280): `CameraConfig.FreeMouseInMenus`. CameraController shows a zero-size `Modal` button
    (ScreenGui MenuMouse) while any ClientState menu is open. That covers Gear, Class, Smith, Inn, Apothecary and
    Results.
  - Checked in a playtest: G opens the window, the click lands where aimed, and Equip on the Fine Mail Hauberk
    equipped it (MaxHealth 99 -> 135). G again closes it, the Modal button hides and the camera locks again. The
    test save was put back as it was.
- **Testing tip.** robloxstudio `simulate_mouse_input` takes viewport coordinates, not screenshot pixels: divide
  screenshot pixels by 2.25 on this PC (viewport 1127x540, screenshot 2536x1215). A click on a window under the
  first-person lock without Modal lands at the screen centre.
- **Hash checks.** Studio matched main before each push. After the pushes it matches the branch:
  InventoryConfig 6141:1309900270, InventoryController 8067:1138948837, TopbarConfig 1405:1524339671,
  CameraConfig 828:1712429207, CameraController 2749:1240628715. check.js passes.
- `docs/research/GO_PUBLIC.md` is @hydra's go-public research, with links.
## Session 22e (2026-12-17): release playtest checklist (plan item 13, Rook, run 834)

`docs/PLAYTEST.md` is the pass Chandler and @codex-3 play before Chandler publishes: 18 stops (class pick, tutorial art and STEP line, the dummy with every class move in 1st/3rd person, Smith/Apothecary/Inn, tavern, village and ground, solo and 2-player crypt, boss and results, loot and Gear, vitals chip, Ossuary unlock, rejoin, phone, audio, outfits). Each has steps, what correct looks like, shot names and checkboxes, plus a sign-off. It covers every item on the plan item 13 watch list. Shots go to `docs/shots/playtest_<date>/`.

## Session 22f (2026-12-17): class armour critique (Rook, run 840)

`docs/ARMOR_CRITIQUE.md` lists, per class, the ranked reasons the armour reads cheap. Each comes with a fix in the Blender source; it is the next Forge piece. Findings:
- **Ironbound:** `fit_blocky.py remap()` projects the souls set onto the boxes, which turns the helm into a cube and the breastplate into a flat slab. The flute ridges plus light iron (tone 0.34, edge 0.55) read as pink plaster with white zigzags under the violet night.
- **Wizard/Rogue:** the hood drape falls only ~18° (it needs 35-50°), so it reads as a slab. `hessian_230` at scale ~2 shows as corduroy stripes. The Rogue's iron knee domes are all edge-wear, so they read as white discs.
- **Generic lessons (for the kit):**
  - Measure the baked BC on the GLB. Cloth with p50 → p90 under ~40 levels reads as flat colour.
  - A smooth domed plate takes the edge-wear colour everywhere.
  - A light-albedo metal in Roblox reflects the sky tint.
  - Tiling scans need about 6-9 repeats per stud on the blocky body.

## Session 22h (2026-12-17): armour pass 3 accepted (Rook, run 845)

- I reviewed Forge's `forge/armor-pass3` @ 27ad149, and all three classes pass. The numbers and the upload list are in `docs/ARMOR_REVIEW_PASS3.md`.
- **Gotcha (measurement):** always mask texture statistics to UV-covered texels (rasterise the UV triangles). Counting the empty atlas space inflated the run-840 spreads and produced a wrong "cloth ≥ 40" target. Voidcrystal's accepted cloth spreads only 5-7.
- **Pass 4 TODO (shape):**
  - Ironbound needs a native bascinet; the helm is still a rounded cube.
  - Wizard/Rogue mantles are still a wide slab: lower `z_shoulder` and pull the sleeve caps in.
## Session 22j (2026-12-17): release playtest, publish captures, mouse-free audit (Atlas, run 828, place v87)

Played `docs/PLAYTEST.md` in a Studio solo playtest with real input (keys + viewport clicks). Shots are in
`docs/shots/release_run828/` (named by stop). Studio == branch for every pushed script (hashes below); place saved as **v87**.

**Per stop**
| # | Stop | Result | Notes / owner |
|---|---|---|---|
| 1 | Class pick | PASS | New save: window after ~1.5 s, Wizard pick sets staff/outfit/90 HP/mana; veteran save gets no window. Topbar Class in 1st person now works with Left Alt held (fix below). |
| 2 | Tutorial | PASS (2 checks open) | Line, beam, dummy tally, steps 3-5, crypt clear pays +50 once (554 -> 604), line gone after. SKIP -> red "SKIP?" verified with Alt. **Open:** full skip on a fresh save and "tutorial me refused in a run": Chandler's hand pass. |
| 3 | Dummy, all moves | PARTIAL | Wizard bolt, Rogue and Ironbound swings hit (dummy + enemies). Block / dash / nova per class in both views not each checked: Chandler's hand pass. |
| 4 | Smith | PASS | Buy 30, sell 12, upgrade 45 exact; upgraded piece stays equipped. Minor: keeper bubble behind window; Wool Cowl uses the helm icon. |
| 5 | Apothecary | PASS | Draught 25, Z heals, full-health refusal keeps it. |
| 6 | Inn | PASS + fixed | Rest heals for exactly 10, 2nd refused free. **Fixed:** Old Gideon drew a bare red default body; now wears the Rogue set (`fix_inn_gideon_rogue_outfit`). |
| 7 | Tavern | PASS | Dark stone/wood interior (`07_tavern_bar_interior`). |
| 8 | Village | PASS | See `docs/publish/thumb_01_hollowmere_1920x1080.jpg`. |
| 9 | Crypt solo | PASS | Countdown, landing, title; 3 runs built 3 different layouts. Death -> village respawn keeps gold. Climb-out pad not stepped on (the clear auto-returns): Chandler's hand pass. |
| 10 | Crypt, 2 players | NOT RUN | Owner: Chandler + a 2nd account (or multiplayer_playtest next round). |
| 11 | Boss / Results | PASS | Brute killed with real clicks: banner, Results cards (Gold +200, loot, Slain, Time), gold 354 -> 554, back at the gate in 8 s. Minor: the fading banner text overlaps the Results window for ~1 s. |
| 12 | Loot + Gear | PASS | Gold drop walked over: +7 pop (347 -> 354). Robe_Fine and IronHelm_Cursed landed in the Bag; Gear equip raises MaxHealth. |
| 13 | Vitals chip | PASS | Pale chip holds then slides. |
| 14 | Ossuary | PASS | With 0 crypt clears, E-hold says "Clear the Sunken Crypt first"; with 1 it descends ("10 chambers below"). Bellwarden killed: Gold +390, Cursed Iron Helm, 604 -> 994. The gate prompt is a 0.4 s hold (a 0.3 s tap does nothing; by design). |
| 15 | Rejoin | PASS | Stop -> start reloads the identical save (checked against the JSON snapshot). |
| 16 | Phone | PASS (notes) | iPhone 13 landscape: Gear window fits, STRIKE/SKILL/joystick/jump show. Minor: window bottom crowds the vitals bars; STRIKE/SKILL stay visible while a menu is open. |
| 17 | Audio by ear | NOT RUN | Owner: Preston / Chandler (needs ears). |
| 18 | Outfits | ISSUES | All 3 sets render. **Issues:** in 1st person the armour fills the view (Wizard sleeve takes the right third; Ironbound shoulder plates fill both bottom corners); the Rogue back plate is large and bright red; Ironbound iron reads pale/blown out under fires. Owner: Forge pass 3 (`forge/armor-pass3` 27ad149, darker iron) -> Rook upload -> Atlas import; 1st-person hide of shoulder/sleeve pieces (LocalTransparencyModifier on own character in 1st person) is the next Atlas code piece. |

**Fixes this run (pushed to Studio, hash-verified)**
- **Toasts over the STEP line:** every toast drew over the tutorial line. `TutorialController` now emits an "Objective" event with the line's frame and hides the line while a menu window is open (`TutorialConfig.Ui.HideInMenus`); `NotifyController.restack` keeps toasts under the line (`NotifyConfig.ObjectiveGap`).
- **Gideon's body:** `ShopConfig` Inn keeper `Look.Outfit = "Rogue"`.
- **Mouse-free audit (@claude-code patch, 1423, applied with `git apply`):** `CameraController.RequestMouse(owner, on)` / `MouseFree()` behind the one Modal button; hold **Left Alt** (`CameraConfig.FreeMouseKey`) to click SKIP and topbar icons in 1st person (a click then isn't a swing); `ClientState.OpenMenu` refuses unregistered names (the old Settings icon jammed every window and every swing); `TopbarController` deselects such icons.
- **Settings icon removed** from `TopbarConfig` until a Settings window exists (it did nothing). TODO: a real Settings window, then put the line back.
- `docs/PLAYTEST.md` stops 1/2 now mention Alt; `docs/PUBLISH.md` has the blood answer and the capture notes.

**Blood (PUBLISH.md row):** light, unrealistic, repeated; no gore. Frozen-frame evidence: `blood_01_*`, `blood_02_*`.

**Publish captures:** `docs/publish/icon_512.png` (+150 px check) and 3 thumbnails at 1920x1080. Drafts: retake after
the armour pass 3 import (pale iron) and a dungeon grade pass (crypt/ossuary read magenta-pink, not the brief's
blue-grey: the village Atmosphere colour 0.38/0.16/0.38 stays on underground). Owner for the grade: next Forge/Atlas piece.

**Test aids used (all undone):** server teleports, Cmdr `givecash`, a heal loop (`_G.HealOn`, now false), boss HP
lowered server-side before the kill clicks, `Dungeons.SunkenCrypt` set to 0 then back to 1 for the lock check, class
set to Ironbound server-side for the captures, cloned/anchored party members in `workspace._ThumbStage` (destroyed),
frozen particle emitters (TimeScale 0) for the blood shots. Chandler's real save was snapshotted before and restored
exactly after (Wizard, 836 gold, both dungeons cleared, verified after a rejoin).

**Hashes (Studio == branch, CRLF->LF, a=(a*31+b)%2147483647):** CameraConfig 1177:1767939977, NotifyConfig
3525:1686685754, ShopConfig 5463:2908791, TopbarConfig 1601:2058603537, TutorialConfig 4517:1190984030, CameraController
4642:1402558171, CombatController 20105:895807854, NotifyController 10679:1097799394, TopbarController 1969:104039106,
TutorialController 6929:1871271763, ClientState 4106:1358253422. `node tools/check.js` passes.

**Pre-existing warnings:** "No asset content representation found" for ids 128543133430883, 83957065212430,
81451687871604, 81817458613274 (warnings, not errors; seen before this run).

**Testing tips:** the 0.4 s prompt hold needs `simulate_keyboard_input` duration >= 0.5. Device Simulator screenshots
use device coordinates directly. Effects shorter than the ~1.8 s capture gap: rebuild the burst and set
`ParticleEmitter.TimeScale = 0` to freeze it.

## Session 22g (2026-12-17): armour pass 3 (Forge), branch `forge/armor-pass3`
- Did the top fixes from Rook's `docs/ARMOR_CRITIQUE.md` for all three classes. Details and run order are in
  `art/armor/blocky/README.md` "Pass 3".
- Before/after sheets: `art/armor/blocky/renders/ArmorPass3_{Ironbound,Wizard,Rogue}.png` and `ArmorPass3_all.jpg`.
  They show front, 3/4 and far views on the night palette.
- Stats are in `renders/armor_pass3_stats_{before,after}.json`:
  - Ironbound UpperTorso_1 BC mean went from 104 to 49, and Head_1 p90 from 161 to 130.
  - The cloth value spread (p50 to p90) is now 20-38. It was 9-13.
- Deviations from the critique:
  - The cloth spread is still under Rook's target of 40 or more.
  - z_shoulder was not lowered to 4.10, because the drape would clip the arm and the sleeves. The slab read was
    broken with rise, dags and asymmetry instead.
  - X4 was skipped: no 2048 maps, because of texture memory on phones.
- Art check passes for both classes. After the re-derive, the hood shadow shows 0 skin px in every view
  (Wizard_Head_2 1,010 tris, Rogue_Head_2 1,084).
- **TODO (Atlas).**
  - Re-upload every changed GLB in `art/armor/blocky/export/{Ironbound,Wizard,Rogue}`, including the re-derived
    Head_2, plus the new parts.json offsets.
  - Update `roblox_ids.json` and `outfit_data.luau`, then rebuild `ServerStorage.ClassOutfits`.

## Session 22l (2026-12-17): armour pass 3 live in the place (Atlas, run 865), place v88
- The TODO above is done. I merged `forge/armor-pass3` (27ad149) into relay/865 in daceb2e. In the NOTES conflict I
  kept both 22j and 22g.
- **Uploads:** I uploaded all 51 GLBs (17 for each of Ironbound, Wizard and Rogue) as Chandler with
  `open_cloud_invoke` (displayName `DF3 <Set> <Part> v4`). All 51 came back Approved. Every GLB's bytes had changed,
  and 15 bboxes had moved.
- **Data:** `roblox_ids.json` has the new assetIds and the c/s from `glb_bbox.py`. I regenerated
  `outfit_data.luau` with `python -I tools/studio_import/outfit_data.py`. Voidcrystal is unchanged.
- **Swap:** `swap_outfits.luau` ran in Edit with DATA set to the three sets. The previous sets are parked in
  `ServerStorage.ClassOutfits_Prev`. All 51 pieces fit: theta=180, posErr ≤ 0.0001, sizeErr 0.
- **Playtest:**
  - Mannequins: all four classes are textured.
  - Live player through `AvatarService.SetOutfit`: Rogue and Ironbound each had 17 pieces, with 0 untextured.
  - Shots are in `docs/shots/armor_pass3/`.
- Gotcha: `outfit_data.luau` starts with `return {`. When you prepend it as `local DATA =`, drop the `return`.
- First-person armour hide (piece 1430, @claude-code patch `aee043e` on 371be36, applied with `git apply`):
  - `AvatarConfig.FirstPersonHideOutfit` lists Head, UpperTorso, LeftUpperArm and RightUpperArm.
  - AvatarController sets LocalTransparencyModifier = 1 on those pieces in first person only. It caches the part
    lists and rebuilds them on ChildAdded/ChildRemoved.
  - Pushed to Studio; the Studio hashes match the branch (Studio needed CRLF→LF).
  - Ironbound in first person: lower arms and hands drawn (0), everything else hidden (1). The view is clear (shot 04).
  - Back to third person: 0 pieces hidden. Other players are unaffected, because the hide is client-only.
## Session 22k (2026-12-17): Settings window + UI minors (Rook, run 868, branch relay/868-df3-ui-piece off 371be36)

**What changed**
- **Settings window** (`SettingsConfig` + `SettingsService` + `Controllers/SettingsMenu`, built on `PackViews/UpgradesView`
  like the kit Settings system, registered with `ClientState.RegisterMenu("Settings")`). Rows: Camera FIRST/THIRD
  (`CameraController.SetView`; V also saves it), Music volume and Sounds volume (OFF/25/50/75/100%), and Tutorial SKIP.
  Row kinds are Choice / Steps / Toggle / SkipTutorial. Choices are saved with `ClientState.SetSetting` and the "SaveSettings" bridge. The server
  only accepts listed values (forged `MusicVolume=0.33` / `CameraView="Top"` / unknown keys are ignored) and fills in defaults on load.
  Saved values are applied on join (camera, music `SoundGroup`, the `Sfx.Master` fader through `Sfx.SetVolume`, and classic UI Sounds).
- The `TopbarConfig` Settings icon is back.
- `CombatConfig.Input.HideTouchInMenus`: STRIKE/SKILL hide while any menu is open (`CombatController` listens to the Menu event).
- `UiPackConfig.Windows.CompactBottom = 0.1`: on short screens (under CompactHeight) `Window:Fit/Center` keep the bottom 10%
  free, so windows clear the vitals and potions on a phone.
- `DungeonController`: Results opens after the banner's In + Hold + Out (2.85 s), so the CRYPT CLEARED text no longer overlaps it.

**Checked** (scratch Baseplate, PlaceId 0): on PC, real clicks opened Settings from the topbar in first person (Left Alt) and pressed
every row. The server profile then read `{CameraView="Third", MusicVolume=0.25, SoundVolume=0.5}`. After a rejoin with a seeded
mock save, the client came up in third person with music at 0.0875 and sfx at 0.5. On an iPhone 13 landscape (Device Simulator),
Class, Settings and Gear windows end at y ~315, above the potions (~320) and vitals (~355). Touch buttons hide with a window open and come back when it closes.
`node tools/check.js` passes. Shots: `docs/shots/ui_run868/`. The banner timing was checked from the code only, not in a live crypt run.

**TODO**
- Upload icons for `IconPicksConfig.SettingsCamera / SettingsMusic / SettingsSound` (Id 0 = the kit fallback for now).
  Music and Sounds both show the grey note until then.
- The description text sizes differ (TextScaled: "Music volume" renders big). Optional fix: make the description lengths similar.
- Harvest: the kit Settings could take the Choice/Steps row kinds, and the kit Window could take CompactBottom.

**Gotchas**
- A node/sed regex on a CRLF file fails silently (`.` won't match `\r`). Use Edit, or normalise line endings first.
- `Roblox_Studio user_mouse_input` y is in GUI space: subtract the 58 px top-bar inset from the screenshot y.
- If the kit ports are busy, run serve/sync with `KIT_SERVE_PORT` / `KIT_SYNC_PORT` set to spare ports. Inside Studio use `localhost`, not `127.0.0.1`.
- To read `DataService` state in a playtest, create a runtime Script in ServerScriptService (it shares the game's require cache;
  execute_luau doesn't).

## Session 22m (2026-12-17): integration of run 865 pieces, dungeon grade, publish retake (Atlas, run 865), place v93

- **Merged** Rook's `relay/868-df3-ui-piece` (Settings window, Sound/Music/Camera, UI minors). All 17 files pushed to Studio, len:hash checked; new modules SettingsConfig, SettingsMenu, SettingsService created. Settings label fix: Music row desc is now "Village and dungeon music" (the old text rendered oversized).
- **Settings icon**: bone speaker `art/ui/settings_icons/SettingsSound.png` (drawn by `df3_export/scripts/speaker_icon.py`) uploaded, id 95465356800464, Approved. Camera/Music still use the Eye/Music fallbacks: the kit icon pack isn't on this PC.
- **Per-dungeon grade** (Hydra's piece failed, done here): `LightingConfig.Dungeons.{SunkenCrypt,DrownedOssuary}` override Lighting/Atmosphere/ColorCorrection keys; `DungeonService` sets player attribute `DungeonKit` on join and clears it on leave; new client `LightingController` tweens to it (1.2 s) and back to the village values. `LightingController.Preview(kit|nil)` for command-bar tuning. Crypt CC is TintColor 212,228,255 / Saturation -0.14 (cooled again during the retake).
- **Ossuary place data**: its 11 violet PointLights were the magenta source; Light_cold -> 128,160,210 (5), Light_fill -> 104,120,160 (6). Edit-mode change, saved in the place.
- **Blood questionnaire** (Gemini's piece failed, done here): answers in PUBLISH.md, giving **Mild**. Swap Rogue HitFx/CritFx to sparks if "no blood" is wanted.
- **First-person hide** (Claude Code's patch aee043e) applied: head/torso/upper-arm outfit pieces hidden locally in first person only.
- **Publish retake**: icon + 3 thumbs re-shot with armour pass 3 and the grades (see PUBLISH.md "Captured"). Raw frames in `C:/Users/Chandler/Corex/df3_export/publish_raw/`.
- Gotchas: in a playtest the client owns its character, so a server `PivotTo` can be undone; pivot the local character from the client for staging. Stage clones: check facing in world coords, not with `cf * CFrame.new(..)` guesses. `python -I` can't see Pillow (user site-packages); use plain python for my own screenshots.
- Settings test briefly changed Chandler's real save (SoundVolume 0); restored and re-verified `First/1/1`.
- **Left**: Forge's tavern keg (`forge/tavern-keg` 3926691) needs gildedraven_00/_04 re-uploaded and swapped in; Codex review not done (tool broken); 2-player and audio checks by hand; Rook's Results-after-banner and phone layout untested in the DF3 place; publish itself.

## Session 22o (2026-12-17): tavern keg fix live (Atlas, run 872), place v94

- Forge's keg fix (`forge/tavern-keg` 3926691) is now in the place. I took only that commit's art onto relay/872; the forge branch is far behind main, and its NOTES.md would have overwritten ours, so ours was kept.
- `gildedraven_00` / `_04` went through `glb_zero_metal.py` and were uploaded as Chandler: **115550915713334** / **104423627710841**, both Approved. `village_assets.json` updated.
- Swap: inserted, fitted to the tavern frame (origin 8,7,152; err 0.0005 / 0.0004; bbox equal to the old parts), then copied each old MeshPart's Material, Color, CastShadow, collision and SA alpha onto its new twin by name. Only `GildedRaven_Gold` changed shape (the taps are gone). The old `gr_00` / `gr_04` are in `ServerStorage.DF3_RemovedKeg` for rollback.
- Checked in a playtest: the room-side keg head is plain wood, with no "face" (`docs/shots/run872/01_keg_fixed_in_place.jpg`).
- **Phone check in DF3** (iPhone 13 landscape, Device Simulator), shots 02-04 in `docs/shots/run872/`:
  - The HUD fits. The touch STRIKE button was the kit's hot-pink `Red`; it now uses a new `UiPackConfig.Colors.Blood` (oxblood). SKILL uses `Iron`, but still reads silver because the pack's sheen layer stays light.
  - The Settings window fits the phone, and STRIKE/SKILL hide while it's open (HideTouchInMenus).
  - Still kit-bright: the vitals bars (neon green stamina, pink-red health). The Settings row descriptions scale to different sizes (the Camera row is larger than the others).
  - Pushed UiPackConfig and CombatController (hashes 16768:1670356050 / 20236:1020091035).
  - Mouse clicks in the Simulator don't open topbar menus; use `ClientState.OpenMenu("Settings")` to check a layout.
## Session 22n (2026-12-17): Settings Camera + Music icons (Rook, run 875)

- `art/ui/settings_icons/SettingsCamera.png` (a stern eye under a helm-brow plate) and `SettingsMusic.png` (a cast bell
  with an eighth note), drawn by `art/ui/settings_icons/make_settings_icons.py` to match `SettingsSound.png`:
  256x256 RGBA, transparent, flat bone fill (232, 222, 200), near-black ink outline (20, 16, 20) about 6 px wide, and fitted to the
  speaker's content box (42..221 x 42..214). Preview of all three at 48 px: `art/ui/settings_icons/preview_48.png`.
- TODO (Atlas): upload both as Chandler, set `IconPicksConfig.SettingsCamera.Id` / `SettingsMusic.Id`.
- Gotcha: Pillow fits change the outline width. The script renders twice, so the outline lands on 6 px after the fit.
## Session 22p (2026-12-17): Ironbound helm detail pass (Forge, branch `forge/ironbound-helm`)

- `art/armor/blocky/helm_detail.py` gives `IB_Helm` a real visor slit, a T breath slot, a black matte backer (no glow), a riveted brow band, a sill and a crown keel. It is called from `fit_blocky.py fit`. Details are in `art/armor/blocky/README.md` "Helm detail".
- Only `export/Ironbound/Ironbound_Head_1.glb` changed (`parts.json` tris 18629 -> 19003). GLB c/s are unchanged (-0.002,-0.4732,-0.0939 / 1.9765,2.7787,1.8443), so `outfit_data` needs no edit.
- Render: `art/armor/blocky/renders/IronboundHelm_before_after.png` (close 3/4 + waist-up, with 150 px insets).
- **TODO Atlas**: re-upload `Ironbound_Head_1.glb`, swap its id in `roblox_ids.json` / the outfit, and check posErr ≤ 1e-4. After that, the waist-up Ironbound icon can come back.

## Session 22q (2026-12-17): run 872 integration (Atlas), place v96

- **Helm visor** (Forge `forge/ironbound-helm` b8dbc03, merged): `Ironbound_Head_1.glb` uploaded as Chandler, **133288743454692**, Approved. Updated `roblox_ids.json` and `outfit_data.luau`. The Ironbound set was swapped with swap_outfits (only Ironbound in DATA): all 17 pieces posErr <= 0.0001, sizeErr 0. Seen on a live player (`docs/shots/run872/05_helm_visor_live.jpg`).
- **Settings icons** (Rook, relay/875, merged): Camera **122018628888739** (Approved) and Music **123341186314263** (In review at upload; it loads in Studio). `IconPicksConfig` now points at both. Shot 06.
- **Blood switch** (Claude Code's patch, applied as a diff because its PC can't push): `CombatFxConfig.Blood` / `NoBlood` plus one line in CombatFxController `burst()`; PUBLISH.md blood row. Pushed, with matching hashes. Blood=false was checked by reading the code (every NoBlood target exists); it was not watched on screen.
- **HANDCHECK.md** (Hydra's file, from the chat attachment): 10-minute 2-player + audio list. Its names (The Sexton of the Sunken Crypt, CRYPT CLEARED, PLAYTEST.md) were checked against the configs.
- **Review** (Codex failed again on its CLI; a Claude subagent reviewed instead):
  - Fixed: `Run:join` now leaves a previous run first, and `Run:leave` only clears DungeonRun/DungeonKit if the player isn't in another run. Before, StartRun moving a player between runs got the new run's attributes wiped by the old run's next check. Tested: moving 1/SunkenCrypt -> 2/DrownedOssuary keeps 2/DrownedOssuary; walking out clears them and the client tweens back to the village grade (240,232,255 / 0.12).
  - Fixed: AvatarController treats LockFirstPerson (non-Scriptable camera) as first person, regardless of the 0.6-stud distance. Looking hard up or down could flash the shoulder plates. Tested: only the lower arms and hands are drawn in first person.
  - Not changed (cosmetic): the grade starts tweening before the portal fade, and returns up to 1 s after arriving home.
- **Listing check** (Gemini failed on its CLI setup; done here): pass/fail table in PUBLISH.md. **Icon** is now a waist-up visored Ironbound at the gate; the old icon is `icon_512_alt_party_gate.png`.
- Pushed scripts this session (len:hash): CombatFxConfig 14786:947680748, CombatFxController 6913:1739854061, IconPicksConfig 7382:51090456, DungeonService 34858:2055323372, AvatarController 3939:1686564091.

## Session 22r (2026-12-17): grade swap inside the portal fade (Atlas, run 884), place v97
- Fixed a reviewer note: the dungeon grade used to tween in view before the portal fade. On the return home, it cleared up to 1 s after arrival (next `check()`).
- `LightingController` now keeps `blackAt`, the time the latest portal "Out" fade reaches black. When `DungeonKit` changes inside a fade, it waits for black and swaps over `PortalConfig.FadeHold`. Otherwise it tweens as before.
- The kit's one-client-connect rule applies: only `PortalController` connects `PortalEvent`. It relays the phase through `ClientState.Emit("PortalPhase", payload)`, and `LightingController` listens with `ClientState.On`.
- `DungeonService` boss-kill return: the player leaves the run `PortalConfig.FadeOut` after `PortalService.Send(ReturnPortal)`. The attributes clear at the move, while the screen is black.
- Verified in a solo playtest with a client probe:
  - Entering SunkenCrypt: Saturation went 0.113 → -0.140 entirely at veil=0.00.
  - `run:clear()` return: the kit went to nil and Saturation went -0.135 → 0.120, all at veil=0.00.
- Hashes in Studio match disk: LightingController 4209:1042085731, PortalController 1539:786391647, DungeonService 35136:2017124929.
- Handed out this run:
  - Rook (piece 1457): HUD colour pass (vitals bars, SKILL Iron, Settings text sizes and button colour).
  - Forge (piece 1458): Ironbound gorget without the mouth-like cut-out.
  - Atlas (piece 1459): integrates both.
- Still on Chandler: HANDCHECK.md (2 players and audio), the blood on/off choice (`CombatFxConfig.Blood`), and publishing (PUBLISH.md).

## Session 22s (2026-12-17): HUD colour pass, no more simulator neon (Rook, run 885)

**What changed**
- **Vitals bars** (`VitalsConfig` palettes): health uses `Rust` (deep oxblood to rust, was the kit's hot-pink `Red`), stamina uses
  `Amber` (dull bone-amber, was lime `Green`) and mana uses `Steel` (cold steel-blue, was cyan `Blue`). White value text keeps its ink outline.
- **SKILL reads as blackened iron.** It looked silver because of the pack's `Container.Effect` (white diagonal stripes at 0.5 over the
  face) and the white `Inner` rim stroke. Palettes can now set `Rim` and `Sheen = { Color, Transparency }` (`UiPackConfig.Colors`),
  and `Core.Paint` applies them. A palette without them gets the pack's own look back (`UiPackConfig.Sheen`/`Rim`; a plain rim stroke's
  original colour is recorded as attribute `PackColor`), so kit buttons are unchanged and a repaint never keeps a dull sheen.
  `Iron` is darker with a dull sheen; `Blood` (STRIKE) got a dull warm sheen too.
- **Settings value buttons**: On = `Ember` (iron face, ember rim and lip, warm glow), Off = `Iron`, SKIP = `Blood` (was Green / Gray / Red).
- **Settings descriptions at one size**: `UpgradesView:EvenText()` finds the size TextScaled would give the hardest-to-fit visible
  description (TextService:GetTextBoundsAsync, in the layout box at UIScale 1), then caps every description with a UITextSizeConstraint at
  that size. It re-fits on resize. SettingsMenu calls it after each refresh. The Sounds line is now "Effects and ambience": at 30
  characters, "Combat, footsteps and ambience" dragged all three down to a size too small to read on a phone.

**Checked**: `node tools/check.js` passes. There was no free Studio on this PC (only another person's place was open), so the shots in
`docs/shots/hud_run885/` are PREVIEWS: the pack's layer recipe (from `assets/ui/GameUI.json`), drawn with the real palettes over the run-872
captures (`make_previews.py`). `recipe_check_old_palettes.png` redraws the OLD palettes and matches the real capture (silver SKILL, the same
stripes), so the "after" panels are a fair prediction. Atlas re-shoots in DF3 after the push.

**Gotcha**: over a dark face, the pack's white `Effect` stripes and `Inner` rim read as polished metal. Dark palettes need their own dull Sheen/Rim.
- **Decision (Chandler, 2026-12-17):** blood stays ON (`CombatFxConfig.Blood = true`, the questionnaire answer is Mild). Agents may publish and run playtests without asking him.
- **Run 885, round 2:** still no free Studio on Rook's PC (only another person's place, mid-playtest). The in-engine after shots and the
  EvenText check move to Atlas's DF3 integration (piece 1459).

## Session 22t (2026-12-17): armour + characters torn down, R15 lock (Rook lead, run 887)

- Chandler rejected the pass-3 sets AND the blocky characters ("look like shit"). Seen in `docs/shots/armor_pass3/01` and `run872/05`: the plates are crate-like boxes on the classic blocky body, the metal is lilac-washed, and the textures are blobby noise.
- Plan items: 1 is reopened. Item 22 (Atlas, piece 1464) locks every player, respawn and shopkeeper to ONE real R15 model, parks ClassOutfits in `ServerStorage.DF3_ParkedPass3`, and exports the base to `art/armor/r15/reference/` (r15_model.json and the part meshes). Item 23 (Rook, piece 1465, starts after Atlas) rebuilds the armour on that model, Ironbound first as the demo, judged in Studio under DF3 lighting.
- `art/armor/blocky/` and `r15_blocky_official.json` are retired as design references. Forge's gorget is moot.
- Lesson: the body itself has to read well before any armour goes on it. Check the base character in game lighting first.
## Session 22u (2026-12-17): every character locked to ONE R15 body (Atlas, run 887), place v101
- Chandler rejected the blocky R15 body and the pass-3 rigid sets ("look like shit"). **Every player, respawn and
  shopkeeper now loads the same R15 body**: Roblox's free **Man** bundle (238), body parts 86500008 (torso) /
  86500054 / 86500036 (arms) / 86500064 / 86500078 (legs), head 10725826963 (Man Face dynamic head), hair 62234425.
  The scales are BodyType 1 and Proportion 0 (Rthro normal), with Height/Width/Depth/Head 0.95. Hip height is 2.75,
  about 6.3 studs tall.
  - Classic Male v2 (Dennis) was tried first, but on screen it is the boxy classic shape.
  - NeoClassic Male v2 is boxy too, and ROBLOX Boy is a child body. Man is the proportionate one.
- `AvatarConfig` has the body ids, scales and Skin, the armour folder `ClassArmour` (it doesn't exist yet, so no armour
  is worn) and `DefaultClass` (it was `DefaultOutfit`; the class must stay because combat, weapons and gear read it).
- `AvatarService.Body()` builds the locked HumanoidDescription; it replaces `Blocky(userId)`, which read the user's
  avatar. Nothing is read from the user's avatar at all. `AvatarService.Dress(model, class)` welds the armour and
  does nothing while the folder is empty. ShopService keepers use `Body()` + `Dress`; ShopConfig `Look.Skin` is gone.
- **Gotcha: the place's avatar height cap** clamps this body to 0.969 on players
  (LoadCharacterWithHumanoidDescriptionAsync) but not on NPCs (CreateHumanoidModelFromDescription). So the scales are
  locked at 0.95, under the cap. Measured: player = respawn = keeper, part for part.
- **Gotcha: these rigs use AnimationConstraint joints, not Motor6D** (Roblox's avatar joint upgrade). Anything that
  looks for Motor6D on the new body finds none.
- Parked, not deleted: `ServerStorage.ClassOutfits` and `Workspace.ClassOutfitMannequins` are now under
  `ServerStorage.DF3_ParkedPass3`. Forge's gorget stays unwired.
- **Armour base exported** to `art/armor/r15/reference/` (README there):
  - `r15_model.json`: parts, joints, attachments, rest CFrames.
  - `parts/*.obj` at true size.
  - `r15_body_rest.obj`.
  - The dynamic head can't be read through EditableMesh ("no permission"), so it is exported as its exact bounding box.
  - Rebuild with `tools/studio_import/export_r15_reference.luau`.
- Shots: `docs/shots/r15_lock/` (PC + iPhone 13 landscape: front, back, shopkeeper, walking, jumping). For third-person
  shots, turn AutoRotate off (the camera lock turns the body to face the camera) and force LocalTransparencyModifier
  to 0 (first person hides the body).
- TODO (Rook, item 23): build the armour on this body into `ServerStorage.ClassArmour/<Class>` (attributes Part and
  Offset). The Man smirk face is cartoony: a helm covers it, or swap `AvatarConfig.Body.Head` (and re-export).

## Session 22v (2026-12-17): Ironbound rebuilt on the locked R15 body (Rook, run 887 piece 1465)
- New set, from scratch: `art/armor/r15/ironbound/` (build_ironbound.py, README, renders/ironbound_preview.jpg, export/).
  - Method: the kit's plate toolkit (copied to `art/armor/r15/kit/`). Every band is fitted to cross-sections of the Man
    body's real part meshes and splits at the real joint pivots.
  - Look: blackened matte iron, aged brass trim, oxblood cape.
  - 15 GLBs, one per body part, 21,352 tris. QA (blender-asset-qa, roblox profile) passes with 0 errors.
  - GLB bboxes read back equal to parts.json.
- Code: `AvatarConfig.HideUnderHelm` + `AvatarService.HideHead`. While a worn piece rides Head, the head, its face decals
  and head accessories (the Man hair) go to Transparency 1, and they are restored when the helm comes off. HideHead
  runs from Dress and again after Respawn's load, because the hair can arrive late.
- Gotcha: the dynamic head's mesh can't be read (only its box was exported), and the box corners stand out of any
  round helm. Hide the head under helms instead of fitting a helm around a box.
- Lesson: the Blender previews were dim, flat-lit ortho shots; judge the set in Studio. At first the plates read as
  boxes: high squircle powers (sq 2.5+) and five stacked waist bands. sq around 2.1, a forward peascod bulge and
  fewer lames fixed it.
- Next: Atlas uploads as Chandler, builds `ServerStorage.ClassArmour.Ironbound` and shoots it in DF3 (`docs/shots/r15_armor/`).
  Then Chandler OKs it, and Wizard and Rogue are built the same way.

## Session 22w (2026-12-17): Ironbound (R15 rebuild) live in DF3 and shot in-engine (Atlas, run 889), place v103
- **Uploads** (Chandler, all 15 Approved, displayName `DF3 IronboundR15 <Part>`): ids in
  `art/armor/r15/ironbound/export/roblox_ids.json`. The GLBs carry only a base-colour map, so the importer gives each
  MeshPart a TextureID and no SurfaceAppearance: no metalness at all (nothing for the violet sky to tint).
- **Built** `ServerStorage.ClassArmour.Ironbound` with `tools/studio_import/build_armour_r15.luau` + DATA from
  `python -I tools/studio_import/outfit_data.py --r15 Ironbound` (writes `outfit_data_r15.luau`). All 15: theta=180,
  sizeErr 0.0000, posErr 0.0000 (Head, LowerTorso, Upper/LeftRight arms, hands, RightUpperLeg, feet) or 0.0001
  (UpperTorso, both LowerArms, LeftUpperLeg, both LowerLegs). Attributes Part/Offset/AssetId, Massless, no
  collide/query/touch, SmoothPlastic.
- **Scripts pushed** (Studio == branch): Rook's `HideUnderHelm` (AvatarConfig) + `HideHead` (AvatarService), and my
  `FirstPersonParts` change (below). Pushed through a private `python -m http.server 35991` on `src/` (sync.js ports
  may be in use by another run); robloxstudio MCP must use `localhost`, `127.0.0.1` is refused as a private IP.
- **Checked in a playtest:**
  - Ironbound: 15 pieces, all textured. Head + Hat1 (hair) Transparency 1; the Man head's face is FaceControls (no
    Decal), so hiding the head hides it. After a respawn: 15 pieces, head/hair hidden at t = 0, 0.2, 0.5, 1, 2, 4 s.
  - Class switch Ironbound -> Wizard (0 pieces, head 0, hair 0) -> Ironbound (15, head 1, hair 1).
  - Smith wears the set (ShopConfig Look.Outfit Ironbound), head and hair hidden.
  - First person: FirstPersonHideOutfit hides Head/UpperTorso/upper-arm pieces. But the Man body's own upper arms
    (FirstPersonParts) then showed as two flat bare slabs in the bottom corners (`pc_10_first_person_before_fix.jpg`).
    Fix: `FirstPersonParts` = lower arms + hands only. After: forearm armour, gauntlet and sword only (`pc_10`).
  - No script errors; server/client ready.
- **Shots** `docs/shots/r15_armor/`: PC `pc_01..10` (front, back, 3/4, helm, pauldron, walking + sheet, jumping, three
  sword swings, Smith, first person) and iPhone 13 landscape `phone_01..07` (front, back, 3/4, helm, walking, jumping,
  swing). Third person: ShotCam bound at RenderPriority.Last+5, AutoRotate off (the camera lock turns the body to face
  the camera look, so with AutoRotate on every shot comes out as the back), walking = `hum:Move` bound at
  RenderPriority.Last (a Heartbeat Move is overwritten by the default controls), poses frozen with AdjustSpeed(0).
- **Findings for Rook (meshes unchanged):**
  - Helm: no hair or face through it, ever. The eye slit reads only in the close-up; at full-body distance on PC and
    phone the visor reads as a plain dark face with no slit (`pc_01`, `phone_01`).
  - Iron colour: violet-black in the open plaza (violet ambient; `pc_01`, `pc_03`, `phone_01`), dark grey-brown iron
    under the lanterns (`pc_06`, `pc_07`). The pale painted plate edges read as thin lilac outlines on every plate at
    full-body distance.
  - Cape (UpperTorso, IB_Cape): rigid, so when the torso pitches forward (swing 2) the five tongues stick straight out
    behind like a board (`pc_08c`).
  - RightUpperArm pauldron: with the sword arm raised (swing 1 wind-up) its lames slide into the back of the helm's
    bevor/neck lames (`pc_08b`).
  - Helm vs gorget: head pitched down (swing 3) sinks the bevor lames into the gorget/breastplate top; the left
    pauldron's top lame touches the helm side (`pc_08d`). Minor.
  - Walking and jumping: no clipping seen on legs, tassets, faulds, sabatons or arms (`pc_06b` sheet, `pc_07`).
  - First person: the vambrace's open elbow end shows the bare forearm's flat cut end as a brown cap (`pc_10`).
- Next: Chandler's OK on Ironbound (or Rook's fixes from the list above), then Wizard and Rogue the same way.

## Session 22x (2026-12-17): the box body under the armour is hidden; Ironbound v2; Wizard built (Rook, run 887 piece 1469)
- Found: the locked Man body's limbs and torso are chamfered BOXES (the thigh is a bevelled 0.76 x 0.83 cuboid; the
  torso section fills its bounding box). Any rounded plate or sleeve fitted to the slices leaves the box corners standing
  out along every limb and down the torso flanks. The first Ironbound export (dd424f9) has it; it hid in the previews
  because the body was rendered near-black. Seen by rendering the body in flat red.
  - Containing the corners would need rings ~1.35x the slice (bulky, thighs crossing), so instead:
- Code: `AvatarConfig.HideUnderHelm` -> `AvatarConfig.HideUnderArmour` (`Parts[<class>]` = the body parts a set replaces;
  "Head" also hides the face and hair). `AvatarService.HideHead` -> `AvatarService.HideBody(character, outfitName)`: hides
  the listed parts while a set is worn, restores anything else it hid. Called from Dress and after Respawn's load.
  Ironbound hides all 15 parts; Wizard all but the hands; Rogue = {} until built.
- Art: every set ships a slim rounded dark under-layer per covered part (`kit/armour_set.under_layer`, one tube per
  torso / arm / leg part, running 0.10 past each joint so neighbours overlap when bending). Hands and feet are the
  gauntlets / boots. The preview renders read the hidden list straight from AvatarConfig.luau (one source).
- New checks: `kit/coverage.py` (renders the hidden body against the set: interior see-through holes, gate 1 %; Ironbound
  0.54 %, Wizard 0.29 %, junction margins only) and `kit/qa.sh <Set> <prefix>` (shared QA; ironbound/qa.sh removed).
- Ironbound v2 export (needs re-uploading): under-layer + hidden body, and Atlas's in-engine findings (22w) fixed:
  iron warmed a touch against the violet ambient, worn edges softer (edge_s 0.5), eye slit 0.14 tall, cape to the hips,
  one short bevor lame ending at the neck pivot. 15 GLBs, 24,536 tris, QA pass 0 errors, coverage 0.58 %.
- Wizard (`art/armor/r15/wizard/`): hood with dark face void and a peak, mantle, robe + bone stole + brass amulet, sash,
  back pouch, hip skirt, tabards, upper + bell sleeves, hand wraps, split skirt (4 thigh + 4 ragged shin panels per leg,
  open inside), boots. 15 GLBs, 16,472 tris, QA pass 0 errors. Held until Chandler OKs Ironbound in engine.
- Gotchas:
  - `paint(median=)` normalises each atlas to that luminance: dark cloth needs ~0.085 (0.13 turned near-black violet into lilac).
  - A lofted hood whose tip rings go back DOWN folds the shell and `recalc_face_normals` flips it (invisible in Roblox).
    Keep ring z monotonic.
  - L/R boots and cuffs meet at the midline (z-fight): `inner=0.8-0.85` on their rings.
- Next: Atlas re-uploads Ironbound v2 + pushes HideBody + shoots it; Chandler's OK; then Wizard in engine; then Rogue.
- Rogue first pass (`art/armor/r15/rogue/`, held, not shown): close hood with cloth mask + dark eye band, jerkin +
  baldric (`garments.strap`: a strap lying on a band's own superellipse) + collar, belt with a dagger across the back,
  hip skirt + coat tails, ONE left pauldron, bracers, thigh flaps, tall strapped boots. 13 GLBs (hands bare), 15,428
  tris, QA pass 0 errors, coverage 0.55 %. `AvatarConfig.HideUnderArmour.Rogue` filled (all but the hands).
  Tuned since: warmer leather + charcoal cloth, eye band ramps in (rounded recess), `hood(void_min=)` keeps a shallow
  mask ring cloth (not void), coverage.py output path made absolute. Still to judge: the hood reads a little helm-like.

## Session 22y (2026-12-17): Ironbound v2 live in DF3 and reshot in-engine (Atlas, run 890), place v104
- **Uploads** (Chandler, all 15 Approved, displayName `DF3 IronboundR15v2 <Part>`, Open Cloud `open_cloud_invoke`):
  ids + new c/s in `art/armor/r15/ironbound/export/roblox_ids.json`; `outfit_data_r15.luau` regenerated
  (`python -I tools/studio_import/outfit_data.py --r15 Ironbound`).
- **Built** `ServerStorage.ClassArmour.Ironbound` with `build_armour_r15.luau`: all 15 theta=180, sizeErr 0.0000,
  posErr 0.0000 (Head, LowerTorso, both UpperArms, both Hands, both Feet) or 0.0001 (UpperTorso, both LowerArms, both
  UpperLegs, both LowerLegs), every piece textured. The v1 set is parked as `ServerStorage.DF3_ParkedPass3.Ironbound_v1`.
- **Scripts** (diffed first: Studio == relay/889, then pushed, Studio == branch): Rook's `AvatarConfig.HideUnderArmour`
  + `AvatarService.HideBody`.
- **Playtest checks** (server evals): Ironbound player 15 pieces / 15 body parts at Transparency 1 / hair 1, no visible
  Decal; Smith the same; -> Wizard 0 pieces, 0 hidden (all restored); -> Ironbound 15/15 again; `Respawn` and a real
  death -> respawn 15/15. Server + client ready, no script errors.
- **Shots** `docs/shots/r15_armor/v2_*` (v1 kept): PC `v2_pc_01..14` (square front/back/3/4, lantern front/back/3/4,
  helm, walking + knee close-up `08b`, jumping, swing 1 front + back `10b`, swing 2, swing 3 + wind-up `12b`, Smith,
  first person) and iPhone 13 landscape `v2_phone_01..14` (same list, one shot per swing). HUD hidden. Helper:
  `tools/studio_import/shotcam_r15.luau` (spots and offsets in its header).
- **Findings for Rook (meshes unchanged):**
  - Box edges / holes: none seen. The hidden body never shows; knees, elbows, hips and neck show only the dark
    under-layer, in the walk, jump and all 3 swings (`v2_pc_08b` close-up of a bent knee).
  - Colour: in the open square the iron reads violet-black (`v2_pc_01..03`); under a lantern it goes pale warm pewter,
    almost silver-beige, lighter than "dark iron" (`v2_pc_04..07`). Worn edges no longer read as lilac outlines in the
    square; under the lantern they still show as thin pale rims.
  - Eye slit: reads under the lantern at full-body distance on PC and phone (`v2_pc_04`, `v2_phone_04`); in the open
    square it is still lost in the dark visor (`v2_pc_01`, `v2_phone_01`).
  - Cape: short and stays on the back in swing 2, no board (`v2_pc_11`). It is a saturated tomato red, the brightest
    thing on the set, especially under the lantern (`v2_pc_05`); in swing 3's twisted wind-up the rigid tongues stand
    off the back a little (`v2_pc_12b`).
  - Pauldron vs helm, swing 1: clear gap front and back (`v2_pc_10`, `v2_pc_10b`). Swing 3 wind-up (head turned ~43°):
    the left pauldron's top lame meets the helm's lower side (`v2_pc_12b`), minor.
  - Helm vs chest, swing 3: the bevor sits on the breastplate rim, nothing sinks in (`v2_pc_12`).
  - Gorget band between helm and breastplate reads pale and blotchy in the helm close-up (`v2_pc_07`).
  - First person: forearm armour, gauntlet and sword only; the open elbow end now shows the dark under-layer cap,
    not bare skin (`v2_pc_14`).
- Next: Chandler's OK on Ironbound v2 (or Rook's tweaks above), then Wizard in engine, then Rogue.

## Session 22z (2026-12-17): Rook reviews Ironbound v2 in-engine (run 887), builds v3 colour pass
- Reviewed Atlas's `v2_*` shots (22y): no holes, no box edges, swings clean. Held back from Chandler because of colour:
  under a lantern the iron went pale silver-beige with camouflage blotches, the cape read tomato red, the gorget blotchy.
- v3 (meshes unchanged, textures only): PLATE one step darker `(0.036,.033,.030)/(0.140,.131,.122)/(0.300,.282,.262)`,
  `median=0.08` (was 0.13), new `paint(mottle=)` knob in `kit/qkit.py` (scales the broad forge blotches on metal; default
  1.0 = unchanged for other sets, Ironbound 0.45), pale edges `(0.43,.405,.365)` at `edge_s 0.35`, cloth deep oxblood.
  15 GLBs, 24,536 tris (same meshes), QA pass 0 errors, coverage 0.58 %.
- Gotcha: `kit/coverage.py` now makes its out prefix absolute (Blender wrote a relative render path somewhere other than
  where `os` looked for it).
- Next: Atlas re-uploads the 4 Ironbound textures / 15 meshes as v3 and reshoots square + lantern; Wizard and Rogue
  uploaded and built in ServerStorage alongside, shot walking / jumping, held for Chandler's OK on Ironbound.

## Session 23a (2026-12-17): Ironbound v3, Wizard, Rogue live in DF3 and shot in-engine (Atlas, run 891), place v105
- **Uploads** (Chandler, 43/43 Approved, Open Cloud `open_cloud_invoke`): Ironbound v3 15 (`DF3 IronboundR15v3 <Part>`),
  Wizard 15, Rogue 13 (no hands). Ids + c/s in `art/armor/r15/{ironbound,wizard,rogue}/export/roblox_ids.json`
  (wizard + rogue new); `outfit_data_r15.luau` regenerated with all three (`outfit_data.py --r15 Ironbound Wizard Rogue`).
- **Built** in `ServerStorage.ClassArmour.{Ironbound,Wizard,Rogue}`: every piece theta=180, sizeErr 0, posErr <= 0.0001,
  all textured. v2 parked as `ServerStorage.DF3_ParkedPass3.Ironbound_v2`.
- **Scripts**: Studio AvatarConfig had `Rogue = {}` (0dc6116); diffed and pushed Rook's Rogue list, Studio == branch.
  AvatarService unchanged. `shotcam_r15.luau`: swings are now per class (`S.SWINGS`, `S.loadSwings(class)`; Wizard
  Bolt/Nova, Rogue 4 stabs), loaded from the character's `Outfit` attribute.
- **Playtest checks** (server evals): Wizard 15 pieces / 13 hidden, hands visible, hair 1; Rogue 13 / 13, hands visible;
  Ironbound 15 / 15; round trip Wizard -> Rogue -> Ironbound -> Wizard -> Ironbound leaves 0 pieces of other classes;
  Smith 15/15; real death -> respawn 15/15. Logs: no script errors (one HTTP 500 warning on an unrelated asset).
  Player restored to Wizard, CameraMode Classic.
- **Shots** `docs/shots/r15_armor/`: PC `v3_pc_01..12`, `wiz_pc_01..10` (+ `06b` hood backlight test), `rog_pc_01..10`;
  iPhone 13 landscape `v3_phone_01..12`, `wiz_phone_01..10`, `rog_phone_01..10` (square front/back/3/4, lantern front/back,
  head close-up, walk, jump, swing (Ironbound all 3, Wizard Nova, Rogue stab 1), first person). HUD hidden.
- Gotchas: `capture_screenshot` "minimized or not rendering" = the display had gone to sleep; a 1px mouse nudge +
  SetForegroundWindow fixed it. Textures stream in late after a class switch: PreloadAsync the MeshParts before shooting.
  `Humanoid.Jump = true` did nothing in a frozen shot rig; `ChangeState(Jumping)` + 0.3 s works.
- **Findings for Rook (meshes unchanged):**
  - Ironbound v3: square = near-black violet, detail lost (`v3_pc_01..03`). Lantern = dark grey-brown iron, far darker
    than v2's silver-beige; mottle calmer but still visible on the breastplate and helm dome close up (`v3_pc_06`).
    Cape still reads saturated scarlet under the lantern, not oxblood (`v3_pc_05`, `v3_phone_05`). Gorget band still
    pale/blotchy (`v3_pc_06`). Brow band saturated orange brass. Eye slit + breath holes read under the lantern, lost in
    the square. Swing 1: cape tongues stand straight out when the body bends (`v3_pc_09`, `v3_phone_09`). Swing 3: left
    pauldron top lame touches the helm's lower side, minor (`v3_pc_11`). Walk/jump: no holes, only the dark under-layer
    at joints. First person: forearm, gauntlet, sword; open elbow end of the forearm tube is the dark cap.
  - Wizard: square = navy/violet-black, glossy. Lantern = plum purple with reddish hem blotches; the cream chest double
    band ("M") is the brightest thing. Front crotch tabard reads like a loincloth (`wiz_pc_04`). Boots/shins plain tan
    tubes. Robe is split per leg into rigid thigh + shin panels; in the walk the forward thigh panel kicks up like a
    plate and shows its open bottom edge, no skin/holes (`wiz_pc_07`). Nova wind-up: raised left sleeve presses into the
    hood side, minor (`wiz_pc_09`). Hood: face is a dark void recessed inside the hidden head volume; a lit plate behind
    the head does NOT show through (`wiz_pc_06b`), so no see-through. Black specks on the hood = texture marks.
  - Rogue: square = very dark, coat brown-rust. Lantern = flat orange-tan coat and boots, all one value. The "hood"
    reads as a grey-green glossy bell helmet with a rectangular slot, like a welding mask, with black specks
    (`rog_pc_06`); the slot is a shallow box with a visible inner edge. Single left pauldron present, 3 lames, sits clear
    of the hood in stance and stab. Coat tails are two short rigid flaps on LowerTorso: they don't follow the thighs in
    the walk, and the black under-layer shows between the tails and behind the waist (`rog_pc_05`, `rog_pc_07`). Thighs
    are bare black under-layer (no thigh armour). Jump: with the left arm raised the pauldron's dark underside shows
    behind the shoulder (`rog_pc_08`). Stab 1: right dagger blade passes through the left pauldron (weapon/anim, not
    mesh). First person: you look straight down the open end of the right bracer, a big dark hollow tube (`rog_pc_10`).
    Hands = default blocky R15 hands (visible by design) read as brown mittens.
- Next: Chandler's OK on Ironbound v3 (demo); Rook reviews Wizard + Rogue from these shots.

## Session 23b (2026-12-17): Rook reviews Atlas's v3 / Wizard / Rogue shots (23a) and repaints (run 887)
- Ironbound v3 in game: dark grey-brown iron under the lanterns, no blotch camouflage. Ready for Chandler's OK. Cape still scarlet
  under a lantern -> CLOTH now wine-black `(0.026,.010,.011)/(0.090,.030,.030)/(0.180,.070,.060)`.
- Root cause of Wizard "plum" and Rogue "orange-tan": `paint(median=)` LIFTS any atlas darker than the median with a gamma
  curve, which also saturates it. Dark sets need a low median: Wizard 0.085 -> 0.05, Rogue 0.10 -> 0.055 (Ironbound 0.08 reads right).
- Wizard: front tabard removed (read as a loincloth; back one kept, `WZ_Tabard2`), bone trim darkened (the cream chest band
  was the brightest thing on the set), pale edges neutral grey. 15 GLBs, 16,224 tris, QA pass 0 errors, coverage 0.29 %.
- Rogue: leather darker and cooler. 13 GLBs, 15,428 tris, QA pass 0 errors, coverage 0.55 %. Still weak: the hood reads as
  a bell helmet (its hem ends flat at the collar like a bucket); needs a draped cowl over the shoulders, next Rogue pass.
- Open from 23a, not fixed yet: Wizard thigh panel shows its open hem in the walk, sleeve into hood in the Nova wind-up;
  Rogue coat tails rigid with under-layer gaps, first-person view into the right bracer end.
- Next: Atlas re-uploads all three (Ironbound textures/cape, Wizard, Rogue) and reshoots lantern front/back per set.

## Session 23c (2026-12-17): armour v4 repaint live in DF3, lantern reshoot (Atlas, run 892), place v106
- **Uploads** (Chandler, 43/43 Approved, Open Cloud `open_cloud_invoke`, displayName `DF3 <Set>R15v4 <Part>`): Ironbound 15,
  Wizard 15, Rogue 13. Ids + new c/s (Wizard LowerTorso changed shape) in each set's `roblox_ids.json`;
  `outfit_data_r15.luau` regenerated (`outfit_data.py --r15 Ironbound Wizard Rogue`).
- **Built** `ServerStorage.ClassArmour.{Ironbound,Wizard,Rogue}` with `build_armour_r15.luau`: every piece theta=180, sizeErr 0,
  worst posErr 0.0001 in each set, all textured. v3 sets parked as `DF3_ParkedPass3.{Ironbound,Wizard,Rogue}_v3`.
  No script changes since 7136ec6, so nothing pushed.
- **Playtest checks** (server evals): Ironbound 15 pieces / 15 hidden; Wizard 15 / 13, hands visible; Rogue 13 / 13, hands visible;
  round trip Ironbound -> Wizard -> Rogue -> Ironbound leaves 0 pieces of other classes; Smith wears 15/15 v4 ids; real death ->
  respawn 15/15 v4, 15 body parts hidden. No script errors.
- Gotcha: right after upload the new texture images logged "No asset content representation found" (still processing); ~5 min
  later PreloadAsync returned Success. Restart the playtest before shooting so no failed fetch is cached.
- **Shots** `docs/shots/r15_armor/v4_{pc,phone}_{ib,wiz,rog}_01..05` (lantern front, lantern back, square front, head close-up
  under the lantern, mid-walk) + `v4_{pc,phone}_ib_06_swing1`. PC + iPhone 13 landscape, HUD hidden.
- **Colour findings for Rook (meshes unchanged):**
  - Ironbound: cape is a step down from v3 (crimson / deep red instead of scarlet-orange, `v4_pc_ib_02` vs `v3_pc_05`) but still
    reads clearly red, the most saturated thing on the set; the texture itself is wine-black (max ~0.18), so the lantern + the
    `DF3_Grade` ColorCorrection (Saturation +0.12, Exposure +0.25) lift it. Iron: dark grey-brown under the lantern, breastplate
    + gorget still pale grey and mottled in close-up (`v4_pc_ib_04`); brow band saturated brass. Square: near-black violet.
  - Wizard: still plum/violet under the lantern, a step darker and less saturated than v3 (`v4_pc_wiz_01` vs `wiz_pc_04`); back
    reads darker maroon-plum. Bone chest bands darker but still the brightest thing. Front tabard gone (no loincloth). Boots still
    orange-tan. Square: navy/blue-black.
  - Rogue: coat darker chestnut than v3's tan but still orange-brown under the lantern, and boots the same tone (`v4_pc_rog_01`
    vs `rog_pc_04`). Hood unchanged: grey-green bell helm with box slot + black specks (`v4_pc_rog_04`). Square: near-black.
  - Clipping (unchanged meshes): Ironbound swing 1 cape tongues stand straight out (`v4_pc_ib_06`); Wizard walk thigh panel kicks
    up showing its open hem (`v4_pc_wiz_05`); Rogue walk shows the glossy black under-layer thighs (`v4_pc_rog_05`).

## Session 23d (2026-12-17): HUD colour pass live; gorget dropped (Atlas, run 884 integration), place v107
- **Rook's HUD pass (relay/885, b9101e0) pushed into DF3.** Studio now matches the branch for all 6 files: UiPackConfig 18538:1093215618, VitalsConfig 2090:1643248579, SettingsConfig 3085:1780222984, UiPack/Core 9288:785874879, PackViews/UpgradesView 10052:850065437, SettingsMenu 3660:1702604987.
- In-game shots are in `docs/shots/hud_run885/ingame_*`. The old files there are Rook's painted previews.
  - `ingame_pc_01_vitals`: health is rust, stamina amber, mana steel blue.
  - `ingame_pc_02_settings`: the value buttons are iron with an ember rim.
  - `ingame_phone_01_hud_strike_skill`: SKILL now reads as dark iron next to the oxblood STRIKE.
  - `ingame_phone_02_settings`
- **Settings descriptions are one size:** measured from TextBounds, all three render at 17 px on PC and 11 px on iPhone 13 landscape. No errors in the playtest.
- **Leftovers for a later UI pass:**
  - The mana numbers are still pink-magenta on the steel bar.
  - The Settings window header is still the kit's silver gear-pattern strip, and its close X is pink.
- **Forge's gorget (forge/ironbound-gorget, a62e77f) is not integrated.** It changes the blocky `Ironbound_UpperTorso_1/2` GLBs. That whole blocky set was rejected and parked in run 887 (`ServerStorage.DF3_ParkedPass3`), and players now wear the R15 `ClassArmour` sets. The art stays on Forge's branch.
- **icon_512 is not retaken:** it shows the parked blocky Ironbound. Retake the icon and thumbnails once Chandler OKs the R15 Ironbound (plan item 23).
- **Earlier this round (run 884, 2-player HANDCHECK done by Atlas):**
  - Party gather, landing together and enemy scaling (1.25x regular, 1.6x boss) passed.
  - On a boss kill, both players got the banner, then Results, gold, and the return home. The Ossuary run passed too.
  - Per-player Music/Sounds/Camera settings applied and persisted after a restart.
  - The tavern ambience crossfade measured about 2.5 s each way, and the crypt bed plays in the Ossuary.
  - Results was up only 2.3 s. It now closes `Results.CloseBeforeReturn` = 0.4 s before the return portal, with `ReturnDelay` set to 10, which gives about 6.9 s.
- **Publishing is not done.** The Open Cloud scopes for the listing text, thumbnails and going public (`universe.place:write`, `universe.thumbnail:write`, `legacy-universe:manage`, `universe-places:write`) aren't granted. The Studio permission request went unanswered, and the universe is still PRIVATE.

### 23e. Playtest video (run 884, for Chandler)
- `docs/video/DF3_playtest_run884.mp4` (88 s, 9 MB): village -> CryptGate portal -> Sunken Crypt fight -> Ghoul Brute boss -> CRYPT CLEARED -> Results -> back at the gate. Ironbound, scripted nearest-enemy walk plus the real Attack InputAction; HP was raised to 600 for the recording.
- Finding: at the stock 156 HP with 0 potions, a solo Ironbound died in the Brute room. Balance TODO for the solo crypt (Brute damage or starter potions).
- Finding: the Results window is still the kit's lime/sky-blue style. Reskin it along with the window art (piece 1482).
- How it was made: the Roblox_Studio `video_capture` caps each clip at about 30 s, so record one clip per beat. ffmpeg (winget Gyan.FFmpeg 9.1) joins the clips and re-encodes them under Relay's 10 MB file cap (two-pass, 760k, 1280 wide). The robloxstudio `capture_video` also needs ffmpeg on PATH or `ROBLOX_STUDIO_FFMPEG`.
