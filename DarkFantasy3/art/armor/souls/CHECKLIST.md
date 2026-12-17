# Souls-like armour review: ART_DIRECTION section 8 + 7b (2026-12-17)

Checked against the real `DarkFantasy3/docs/ART_DIRECTION.md` on `main` (sections 6, 7b and 8). It replaces the
2026-12-16 checklist, which was rebuilt from Atlas's brief because the bible wasn't reachable then.

**What the real 7b failed in the first pass (370d89e), and what changed.** The Voidcrystal Knight read as neon
violet: a flat violet visor bar, bright rune bands on every limb, seven crystal wounds with saturated violet spikes,
and glowing violet studs. In the close-ups violet covered 8.5 % of the helm shot and 8.2 % of the shoulder shot, over
the ~5 % limit. 7b says magic is "rare and restrained (a faint rune, one crystal), never glowing dots and neon
everywhere". Fixes:
- Seven eruptions are now three: one hero wound on the chest and two small ones on the sword side (right pauldron and
  gauntlet). The helm crown, left pauldron, vambrace and greave eruptions are gone.
- The shoulder crystal fans are cut to stubs (22 % right, 12 % left, was 42 %).
- All glow is one desaturated violet (0.30, 0.15, 0.52) at low strength: crystal 0.14, crack fissures 0.16,
  runes 0.03, and the visor and chest gem 0.025 (dark slots).
- Crystal albedo is smoky near-black and rougher, so it reads old, not gem-bright.
- The lantern was burning white under AgX (emission 14). At 1.1 it reads amber.
- The night reflection fill went up a little, and the Voidcrystal close-ups get a dim cool camera fill, because the
  blackened plate crushed to pure black.

Numbers are from `check_frame.py` (copied from Forge's crypt pass, same thresholds) on the final renders.

## Section 7b: dark fantasy, NOT Halloween

| Line | Voidcrystal | Ironbound |
|---|---|---|
| Colour: cold blue-grey night, violet only faint | PASS: violet 0.03-0.09 % of the full-body frames, 0.02-1.03 % in the close-ups (was up to 8.5 %) | PASS: 0 % violet |
| Moon small and pale | n/a: no sky in the turnaround; the moon is a cool key light | n/a |
| Props grim and lived-in, not spooky | PASS: no skulls or spooky trim; mud, rust, torn cloth | PASS |
| Shapes heavy and believable | PASS: fluted plate, pointed cops. The horned helm is the one fantasy trait | PASS |
| Magic rare and restrained | PASS: one hero crystal on the chest, two small ones, runes barely there | n/a: no magic |
| Test: grim film still, not a Halloween poster | PASS: purple + orange are never the main colours | PASS |

## Section 8 checklist

| # | Check | Voidcrystal Knight | Ironbound | Evidence |
|---|---|---|---|---|
| 1 | Reads gothic at thumbnail size (pointed, vertical, heavy) | PASS: fluted helm with a crest spike, pointed couters and poleyns, long cape | PASS (munition grade): plain pointed bascinet-style helm, broad fluting | `*_turnaround.png` |
| 2 | Five density layers | n/a: this is for shots and scenes. The armour has its own layering (section 6) instead: gambeson, mail, plate, torn tabard, belts and straps, cape | n/a (same: gambeson, mail, plate, tabard, rope belt) | `*_wear.png` |
| 3 | Decay on every surface | PASS: rust bleed, edge scratches, pitting, mud up the legs, scorched and torn cloth | PARTIAL: rust, mud, dents and torn cloth, but the helm dome still reads fairly clean and bright in the close-up | `*_wear.png` |
| 4 | Warm light to walk toward; 60 %+ in shadow; never pure black | PASS: shadow 78-84 % (full body), 77-99 % (close-ups). Black 0.1-0.7 % (full body). The amber lantern is now amber (was white) but small: 0.02 % of the frame. PARTIAL: the chest close-up is 4.75 % pure black in the deep plate recesses | PASS: shadow 77-84 %, black 0.03-0.1 % (full body), 0-4 % (close-ups) | `check_frame.py renders/*.png` |
| 5 | Violet/magenta under ~5 %, teal moss present, moonlight cool | PASS: violet <= 1.03 % in every frame, cool shadows (B - R > 0 in every frame). Teal moss: n/a for armour | PASS: 0 % violet, cool | same |
| 6 | Photoreal materials (scans, varied roughness, AO, no flat colours, no plastic) | PASS: Poly Haven CC0 scans (rusty_metal_04, rust_coarse_01, rough_linen, brown_leather, brown_mud), roughness driven by the scans and wear masks | PARTIAL: the scans are in, but the patched gambeson shows low-poly facets in the arm close-up | `README.md`, `*_wear.png` |
| 7 | It is ours (no copied design from a shipped game) | PASS: built by script from our own base sets; no copied helm or crest | PASS | `souls.py` |
| 8 | Survives Roblox import (tri budget, MeshPart <= 2048 studs, baked maps) | PARTIAL: 36 pieces, max 19,300 tris (< 20k), all R15-skinned, 5.8 studs tall. **Maps not baked yet**: the materials are procedural over scans | PARTIAL: 30 pieces, max 19,152 tris, all skinned; same bake still owed | `export/parts.json` |

## Open

- Texture bake before the Studio import (point 8). The GLBs carry the shapes, the R15 skin and the material slots only.
- Ironbound: the helm dome reads too clean in the close-up, and the gambeson patch shows facets (points 3 and 6).
- Voidcrystal chest close-up: 4.75 % pure black in the deepest recesses.
- The lantern is the only warm light, and it is small. That is right for a model turnaround. In a scene, the scene's
  own practicals cover point 4.
