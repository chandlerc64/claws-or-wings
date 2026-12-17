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
