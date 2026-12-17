# Class armour critique (run 840, Rook)

Preston called the class armour "dogshit". This document explains why, measured against the bar: Voidcrystal Knight quality, souls-like, semi-realistic on the blocky R15 body (`ART_DIRECTION.md` section 6, `art/armor/README.md`). Each fix names the Blender source file to change. Issues are ranked by **impact for effort**: the cheapest change that removes the most "cheap" read comes first.

Out of scope: face and skin gaps, which are already handled. Forge's hood shadows (`forge/hood-shadow` 8fe5d86) cover the smiley showing in the hoods, and @claude-code's under-suit covers skin and pants showing between plates.

Evidence:
- Shots: `docs/shots/outfits_run826/1_ironbound_on_player.jpg`, `2_rogue_on_player.jpg`, and `docs/shots/visual_pass_run828/1_mannequins_all_textured.jpg`, `2_wizard_on_player_textured.jpg`. The run 828 shots are on branch `relay/828-...`, not on main.
- Measurements of the shipped GLBs in `art/armor/blocky/export/`. I read the embedded base colour (BC), roughness and metal maps, on a 0-255 scale, over the used texels.

| Set / piece | BC mean rgb | luminance p50 → p90 | Rough mean | Metal mean |
|---|---|---|---|---|
| Ironbound Head | 89,83,80 | 71 → 162 | 135 | 158 |
| Ironbound UpperTorso | 91,83,79 | 92 → 135 | 150 | 170 |
| Ironbound LeftUpperArm | 74,67,61 | — | 156 | 75 |
| Wizard cloth pieces | ~45,35,34 | ~44 → 55-72 | 138-185 | 0 |
| Rogue pieces | 39-85 | → 67-100 | 139-166 | 0-16 |
| Voidcrystal (the bar) | ~49-67 | → 86-144 | 119-155 | 118-169 |

What the numbers say:
- **The cloth sets are nearly one value.** On the Wizard, p50 → p90 spans only 10-25 levels, while Voidcrystal spans 40-80. That narrow range is the "flat colour" read.
- **Ironbound is light, mostly metal and low in contrast.** Under the violet night it reflects the sky, so it reads as pink plaster.

---

## Cross-cutting fixes (do these first: one change, every class)

**X1. Widen the baked value range.** This has the biggest impact for the effort, and it fixes the flat read on all three classes.
- **File:** `art/armor/souls/souls_lib.py` `mat_cloth()`.
  - The `fade` / `blot` ranges (`1.0 - 0.45*stains` … `1.0 + 0.35*stains`) are too gentle at the blocky scale.
  - Add a large-scale value break: noise at scale ~0.6, mapped to ×0.55 … ×1.25.
  - Make the hem grime band 2× taller.
- **File:** `art/armor/blocky/bake_export.py`.
  - Bake an **AO pass** (Cycles `AO`, 16 samples, distance 0.15) and multiply it into BC at 0.6 before the BC image is saved.
  - Today nothing darkens the overlaps, so a mantle on a torso, a belt on a robe or a strap on a bracer reads as one painted surface.
- **Accept:** every cloth piece has p50 → p90 of at least 40 levels (re-run the GLB stat), with dark crevices where pieces overlap.

**X2. Fix the cloth texture scale and pattern.** The Wizard and Rogue hood and mantle cloth reads as large vertical corduroy stripes.
- **Cause:** `hessian_230` at `scale=1.6-2.2` (`build_blocky.py` `wizard()` `robe`, `mantle`, `hood`; `rogue()` `cloak`, `hood`, `trouser`). On a 2-stud torso that is one or two weave repeats per stud, so the weave becomes stripes.
- **Fix:**
  - Use `scale` 6-9 for wool.
  - Swap the `hessian_230` mantle and hood to `rough_linen` (or a felted wool scan).
  - Keep the large-scale variation from X1, so the higher frequency doesn't turn into noise.
- `BL.add_creases(... scale=2.0)` on the hoods stays: the creases are what should read big, not the weave.

**X3. Make Ironbound iron read as dark iron.**
- **File:** `art/armor/souls/souls.py` `ironbound()`.
  - `S_IB_Iron` tone `(0.34,0.34,0.35)` is too light: set it to `(0.13,0.13,0.14)`.
  - `edge_col` 0.55 → 0.42.
  - `rough` `(0.48,0.74)` → `(0.55,0.85)`.
- **File:** `souls_lib.py` `mat_plate()`.
  - Lower the scratch contribution: `MULTIPLY scr 0.55` → 0.25.
  - Raise the grime-in-cavity max from 0.85 to 0.95.
- Metal stays at 1 for the plate. That is correct; with a dark albedo it reflects a dark, tinted environment, which is the Voidcrystal look.
- **Accept:** Ironbound UpperTorso BC mean is at most 60, and Head p90 is at most 130.

**X4. Check texel density before baking.**
- **File:** `bake_export.py` (smart_project at 55°, `island_margin 0.003`, one 1024 atlas per mesh).
  - After `pack_islands`, add an **average texel density per island** report and fail any island below 0.5× the mesh median. That is the smeared blob on the Ironbound left upper arm.
  - Give the UpperTorso and Head meshes `TEX = 2048`; they fill half the screen in the class shot.

---

## Ironbound (worst offender: rebuild the silhouette)

The souls set has real detail: 14 gothic flutes on the chest, dents, couters/poleyns, layered pauldrons and a tabard. `fit_blocky.py` `remap()` throws most of it away. Each vertex is moved onto the R15 box along its ray from the hull centre (`bc + n*(rb + (r-rc)*k)`), so a round bascinet becomes a cube and a curved breastplate becomes a flat slab. Flutes 0.014 deep survive only as thin bright lines, and the edge wear on their ridges makes the white "zigzag stitch".

1. **Cube helm.** This has the highest impact.
   - **Read:** a plain box with one seam and a slit. That is the opposite of the "pointed bascinet" in `ART_DIRECTION` §6.
   - **Fix:** in `fit_blocky.py` `remap()`, add a per-part **curvature keep**: `out = bc + n*lerp(rb, rc*s, keep) + ...`, with `OFFSET_PART`-style `KEEP_PART = {"Head": 0.6, "UpperTorso": 0.35}` and `s` scaling the hull radius to the box.
     - The helm keeps its rounded skull and visor brow but still covers the head box. Clamp it to at least `rb` so nothing sinks in.
   - **Better (more effort):** build the helm natively in `art/classes/blocky/blocky_lib.py`, the way Wizard/Rogue are built:
     - a lathed bascinet on the Head box (`AL.lathe` profile with the crown point ~0.25 stud above the box);
     - a pointed visor snout on two hinge studs;
     - a mail aventail shell (`BL.shell` + `mat_mail`) falling to the shoulders.
2. **Flat chest slab.**
   - **Fix:**
     - With the curvature keep from 1 (UpperTorso 0.35), the breastplate gets its keel back.
     - Also raise `SL.flute(O["IB_Chest"], …, 14, 0.014, …)` to `8, 0.03`: fewer, deeper flutes that survive the box.
     - Add a **plackart**, a second plate over the lower chest with a cusped top edge (`SL.leaf_plate`), so the torso has two layers.
3. **No pauldrons past the box.**
   - **Read:** the arm silhouette is just the UpperArm box with a decal.
   - **Fix:** in `fit_blocky.py`, give `IB_PauldronL/R` their own `OFFSET_PART` entry of 1.6 so they stand off the box.
     - Better: replace them with the Rogue's `lame()`/`pauldron()` construction from `build_blocky.py` in iron: 3-4 lames, a raised haute-piece on the left only (one silhouette trait), and the mismatched rusty `S_IB_IronOdd` on the right.
     - Overhang target: ~0.25 stud past the arm box (the Wizard drape budget is 0.14; plate can go further).
4. **Bright zigzag "stitches" on the chest.** These are the flute ridges taking full `edge_col` wear.
   - **Fix:** X3 (edge 0.42, scratches 0.25). In `ironbound()`, also call `SL.flute(..., fade=0.25)` so the ridges fade before the plate edge.
5. **Smeared arm texture.** This is UV stretch from the remap; see X4.
   - Also re-run `smart_project` *after* `remap()` (already the order in `bake_export.py`). Check that `IB_PauldronL` isn't getting one island stretched over the cube corners; angle 40° gives cleaner islands on boxy pieces.

## Wizard

1. **Slab mantle.** `hood_drape("WZ_HoodDrape", A=2.08, …, z_neck=4.44, rise=0.40, z_shoulder=4.38)`.
   - **Read:** the fall from the neck peak (4.84) to the shoulder roll (4.38) happens over ~1.4 stud, about 18°. NOTES lesson 1 asks for 35-50°, so from the front it reads as a flat board laid across both arms.
   - **Fix:**
     - `z_shoulder` 4.38 → 4.10, `rise` 0.40 → 0.30, so the cloth falls ~0.6 over the shoulder.
     - `A` 2.08 → 1.98, so the overhang hugs the arm.
     - Raise the dag depth on the front hem (`dags(x, -1.5, 1.5, 4, 0.16)` → `0.26`) so the hem breaks the horizontal line.
2. **Stripe cloth and flat value.** Fix with X1 + X2.
   - In `wizard()`: `robe`, `mantle` and `hood` scale 1.6-2.0 → 7, tex `rough_linen` for `mantle`.
   - Darken `robe` toward the hem with `grime=1.3`.
   - Make the mantle a different value from the robe: `mantle` tint `(0.26,0.22,0.17)` vs `robe` `(0.15,0.16,0.185)` already differ, but after the bake they land within 10 levels of each other. Push the mantle to `(0.34,0.28,0.20)`.
3. **Box forearm.**
   - **Read:** the right arm in the player shot is a tan leather box with a cord wrap, the same size as the arm; the bell sleeve doesn't read.
   - **Fix:** in `wizard()` the `WZ_BellSleeve_*` `BL.shell(..., z0=2.42, z1=3.30)` needs a real bell: `grow` to about +0.18 stud at the cuff (v=0) with a torn hem (`BL.tear_profile`), so it overhangs the hand.
     - Make the leather glove darker: `WZ_Leather` tint `(1.45,1.33,1.17)` is lifted; set it to ~1.0.
     - Then the cuff, not the arm box, defines the silhouette.
4. **Bright gold trim lines on the skirt.** `WZ_Trim` is `mat_plate` with `edge_col (0.52,0.42,0.27)`. The thin trims are all edge, so the whole strip takes the edge colour.
   - **Fix:** `edge_col` → `(0.36,0.28,0.17)`, `rough` → `(0.45,0.70)`.
   - Widen `edge_trims w=0.075` → 0.10, so the braid reads as a band, not a pinstripe.

## Rogue

1. **White knee "moons".** The knee cop dome in `rogue()` (`AL.lathe(bm, kc, …, mat=1)`) is `RG_Iron` with `edge_col (0.70,0.68,0.64)`. A smooth dome is all curvature, so the wear mask lights the whole disc.
   - **Fix (one line):** set the dome to `mat=0` (`RG_LeatherOx`) and keep only the boss and rivets as iron. Or drop `RG_Iron` `edge_col` to `(0.40,0.39,0.37)`.
   - Also shrink the dome radius 0.215 → 0.17, so it sits on the knee instead of covering it.
2. **Slab mantle.** `hood_drape("RG_HoodDrape", A=2.07, B=0.83, …)` has the same problem as the Wizard.
   - Apply the same slope fix: lower `z_shoulder` ~0.28 and `A` → 1.97.
   - Since the Rogue already has the left pauldron as its silhouette trait, also shorten the right side's hem, so the drape is asymmetric and the pauldron side stands out.
3. **Flat torso leather.**
   - **Read:** one brown value with a bandolier, low detail. `RG_Leather` tint `(1.30,1.20,1.18)` vs `RG_LeatherStrap` `(2.0,1.80,1.50)`, but the strap pieces are thin, so the torso is one field.
   - **Fix:** add jerkin panels in `rogue()`:
     - two front panels split by a laced seam (reuse the bracer lacing code);
     - a darker yoke band across the chest (`RG_LeatherOx`);
     - 3-4 stitched seam lines (`BL.strap_path` 0.012 wide in `lining`).
   - With the X1 AO pass, the bandolier gets a shadow line.
4. **Box bracers.** `RG_Bracer_*` `BL.shell(..., grow=lambda s, v: 0.03 * v)` grows only 0.03.
   - **Fix:** flare it to the elbow (`0.09 * v ** 1.5`) and add a raised cuff rim at the wrist, so it tapers instead of boxing the forearm.
5. **Stacked leg boxes.** Shaft, cuff, band and greave stack as boxes.
   - **Fix:** taper `RG_BootShaft` (grow +0.06 at the cuff, 0 at the ankle) and fold the cuff over (`BL.shell` with a 0.05 outward roll).
   - Replace the red patch with wraps: 3 `leg_strap()` puttee bands at alternating tilts.

---

## Order for Forge (impact ÷ effort)

1. **X3** (Ironbound iron values) and **Rogue 1** (knee domes): a few numbers, a big read change.
2. **X2** (cloth scale and pattern), **X1** (value range + AO bake): re-bake all three sets.
3. **Wizard 1 / Rogue 2** (mantle slope): one call each in `build_blocky.py`.
4. **Ironbound 1-3** (curvature keep in `fit_blocky.py` + pauldrons + deeper flutes).
5. The rest: Wizard 3-4, Rogue 3-5, X4.

## Acceptance check

- Full-body sheet (`make_sheets.py` / `souls.py render_stage`) under game-like light: violet night with teal bounce (`ART_DIRECTION` 7b). Not a neutral studio.
- GLB stat on the exports:
  - every cloth piece p50 → p90 ≥ 40 levels;
  - Ironbound plate BC mean ≤ 60;
  - no island below 0.5× median texel density.
- Studio shot of each class on a player at the class pick and in the Town.
- Side by side with the Voidcrystal mannequin, the three classes should read as the same world, not as one detailed knight next to three painted boxes.
