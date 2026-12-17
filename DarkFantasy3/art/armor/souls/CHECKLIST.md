# Souls-like armour review: 8-point check (2026-12-16)

The art bible `ART_DIRECTION.md` (relay/699, commit 95b78cc) lives on Chandler's PC, and that branch isn't pushed, so
I couldn't read sections 6 and 8 from here. These 8 points are the armour rules in Atlas's brief, which summarises
section 6 for armour, plus the review items the brief names (palette, light, wear close-ups, Roblox limits). Each one
was checked against the final renders in `renders/`.

| # | Check | Voidcrystal Knight | Ironbound | Evidence |
|---|---|---|---|---|
| 1 | **Layered kit**: gambeson -> mail -> plate -> tabard/surcoat with torn hems -> belts, straps, buckles, pouches, scabbard (+ optional cape) | PASS: quilted gambeson, mail skirt, plate, torn tabard front and back, sword belt with a buckle, 2 pouches, scabbard and sword, 8 limb straps with buckles, heavy cape with clasps | PASS: quilted gambeson, mail skirt, plate, torn tabard front and back, rope belt with a sack pouch, 4 limb straps | `*_turnaround.png`, `Voidcrystal_close_belt_hem.png`, `Ironbound_close_rope_belt.png` |
| 2 | **Worn, never shiny**: dents, edge scratches, rust bleed, mud on greaves, scorched/frayed cloth | PASS: pitted blackened steel scan, bright scratched edges from convexity, rust bleeding down from cavities, mud splashed up the legs, scorch patches and wet grime on the cloth, frayed V-torn hems | PASS: heavier rust and mud, beaten-in helm and breastplate (7 + 6 dents) | `*_wear.png` |
| 3 | **Gothic forms**: fluted plate, pointed couters/poleyns, cusped edges | PASS: fan fluting on the breastplate and pauldrons, axial fluting on the greaves, cuisses, vambraces and helm. Pointed cops, with cusped and ribbed fan wings on the couters and poleyns | PASS (munition grade): broad fluting on the breastplate, plain pointed couters (wing on one side only) | `Voidcrystal_close_knee_mud.png`, `*_side.png` |
| 4 | **Ironbound poor and real**: patched gambeson, dented helm, rope/plain belt, mismatched pieces | n/a | PASS: patches on both arms, a thigh and the tabard. Dented helm. Rope belt. Right pauldron and left greave come from an older, blackened harness | `Ironbound_wear.png` |
| 5 | **Voidcrystal ancient and cursed, not sci-fi**: crystal erupting from cracks, runes carved and dim, halo/shards toned down | PASS: 7 split-plate eruptions (chest, both pauldrons, helm, gauntlet, vambrace, greave) with fissures and scorched metal. Runes are dark grooves that smoulder. Halo, shards and back fan are moved to the hidden `Voidcrystal_RaidBoss` variant. Shoulder crystals cut to 42 % | n/a | `Voidcrystal_wear.png`, `Voidcrystal_front.png` |
| 6 | **Palette**: dark slate/blackened iron, cool moonlight, magenta/violet only as small accents | PASS: iron 0.11-0.15 albedo, glow at 0.12-0.45 emission (visor, runes, fissures, crystal cores). Violet covers well under 5 % of the frame | PASS: no violet at all | `*_front.png` |
| 7 | **Light**: night, cool moonlight + one warm amber practical | PASS: moon sun, rim and fill, one amber lantern, low mist | PASS | all renders |
| 8 | **Roblox limits**: rigged to R15, every MeshPart < 20k tris | PASS: 36 pieces, max 19,300 (chest decimated), all skinned | PASS: 30 pieces, all skinned | `export/parts.json`, `parts_tris.json` |

Open (not part of this check): the materials are procedural over scans and still need a texture bake before the Studio import.
