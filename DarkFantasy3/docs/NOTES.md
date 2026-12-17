# Dark Fantasy 3 - notes

## Blocky R15 for every player (2026-12-16, Rook)

- **Decision (Preston, 2026-12-16):** every player spawns on the default blocky R15 body, so armour is built for ONE
  body. `AvatarService` + `AvatarConfig` (keeps the player's colours, face, shirt/pants, hats/hair; replaces body
  parts and scales; default animations). The body to build for: `art/avatar_fit/reference/` (README + measured json).
- **Gotcha:** the reference = a fresh HumanoidDescription's default scales (BodyTypeScale 0.3, ProportionScale 1).
  Zeroing them gives a different body (torso 2.0 x 1.6, hip 2.0).
- **TODO:** push to the place (81079930569057) and playtest a spawn + death respawn. Game Settings > Avatar must be
  R15 (the service warns at start if not). Not tested in DF3 yet: only the description build was checked in Studio.

## Avatar fit (2026-12-16, Rook)

- **Decision (Chandler, 2026-12-16):** every piece of clothing and armour is built for real Roblox avatars, so it
  fits any player's body and any NPC. The method lives in `art/avatar_fit/README.md`.
- **Pipeline:**
  1. model on any body;
  2. retarget onto Roblox's Combined Template body by cage;
  3. package each group as a layered accessory (≤ 4k tris, 1024 PBR bake, `_InnerCage` / `_OuterCage`, R15 skin,
     `_Att`);
  4. validate;
  5. preview it on the Rthro, Slender and Classic bodies.
- **Ironbound:** done. 6 layered items, 23,221 tris for the whole set. Every check passes except one: the
  Sabatons sit 0.007 studs inside the foot cage at a toe crease. The Gambeson also has open neck, wrist and ankle
  edges.
- **TODO:**
  - Voidcrystal: layered plates, plus rigid Accessories for the halo, shards and back crystals.
  - Wizard and Rogue (Atlas): same commands.
  - Studio import test: needs an upload go-ahead.
  - Cap the Gambeson's openings.
  - Material pass: the bakes read darker and flatter than the Blender originals.

## Souls-like armour vs 7b (2026-12-17, Rook)

- The first souls pass (370d89e) failed ART_DIRECTION 7b: the Voidcrystal Knight read as neon violet (seven crystal
  wounds, violet rune bands everywhere, a flat violet visor). Now there are three wounds (chest hero, right pauldron,
  gauntlet), one desaturated violet at low emission, and a dark visor slot. Violet is under 1.1 % of every render.
  Check: `art/armor/souls/CHECKLIST.md`.
- **Gotcha:** Blender stamps the local `.blend` path into every PNG's text chunk by default. `souls_stage.render()`
  turns it off; run `art/armor/souls/strip_png_meta.py <folder>` on any render folder before a push.
- **TODO:** bake the armour materials to texture sets before the Studio import; Ironbound helm reads too clean up close.

## Blocky outfits review (Rook, 2026-12-17)
- Sculpt pass 05748f6 (relay/791) improved hems/braid/knives, but at full-body distance: shoulder drapes read as a flat shelf jutting past the arms, hoods as buckets, Rogue as one dark rectangle. Second pass out to Atlas (piece 1307).
- Lessons for blocky-body outfits: (1) cloth on the box shoulders must slope 35-50 deg and hug the arm, never overhang flat; (2) taper hoods and give them a tail/peak or they read as a box on a box; (3) silhouette breakers (raised pauldron, long cape, staff above head) are what make Voidcrystal read; (4) keep leather/iron values clearly lighter than cloth or the detail vanishes at game distance. Judge from the full-body sheet, not close-ups.
