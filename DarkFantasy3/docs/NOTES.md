# Dark Fantasy 3 - notes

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
