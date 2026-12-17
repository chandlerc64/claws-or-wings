# Blender kit -> Roblox Studio (Dark Fantasy 3)

The route every finished Blender kit takes into the place. It was proved on the Sunken Crypt corridor on 2026-12-17
(`Workspace.DF3_ImportTest.Crypt_Straight`): the geometry, the atlas textures, the scale (16-stud floor, 24-stud
walls), anchoring and the pivot all checked out in Studio.

1. **Bundle** the per-piece FBX exports into one FBX per assembly or category. That makes one Open Cloud upload
   instead of one per piece:
   `blender -b --factory-startup --python-exit-code 1 -P bundle_fbx.py -- out/<Name>.fbx <piece1.fbx> <piece2.fbx> ...`
   - Every mesh stays its own MeshPart, named `<piece>__<material>`. The bundler fails if a mesh is over 10k tris.
   - It also writes `out/<Name>.json` with the true size of the largest mesh, which step 4 uses to fix the scale.
   - `out/` is build output: don't commit it.
2. **Upload the textures once per kit:** colour, normal and roughness, resized to 1024 (the most a SurfaceAppearance
   uses). Upload each as `assetType: "Image"` through Open Cloud, and skip any map that is almost flat (moderation
   rejects those).
3. **Upload the bundle** as `assetType: "Model"`, then poll the operation until it's `Approved`. Then use
   `insert_asset` into the right folder.
4. **Fix it up** with `apply_import.luau`. Fill in the model, the manifest ref, the image ids and the pivot, then run
   it with execute_luau in Edit. It:
   - unlinks the package;
   - rescales;
   - puts the SurfaceAppearance on each part by its material suffix;
   - anchors everything;
   - moves the model to its pivot.
5. **Look at it:** take a `screen_capture` inside the piece, and check against the Blender render.

Gotchas:
- **The FBX importer rescales bundles by an arbitrary factor.** The crypt wall arrived 2048 studs tall: it was
  clamped to the 2048 limit and the whole bundle was scaled with it. Never trust the imported size. Always rescale
  from the manifest.
- **Uploads are permanent assets on Chandler's account.** Only upload kits that have been signed off, and reuse the
  ids below.
- Candle and brazier lights (`lights` in the crypt's `kit.json`) aren't placed yet. They become PointLights in the
  full kit import.

## Uploaded assets

| What | Asset id |
|---|---|
| Crypt atlas Color (1024) | 83005520640780 |
| Crypt atlas Normal (1024) | 74635744164924 |
| Crypt atlas Roughness (1024) | 130761599563710 |
| Crypt Straight corridor (second-pass geometry, test) | 117510475450840 |
| Valley v2 terrain_00..08 (71 chunks) | 82045871359043, 79919721338884, 106765292224336, 128496024603280, 93891141237406, 93826135799050, 74137453765561, 91764876079573, 110895075246122 |
| Ravencrest castle + crag | 140258170414788 |
| Cliff hamlet | 84760333928151 |
| Hamlet cliff scan templates (3) | 73008793998809 |
| Lane lantern | 86612939189699 |
| Sky v2 Ft/Bk/Lf/Rt/Up/Dn | 114463234747307, 99695800838137, 78000658771207, 112092118795957, 92010502586473, 121162385367480 |

## GLB route (the valley: `art/map/bake_export.py terrain` + `art/map/export_props.py`)

1. Bake/export in Blender (headless); each writes GLBs + a manifest with every GLB's true Roblox bbox.
2. Upload each GLB as a Model (textures ride inside as SurfaceAppearances; no separate image uploads).
3. Insert, then `fit_glb.luau` against the manifest bbox. It snaps the importer's random yaw back to the Ry(pi)
   frame, rescales and centres. `err` should read 0.
4. Instanced props: fit the template so the Blender origin sits at world (0,0,0), then clone per placement with
   rotation `Ry(ez) * Rz(-ey) * Rx(ex)` (Blender Euler XYZ in Roblox axes) and scale `(sx, sz, sy)`.
   Checked: a lantern flame lands on its Blender light to 0.01 stud.
5. Big placement lists (3,182 pines): write a `.rbxmx` ModuleScript and load it with robloxstudio `import_rbxm`
   instead of pasting data through execute_luau.

## Town buildings (Forge's `<Name>_studio.json` packages: GLBs + colliders + lights + doors + placement)

1. `glb_zero_metal.py` on every GLB, upload each as a Model, record the ids in `village_assets.json`.
2. `python village_data.py <forge art/town> village_assets.json <out>/VillageImportData.luau`
3. `push_rbxm.py` the three modules (`village_import`, `fit_glb`, `VillageImportData`) into `ServerStorage._Import`,
   then in Edit: `local VI = require(game.ServerStorage._Import.village_import); VI.build(VI.data("Smithy"), workspace.Town)`.
   It loads with `InsertService:LoadAsset`, fits, places, and adds Colliders / Lights / SwingDoors. Delete `_Import` after.
4. A misplaced prop inside a merged-by-material GLB: `glb_move_pieces.py` moves whole loose pieces inside boxes (no
   Blender needed); put the same boxes in `village_assets.json` "fix" so colliders and lights follow.
5. Before a play: no SurfaceAppearance may carry an `rbxassetid://` below 100000 (see NOTES session 13).
6. Anything that goes BELOW the valley floor (the DungeonGate stairwell): the floor is heightmap MeshParts, not voxels.
   `python glb_carve_tile.py <terrain_NN.glb> <TH_i_j> <out.glb> xmin xmax zmin zmax y` sinks the grid verts in the
   box; upload, `fit_glb` to the printed bbox, clone the old tile's SurfaceAppearance onto it, park the old tile.
