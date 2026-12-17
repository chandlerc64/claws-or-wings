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
