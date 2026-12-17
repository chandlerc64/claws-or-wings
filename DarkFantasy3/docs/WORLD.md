# Dark Fantasy 3: world design (v1, 2026-12-17)

The shared plan every model and the Studio build follows. Place: **Dark Fantasy 3** (placeId 81079930569057).
Brief (Chandler): a living dark-fantasy hub town (tavern, shops, NPCs, card games) + procedurally generated dungeon
crawls (Dungeon Quest style, solo to 10). Full immersion over monetisation. Realistic dark fantasy, NOT low poly:
Mortal Sin first, then Skyrim, 2000s MMO painterly art, old Zelda world-building. All custom Blender models and
animations; no free assets, no standard Roblox characters. First person by default, third person optional.

## 1. Look (from Chandler's six reference images)

- **Always night.** A deep violet-to-indigo starry sky, a big glowing moon, purple cloud wisps. Dark is never black:
  the scene reads by moonlight (cool blue-violet) against warm window and lantern light (amber 2700K).
- **Stone that glows with moss.** Rough fieldstone walls with teal-green moss and lichen in the joints
  (ref: green stone cottage street, the teal cobbled bridge); cobblestone lanes polished by moonlight.
- **Storybook-gothic silhouettes.** Steep crooked roofs (terracotta and dark slate), leaning towers with witch-hat or
  mushroom caps, chimneys, dormers, arched doors with iron straps, small mullioned windows glowing amber.
- **Purple foliage.** Twisted trees with violet canopies, lavender and nightshade beds, hanging vines, glowing fungus.
- **PHOTO REALISM (Chandler, 2026-12-17; replaces the painterly-MMO reading).** Everything visual is built in
  Blender: map/terrain, assets, environment. It follows the realism lane (`RobloxKit/skills/roblox-craft/references/realism.md`):
  - scanned Poly Haven PBR textures with AO multiplied in;
  - roughness that's never flat;
  - Cycles-baked light/AO where it helps;
  - a photographic sky;
  - no Studio parts or Studio terrain for anything visible.
  Keep the references' mood and palette (violet night, big moon, mossy stone, warm windows), but render it real.
  Photo references: `docs/references/` (Codex).
- **Palette:** sky #120A2E -> #3B1A6B, moon #9EC2FF, moss #2F8F6A / #4FB38A, stone #4A4A55 / #6B6658,
  roof terracotta #8A4A2E, slate #2C2F3A, window amber #FFB347, magic accent #B04CFF / #FF3FB4.
- **Armor** (ref: the violet knight): dark slate plate with chunky bevelled pauldrons, engraved rune trim, a T-visor
  helm with horns, violet crystal spikes and a rune halo for the high tiers, magenta glow seams. Tiers go from
  plain iron (starter) to crystal-and-rune (endgame raid).

## 2. Scale (true scale, enterable)

- Character 5.5-6 studs tall. 1 stud ~ 0.3 m. Doors 8 x 5 studs, ceilings 12-14 studs, stair steps 1 stud.
- Every public building holds 10-15 players: the tavern hall >= 50 x 40 studs inside, shops >= 30 x 24.
- Lanes 14-20 studs wide; the market square ~ 90 x 70 studs.
- **Play area = one small village (Chandler, 2026-12-16: "the map is wayyyy too big ... its a small village where
  you go into dungeons").** Walkable ground is X -170..250, Z -40..320 (420 x 360 studs) around the Gilded Raven,
  fenced by invisible walls (`Workspace.Map.VillageBounds`): the river bank to the north, the pine wall on the other
  three sides. Everything in the plan below has to fit inside it: tavern, square, the shops, the dungeon gate (move it
  from the far west falls to the village's west edge, about X -150, Z 120). The valley, the mountains and Ravencrest
  are backdrop only. Re-run: `tools/studio_import/village_bounds.luau`.

## 3. Layout: Hollowmere, a mountainside hamlet

Valley runs west -> east; the river **Mire** flows down from a falls at the west end, through the hamlet, under two
bridges and out east. North slope rises to cliffs; the castle **Ravencrest** sits on a crag 1,200+ studs north-east,
always on the skyline (a far silhouette with lit windows, not visitable yet).

```
                 N   (cliffs, pine and violet woods; Ravencrest castle far NE on a crag)
     falls  ~~~~                                         
   W  ~~~~~ Mire ~~~~~~~[Old Bridge]~~~~~~~~~~~[Mill Bridge]~~~~~ river exits E  E
            |  Watchtower   |  MARKET SQUARE  |  Mill
            |               |  (well, notice board, card tables)
   Dungeon  |  Smithy  Apothecary   TAVERN "The Gilded Raven"   Chapel ruin
   Gate     |  Armorer  Trader      Inn rooms above             (graveyard)
   (cave in |                                                    
   the west |        S  (lower meadow, lanterns, road out to the raids area later)
    cliff)
```

- **Market square** (centre, south bank): fountain-well, notice board (quests), 3 outdoor card tables under a
  canopy, lantern posts, market stalls.
- **The Gilded Raven tavern** (south side of the square, the hub): 2 storeys, big hearth, bar, 6-8 tables,
  card-game tables, a stage corner for a bard, stairs to inn rooms. The social heart: most time is spent here.
- **Shops** around the square: Smithy (weapons, forge glow), Armorer, Apothecary (potions, glowing jars),
  Trader (1:1 trading post), Arcanist (attribute respec / class change).
- **Dungeon Gate** (west, at the foot of the falls): a carved stone archway into the cliff with rune braziers;
  party queue pads in front (5 dungeon types, difficulty tiers chosen here).
- **Chapel ruin + graveyard** (east): gothic broken arches (ref: the cathedral ruin), mood piece and a lore spot.
- **Watchtower** (north-west, on the river bend): a tall leaning stone tower with a witch-hat roof; a viewpoint over
  the valley to the castle.
- Paths: cobbled main lane square -> gate and square -> bridges; dirt side paths; stone steps up the slope.

## 4. Lighting and atmosphere (Studio)

- Lighting.Technology Future, ClockTime ~ 0 (night), a custom violet starry Sky + big moon (custom textures),
  Atmosphere: density 0.35, colour violet-grey, haze 1.5, glare 0.2. Bloom on (window glow), ColorCorrection
  slightly saturated + cool shadows. No DepthOfField (taste: "just drop the blur"); distance reads through Atmosphere.
- Warm PointLights / SpotLights in every window, lantern and hearth (shadows on for the hero lights only).
- River: Terrain water with a blue-violet tint and moonlight glints; mist particles at the falls and river.
- Ambient life: fireflies, drifting embers from chimneys, flickering candles, bats near the tower.
- Audio: night ambience (crickets, river, wind), tavern murmur + hearth crackle inside, a dark-fantasy music
  playlist in the vibe of Chandler's clip (choir, low strings, music box).

## 5. Who builds what (v1)

| Piece | Owner | Where |
|---|---|---|
| World design (this file); the valley map built in Blender (terrain, river, falls, rocks, pine forests, sky); lighting; first-person camera | Atlas | `DarkFantasy3/art/map/`, `DarkFantasy3/src`, `docs/WORLD.md` |
| Town building kit + hero buildings (tavern exterior + interior first, then shops) | Forge | `DarkFantasy3/art/town/` |
| Realistic character base + armor sets (starter iron -> violet crystal knight) | Rook | `DarkFantasy3/art/armor/` |

Gameplay (dungeon generator, classes, attributes, loot, parties, trading) comes after the world and armor look are
approved.
