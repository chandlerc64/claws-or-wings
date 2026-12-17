# Classes on the blocky R15: Wizard and Rogue

Hard-surface outfits built straight on the plain blocky R15 boxes (`art/avatar_fit/reference/r15_blocky_official.json`),
with the souls-pass techniques (`art/armor/souls/souls_lib.py`, scanned PBR in `souls/textures`). There is no layered
clothing cage and no ray projection: every mesh is rigid to ONE body part.

## Files

| File | What |
|---|---|
| `ClassesBlocky.blend` | collections `Wizard`, `Rogue` (the outfits) + `Body` (reference boxes + render-only face, not exported) |
| `build_blocky.py` | re-runnable build: `build`, `render`, `close`, `flat`, `check` stages |
| `blocky_lib.py` | shell / hood / yoke-cape / strap / belt builders on the boxes |
| `make_sheets.py` | turnaround, close-up, flat and vs-Voidcrystal sheets from `renders/` |
| `renders/` | `<Class>_turnaround.png`, `<Class>_wear.png`, `<Class>_flat.png`, `Classes_vs_Voidcrystal.png` + the single views |

## Run

```
blender -b --factory-startup --python-exit-code 1 -P build_blocky.py -- build      # writes ClassesBlocky.blend
blender -b ClassesBlocky.blend --factory-startup -P build_blocky.py -- render [quick] [Wizard|Rogue] [view]
blender -b ClassesBlocky.blend --factory-startup -P build_blocky.py -- close [quick]
blender -b ClassesBlocky.blend --factory-startup -P build_blocky.py -- flat [quick]
ROBLOXKIT_BLENDER_KIT=<kit>/blender/kit blender -b ClassesBlocky.blend --factory-startup -P build_blocky.py -- check [where]
py make_sheets.py
py ../../armor/souls/strip_png_meta.py renders     # before every push: Blender stamps the local path into PNGs
```

## Contract (what the game reads)

- Meshes `WZ_<Piece>` in collection `Wizard`, `RG_<Piece>` in `Rogue`.
- Custom property `part` = the blocky body part the mesh is rigid to (`UpperTorso`, `LeftLowerLeg`, ...). Anything
  that crosses a joint is split (boot = Foot, boot shaft = LowerLeg; sleeve = UpperArm, bell sleeve = LowerArm).
- 10,000 tris max per mesh, no decimation. Rest pose, identity transforms, Principled node trees
  (slot 0 = outer, slot 1 = lining).
- Space: Blender = Roblox (-x, z, y), 1 unit = 1 stud, avatar faces -Y, Z up. The avatar's LEFT is +X.

## Check

`check` runs the contract and then the RobloxKit `art_check` once per body REGION (head, torso, each arm, each leg):
that region's boxes are joined into one host (`Main@Body`) and every piece gets `Part = <Piece>@Body`. After that it
runs a strict garment-vs-garment z-fight pass across the whole outfit. `check where` prints every z-fight spot.

## Rules these outfits rely on

- Inner walls sink `SINK = 0.01` into the box. A limb's body-side (or between-the-legs) wall sits wholly inside the box
  (`inset(part, t)`: outer face 0.045 under the box face), so it never shares a plane with the torso garments, the other
  leg or the box.
- The kit counts two faces closer than 0.02 as a z-fight whichever way they face. Every layer that overlaps another
  keeps both of its faces 0.02 or more from the other layer's faces. Straps lie mid-wall (`strap_path` builds outward
  from its points: the points are the back face).
- The boot upper flares into a lip, and the shaft starts inside the lip (`BOOT_TOP`, `SHAFT_Z0`). The Rogue's jerkin hem
  cinches into the box under the belt. The Rogue's trousers tuck into the boot cuff.
- Cloth grime runs up a fixed `HEM = 0.9` stud band from the hem, not a share of the piece. Short pieces stay clean.
