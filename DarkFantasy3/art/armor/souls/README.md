# Dark Fantasy 3 armour - souls-like pass

Chandler's direction (2026-12-16): "the game should be to the level of a dark souls game, same visual art density, same
dark gothic vibe, with our dark fantasy vibe." This folder reworks both base sets (`../ArmorSets.blend`, built by
`../build_armor.py`) to that bar. It is a pass on top of the base sets, so the base build and the separate photoreal
pass stay untouched. Everything is made by script. There are no generators and no hand edits.

| Set | What changed |
|---|---|
| **Voidcrystal Knight** (endgame) | Blackened, pitted iron with scratched bright edges, rust bleed and mud on the legs. Gothic fan fluting on the breastplate, pauldrons, cuisses, greaves, vambraces and helm. Pointed couters and poleyns with cusped, ribbed fan wings. Crystal erupts from three split-plate wounds: one hero wound on the chest, two small ones on the sword side (right pauldron, gauntlet), each with faint violet fissures and scorched metal around it (ART_DIRECTION 7b: magic is rare and restrained). Runes are carved grooves that only just smoulder, and the visor and chest gem are dark slots. All glow is a desaturated violet (0.30, 0.15, 0.52), never neon. Layers: quilted gambeson, mail skirt, torn aubergine tabard front and back, sword belt with a buckle, two pouches, a scabbard and sword, leg and arm straps, and a heavy scorched cape pinned with two clasps. The shoulder crystal fans are cut to stubs (22 % right, 12 % left), and the belt claws are cut to stubs. |
| **Voidcrystal raid-boss extras** | The halo rings, floating shards and big back crystal fan are moved to the collection `Voidcrystal_RaidBoss`. It is hidden and exported separately as an optional variant. |
| **Ironbound** (starter) | Plain grey munition iron that is rusty, mud-caked and dented. The helm and breastplate are visibly beaten in. Mismatched pieces: the right pauldron and left greave are older, browner and blackened, from another harness. A quilted gambeson with hessian-style patches on both arms and a thigh. A mail skirt, a dirty, torn undyed tabard with a patch, a rope belt with a knot, hanging tails and a sack pouch, and plain couters (only one has a wing). |

## Run (Blender 5.3, from this folder)

```
py fetch_textures.py                                                                        # CC0 Poly Haven scans -> textures/
blender -b ../ArmorSets.blend --factory-startup --python-exit-code 1 -P souls.py -- build   # -> ArmorSouls.blend
blender -b ArmorSouls.blend --factory-startup --python-exit-code 1 -P souls.py -- render    # turnaround -> renders/<Set>_<view>.png
blender -b ArmorSouls.blend --factory-startup --python-exit-code 1 -P souls.py -- close     # wear close-ups -> renders/<Set>_close_*.png
blender -b ArmorSouls.blend --factory-startup --python-exit-code 1 -P souls.py -- export    # export/*.glb + parts.json
py make_sheets.py                                                                           # renders/<Set>_turnaround.png, <Set>_wear.png
```

Add `quick` after the stage for low-res previews (`*_q.png`, git-ignored). Put a set name or view name after it to render only those.

Files:
- `souls_lib.py`: fluting, dents, crack eruptions, island shrink, leaf plates and pointed cops, cloth drape with torn hems, straps and buckles, rope, pouch, scabbard and sword, and the scanned PBR materials (plate, leather, cloth, mail, cursed crystal, carved rune, ember).
- `souls.py`: the per-set recipes, the render and close-up cameras, and the export.
- `souls_stage.py`: the night stage. Wet scanned cobbles, cool moonlight (sun, rim and sky fill), one amber lantern as the practical, low ground mist, and a night HDRI for reflections only.
- `textures/`: Poly Haven CC0 scans: rusty_metal_04/02, rust_coarse_01, rough_linen, hessian_230, brown_leather, brown_mud, cobblestone_floor_04 and the moonlit_golf HDRI.

## Rig and Roblox

- Every new piece is skinned to the R15 armature. Plates, straps, the belt and the clasps are rigid on one bone. The mail skirt and tabards blend from LowerTorso onto each upper leg. The cape blends from UpperTorso to LowerTorso. `export/parts.json` lists the bones for each piece.
- Every piece stays under 19.5k tris, below the 20k MeshPart cap. A piece that goes over is decimated at build time (`build()` logs it).
- The materials are procedural over scanned maps in `rest` space, so they don't swim when posed. They must be baked to texture sets before they go into Studio. The GLB carries geometry, skin and material slots; the bake is the next step for the Studio import.

## Gotchas learned on this pass

- Poly Haven `metal_plate` is diamond tread-plate. It reads as a floor, not armour. For worn plate, use `rusty_metal_04` (dark, streaked) or `rusty_metal_02` (grey, pitted), desaturated.
- AgX turns any emission above about 1 on dark armour into pink-white. Cursed glow has to stay low (crystal 0.14, runes 0.03, cracks 0.16, visor 0.025) and desaturated to read as smouldering; at 0.12-0.45 with saturated violet it still read as neon in a dark scene (7b fail, fixed 2026-12-17). A practical lantern above ~1.5 emission burns to white under AgX and stops reading amber. Glyph albedo has to be dark too, or the runes still read as neon from the base colour alone.
- `--factory-startup` resets the preferences, and the Cycles GPU choice lives there, not in the .blend. Every render stage has to call `souls_stage.use_gpu()`, or the render quietly falls back to CPU (5-10 min per close-up instead of about 1).
- Solidify with *even thickness* blows up on the collapsed rows of a torn hem: one cape vertex landed 83 studs away. Keep `use_even_offset` off for cloth.
- Straps and belts are ray-wrapped onto what is under them. Build them from a BVH of the plates only, or they wrap around the cape and tabards. Put the cape on last.
