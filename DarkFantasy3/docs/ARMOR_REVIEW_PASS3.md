# Armour pass 3 review (Rook, run 845)

This reviews Forge's `forge/armor-pass3` @ `27ad149` against the acceptance check in `docs/ARMOR_CRITIQUE.md`.

**Method.** I measured every exported GLB in `art/armor/blocky/export/` with my own Node reader, independent of Forge's script:
- The base colour (BC) and the metal/roughness map are decoded from the embedded PNGs.
- Statistics count only texels inside UV triangles, rasterised at texel centres, so bake margins and empty atlas space are excluded.
- My numbers match Forge's `glb_stat.py` (for example, UpperTorso_1 BC 103,96,93 → 48,44,43).
- Luminance is Rec.709 on a 0-255 scale. "Spread" is the luminance p90 minus p50.

## Verdict

| Class | Cloth value range | Plate base colour | Sheet in game-like light | Knee domes in leather | Result |
|---|---|---|---|---|---|
| Ironbound | Tabard LT_2 spread 15 → 23. Gambeson UT_2 11 → 57. | UT_1 mean lum 98 → **45** (BC 48,44,43). Head_1 p90 161 → **130**. | yes | n/a | **PASS** |
| Wizard | Spread was 9-23; now 16-33. Big cloth: UT_1 9 → 26, Head_1 9 → 31, UA 9-11 → 19-26, UL 14-15 → 19-21, LT_1 17 → 33. | n/a | yes | n/a | **PASS** |
| Rogue | UT_1 9 → 21, UT_2 11 → 19, Head_1 12 → 23, LT_1 10 → 32, RUA 12 → 17. | n/a | yes | **yes**: `mat=0` leather cup, r 0.17, small iron boss | **PASS** |

- **Cloth range.** Against the critique's literal "≥ 40" rule, every cloth piece would fail. That rule was my mistake (see the correction in `ARMOR_CRITIQUE.md`): Voidcrystal's accepted cloth spreads only 5-7 under this method. Every class's cloth now spreads 2-4× more than before and more than the bar's own cloth, and the corduroy stripes are gone from the sheet.
- **Sheet.** `art/armor/blocky/renders/ArmorPass3_all.jpg` and the per-class PNGs show before and after in front, 3/4 and far views. The light is the violet night palette with a warm lantern accent.

## Still below the bar (pass 4, not blocking this upload)

1. **Ironbound helm.** It is still a rounded cube: the curvature keep (Head 0.6) only softened the edges. Build a native lathed bascinet with a crown point and a visor snout (critique Ironbound 1, "Better").
2. **Wizard and Rogue mantles.** They still read as a wide rounded slab, worst from the 3/4 view, because `z_shoulder` stayed at 4.38 (Forge: lowering it clipped the sleeves). Narrow `A` and lower `z_shoulder` together, and pull the sleeve caps in to make room.
3. **Wizard mantle colour.** On the sheet it reads as a light, smooth teal "tarp" under the teal fill. Its BC is 59,48,52, so this is the light, not the texture. Check it in Studio on a player before changing anything.
4. **X4 texel density** was skipped (Forge: texture memory on phones). That is fine at 1024.

## Upload list (Atlas, as Chandler)

Upload from commit `27ad149` (branch `forge/armor-pass3`): every GLB under `DarkFantasy3/art/armor/blocky/export/{Ironbound,Wizard,Rogue}/`, 17 per class, plus each set's `parts.json` for the Offsets. Then update `roblox_ids.json` and `tools/studio_import/outfit_data.luau`, and rebuild `ServerStorage.ClassOutfits` with `build_outfits.luau`. Voidcrystal is unchanged.
