# The Sunken Crypt: Studio hand-off

Pass 3 (`655aef7`), exported as the assembled sample layout: Descent stair, 3 Straight galleries, 2 Moonwells,
the Tee, the Shrine with the Saint, and the Sanctum. Ready to upload. No Blender step is left.

## Files

| File | What |
|---|---|
| `sunkencrypt_00..09.glb` | the whole crypt, south (stair) to north (Sanctum), 908k tris across 269 MeshParts |
| `SunkenCrypt_studio.json` | frame, GLB bboxes, entrance, spawn, 80 colliders, 57 lights, 29 doorway/headroom probes |
| `shots/crypt_plan.png`, `shots/crypt_iso.png` | GLBs re-imported, with colliders (red) and probes (green) drawn over them |
| `tools/` | the scripts that made all of this from `SunkenCrypt.blend` (re-runnable headless) |

Every GLB has ≤100k tris (largest 99,794), is ≤8.3 MB, and has no MeshPart over 10k tris. Each mesh is split by material
and named `<Part>_<n>__<Material>`, so every MeshPart gets one SurfaceAppearance. The Ravencrest atlas (Color, Normal,
Roughness + Metalness) is embedded as 1024 JPEG.

## Frame (read this first)

All positions are in the **crypt's Roblox-local frame**: origin = SW floor corner of the first gallery cell, at gallery
floor level. +X east, +Y up, +Z south. Roblox (x, y, z) = Blender (x, z, -y). **Not raw Blender coordinates.**
The crypt runs north, toward -Z. World = `Origin * CFrame.Angles(0, yaw, 0) * localPos`.

- **Entrance:** (8, 12, 16). This is the open top of the stair, 12.3 studs wide. Connect the surface tunnel or hatch
  here, walking toward -Z. `entrance_seal` is an optional collider for when nothing is built there yet.
- **Spawn:** (8, 0, -3), facing -Z. It's on flat floor at the stair foot, looking down the first gallery.
- Floor is at y 0. The stair rises to y 12 at the entrance. The Sanctum vault reaches y 41.2. Bury the origin deep enough
  that the vaults (y 24, and y 48 over the stair) stay under the terrain.

Fit each GLB with `fit_glb.luau` against its `min`/`max` (relative to the origin). Everything in the JSON then lines up.

## Import

1. Upload the 10 GLBs as Models, insert them, and run `fit_glb.luau` on each. Expect err 0.
2. Make every visual MeshPart Anchored, CanCollide off and CollisionFidelity Box. Then set materials by name suffix:
   - `__Flame`: Neon, Transparency 0.3, no shadow (or swap it for a Fire emitter).
   - `__Smoke`: Transparency 0.6, no shadow.
   - `__Taper` and `__Grime`: SurfaceAppearance AlphaMode Transparency, no shadow.
   - `__Coal`: Neon (255, 110, 40).
3. Colliders: each entry is an invisible, anchored, CanCollide Part (`pos` = centre, `size`, `yaw_deg`). They are:
   - 16 floor slabs;
   - the solid side walls of each cell;
   - the jambs and lintel of the Sanctum arch;
   - the piers, cressets, dais and Saint;
   - 20 stair steps (0.6 rise).

   Every port between cells, the arch and the entrance stays open. Roots, rubble, bones, chains, candles and grime cards
   have no collision.
4. Lights: 53 PointLights and 4 SpotLights. They're retuned from the Cycles watts, not copied. Spots need a `direction`
   and `angle_deg`; see `lights_note`. Shadows are on only for the big sources. If the light budget bites, the 16 small
   ring candles can be merged into the 4 big ones.

## Checks run

- **Doorways: 29/29 clear** for a 4×7-stud player (`python tools/door_check.py SunkenCrypt_studio.json`):
  - the entrance;
  - all 7 ports between cells, including Tee → Shrine;
  - the Sanctum arch;
  - the flat floor at the stair foot;
  - 7 studs of headroom over each of the 20 stair treads.
- **Re-import** (`tools/verify_glbs.py`): all 10 GLBs open in a clean Blender. Each bbox matches the JSON to 0.000 stud,
  and every material keeps its 1024 maps. Coal is plain on purpose.
- **Repo safety:** no local paths in any GLB or JSON.
- **Not tested:** walking it in Studio, and the light look in Roblox. Both need the place.
