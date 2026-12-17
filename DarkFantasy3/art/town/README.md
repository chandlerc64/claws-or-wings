# Hollowmere town kit + The Gilded Raven

Made by script in Blender 5.2: every mesh is custom geometry. The surfaces are levelled CC0 photo scans
(credits below) plus procedural maps for the things no scan covers (flame, amber glass, grime, felt).
1 Blender unit = 1 stud, Z up, and the scale is true: a character is 5.5–6 studs, doors are 8x5 and ceilings
are 12–14 (1 stud ≈ 0.3 m).

## Gothic pass (December 2026)

Brief: Dark Souls-level density and a heavy, lived-in gothic look, on the dark-fantasy side of the line and not the
Halloween side (ART_DIRECTION v2 sections 2 and 8, plus Atlas's de-Halloween notes).

- **Walls:** cold blue-grey limestone ashlar, 3.5 studs thick. `kit.stone_wall(..., plinth=True, strings=(7,),
  cornice=True)` adds a battered plinth with a wet, mossy foot, a moulded string course with an undercut drip, and
  a corbelled cornice. Grime streaks run down under every ledge (`kit.mouldings`).
- **Openings:** every arch is a two-centred pointed (lancet) arch, with radial voussoirs meeting at an apex
  joint, a hood moulding and label stops.
  - Windows sit in deep reveals with simple stone tracery: a mullion, two sub-lancets, and an oculus with
    quatrefoil cusps.
  - Doors are oversized (7 x 13 and 8 x 13) with iron-strapped plank leaves.
  - Lit windows (`WindowGlow`) are dim and few. Unlit rooms get `WindowDark`, a smoky glass that catches the moon.
- **Break-up:** `kit.buttress` is a stepped buttress with two set-back stages and sloped weatherings.
- **Roofs and caps:** steep slate roofs and slate dormers. `kit.cap_spire` is a tall slate spire on a stone
  eaves ring with four pinnacles and an iron finial. It replaces the storybook mushroom and witch-hat caps
  (`Cap_Mushroom`, `Cap_WitchHat` and `Roof_Terracotta` are removed from the kit).
- **Palette:** cool grey stone, teal moss in the damp cells, cold slate, dark timber, a cooler plaster. The
  night grade is cold blue, not violet. The moon disc is small and pale (emission 0.6).
- **The Gilded Raven:**
  - ground storey: ashlar, buttressed bays, lancet windows (8 of 14 dimly lit, the rest dark glass), the 8 x 13 front door standing open
    onto the warm hall;
  - upper storey: ashlar on the ground storey's cornice, lancet windows, corbelled cornice;
  - roof: slate at 50 deg;
  - tower: a round ashlar tower with the spire on the NE front corner.
- **Fix round (Atlas's review against section 8 and 7b):**
  - the upper storey is ashlar too (lancet windows with deep sills; no half-timber, no shutters), and the
    gables are coursed stone with coping (`kit.gable_stone`);
  - the tower (`kit.round_tower(strings=, slits=, parapet=True)`) has irregular block sizes, string courses,
    arrow slits and a corbelled, crenellated parapet with the spire inside it;
  - the stone atlas carries real dirt (rain runs, soot blotches, dirty top lips); grime decals are darker,
    denser and glossy where wet, with a wash under every sill; moss cushions sit on the plinth tops and feet
    (`kit.moss_cushion`);
  - cobbles are mixed sizes bedded in mud at uneven heights and tilts (some sunk, some missing), with matt tops.
    Puddles lie only in the mud.
- **Polish round (Atlas, section 8 point 6 + 7b):**
  - tower masonry is flush: faces stand 0.05-0.15 proud (was up to 0.3, with random jutting), so the string
    courses, arrow slits and corbelled parapet carry the relief (`kit.round_tower`, also `Tower_Round`);
  - moss is dark muted olive-green (`Moss` retinted in `make_textures_gothic.py`) and lives only in the mud
    joints between the setts (low mats whose tops stay under the sett tops), at wall and ruin feet and on the
    ruin's damp step tops; no more domes on the cobble tops. It measures 0.61 % of street_eye;
  - dormers are stone: coursed ashlar front with quoins, a small lancet with voussoirs, hood mould and sill,
    coursed stone cheeks, a stone gable with coping, slate roof on a stone verge (`kit.dormer`; one front
    dormer dimly lit);
  - the ruined wall (`gothic.ruin_wall_end`) is a few big rounded weathered through-blocks (`gothic.worn_block`,
    a true rounded box with low weathering) in tall courses, stepping down in three ragged steps with missing
    edge stones, fallen blocks and rubble spilling onto the cobbles. In the street shot it now stands face-on as
    the left frame, and a render-only cold spot (`RuinMoonCatch`, `TAV_RUIN_CATCH`) grazes its top beds the way
    moonlight through the gap by the tower would.
- **Dressing set:** `../gothic/` (broken pillar, ruined wall end, rubble, iron fence and gate, brazier, lantern
  bracket, tattered banner, stores, candle group, moss tufts). `build_tavern.py` uses it for the eye-level
  street shot.

## Rebuild

```
blender -b --factory-startup --python-exit-code 1 -P textures/fetch_scans.py   # once: CC0 scans + HDRI -> textures/src (gitignored)
python textures/make_textures.py      # PBR sets -> textures/*.png + texture_report.json
python textures/make_manifest.py      # -> materials.json
blender -b --factory-startup --python-exit-code 1 -P build_kit.py      # kit/*.fbx|json, Kit.blend, renders/kit  (KIT_SAMPLES, KIT_ONLY)
blender -b --factory-startup --python-exit-code 1 -P build_tavern.py   # tavern/*, renders/tavern  (TAV_SAMPLES, TAV_SHOTS, TAV_RES, TAV_GLOW, TAV_MIST, TAV_MOON_AZ/EL, TAV_EXP_EXT/INT)
python textures/make_window_dark.py  # WindowDark maps (after make_textures.py)
python compose_sheets.py [ref.png photo.jpg "credit"]                  # KitSheet.png, TavernSheet.png (+ _compare/, gitignored)
python check_frame.py renders/tavern/street_eye.png                    # section 8 numbers: shadow %, black %, violet %, moss %, warm %, cool shadows
```

`fetch_scans.py` uses only urllib, so plain Python can run it too. Both build scripts run a validation pass
before export: every MeshPart under 20,000 tris, no NaN verts or UVs, normals recalculated outward per
closed shell (Roblox culls back faces).

## Render-only context

The renders show the assets in a night street that is **not** exported:

- a cold blue-graded night HDRI (Poly Haven `qwantani_night_puresky`, CC0) with a low moon key light behind the
  buildings and a small, pale moon disc;
- a wet street: a dirt slab and cobble tiles with puddles, plus a ring of dark hills;
- the street dressing in front of the tavern, built from the gothic set and town props: three clusters (the
  door; the east yard under the tower; the square) and about 95 loose clutter pieces plus moss tufts along the
  wall foot, the step kerb and the ruin;
- a thin mist volume outside and a smoke volume in the hall for interior shots.

In-game, use the Roblox lighting, atmosphere and the exported kit pieces (cobbles, crates, cart, lanterns) to
build the same scene. The `win` lights (just inside each window) are exported for Roblox but skipped in the
renders.

## Layout

| Path | What |
|---|---|
| `lib/hm.py` | mesh core: chamfered slabs, panels with holes, lathe, tube; one mesh per material; materials; FBX export; collider and light JSON |
| `lib/kit.py` | building parts: ashlar walls with plinth / string course / cornice, lancet arches with voussoirs and hood moulds, tracery windows, strapped doors, buttresses, timber storey with grime decals, slate roofs, gable ends, dormers, chimneys, round tower, slate spire with pinnacles, cobbles, lantern post |
| `lib/props.py` | furniture and clutter: tables, benches, card table, bar, back bar, kegs, chandelier, sconce, hearth with fire, stage, stairs, railing, bed, chest, crates, cart |
| `lib/nightrender.py` | night render setup (Cycles): HDRI, moon, street, puddles, hills, volumes |
| `lib/kitrun.py` | shared build / validate / export / render loop for kit pieces (used by `build_kit.py` and `../gothic/build_gothic.py`) |
| `kit/` | 19 pieces: `<Piece>.fbx` + `<Piece>.json` (tris, MeshParts, size, colliders, lights), `Kit.blend` |
| `tavern/` | `GildedRaven.fbx/.json/.blend` |
| `renders/` | `kit/*.png`, `kit/KitSheet.png`, `tavern/street_eye.png` (the eye-level street shot), `tavern/*.png`, `tavern/TavernSheet.png` |
| `check_frame.py` | measures a render against section 8's numbers |
| `materials.json` | material name -> texture files (or the material it borrows maps from), studs per tile, emissive and alpha flags, Roblox notes |

## Importing into Roblox

Studio was not reachable from this build, so nothing is in `Workspace.Town` yet. Every file is ready to
import:

1. **Import the FBX.** Use the 3D Importer with the scale left at 1, since the FBX is already in studs.
   Each object becomes a MeshPart named `<Asset>_<Material>[_n]`.
2. **Add the surfaces.** Give each MeshPart a SurfaceAppearance using the maps that `materials.json`
   lists under its material suffix.
   - `maps_from` means the material borrows another set's maps (`WindowGlow` and `LampGlass` use `AmberGlass`).
     `WindowDark` has its own maps.
   - `alpha: true` materials (`FlameCard`, `GrimeStreak`, `GrimeBase`) need `AlphaMode = Transparency`.
   - Emissive materials follow their `roblox` note: the amber glass keeps its SurfaceAppearance with a
     PointLight inside, and `FlameCard` pairs with a Fire or ParticleEmitter at the hearth for motion.
   - Plain materials take the Roblox setup given in `materials.json` (`Ember` Neon, `BottleGlass` Glass,
     `Gold` Metal).
3. **Set up collision.**
   - Set the visual MeshParts to `CanCollide = false`, `CollisionFidelity = Box`.
   - Build invisible anchored Parts from the `colliders` list in the JSON. Each entry has a centre, a
     size and a yaw in Blender coordinates. Convert to Roblox with (x, z, −y).
   - The stairs have one collider per step.
4. **Add the lights.** Place a PointLight at each entry in `lights`, using the given `roblox_range` and
   `brightness`.
   - `kind: "int"` is interior light: shadows on, but only for the few largest lights.
   - `kind: "spill"` is the warm pool outside a window: shadows off.
   - `kind: "win"` sits just inside a window so the glass glows: shadows off.
   - Keep around 20 lights active per room and stream the rest.
5. **Place the tavern.** The tavern origin is the SW outside corner at floor level. The front door faces
   Roblox −Z.

## Sizes

- **Tavern:** footprint 64x52, walls 3.5 thick, inside hall 57x45, ground storey 16 high, eave 28, ridge 59,
  tower 44 + spire 29.6 (top about 74).
- **Tavern interior:** hearth, L-shaped bar with a back bar, 6 long tables with benches, 2 card tables,
  bard stage, 25-stud stair to the gallery, 5 inn rooms off the gallery, 3 candle chandeliers.
- **Tavern totals:** 384,020 tris in 42 MeshParts (largest 19,950, auto-split under 20,000), 218 colliders, 76 lights.
- **Kit pieces:** sizes are in each `kit/<Piece>.json`.

## Texture sources (CC0, no attribution required; listed anyway)

All from Poly Haven (polyhaven.com): surface scans and the night HDRI, levelled into the game palette. Full list
with links: `textures/SCANS_CC0.json`. No third-party models are used anywhere.
