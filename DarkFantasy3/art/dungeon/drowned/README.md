# The Drowned Ossuary
Dark Fantasy 3 (place 81079930569057), plan item 9, second half: the room kit for the second dungeon, below the Sunken Crypt.

[Kit sheet](renders/kit_sheet.png) / [Corridor, eye level](renders/corridor.png) / [Boss arena](renders/arena.png) / [Entry stair](renders/descent.png)

## Why this theme

The crypt is a dry burial gallery. One level down, the river came in. The Drowned Ossuary is the charnel store the crypt
emptied into: the bone vaults that flooded, then drained, and were left wet. I picked it over a bone cathedral or an
iron foundry for four reasons:

- **It reads as a step down from the crypt.** It uses the same gothic structure (rib vaults, lancets, clustered shafts),
  but the stone is wetter and darker, the floors are broken by black standing water, and the walls are packed with bone.
  A foundry would read as a different game, and a bone cathedral would be the crypt with more skulls.
- **It is new, not reskinned.** Water is the new material. It shows up as a tide line on every wall, sunk flags with
  puddles, flooded floors, a grated sump, a culvert outfall, a basin round the Saint, and the arena's pool. Bone is
  the new wall finish. The breach shaft and the ruin let the cave in.
- **It keeps the art direction.** Cold violet light, wet blue-grey limestone, and a few warm fires (cressets and
  braziers) to walk toward. There is no orange-on-purple, no glowing dots and no cute skulls. Skulls are muted ivory,
  many are broken, and they sit in rows inside long-bone courses, the way real ossuaries stack them.
- **It has a set-piece boss arena.** The Sanctum is a 48 x 48 hall springing at 20 studs, with four compound piers. It
  has a clear fight floor where the boss and spawn points sit. Behind that, in the north apse, the Drowned Bell has
  fallen from the vault into a kerbed pool, with its snapped chains still hanging from the boss.

## Use with DungeonService (the contract)

This kit matches the crypt kit's contract (`../crypt/README.md`, `kit.json`, `layout.py`), so DungeonService needs only
a second kit entry ([dungeon_config.luau](dungeon_config.luau)). No new generator is needed.

- **Units and axes.** 1 Blender unit is 1 stud, with east +X, north +Y and up +Z. Roblox-local (x, y, z) = Blender
  (x, z, -y).
- **Cells and ports.** A cell is 16 x 16, origin at its SW floor corner. Ports are edge midpoints at floor level. Each
  doorway leaves a clear 12-stud lane (x 2..14) up to the Z 17.4 lancet.
- **Placement.** A placement `[x, y, z, q]` is a translation followed by q positive quarter turns about +Z. In Roblox
  use `CFrame.new(x, z, -y) * CFrame.Angles(0, q*math.pi/2, 0)`. Children compose parent * child.
- **Edges.** Edge pieces are authored on the south edge with the stone facing inward: S (0,0,0,0), E (16,0,0,1),
  N (16,16,0,2), W (0,16,0,3). Corner pieces are authored in the SW corner.
- **Descent.** S high at Z 0, N low at Z -12. It is placed at z = 12, like the crypt's.
- **Same source cells as the crypt.** The proof source repeats the crypt's nine placements cell for cell. That means
  `DungeonConfig.Rooms`, `Arrival` (stair foot, 8 / 1.2 / 1.2), `ClimbOut` (stair top, 8 / 12.1 / 13), `Spawns.At`
  and `Boss.At` (0 / 0 / -20, the centre of the arena fight floor) all carry over unchanged. Only `Source` changes, to
  `Folder = "DrownedOssuary"` with a suggested `Origin` 100 studs under the crypt.
- **Import.** Import every `glb/source/P##<Room>_NN.glb` into the `DrownedOssuary` folder at the source Origin. They
  are already placed: one model per placement, with the maps embedded as SurfaceAppearance. Every mesh, collider and
  light centre lies inside a cell its own room owns, so the cell cut works as it does for SunkenCrypt.
  - Colliders are in [dungeon_colliders.json](dungeon_colliders.json): invisible boxes in Roblox-local coordinates.
    `walk=true` marks floors and treads.
  - Light anchors are in [dungeon_lights.json](dungeon_lights.json): warm fires and cold shafts, with range and
    brightness for Studio.
  - Fire cards are FlameCard (alpha, keep them out of collision). Ember and Flame are Neon.

| Assembly | Ports before rotation | What it is |
|---|---|---|
| Straight | S N | Flags, rib vault, ossuary wall + plain wall; variants add a sluice wall or a flooded floor |
| Moonwell | S N | Flooded floor, the Breach (fallen vault, a rock shaft up to a cold light), a sluice and a ruined wall |
| Turn | E N | Outside walls S and W, a free pier at the inner corner |
| Tee | S E W | North sluice wall with a warm cresset, free piers at the open corners |
| Cross | S E N W | Iron grate over a black-water sump, four free piers |
| Shrine | S | The Drowned Saint: a hooded figure over a sword, in a basin, candle ledges |
| Tomb | S | A chained sarcophagus with a knight's effigy, between two ossuary walls |
| Gate / Portcullis | south boundary | Lancet + iron-strapped Doors / Lancet + Grille (closures, not in the source) |
| Descent | S high, N low | 16 risers of 0.75 under a sloped vault, side walls, two cressets, a Grille behind the top landing |
| Sanctum | S at X=24 | 3 x 3 cells: high walls with a blind arcade, 9 high vaults, 4 piers, 4 braziers, the Bell in its pool |

**Parts (28).**

- Floors: Flags, Flooded, Grate, Pool.
- South-edge walls: Wall, Ossuary, Sluice, Ruin.
- Closures: Lancet (open), Doors, Grille.
- Corners and piers: Inner, Outer (corner returns), Pillar (arena pier).
- Vaults: Vault, Breach.
- Entry stair: Flight, DescentWall, DescentSide.
- Set pieces: Saint, Sarcophagus.
- Arena: HighWall, HighWallLit, HighDoor, HighInner, HighVault, Bell, Brazier.

Each part's triangle split, light anchors and colliders are in [kit.json](kit.json). Part files are
`parts/<Part>.fbx` (geometry only; mesh names are `<Part>_<Material>[_n]`; maps are in
[materials.json](materials.json)).

## Budgets and materials

- Every mesh is under 20,000 triangles; the builder asserts this.
  - The largest part mesh is Ossuary's Bone at 14,250; the largest source mesh is 19,950.
  - The Sanctum source has 178k triangles across 20 meshes in two GLBs, each GLB at most 100k.
- Baked PBR. Color is sRGB. Normal and Roughness are linear.
  - `glb_zero_metal` zeroes metalness on everything except Iron.
- Five kit-owned maps, at 1024 and tileable (`make_textures.py`):
  - **StoneAtlas, Limestone and Mortar** are graded from the town and gothic CC0 scans: cold violet-grey,
    desaturated, wet roughness.
  - **Bone** is procedural: grey-ochre ivory, pitted, stained.
  - **Water** is near-black with gloss 0.05 to 0.11 and a ripple normal.
- Everything else (Iron, Moss, WaxOld, DoorPlanks, Timber, Bark, Soot, the fire set) is shared from the town and gothic
  sets.

## Checks (all run on this commit)

| Check | Result |
|---|---|
| Clean reload (`verify_glbs.py`, re-imports every GLB) | source 14 GLBs and parts 28 GLBs: **0 bbox mismatches**; every material has its maps (Ember and Flame are plain Neon by design) |
| Port pairing (`py layout.py`) | 13 placements, 21 cells, 11 joined seams. The only open port is the stair top. The branch's two spare Cross ports are sealed by Gate and Portcullis |
| Cell ownership (`layout.py`) | 365 mesh, collider and light centres are all inside their own room's cells |
| Lane (`build_drowned.py`) | 12-stud lane through every port, from 0.3 to 7 studs above the floor (the stair is checked slice by slice along the treads, the arena on its entry and fight floor): no solid vertex or collider inside |
| Lighting (`town/check_frame.py`) | corridor, arena and descent all **PASS**: shadow ≥ 55 %, black < 1 %, violet ≥ 8 %, violet shadows, warm practicals present |

The renders are Cycles. A violet area fill and AO-radius ambient stand in for Studio's Ambient. Fire is pushed per shot
so the warm accents survive tone mapping. All of this is render-only: Studio brightness comes from the light anchors.

## Rebuild

```bash
"/c/Program Files/Blender Foundation/Blender 5.2/blender.exe" -b --factory-startup --python-exit-code 1 -P build_drowned.py -- build
bash package.sh          # textures->materials.json, build, FBX->GLB with maps, zero metal, verify_glbs (source + parts)
py make_kit.py           # kit.json, dungeon_colliders.json, dungeon_lights.json
py layout.py             # port pairing + cell ownership + lane result
blender ... -P build_drowned.py -- render    # renders/corridor|arena|descent.png
blender ... -P build_drowned.py -- sheet     # build/kit_sheet_raw.png, then: py label_sheet.py
py ../../town/check_frame.py renders/corridor.png renders/arena.png renders/descent.png
```

`py make_textures.py` regenerates the five kit maps. Only collision, streaming and runtime performance still need a
Studio pass.
