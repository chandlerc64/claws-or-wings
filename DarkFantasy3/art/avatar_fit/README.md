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
   - **Textures:** a 1024 PBR set is baked from the full-detail pieces: colour (AO folded in), normal (OpenGL),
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

## Into Studio (`studio/`)

1. **Upload as the place owner.** Each `export/<Set>/<Item>.fbx` goes up as an Open Cloud **Model** asset, and its
   `T_<Item>_BC.png` as an **Image** (`studio/upload.sh`, or the Studio Assistant's `open_cloud_invoke`). Roblox's
   FBX import keeps the cages: the Model holds a MeshPart with a **WrapLayer** (cage + reference mesh), a
   SurfaceAppearance (normal, roughness and metal maps from the FBX) and the `_Att` marker.
2. **Build the accessories:** `studio/build_outfits.luau` (Edit mode) turns each Model into
   `ServerStorage.DF3_Outfits/<Class>/<Item>`: an Accessory with a `Handle` MeshPart, `WrapLayer.Order` from the
   table above, the re-levelled colour map, and the body attachment (`BodyFront`/`WaistCenter`/`HatAttachment`).
3. **Wear:** `AvatarService` adds `AvatarConfig.DefaultOutfit` to every character with `Humanoid:AddAccessory`.
   `outfit <class>` (Cmdr, F2) swaps it, and the swap is kept on respawn. `AvatarController` keeps the arms and the
   outfit's `FirstPerson` items drawn in first person (DF3 is LockFirstPerson).

**Asset privacy.** Images and meshes owned by another account come back `Failure` in DF3, and their Model won't
load ("Requester does not have permission for Asset"). Upload with the owner's credentials (Chandler, userId
10093357044), or grant the DF3 universe Use permission. `studio/assets.json` holds the first upload, made from
Preston's account. It works in a private Baseplate and is useless in DF3.

## Colour levels (`roblox_levels.py`): the "baked maps look black" fix

`package.py bake()` runs every colour map through `roblox_levels.levels`. To re-level exported maps, run
`py roblox_levels.py export/<Set>`, always on the original bakes. The fix does three things:

- **Metal:** lifted into a worn-steel albedo of about 0.38-0.70 sRGB. It was baked at about 0.26 with metalness
  0.95, and Roblox renders that black at night.
- **AO:** folded in at 25% instead of 50%.
- **Dark cloth:** lifted toward a 0.2 sRGB floor. Wizard and Rogue cloth baked at 0.08-0.13 sRGB.
- **Too far is cream-white:** metal at 0.51-0.88 sRGB read cream-white under DF3's warm lamps. Those were the
  first levels I tried.
- **Atlas's bake stand-in:** `bake_maps.py` on relay/708 baked base colour with the DIFFUSE COLOR pass, which
  darkens anything with sheen, coat or metal. Use the skill's emission-routed `bake_maps.py` instead; `package.py`
  already imports that one.

## Gotchas learned here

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
