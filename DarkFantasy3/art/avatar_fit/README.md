# Dark Fantasy 3: fitting armour and clothing to Roblox avatars

Every wearable ships as a Roblox **layered accessory**. A WrapLayer re-fits it to whatever body wears it: any
player's avatar (Rthro, Slender, blocky Classic, custom) and any NPC rig. Everything is built by script in
Blender 5.3, with no hand edits. Ironbound is converted and checked; Voidcrystal and the class sets (Wizard,
Rogue) go through the same three commands.

![Ironbound on three Roblox bodies](renders/Ironbound_on_3_bodies_front.jpg)

## The method

1. **Model on any body.** Our sets were built on the custom 5.8-stud body in `../armor/`, and that stays fine.
2. **Move the outfit onto Roblox's own template body** (`fit_armor.py retarget`):
   - Roblox's clothing cage (1,358 vertices, from `Combined-Template.blend`) is fitted onto our body:
     1. a rough bone-by-bone move;
     2. each cage vertex is projected onto the body area of its own bone;
     3. the cage is relaxed and projected again.
   - Every garment is tied to that cage. Each vertex records its foot point on the 8 nearest cage triangles of
     its own bone or a neighbouring one, plus its offset in each triangle's frame (`cage_deform_by_bone`).
   - The cage is then put back onto the template body, and the garments ride along with it. This is the same
     job a WrapLayer does in game, so the armour lands where Roblox expects it.
   - Skin-tight cloth is snapped to the body at 0.012 studs. Plates are pushed clear to 0.03 studs.
3. **Package each wearable group** (`package.py package`):
   - **Mesh:** the group's pieces are joined into one mesh, decimated to at most 3,950 triangles (the cap is
     4,000), given one fresh UV atlas, and pushed clear of the cage again.
   - **Textures:** a 1024 PBR set is baked from the full-detail pieces: colour (no AO fold, see Gotchas), normal (OpenGL),
     roughness and metalness. These are the files a SurfaceAppearance takes.
   - **Skin:** weights go onto the template R15 armature, at most 4 bones per vertex, normalised.
   - **`<Item>_InnerCage`:** the template cage, untouched (vertex order, count and UVs are what Roblox matches on).
   - **`<Item>_OuterCage`:** the same cage pushed out along its normals just past the garment, at most 0.6 studs.
   - **Attachment:** the template's own `_Att` marker (`BodyFront_Att` for tops, `WaistCenter_Att` for bottoms
     and shoes, `Hat_Att` for helms).
   - **FBX:** Roblox's settings. FBX Unit Scale, textures embedded, no leaf bones. The armature holds the mesh
     and the `_Cages` empty holds the two cages.
4. **Check against Roblox's rules** (`package.py validate`). Each FBX is re-imported and every rule is checked
   (list below).
5. **Preview on other bodies** (`package.py bodies`). Every item is moved cage-to-cage onto Roblox's Rthro, Slender
   and Classic mannequins and rendered.

### Hard armour (helms, pauldrons, plates)

Hard armour is layered too, not welded. That way a pauldron follows a broad Rthro shoulder or a blocky Classic arm.
Plates deform a little with the body, and Roblox's own armour UGC works the same way.

Things that should never deform get a rigid Accessory on an R15 attachment instead: floating shards, the
Voidcrystal halo, and weapons as Tools. That path is next, with Voidcrystal.

## Ironbound → 6 layered accessories (`export/Ironbound/`)

| Item | Roblox type | Layer order | From | Tris | Outer cage max |
|---|---|---|---|---|---|
| IB_Gambeson | Shirt (full under-suit) | 2 | ArmingSuit | 3,871 | 0.08 |
| IB_LegPlate | Pants | 5 | tassets + greaves | 3,870 | 0.22 |
| IB_Cuirass | Jacket | 8 | chest, belt, pauldrons | 3,870 | 0.33 |
| IB_Arms | Sweater | 9 | vambraces + gauntlets | 3,870 | 0.21 |
| IB_Sabatons | Shoes | 10 | both sabatons | 3,870 | 0.46 |
| IB_Helm | Hat | 12 | helm | 3,870 | 0.31 |

That makes 23,221 triangles for the full set, against 139,747 before.

**Check results (`export/Ironbound/validate.json`):**
- Every item passes these:
  - mesh, cages, armature and attachment are present;
  - ≤ 4,000 tris;
  - one UV set, inside 0–1;
  - ≤ 4 bones per vertex;
  - every vertex skinned to R15 bone names;
  - inside 8×8×8 studs;
  - both cages match the template's vertex count and UVs;
  - inner cage untouched;
  - outer cage never inside the inner;
  - 100% of vertices between the cages.
- **IB_Sabatons fails one check:** a toe-crease region sits 0.007 studs inside the foot cage, against a 0.005
  tolerance.
- **IB_Gambeson has 113 open edges** at the neck, wrist and ankle openings. Roblox wants watertight meshes, so
  these need caps.

## Wizard and Rogue → 12 layered accessories (`export/Wizard/`, `export/Rogue/`)

Atlas's class sets (`../classes/ClassSets.blend`, same custom body and `R15` rig) go through the same commands
(`retarget|package|validate|bodies Wizard|Rogue`). `SOURCES` in `fit_armor.py` points each set at its .blend.

| Item | Roblox type | Layer order | From | Outer cage max |
|---|---|---|---|---|
| WZ_Robe | Shirt | 3 | robe + sleeves | 1.25 (flared skirt) |
| WZ_BeltKit | Pants | 6 | belt, buckle, 3 pouches, vials, scroll case, chained grimoire | 0.43 |
| WZ_Mantle | Jacket | 8 | mantle + stole | 0.59 |
| WZ_Gloves | Sweater | 9 | both gloves | 0.17 |
| WZ_Boots | Shoes | 10 | both boots | 0.36 |
| WZ_Hood | Hat | 12 | hood | 0.55 |
| RG_Underlayer | Shirt | 2 | shirt, sleeves, trousers | 0.40 |
| RG_Jerkin | Jacket | 7 | jerkin, belt, thigh pouch | 0.34 |
| RG_Gear | Jacket | 8 | pauldron + lames + rivets, baldric, knives, back dagger | 0.25 |
| RG_Arms | Sweater | 9 | bracers + gloves | 0.16 |
| RG_Boots | Shoes | 10 | both boots | 0.37 |
| RG_Hood | Hat | 12 | hood, cape, face scarf | 0.81 |

Every item is 3,870 tris and passes every `validate` check (0 non-manifold edges). The staff stays out: weapons
become Tools. `RG_Shirt`/sleeves/trousers keep the under-suit gap (`BASE_LAYER`) but aren't snapped, so their folds
survive.

`bake_maps.py` is a local stand-in for the blender-texture-baking skill helper (same `run()` call), so `package`
works on a PC without that skill. Metalness is baked by routing each material's Metallic input into an Emission
shader (Cycles has no metalness bake).

Known issues: the Wizard hood
loses its tall peak on the template head; small parts (fingers, vials, knives) leave noisy patches in the normal
maps.

## Run

```
blender -b --factory-startup --python-exit-code 1 -P fit_armor.py -- retarget Ironbound        # -> work/Ironbound_fit.blend
blender -b work/Ironbound_fit.blend --factory-startup -P fit_armor.py -- render Ironbound [quick]
blender -b work/Ironbound_fit.blend --factory-startup --python-exit-code 1 -P package.py -- package Ironbound
blender -b --factory-startup --python-exit-code 1 -P package.py -- validate Ironbound
blender -b --factory-startup --python-exit-code 1 -P package.py -- bodies Ironbound [quick]
```

- The Roblox templates download into `templates/` on the first run (git-ignored). They come from Creator Hub >
  Layered accessories > Project files, via `prod.docsiteassets.roblox.com`. The `create.roblox.com/docs/assets/`
  links return 404.
- **New set:** add its groups to `GROUPS` in `fit_armor.py` (item name, Roblox type, layer order, source pieces).
  The source is any collection on a skinned R15 body. Atlas's Wizard and Rogue use the same body as Ironbound and
  plug straight in.

## Studio import (done 2026-12-16, place v26)

All 18 items are in `ServerStorage.ClassOutfits.<Ironbound|Wizard|Rogue>` as Accessories. Every asset id is in
`export/roblox_ids.json`. Three dressed R15 mannequins stand next to the spawn (`Workspace.ClassOutfitMannequins`).
How it was done, without the 3D Importer UI:

1. **Mesh:** Open Cloud `POST /assets/v1/assets` with each FBX as `assetType: "Model"`, creator = the place owner.
   `InsertService:LoadAsset(id)` in Edit gives a Model whose MeshPart already has the WrapLayer with inner and outer
   cage ids, a SurfaceAppearance, a Motor6D and the template's attachment on `RootPart` (e.g. `BodyFront`).
2. **Maps:** Studio `upload_image` from a local `http.server` in `export/` (identical all-black metal maps dedupe to
   one id).
3. **Accessory:** MeshPart renamed `Handle` (Motor6D removed, unanchored, massless, no collide), `WrapLayer.Order`
   from `items.json`, SurfaceAppearance Color/Normal/Roughness/Metalness set, and an attachment named
   `BodyFrontAttachment` / `WaistCenterAttachment` / `HatAttachment` at the RootPart attachment's offset.
4. **AccessoryType:** there is no `Shoes` enum (Roblox shoes are LeftShoe/RightShoe), so the one-piece boots are
   `Unknown` with a `ClothingType = "Shoes"` attribute.
5. **Wear:** `Humanoid:AddAccessory(acc:Clone())`. Tested on a blocky R15 player in a playtest and on three
   `CreateHumanoidModelFromDescription` R15 rigs: 6 of 6 attach per class, no layered-clothing errors.

This step uploads meshes and images to Roblox, so it waits for a person's go-ahead.

**Upload from the account that owns the place.** Dark Fantasy 3 (universe 10789125052) belongs to user
10093357044. An image or mesh uploaded by another account won't load in that game without asset permissions, so
the import runs in a Studio signed in as the place's owner (Chandler's PC), not on Preston's PC (user 409532794).

## Gotchas learned here

- **Don't fold a baked AO into the colour.** The low shell sits 0.006–0.03 studs outside the high pieces and the
  plates overlap, so a selected-to-active AO bake comes out near black (0.02–0.12, even with the scene isolated,
  a 0.25-stud AO distance and the low made ray-invisible). The old `0.5 + 0.5*AO` fold halved every colour map:
  the Ironbound cuirass rendered 0.22 against 0.56 for its source under the same light. Without the fold the
  baked colour matches the source (0.61 vs 0.58), and the creases still read, because the source materials
  darken them from the `cavity` attribute. Metal items still render about 20% darker than their source in a white
  studio; that's geometry the 3,950-triangle mesh can't hold, not the maps.

- **Stale transforms.** Objects appended from a library or imported from FBX keep a stale `matrix_world` until
  `view_layer.update()`. Read transforms only after that call.
- **Template cage scale.** Roblox's template keeps the clothing cage at object scale 0.9957. That scale is part
  of the cage, so bake it into the mesh before using it.
- **Face hole.** The template clothing cage has a 28-edge hole at the face. Ray-parity inside tests need the hole
  capped (`closed_bvh`). Use the cage-frame test (`cage_heights`) instead, because once the outer cage is raised
  it folds at the armpits.
- **Surface Deform.** Blender's Surface Deform refused to bind several plates to the cage, so the cage deform is
  our own (`cage_deform`): barycentric foot plus a triangle-frame offset, blended over k triangles.
- **Bone neighbourhoods.** Bind by bone neighbourhood. On an arms-down body the hands hang beside the tassets,
  and an unrestricted bind made the tassets flare into fins.
- **Slender FBX.** The Slender mannequin FBX carries animation keys and shape keys. Both put the parts back at
  render time, so clear them.
- **Mirrored parts.** Mirrored mannequin parts can share one mesh. Copy the mesh data before transforming it.
