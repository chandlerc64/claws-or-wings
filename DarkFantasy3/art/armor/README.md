# Dark Fantasy 3 - character armour

Two armour sets on a realistic R15-sized body. Everything is built by script in Blender 5.3; there are no paid generators and no hand edits.
Renders are photoreal Cycles stills on a moonlit cobblestone street (pass 2, 2026-12-17).

| Set | Pieces | Tris (set, body excluded) | Look |
|---|---|---|---|
| **Voidcrystal Knight** (endgame) | 22 | 230,573 | Dark slate plate with worn edges and engraved violet runes. Horned helm with a magenta T-visor and a diamond chest gem. Crystal spikes fan up and out from the back and shoulders, crystal claws hang off the fauld, plus a double runic halo and floating shards. Matches Chandler's reference (`reference/voidcrystal_reference.png`). |
| **Ironbound** (starter) | 16 | 139,747 | Plain worn iron plate with light rust. Closed bascinet with a mail aventail, over a quilted gambeson, leather and trousers. |

Body base: 19,000 tris, 5.8 studs tall (1 Blender unit = 1 stud).

The R15 armature has 16 bones: HumanoidRootPart, Lower/UpperTorso, Head, and Upper/Lower arm, hand, upper/lower leg and foot on each side.

## Pieces and the bone each rides

Every armour piece is rigid-skinned (weight 1.0) to one R15 bone. `ArmingSuit` and `Body` have smooth weights.

- **Helm, HaloA, HaloB** → Head
- **Chest, BackCrystals, Shards** → UpperTorso
- **Belt** → LowerTorso
- **PauldronL/R** → Left/RightUpperArm
- **VambraceL/R** → Left/RightLowerArm
- **GauntletL/R** → Left/RightHand
- **TassetL/R, CuisseL/R** → Left/RightUpperLeg
- **GreaveL/R** → Left/RightLowerLeg
- **SabatonL/R** → Left/RightFoot

Pieces are prefixed `VC_` and `IB_`. Every mesh is under 19.5k tris, below Roblox's 20k MeshPart cap; `fit_budget` in `sets.py` decimates any piece over that. Full per-piece numbers, materials and bounding boxes are in `export/parts.json`.

## Photoreal pass (pass 2)

- **Scanned textures** (Poly Haven, CC0, 1k copies in `textures/scan/`):
  - `rusty_metal_02`: pitting height, roughness breakup and real rust colour for the plate;
  - `brown_leather`: grain height, roughness and tone for every leather part;
  - `cobblestone_floor_04`: the ground;
  - `moonlit_golf` night HDRI: reflections and the treeline background.
- **Metal** (`mat_metal`):
  - base and edge are true metal reflectance, never dark (the night makes it dark);
  - roughness comes from the scan, re-levelled �0.12, so it is never flat;
  - polished worn edges and fine scratches;
  - grime in the crevices;
  - rust only where the crevices and the scan agree;
  - Voidcrystal plate is brushed and anisotropic.
- **Runes** are engraved: they are recessed in a bump while still emitting.
- **Crystals** have refractive flat-shaded facets around a violet absorbing volume. Cloudy inclusions in the volume carry the inner glow.
- **Ironbound gauntlets** are articulated plate over a leather glove:
  - flared cuff and hand plate;
  - ridged knuckle plate;
  - three overlapping lames per finger and two on the thumb, with fingertip caps;
  - rivets and a strapped wrist with an iron buckle.
  Both sets now share one builder, `plate_gauntlet()` in `sets.py`.
- **Stage:**
  - displaced wet cobbles near the figure; the tiling is broken by a macro tone and a rotated second sample;
  - a violet moon key, a warm torch rim and a faint violet back rim;
  - AgX Medium High Contrast and bloom.
  Each 900x1350 frame takes about 2 min on an RTX 4070 (192 samples, OptiX denoise).

## Run

```
blender -b --factory-startup --python-exit-code 1 -P build_armor.py -- build              # -> ArmorSets.blend
blender -b ArmorSets.blend --factory-startup -P build_armor.py -- render [quick] [Set] [view]   # turnaround -> renders/
blender -b ArmorSets.blend --factory-startup -P build_armor.py -- fp                       # first-person gauntlets
blender -b ArmorSets.blend --factory-startup -P build_armor.py -- pose                     # rig deformation test
blender -b ArmorSets.blend --factory-startup -P build_armor.py -- export                   # export/*.fbx, *.glb, parts.json
py make_sheets.py                                                                          # renders/<Set>_turnaround.png
```

Files:
- `armor_lib.py`: the shell primitive (raycast-wrapped plate), ornaments, worn PBR materials and rig helpers.
- `body.py`: the metaball body, R15 rig and skin weights.
- `sets.py`: both sets and the export.
- `studio.py`: the night stage under violet moonlight.

## Studio import

Use `export/Voidcrystal_Knight.glb` (or `.fbx`) and `export/Ironbound.glb`. Each holds the R15 armature, the body, the arming suit and every piece.

- The kit's notes say GLB imports skinned meshes more reliably than FBX in Roblox.
- Import through the 3D Importer as a rig. Bone names already match R15.
- The emissive parts (crystal, glow and rune materials) are separate materials, so they can be set to Neon or given a SurfaceAppearance emissive mask.

## Notes and gotchas (Blender 5.3, learned on this build)

- **Compositor bloom.** Use `scene.compositing_node_group`, and create the group's interface socket *before* the output node, or nothing links. Glare type is now an input: `glare.inputs["Type"].default_value = "Bloom"`.
- **Studio backdrop.** The camera must sit inside the backdrop cylinder (radius 32 here), or the render comes out black.
- **Shell raycasts.** A ray that slips past a thin limb hits a far body part (the sabaton finds the thigh, the pauldron finds the other shoulder), which leaves long stray panels. Reject hits further than `median * 1.8 + 0.1` and fill them from their neighbours (`Shell(outlier=...)`).
- **Rune strip UVs** are in glyph units, so the material scales U by 1/glyphs. Without that, the glyphs squash into white bars.
- **Light calibration.** Calibrate the lights on the skin, not the metal. A dark metal looks fine under twice too much light while every diffuse material washes out. Saturated magenta rims turn cloth pink from behind, so keep the rims violet-white.
- **Leather wear.** Thin leather straps read as all edge to a convexity `wear` attribute, so keep leather edge wear light.
- **Smooth-shaded crystals.** `bm_object(smooth=True)` turns crystals into purple plastic. `make()` flat-shades every crystal face.
- **Volume render cost.** A refractive crystal fan with a volume inside costs about 13 min a frame with 12 transmission bounces and OIDN. With 8 bounces, volume step rate 3, adaptive 0.03 and the OptiX denoiser it costs about 2 min.
- **Mix node fac = 1.0** returns input B. A leftover `mixc(1.0, x, white)` silently turned the whole ground white.
- **Night calibration.** With the HDRI at strength 0.7 for lighting (0.45 to the camera) and exposure -0.6, the scene reads as night. Strength 1.6 looked like day.
