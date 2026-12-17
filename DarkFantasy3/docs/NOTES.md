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

## Class outfits in the place (2026-12-17, Rook, branch relay/754)

- **Live in DF3:** ServerStorage.DF3_Outfits/{Ironbound,Wizard,Rogue} holds 18 layered Accessories. The pushed
  scripts are AvatarService, AvatarConfig, CmdrTypes/outfit, Commands/outfit(+Server) and AvatarController.
- **What a player gets:** every spawn wears Ironbound, and `outfit Wizard` / `outfit Rogue` (F2) swaps it. Checked
  in a DF3 playtest: wear, swap, respawn and first-person arms.
- **BLOCKER:** the textures and meshes were uploaded from Preston's account, and DF3 returns them as
  ContentProvider `Failure` (asset privacy). The outfits show as untextured shapes. Fix: re-upload as Chandler,
  then run `art/avatar_fit/studio/build_outfits.luau`.
- **Gotcha:** DF3 is LockFirstPerson. The default camera hides the whole character, so AvatarController re-shows
  the arms and gauntlets after the camera step.
- **Gotcha:** Studio here blocks HttpService to 127.0.0.1 ("private/reserved IP"). Push scripts as an .rbxmx through
  robloxstudio `import_rbxm` and copy the Source across.
- **TODO:** the Wizard hood loses its peak. Check walk and jump clipping once the textures load. Gauntlets are only
  in view when the player looks down: a first-person viewmodel or weapon pose would bring them up.
