# Dark Fantasy 3 armour on the blocky R15 body (game-ready)

Why this exists: the first in-game armour (the `avatar_fit` layered accessories) was rejected on 2026-12-17. In Studio
the helm was a melted, bulbous blob. Four causes:
- The plates were ray-projected onto the body.
- They were decimated about 6x to fit the 4,000-triangle layered-clothing cap.
- Cages stretched them over the head.
- They were judged on Cycles renders, never in game.

Every player now spawns on the plain blocky R15 body (`AvatarService`), so hard armour doesn't need to be layered
clothing. This folder turns the souls-pass sets (`../souls/`, the quality bar) into **rigid pieces on that body,
with no decimation**.

## Run (Blender 5.3, from this folder)

```
blender -b ../souls/ArmorSouls.blend --factory-startup --python-exit-code 1 -P fit_blocky.py -- fit       # -> ArmorBlocky.blend, fit.json
blender -b ArmorBlocky.blend --factory-startup --python-exit-code 1 -P fit_blocky.py -- render [quick]    # -> renders/<Set>_<view>.png (souls night stage)
blender -b ArmorBlocky.blend --factory-startup --python-exit-code 1 -P bake_export.py -- bake [Set]      # -> export/<Set>/*.glb, textures/, parts.json
blender -b export/<Set>/Baked_<Set>.blend --factory-startup -P bake_export.py -- look <Set>              # -> renders/<Set>_baked_*.png
```

## Method

1. **Fit (`fit_blocky.py`).** The body is built from `../../avatar_fit/reference/r15_blocky_official.json`. Every
   souls piece rides one bone; cloth that spans bones is split per face by its dominant bone. For each bone, the old
   body's surface is the convex hull of the body vertices that bone owns. The new surface is the blocky part box with
   rounded corners, grown just past the box's sharp corners. Each vertex keeps its direction from the part centre
   and its height above the body, so flutes, bevels, rivets, dents and horns all survive. The armour wraps the box
   instead of a round limb.
2. **Bake and export (`bake_export.py`).** The pieces on one body part are packed into game meshes of at most 19,500
   triangles (the MeshPart cap is 20,000). Each mesh gets one UV atlas and a 1024 colour, normal, roughness and metal
   set, baked from its own procedural materials. The scan bump goes into the normal map. Each mesh is exported as a
   GLB in its body part's own space, in Roblox axes.
3. **Studio.** Each GLB becomes a MeshPart with a SurfaceAppearance built from its four maps, welded to the body
   part named in `parts.json` with an identity offset. If a piece comes in facing backwards, the importer turned it
   half a turn (see `tools/studio_import/TAVERN_IMPORT.md`): rotate it 180° about Y.

## Gotchas

- **Old absolute paths in the souls file.** `../souls/ArmorSouls.blend` was saved with absolute texture paths into a
  since-deleted worktree, which also put this PC's user folder in the file. `fit_blocky.py relink` finds every
  texture by name in the repo and stores it relative to the file. The souls file is now fixed.
- **Windows misreads Blender's `//` paths.** `os.path.basename("//textures/x.jpg")` returns `""`, because Windows
  reads the path as a network share. Use `bpy.path.basename`.
- **`save_as_mainfile` can drop file names.** Its relative remap dropped the file names of freshly relinked images.
  Save with `relative_remap=False`, then run `file.make_paths_relative()`, then assert every image resolves.
- **Box corners poke through.** Wrapping to a rounded box with the same half extents leaves the real box's corners
  sticking out, which showed as tan skin on every arm edge. Grow the rounded box by `rho * (1 - 1/sqrt 3)` plus a skin
  gap.
