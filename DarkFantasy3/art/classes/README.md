# Class armour sets (Dark Fantasy 3)

Player outfits for the starting classes, on the same realistic R15 body and skeleton as Rook's Knight sets
(Ironbound / Voidcrystal, `art/armor/`). Built from scratch in Blender by script; reproducible.

| Class | Set | Thumbnail trait | Layers |
|---|---|---|---|
| Knight | Ironbound (starter), Voidcrystal (endgame) | helm, crystal growth | Rook, `art/armor/` |
| Wizard | **Ashen Magus** | tall peaked hood + root-caged staff | wool robe (scorched, muddy, torn hem) -> bell sleeves -> hessian mantle -> deep hood (face in shadow) -> oxblood stole -> belt, 3 pouches, vials, scroll case, chained grimoire -> linen-wrapped gloves -> boots; staff (Tool) |
| Rogue | **Gravewarden** | single iron pauldron + hood and mask | linen shirt + wool trousers -> leather lamellar jerkin with 4 tassets -> hood + ragged short cape -> face scarf -> left pauldron (2 lames, brass rivets) -> bracers, leather gloves with iron knuckle plates -> tall folded boots -> belt, baldric with 4 throwing knives, back dagger, thigh pouch |

Palette and wear follow `docs/ART_DIRECTION.md` sections 4-6: worn, never shiny; violet only on the staff crystal and
the grimoire clasp gem.

## Files
- `armor_lib.py`, `body.py`, `studio.py`: Rook's armour helpers, body and R15 rig, copied unchanged so both builds
  share one skeleton (when `art/armor/` lands on main, import from there instead).
- `classlib.py`: cloth helpers (row convex hull drape, arm-length UV grids, hem tears, fold fields, nearest-bone
  skinning restricted to a bone set), scanned PBR material (`mat_scan`: Poly Haven CC0 Diffuse/Rough/Normal/AO +
  cavity grime, edge wear, mud from the ground, scorched hems, streaks).
- `garments.py`: robe/cape drapes, limb tubes (sleeves, trousers, boots, bracers), hood, domes (pauldron), straps,
  belts, gloves with separate fingers.
- `wizard.py`, `rogue.py`: the two sets. `stage.py`: Cycles night stage (wet cobbles, stone wall, torch, moon).
- `build_classes.py`: stages `build | render | fp | pose | lineup | export`.
- Textures: `C:/Users/Chandler/df3_dl/ph` (fetch with `../map/ph_get.py <dir> 2k brown_leather fabric_leather_02
  hessian_230 rough_linen poly_wool_herringbone bark_brown_02 velour_velvet cobblestone_floor_13 castle_wall_slates`).

```
blender -b --factory-startup --python-exit-code 1 -P build_classes.py -- build
blender -b ClassSets.blend --python-exit-code 1 -P build_classes.py -- render [quick] [Wizard|Rogue] [front side back 3q face belt]
blender -b ClassSets.blend --python-exit-code 1 -P build_classes.py -- fp | pose | lineup | export
```

## Rigging
Every piece is skinned to the R15 bones (cloth copies weights from the nearest body vertex of an allowed bone set;
robe skirt and jerkin tassets blend LowerTorso into the upper legs; hard pieces are rigid to one bone). Roblox R15 has
no finger bones, so gloves are rigid to the hand. `renders/*_posetest.png` checks a stride + raised arm + head turn.

## Budgets (tris)
Wizard ~52k across 33 pieces, Rogue ~63k across 30 (see `export/parts.json`); the largest single piece (robe) is
~13k, under Roblox's per-MeshPart limit.

## Next (Roblox side)
1. Cloth as **Layered Clothing** (WrapLayer + inner/outer cages), so the robe, jerkin and cape fit any R15 avatar
   body; hard pieces (pauldron, belt kit, grimoire, knives) as rigid accessories welded to their bone.
2. Bake each piece's procedural wear to 1k-2k SurfaceAppearance maps (colour / normal / roughness / metalness).
3. Staff and knives as Tools with grip attachments.
