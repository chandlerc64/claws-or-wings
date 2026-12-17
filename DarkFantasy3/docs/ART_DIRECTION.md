# Dark Fantasy 3: art direction (v2, 2026-12-17): souls-like gothic dark fantasy

Chandler, 2026-12-17: "the game should be to the level of a dark souls game same visual art density same dark gothic
vibe with our dark fantasy vibe ... make sure our models and world match this direction."

This document overrides the "storybook-gothic" wording in `WORLD.md` section 1. Everything else in WORLD.md (layout,
scale, places) still stands. It sits on top of the photoreal rules (`RobloxKit/.../references/realism.md`) and the
mood pass (`art/map/mood.py`): **realism lives in the materials, the dark fantasy lives in palette, light and silhouette,
and the souls-like feel lives in density, decay and weight.**

We take the *qualities* of the souls-like genre (dense, ruined, heavy gothic stone, melancholy, hand-placed detail).
We never copy a specific game's characters, places, armour designs, logos or music. Every model is our own.

## 1. Identity rule (settles arguments)

> **A beautiful world that ended long ago, and is still dying.**
> Every surface tells you something happened here: centuries of weather, a war, a plague, a curse.

Design tests:
- **Ambiguous detail level? Add history, not ornament.** A cracked step, a wax-drowned candle, a sword left in a grave
  beats a new decorative trim.
- **Ambiguous brightness? Darker, with one warm light to walk toward.** The player should always see the next lantern,
  bonfire-style brazier or lit window.
- **Ambiguous shape? Taller, narrower, pointed.** Gothic verticals everywhere; nothing round and friendly unless it is
  organic (roots, fungus) or ruined.

## 2. What "souls-like art density" means in numbers

Density is layering, not scattering. Every screen at eye level has all five layers:

| Layer | What | Target per 30 x 30 stud patch of a "dressed" area |
|---|---|---|
| 1. Structure | walls, arches, stairs, towers, cliff | always 2+ heights in frame (ground + upper walkway/ruin/tower) |
| 2. Break-up | buttresses, pillars, broken wall ends, alcoves, ledges | a silhouette change every 6-10 studs along any wall |
| 3. Dressing | statues, graves, crates, barrels, carts, banners, chains, cages, braziers | 8-15 hand-placed pieces, clustered in 2-3 groups |
| 4. Clutter | rubble, bones, candles, broken pottery, leaves, scattered stones, weapons | 30-60 small pieces hugging wall bases and corners |
| 5. Decay | moss, ivy, roots, cobwebs, grime streaks, wax drips, rust bleed, cracks | on every surface: no clean wall, no clean floor edge |

Rules:
- **Clutter hugs edges.** Floors stay readable and walkable in the middle; the density lives at wall bases, corners,
  stairs and under arches.
- **Clusters tell a story.** Three candles + a kneeling statue + a rotted prayer cushion = a shrine. A broken cart +
  scattered crates + a dead horse skeleton = an ambush. Never single props spread evenly.
- **No flat 1-stud surfaces anywhere visible.** Every wall has bevels, chips, mortar depth, a plinth and a cornice.
- **Exploration areas are dense; the hub is lived-in dense** (same layers, but the decay is lighter and the clutter is
  in use: tankards, sacks, hay, laundry, lit candles).

## 3. Architecture language (gothic, heavy, ruined)

- **Shapes:** pointed (lancet) arches, flying and stepped buttresses, ribbed vaults, tall narrow windows with stone
  tracery and leaded glass, crocketed pinnacles, spires, crenellations, gargoyles and grotesques at roof corners,
  heavy plinths and moulded string courses.
- **Weight:** walls 3-5 studs thick, deep window reveals, oversized doors (12-20 studs) with iron straps and studs.
  Things feel built for giants and abandoned by them.
- **Ruin:** at least a third of structures outside the hub are partly collapsed: missing roof spans showing rafters
  or vault ribs, fallen masonry on the floor below the gap, roots splitting stone.
- **Hub (Hollowmere):** same gothic grammar but intact and inhabited: half-timber upper floors over heavy stone ground
  floors, slate roofs (dark, mossy), lit windows. The storybook mushroom-cap towers become gothic witch-hat spires.
- **Ravencrest and the dungeons:** full cathedral-fortress gothic, black stone, needle spires, blood-moon backlight.

## 4. Materials and wear (photoreal, from scans)

- Scanned PBR only (Poly Haven CC0 or our own bakes). Roughness is never flat; AO is multiplied in.
- **Stone:** dark grey-blue limestone and basalt, not warm sandstone. Wet darkening at the base (0-2 studs), grime
  streaks running down from every ledge and window sill, teal moss in joints on shaded faces, lichen on tops.
- **Metal:** blackened iron with rust bleeding onto the stone under it; brass only on precious things, always tarnished.
- **Wood:** grey, split, weathered; dark oiled wood indoors.
- **Cloth:** heavy, faded, frayed hems, holes; banners hang torn.
- **Wax:** candle clusters with long drips and wax pools on every ledge they sit on.

## 5. Palette and light (keep our dark fantasy identity)

| Role | Colour | Rule |
|---|---|---|
| Night sky / shadow | #120A2E -> #3B1A6B | Never pure black: the darkest values still read violet-blue |
| Moonlight key | #9EC2FF (cool teal-blue) | The main light outdoors; hard shadows, long |
| Safety / warmth | #FFB347 amber, 2700K | Lanterns, candles, braziers, windows: the player walks toward warm light |
| Decay / life | #2F8F6A teal moss | Moss, lichen, ivy on cool stone |
| Magic / curse | #B04CFF violet, #FF3FB4 magenta | Rare accents only: runes, crystals, curses. Never more than ~5% of a frame |
| Danger | blood moon #A3201C | Ravencrest and the hardest dungeons only |

Light rules:
- Contrast is high: 60-70% of a frame sits in deep shadow; light pools are small and motivated.
- Volumetric fog/mist in every exterior; shafts through broken roofs and windows in interiors.
- One warm practical per room interior at minimum; ruins lit only by moon + one brazier/candle cluster.

## 6. Shape language for characters and armour

- **Realistic proportions** (5.8-stud body), heavy layered kit: gambeson/padding -> mail -> plate -> surcoat/tabard ->
  belts, straps, pouches, scabbards. Silhouettes read at thumbnail size by one trait each (helm crest, cape, horns,
  crystal growth).
- **Worn, not shiny:** dents, scratches on every edge, rust bleed, mud on the greaves, frayed cloth, scorched hems.
- **Gothic fluting** on plate (ridged, pointed couters and poleyns, cusped edges).
- **Magic tiers grow out of the armour**, not float around it: endgame crystal erupts from cracks in the plate like
  a curse; runes are carved and glowing dimly in the grooves. Floating halos/shards only for raid-boss-level items.
- Starter gear looks poor and real (patched gambeson, dented kettle helm, rope belt); endgame looks ancient and
  terrible, never clean or sci-fi.

## 7. References (what to take, what to avoid)

- **Souls-like genre** (Dark Souls / Elden Ring / Bloodborne as a *genre*): take density layering, ruin, scale of
  gothic architecture, melancholy, hand-placed storytelling clutter. Avoid: any recognisable location, enemy,
  armour, bonfire design or UI from those games.
- **Real gothic architecture** (Codex boards in `docs/references/`): cathedrals, abbey ruins, ossuaries, old
  cemeteries, castle gatehouses. Take: proportions, tracery, buttress rhythm, real weathering.
- **Chandler's original references** (violet night, big moon, mossy stone cottages, glowing flowers, black spired
  castle under a blood moon): take palette and the fantasy silhouettes.
- **Real museum armour** (worn medieval harness): take layering, straps, wear.

## 7b. Dark fantasy, NOT Halloween (Chandler, 2026-12-17)

"it feels too much like a halloween game its a fine line between halloween and dark fantasy." The line:
- **Colour:** the night is cold blue-grey (#1A2230 -> #2C3A4E), with violet only as a faint tint in the sky. Never
  purple + orange together as the scene's main colours. Warm light is a few dim candle/lantern pools, not orange everywhere.
- **Moon:** small and pale, not a giant glowing disc. A blood moon is dark wine red and rare (Ravencrest only).
- **Props:** grim and lived-in, not spooky decorations. No pumpkins, no cartoon skulls, no bone piles in the open,
  no cobweb curtains, no neon-green moss, no graveyard on every corner. Bones and graves only where the story puts
  them (crypts, ossuaries, a real graveyard).
- **Shapes:** heavy, believable gothic masonry and real mountains, not witch hats, spiky cartoon spires or glowing
  mushroom caps.
- **Magic:** rare and restrained (a faint rune, one crystal), never glowing dots and neon everywhere.
- **Test:** would it fit a grim medieval film still? If it would fit a Halloween poster, pull it back.

## 8. Review checklist (every model, every shot, before it is shown)

1. Does it read as *gothic* at thumbnail size (pointed, vertical, heavy)?
2. All five density layers present in the shot (section 2)? Clutter on edges, floor readable?
3. Decay on every surface: no clean wall, edge or floor?
4. Is there a warm light to walk toward and 60%+ of the frame in shadow, never pure black?
5. Violet/magenta under ~5% of the frame, teal moss present, moonlight cool?
6. Photoreal materials: scanned textures, varied roughness, AO, no flat colours, no plastic?
7. Is it ours (no copied design from any shipped game)?
8. For Roblox: does it survive import (tri budget, MeshPart <= 2048 studs, baked maps) — see `docs/NOTES.md` gotchas.

Visual target: `art/vignette/renders/` (the gothic density vignette, built to this document).
