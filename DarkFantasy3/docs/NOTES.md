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

## Session 5 (2026-12-17): class armour for R15 (Wizard, Rogue) + Codex on the dungeon kit
Chandler: "need some armor done for the roblox r15 models as well so players fit into the world probably something like
knight, wizard, ect." Knight = Rook's Ironbound / Voidcrystal (`art/armor/`, Rook's branch). New here: `art/classes/`.
- **Ashen Magus (Wizard)** and **Gravewarden (Rogue)**, built by script on Rook's body + R15 rig (his `armor_lib.py`,
  `body.py`, `studio.py` copied unchanged, so all classes share one skeleton). README there has the layer lists.
- Cloth method: rows down the garment, rays from outside in, a 2D convex hull per row so cloth spans armpits and the
  gap between the legs, then folds / hem tears / thin solidify; arc-length UVs in studs; Poly Haven scans with cavity
  grime, mud from the ground, scorched hems, streaks (`classlib.mat_scan`).
- Gloves have separate fingers (the body's hands are fused mittens and read badly in first person).
- Skirts (robe, jerkin tassets) blend LowerTorso into the upper legs; hard kit is rigid to one bone.
- Gotchas: a back-view camera must sit in front of the stage wall; strong back rims flatten cloth to grey plastic;
  wear masks on thin straps / lamellar rows turn into tiger stripes (keep wear < 0.15 there).
- **Codex** (now a builder) has the first dungeon tile kit: "The Sunken Crypt", `art/dungeon/crypt/` (16-stud grid).
- TODO: cloth -> Layered Clothing (WrapLayer + cages) so it fits any R15 avatar; bake SurfaceAppearance maps; staff and
  knives as Tools; Rogue knuckle plates are mis-oriented; materials still read CG next to the valley renders.

## Session 6 (2026-12-16): class outfits in Studio
- Rook's AO fix merged (the 0.5+0.5*AO fold halved every colour map); Wizard and Rogue re-packaged, all 12 pass
  `validate`, re-rendered on Rthro/Slender/Classic (`art/avatar_fit/renders/Wizard_Rogue_bake_before_after.jpg`).
- All 18 class items (Ironbound, Wizard, Rogue) uploaded as Chandler (place owner) and built as Accessories in
  `ServerStorage.ClassOutfits`; ids in `art/avatar_fit/export/roblox_ids.json`; mannequins at spawn
  (`Workspace.ClassOutfitMannequins`). Method in `art/avatar_fit/README.md` "Studio import". Place saved v26.
- Gotcha: Open Cloud FBX `Model` upload keeps the cages (WrapLayer comes back ready), so no 3D Importer UI is needed.
- Gotcha: this PC's Studio viewport drew no 3D at all this session (UI only, edit and play), so the in-game look is
  still unchecked by eye.
- TODO: a class-pick system that puts the outfit on the player (no code wears them yet); Voidcrystal; sabatons toe
  check; Wizard hood peak.
