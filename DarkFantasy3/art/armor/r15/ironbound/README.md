# Ironbound on the locked R15 body (run 887, rebuild of the rejected pass-3 set)

Built from scratch on the Man R15 body Atlas locked (`../reference/`). Nothing of `art/armor/blocky` is reused.

![preview](renders/ironbound_preview.jpg)

## Build

```
blender -b --factory-startup --python-exit-code 1 -P build_ironbound.py -- [fast] [export] [shots]
./qa.sh        # blender-asset-qa, roblox profile: must say "QA pass True" (last run: 0 errors, 4 warnings, all harmless)
```

- **Method:** the RobloxKit plate toolkit (`../kit/qkit.py`, a copy of the kit's Hollow Errant q1 kit). Plates are
  watertight all-quad shells, hard edges only where a plate ends, and the detail is painted per pixel: tones, ray-cast
  AO, pale chipped edges, painted rivets.
- **Fitted to the real body:** every limb and torso band takes its rings from cross-sections of `../reference/parts/<Part>.obj`
  (`qkit.slice_of`) plus a clearance. Plates split at the real joint pivots (neck 5.24, shoulder 4.81, elbow 4.07,
  wrist 3.12, waist 3.25, hip 2.75, knee 1.38, ankle 0.57 in Blender z).
- **Look:**
  - The iron is blackened and matte: a neutral, faintly warm charcoal, never lilac. Trim is aged brass, the cape is
    oxblood, and the belt is dark leather.
  - Metalness is 0 in the GLB material, so the violet night sky cannot tint the steel.
- **Pieces:** bascinet helm (brow band, eye slit with depth, rounded visor beak, breaths, comb, two bevor lames), gorget,
  peascod breastplate with a keel, plackart, waist lame, belt and buckle, two faulds, a five-tongue cape, pauldrons (cap,
  three lames, haute-piece), rerebrace, couter with fan, vambrace, gauntlet (bell cuff, mitten, three hand lames),
  two tassets per thigh, cuisse, poleyn with fan, greave, sabaton (boot and four toe lames).

## Export (`export/`)

- `Ironbound_<Part>.glb`: 15 files, ONE MeshPart per body part, 21,352 tris in all. The biggest is UpperTorso at 3,532,
  far under the 19,500 cap.
  - Each file is in its body part's space, in Roblox axes (+X right, +Y up, -Z forward), with the origin at the part
    centre.
  - The painted 1024 map is embedded.
- `IB_Head.png`, `IB_Torso.png`, `IB_Arms.png`, `IB_Legs.png`: the four atlases, also embedded in the GLBs. The right
  side reuses the left's UVs.
- `parts.json`: per mesh, its part, tris, `c` / `s` (bbox centre and size in part space) and texture. The files were read
  back with `tools/studio_import/glb_bbox.py`, and every c / s matched exactly.

## Into the game (Studio, the account that owns DF3)

1. Upload the 15 GLBs as the DF3 owner (Chandler), the same way as pass 3. `parts.json` has the `part`, `c` and `s` that
   `tools/studio_import/outfit_data.py` and `build_outfits.luau` take. Point them at this folder.
2. Build `ServerStorage.ClassArmour.Ironbound`. Each MeshPart gets:
   - attribute `Part` = the body part;
   - attribute `Offset` = `CFrame.new(c)`, with the same half-turn check as build_outfits;
   - Massless, and no collide, query or touch.
   Material is SmoothPlastic; if a SurfaceAppearance comes in, set its metalness to 0.
3. `AvatarService.Dress` welds them. `AvatarConfig.HideUnderHelm` hides the head, face and hair while the helm is worn,
   because the dynamic head's corners would otherwise stand out of the round helm.
