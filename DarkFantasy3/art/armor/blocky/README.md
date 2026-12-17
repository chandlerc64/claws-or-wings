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

## Hood shadow (Wizard_Head_2, Rogue_Head_2)

In game the Wizard and Rogue hood openings showed the player's Roblox face (the smiley) and pale head skin.
`hood_shadow.py` adds one extra Head mesh per set: a near-black, matte cowl lining that sits just off the skin
inside the hood opening.

```
blender -b --factory-startup --python-exit-code 1 -P hood_shadow.py -- build [Wizard Rogue]   # -> export/<Set>/<Set>_Head_2.glb + parts.json entry
blender -b --factory-startup --python-exit-code 1 -P hood_shadow.py -- preview                # -> renders/HoodShadow_preview.png, renders/hood_shadow_check.json
```

- **Shape from visibility.** The blocky head box (from the reference json) is sampled on its front, sides and
  underside. A cell is covered when a ray from that patch of skin escapes past `<Set>_Head_1` (hood, Rogue mask)
  and `<Set>_UpperTorso_*` (hood drape). Rays leave from 5 points per cell, toward 90 view directions (yaw ±70°,
  pitch -25..36°). Covered cells, plus a 1-cell margin where the hood leaves room, become a thin panel 0.005-0.012
  off the skin, always under 45% of the hood's own gap, so it stays behind the hood. Tris: Wizard 1,050, Rogue 1,032.
- **Look.** Lining albedo is 0.004-0.012 linear (cold violet-brown), darkest deep in the cowl with a slight lift
  toward the lip, soft vertical folds and roughness ~0.95. No glow and no eye glints. 512 BC/N/R/M maps, embedded in the GLB.
- **Check.** `preview` renders the set on the blocky body with the default face, before and after. It counts the
  head-skin pixels in 4 views (skin as pure magenta emission, everything else black). After: 0 in every view for
  both sets (`renders/hood_shadow_check.json`).
- **Studio.** Weld it to Head the same way as `<Set>_Head_1` (bbox centre c = (0, 0, -0.54), so the importer's half
  turn shows up as c.z = +0.54). Faces point outward, so single-sided rendering is fine.

## Pass 3 (2026-12-17): Rook's critique fixes (`docs/ARMOR_CRITIQUE.md`)

What changed:
- **Ironbound** (`souls/souls.py`, `souls/souls_lib.py`, `fit_blocky.py`):
  - Darker iron: tone 0.13, edge 0.42, scratch 0.25.
  - The fit keeps the source curvature for the Head (keep 0.6) and the UpperTorso (keep 0.35), with rounder box
    corners. The helm domes instead of reading as a cube.
  - 8 deeper chest flutes and a new `IB_Plackart` (cusped lower plate, 4 rivets).
  - Pauldrons stand 1.6x further off the arm.
  - Cloth breakup (`mat_cloth(breakup=, hem_lo=)`).
- **Wizard** (`classes/blocky/build_blocky.py`):
  - The hood drape has its own crease-free wool. It rises, is dagged, has folds and drops lower over the arms.
  - Cloth breakup and darker tints. Hood creases are at 0.30 (no corduroy).
  - The bell sleeves are longer, wider and torn under the trim. Leather is darker, and the brass trim is duller.
- **Rogue** (`classes/blocky/build_blocky.py`):
  - The drape is asymmetric and dagged.
  - The knee cops are a leather cup with an iron boss and rivets, replacing the bright discs.
  - The jerkin has an oxblood band and seam welts. The bracers flare at the elbow. Iron is duller.
- **Bake** (`bake_export.py`):
  - The bake does an AO pass against the rest of the set plus the body.
  - It multiplies the AO into BC in linear light (16 samples, 0.15 dist, mix 0.6).

Run order (Ironbound, then the classes, then the hood shadow, which re-adds the Head_2 entries the bake drops from
parts.json):
```
blender -b ArmorSets.blend -P souls/souls.py -- build ; blender -b -P fit_blocky.py -- fit
blender -b ClassesBlocky.blend -P ../../classes/blocky/build_blocky.py -- build      # then `-- check` to ART CHECK PASS
blender -b -P bake_export.py -- bake Ironbound Wizard Rogue
blender -b -P hood_shadow.py -- build Wizard Rogue ; blender -b -P hood_shadow.py -- preview
blender -b -P pass3_preview.py -- <Set> <tag> ; ... -- sheet     # renders/ArmorPass3_<Set>.png, ArmorPass3_all.jpg
python glb_stat.py export/Ironbound export/Wizard export/Rogue --json renders/armor_pass3_stats_after.json
```

## Helm detail (2026-12-17): Ironbound visor slit (`helm_detail.py`)

The Ironbound helm read as a blank block in close shots. `fit_blocky.py fit` now calls `helm_detail.apply()` on
`IB_Helm` after fitting, so a normal `fit` + `bake Ironbound` rebuilds it. What it adds:

- A real eye slit (x ±0.60, z 4.58-4.765) and a breath slot (T, x ±0.075, z 4.42-4.60), cut with bisect +
  face delete (an exact boolean cut nothing on this multi-shell mesh and shifted material slots).
- A matte black `IB_Slit` backer about 0.05 behind the face, plus black reveal walls, so the slit has depth. It has no emission and doesn't glow.
- A riveted brow band (9 rivets) above the slit, a sill strip below it, worn pale rim edges, and a low keel on the crown.
- Asserts: tris stay under `MESH_TRIS` 19500 (so no Head_2 split; now 19003) and the bbox drift stays under 1e-4, so the GLB
  c/s and `outfit_data` fit are unchanged.

Run order: `fit`, then `bake Ironbound`, then `git checkout` every Ironbound GLB except `Ironbound_Head_1.glb` if only the helm
should ship. Preview: `blender -b ... -P helm_preview.py -- <export_dir> <tag>`, then `python helm_preview.py sheet` writes
`renders/IronboundHelm_before_after.png`.

## Chest plate (2026-12-17): lens plackart -> 3 shingled lames (`gorget_detail.py`)

In Roblox the pass-3 plackart (a domed, bent lens plate right under the helm) read as a second face with a
"frowning mouth" (Atlas, run 872). There were two causes:
- The helm's mail aventail hem (in the Head GLB, front at y −0.831, down to z 3.383) crossed the plate as a thin dark
  curve, and the bake printed it into the albedo as a slash under two rivets.
- The plate's bent lower half mirrored the dark ground, and the sky/ground horizon made a jagged dark crescent.

`fit_blocky.py fit` now calls `gorget_detail.apply()` after `helm_detail`. It replaces `IB_Plackart`'s mesh with a
bib of 3 overlapping lames:
- The lames are shingled top-over-bottom and each flares out at its lower edge, so its normal tilts up and it mirrors the sky.
- The bottom lame has a turned lower edge. Rivets sit only at the lame ends, and wear is scaled 0.5.
- The top lame starts behind the aventail hem (z 3.42), so the mail laps over the plate.

Asserts:
- Nothing of the helm crosses the plates below the hem.
- The chest stays at least 0.02 behind the plate front on a dense ray grid. It uses the chest's most-forward envelope,
  because a thin rib pokes through a merely smoothed surface.
- Tris stay within budget.
- The `Ironbound_UpperTorso_2` bbox drift is under 1e-4. The piece is shifted in y so its front equals the old plate's.

Ship `Ironbound_UpperTorso_2.glb` and also `Ironbound_UpperTorso_1.glb`, because its baked AO had the old lens shadow.
Restore the other GLBs with `git checkout`.

Preview: `blender -b ... -P gorget_preview.py -- <export_dir> <tag>`, then `python gorget_preview.py sheet` writes
`renders/IronboundGorget_before_after.png`. It uses `helm_preview.render` with `SKY = True` (violet sky over dark
ground, so the plates mirror what they mirror in Roblox).
