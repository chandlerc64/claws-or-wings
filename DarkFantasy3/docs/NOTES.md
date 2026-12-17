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
