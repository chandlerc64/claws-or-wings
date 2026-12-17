
# Claws or Wings: notes (Rook)

> **SHELVED 2026-12-17.** Chandler: "we are going to restart the game and do something else, can we scrap this
> project". All work stopped. Final state = `main` at 4997fc3 (T-Rex v3, Pteranodon v3, fly-or-die gameplay,
> place 134644699150330 "fly or die"). Nothing was deleted: repo, branches and the Roblox place are kept until
> Chandler confirms deletion.

## 2026-12-15: kit scaffold, evolve cards, XP bar
- The project folder is now a RobloxKit game (`new.js`, systems UiPack, Audio, Hud + core). Place "fly or die"
  134644699150330, owner user 10093357044. Serve 35642, sync 35643.
- Built: `EvolveConfig`, `XpBarConfig`, `AnimalConfig` (moved from Forge's prototype into `Shared/Config`),
  `Modules/Mover` (springs), `PackViews/EvolveView`, `PackViews/XpBarView`, `EvolveController`, `XpBarController`,
  `EvolveService`. Card art: `art/` (Codex sheet on magenta, `cut_animals.py`), six animals uploaded.
- Proof: `docs/proof/evolve-desktop.mp4`, `evolve-phone.mp4` (iPhone 13, 844x390), `evolve-ipad.mp4` (1024x768).
- Who owns what: GrowService (Atlas) owns XP and writes `EvoXp`, `EvoNeed`, `EvoStage`; it sets `ReadyToEvolve`
  when the bar is full. EvolveService (Rook) owns the choice: offers, sets `Animal`, clears `ReadyToEvolve`, fires
  `EvolveService.Evolved` (also reachable as `ServerScriptService.EvolveEvents.Evolved`).

## Gotchas
- Team Create is live and Atlas pushes from Chandler's PC into the same place. A whole-tree push overwrites the
  other agent's edits to shared kit files. Until there is a shared git repo: push ONLY your own files by name
  (`node tools/push.js EvolveView XpBarConfig`), never the whole tree.
- `ROBLOX_API_KEY` on this PC is user 409532794; the place owner is 10093357044, so `tools/upload_images.js` gets
  403. Upload images with `Roblox_Studio upload_image` from `http://127.0.0.1:35643/assets/...` (Studio's login).
- `ReplicatedStorage.AnimalConfig` in Studio is a TEMPORARY forwarding module (not on disk) so Atlas's GrowService /
  GrowController boot. Delete it once they require `Shared.Config.AnimalConfig`.
- Forge's prototype scripts are in `ServerStorage._Retired` (kept, disabled).

## Open
- Not tested: three-card row (tier 4+, Owl and Boar have no art), the timer running out, gamepad, sound by ear.
- Atlas's `GrowConfig` in Studio had no `Tiers` when I tested (GrowService never mirrored EvoXp), so the videos
  drive `EvoXp` / `ReadyToEvolve` by hand from the server.
- Next: Animal Index screen; remove the kit Inventory topbar button; themed music.

## 2026-12-15: Forge's animals in the place
- `ServerStorage.Animals.<Mouse|Rabbit|Sparrow|Fox|Crow>`, built by `tools/import_animals.luau` from Forge's JSON mesh
  dumps. Re-run it for one name to swap in a repaint. Paint is per-face vertex colour on uploaded meshes (no texture);
  keep `MeshPart.Color` white.
- Rig: anchored invisible `Root` (PrimaryPart, at ground level under the animal) -> Motor6D `Body1` -> `Body1`; every
  other Motor6D is named after its child part and sits inside the parent part. Front -Z, up +Y, L parts on -X.
  Joint frames are unrotated: X = pitch, Y = yaw, Z = roll / wing flap.
- Forge's dumps come from Blender with +Y forward and the L parts on +X, so the importer mirrors (-x, z, -y). A plain
  rotation would put `LegL` on the animal's right.
- The meshes were uploaded by the Studio user on this PC (409532794); the place owner is 10093357044.
- 2026-12-15 re-import: all five swapped for Forge's fur repaint (thread 2819; Sparrow/Crow Body1 +32 tris). Paint
  is still per-face `triColors`. The dumps now also carry `triUVs` (Blender v-up, use 1-v), but no colour map images
  were shared, so the UVs aren't used yet. Get the PNGs from Forge, then add a texture path to the importer.
- Getting relay attachments to disk: `Corex.exe download <att_id>` saves into the current folder. Run the importer
  through the robloxstudio MCP: plugin HttpService works there with `HttpEnabled` off. The Roblox_Studio MCP blocks
  localhost through its HTTP allowlist.

## 2026-12-15: Evolve offer dies with the body (Codex bug 3)
- `EvolveService`: Humanoid.Died while choosing clears the pending offer and fires `EvolveCancel` (client closes the
  cards). `ReadyToEvolve` stays true, so GrowService skips the death drop and the new body gets a fresh 20 s offer.
  Playtested: killed at 1 s, respawned at 4.3 s, evolved at 24.3 s (the old offer's 21 s deadline did nothing).
- Offer ids (Codex's replay bug): each `EvolveOffer` carries `Id` (server counter); `EvolveChoose` is
  `{ OfferId, Animal }` and the server drops a pick whose OfferId isn't the open offer's. Playtested: offer 1
  (Rabbit,Sparrow), died, offer 2 (Rabbit,Sparrow), pick sent with OfferId 1 -> still Mouse; a real
  `InterfaceController.Pick` on offer 2 -> Sparrow. Saved v26.
- `InterfaceController` now listens to `EvolveCancel` -> `look:Withdraw()` (all cards sink, no winner). Playtested:
  cards gone 1 s after death.

## 2026-12-15: the look (Preston's correction)
- Preston: "I didnt mean just copy hide and seeks style this game should have a completley unique simplistic wildlife
  look to it but the quality should match deadly hide and seek". DHS = the METHOD and quality bar (Kit, Mover, stage,
  sound, no pack template), never its look (ink rails, Kanit italic, anime light).
- Proposed look "park poster": `docs/ART_BIBLE.md`, numbers in `Shared/Config/LookConfig.luau`, mockups
  `docs/proof/look/look-a-*.png` (recommended), `look-b.png`, `look-c.png`; source `mock.html` (render with headless Chrome).
  NOT approved yet. Nothing is in Studio.
- The from-scratch UI lab (other run, master 566b544, `uilab/`) keeps every look decision in `Interface/HudStyles` +
  `InterfaceConfig`; once a look is approved, point those at `LookConfig` and delete the anime pieces in `art/ui`.
- Open: redraw animal card art without the navy outline? 3D world art direction from the same palette.

## 2026-12-15: "Dusk Camp" is the look, and it is in the game
- Preston: "we like C but maybe spice it up a bit more make it even higher quality in game suprise me!" Built it:
  `LookConfig` (palette, skies, type, shape), `InterfaceConfig` (sizes), `Interface/HudStyles` (Panel, Scene, Chip,
  Button, Bar, Clock, Backdrop, Twinkles, Fireflies, Sway, Title), `Interface/Look` (XP strip), `Interface/Evolve`.
  Art in `art/ui/make.py` -> `art/ui/out` -> `Interface/Art.luau` (uploaded under 409532794; loads in the place).
  The anime pictures are gone from disk and from `Art.luau`. Bible: `docs/ART_BIBLE.md`. Proof: `docs/proof/dusk-*`.
- Pushed to "fly or die" by name (7 scripts: Interface/Kit, Look, Evolve, HudStyles, Art, InterfaceConfig,
  LookConfig). Tested in a playtest: gains, full bar, 2 cards on desktop and iPhone 13, 3 cards on iPhone 13, hover,
  a real click and a real tap picking, the timer running out (server picks). Not tested: gamepad, a real phone,
  sound by ear.
- `uilab/` is now STALE (the Hide and Seek skin). `src/` is the truth; delete `uilab/` once nobody needs the history.

## Gotchas (2026-12-15)
- `HttpEnabled` in this place is off. The `robloxstudio` MCP cannot toggle it ("lacking capability LocalUser") and
  the `Roblox_Studio` MCP cannot reach 127.0.0.1 ("not in the Assistant HTTP allowlist"). Push = toggle it on with
  `Roblox_Studio execute_luau`, run push.lua with `robloxstudio execute_luau`, toggle it off again.
- `UITextSizeConstraint.MaxTextSize` is real px: a UIScale above it does not shrink the cap. Fitted words draw
  bigger on a phone's smaller stage. Use `fit` only for words whose length varies; fixed words get a plain size.
- Only a CanvasGroup cuts its children to round corners (the card's dusk window). A UIGradient on the CanvasGroup
  itself would tint every child, so the sky is a child frame.
- Draw order on the evolve screen: far hill 2, cards 3, head 6, tree line + near hill 7, fireflies 9. The trees
  stand in front of the cards on purpose (cards are dealt from behind them and sink behind them).
- Phones: the title and clock share one row and sit right of centre, clear of the Roblox menu, chat and mic icons.

## 2026-12-15: evolve screen over the live game (Preston: "no ai made background where you cant see whats going on")
- The full-screen dusk backdrop (sky, moon, hills, tree line, fireflies, comet) is gone. `HudStyles.Dim` = one Deep
  shade with a vertical transparency fade (`InterfaceConfig.Dim.Shade`), so the world reads behind the cards.
  The cards keep their own dusk windows (the approved Dusk Camp look); only the screen behind them changed.
- Added: an "Auto-pick" tag on the card the timer will choose (EvolveService takes `options[1]`), turning Berry and
  counting down in the last `Late` seconds; cards ignore presses for `Evolve.Guard` s after opening (no picking
  with the bite that filled the bar); number keys 1-3 with a key chip on each button for keyboard players; a
  gamepad starts with the first card selected. Knobs: `InterfaceConfig.Evolve.Guard / Auto / Key`.

## 2026-12-16: stamina pill + touch flight pad in the game's own interface (Codex flight test fail)
- `FlightController` (Atlas's) draws nothing now. It publishes `FlightController.State` { Bird, Flying, Stamina } and
  binds the interface's buttons with `FlightController.Pad(up, down)`. The InputActions are made at require time, so
  load order does not matter. Keys moved to `FlightConfig.Input`.
- `Interface/Flight.luau` (mixed into Look): the stamina pill sits centred over the XP strip in Dusk Camp: a feather,
  a 160x12 Sky bar, a Paper relaunch tick at `LaunchMin` (30), and a 16 px number. At `Low` (25) or less it turns Ember
  and the feather becomes a falling chevron; at 0 it turns Berry with one shake. It hides while you walk and stows
  with the XP strip during the evolve screen. Knobs: `InterfaceConfig.Flight`.
- The touch pad uses Roblox's real jump button art (taste: touch action buttons = the jump button with their own glyph),
  in its own ScreenGui `FlightPad` (DeviceSafeInsets, real px). Down sits exactly on the jump button's spot (measured:
  654,241 70x70 on iPhone 13), Up stacks above it. Disabling the Jumping state for birds hides Roblox's own jump
  button, so nothing doubles up. It re-lays itself out when the screen size changes. Small/Large = Roblox's rule (short
  side <= 500 -> 70 px).
- Not Codex's 60 px circles at 52 px: Preston's taste rule (real jump button art and size) wins.
- Proof: `docs/proof/stamina-desktop-{full,low,empty}.png`, `stamina-desktop-drain.jpg` (20 -> 12 -> 5 -> 0 %),
  `stamina-phone-pad.png`, `stamina-phone-low.png` (iPhone 13 landscape).
- Gotchas: in a playtest from MCP the Studio window renders no frames, so Scheduler "Gui" jobs never run and the HUD
  looks frozen. Set the LocalPlayer attribute `PerfStats = "Drive"` first. A simulated key press flips
  PreferredInput to keyboard, which hides the pad (correct behaviour).
- `Ground.luau` and `PreyConfig.luau` are verbatim copies from Studio (Atlas pushes from Chandler's PC) so the disk
  require check resolves. Studio stays their source until Atlas's branch lands.
- Open: the touch press itself was checked by binding (Up/Down -> FlightPad buttons), not by a real finger.
  "Land to eat" no longer shows on the HUD the whole flight; the spec wants it once per airborne eat attempt (eat
  code, Atlas).
## 2026-12-16: Forge's 14 scenery props in ServerStorage.Props
- `tools/import_props.luau` (new; same method as `import_animals.luau`): one anchored, textured MeshPart per prop,
  named as in Forge's `props_index.json`. Kind is in the `Kind` attribute and the mesh asset id in `MeshAssetId`.
  The pivot is the base centre (`PivotOffset`), so `place_props` can `PivotTo(slot CFrame)`.
- Axis map: (x, y, z) -> (x, z, -y). This is a plain rotation (the animal dumps mirror; these don't). UV = (u, 1 - v).
  Winding still comes from the signed volume, and UVs follow their swapped corners.
- Collision: Tree / Perch use Default (walk under canopies, land on the cross-branch); Rock / Log / Stump use Hull;
  Bush / Flowers / Reeds are CanCollide off. Everything is CanTouch off.
- Colour maps were uploaded with Studio's `upload_image`. The ids are in the import calls below (save in case of a
  re-import):
  Tree_Oak 140458531402847, Tree_Pine 125760638009451, Tree_Birch 129770832637605, Rock_A 104065233098989,
  Rock_B 89595539615304, Rock_C 81536122167939, Log 74064178780448, Stump 104876666265109, Perch 138360641350955,
  Bush_A 106159828937614, Bush_B 94666719130465, Bush_C 136237478614137, Flowers 95353253579131, Reeds 136944039719565.
- Checked: every size matches Forge's dump bounds (asserted to 0.02 studs). All 14 are anchored and textured, with
  the right collision. Saved as version 28 (not published).
- NOT checked by eye: Studio's 3D viewport rendered nothing (edit and playtest, both MCP connectors), so the UV
  orientation hasn't been seen in Roblox yet. First look: when Atlas's place_props screenshots come in.
- Gotcha: a local file server for Studio must send PNGs as bytes (reading them as utf8 corrupts them).

## 2026-12-16: animal animations (code-driven, every rig, every player)
- `Shared/Config/AnimalMotionConfig` (every knob, one row per animal) + `Shared/Modules/AnimalPose` (OOP: one per
  body, writes Motor6D.Transform only) + `Controllers/AnimalMotionController` (poses EVERY player's AnimalBody on
  each client; Transform doesn't replicate).
- What plays: idle (breath, slow look, tail wave, ear twitches), walk -> run (trot -> gallop for Mouse / Fox, a bound
  for Rabbit), jump / fall (legs reach), eat (head reaches the ground and chews), hurt (flinch). Birds: folded wings
  perched (Forge's fold), Sparrow hops / Crow struts, head snaps, tail flicks, take-off burst, flap, glide when
  sinking, landing flare near the ground, legs tucked and banking in the air.
- Signals any client can read: speed vs Humanoid.WalkSpeed (Run.From / To), FloorMaterial, EvoXp going up = a bite
  (FoodEat is client -> server only), Health going down = hurt, bird air state from physics (the Flying attribute is
  local to its owner).
- Rig contract (keeps Forge's remodels working): Motor6Ds named after their part, unrotated joint frames, front -Z.
  Missing joints are skipped; an animal with no row moves like AnimalMotionConfig.Default[kind].
- GOTCHA (big): on a Humanoid character the Animator rewrites every Motor6D.Transform after RenderStepped, so a pose
  written at Render never reaches the parts (it LOOKS right on loose review models, which have no Humanoid). Write
  joints in PreSimulation: new Scheduler phase "Simulation", tier "Joints" (SchedulerConfig). Kit-worthy: harvest.
- Gotcha: Motor6D poses don't show in edit mode at all; review in Play (Run mode can't be screen-captured).
- Players always move at full WalkSpeed on a keyboard, so the keyboard look is the run; the walk shows on a
  half-pushed thumbstick and while speeding up.
- Proof: `docs/proof/anim-fox.mp4` (walk, gallop, two bites, hurt), `anim-crow.mp4` (perched fold, strut, take-off,
  flap, glide), `anim-bird-poses.jpg`, `anim-phone-crow.jpg` (iPhone 13). Saved as version 33.


# Atlas notes (flight, grow, prey, map; merged from AI_PC main 24dc554)


## State (2026-12-15)
- Game place: "fly or die", placeId 134644699150330 (Team Create; Rook edits it too).
- Eat / grow / death loop is in the place and playtested (Studio solo): Mouse -> Rabbit -> Fox, death drops
  Fox -> Rabbit (40/80) -> Mouse (15/30). Both picks were the 20 s timeout; clicking a card was NOT tested
  (Studio viewport was not rendering).
- My files: `GrowConfig`, `GrowMath`, `Services/GrowService`, `Controllers/GrowController`,
  `Workspace.FoodZones.Meadow` (invisible, tag `FoodZone`, 120x120 at spawn).
- Contract (changed by Rook 2026-12-15): GrowService owns XP (`EvoXp` / `EvoNeed`, `GrowConfig.Need`) and sets
  `ReadyToEvolve`; Rook's EvolveService offers the choice and fires `Evolved`. `givexp` calls `GrowService.Give`.
  Re-read Rook's scripts in the place before changing the loop: they move.
- Sound error fixed (`SoundController.PlayUi`, Rook's fix): XP gain and evolve sounds play with no errors.

## Careful when pushing
- Rook's modules are only in Studio, not in `src/`: `check.js` shows 3 broken require paths for that reason.
  Do NOT push all of `src/` (it would overwrite Studio-side edits to kit files); push named Grow* files or diff first.
- The MCP blocks Studio HttpService to 127.0.0.1, so the diff / pull snippet in `tools/PUSH.md` fails from
  Assistant tools; this session wrote script Source directly and checksummed it against disk.

## Open
1. Pick Crow / Sparrow by hand, and two players racing for one berry: not tested.
2. No animal bodies yet (scaled avatar); food is placeholder balls; no flight; players cannot eat each other.
3. Game needs its own playlist (`check.js` `kit-default-music`).
4. Git: no commit identity and no remote yet.

## Flight v1 (FlightConfig / FlightController, in place)
- Numbers from Codex's flight-spec.md (Sparrow 8 s, Crow 10 s). AnimalConfig.flightTime (4 / 7) disagrees and is unused.
- Plain client-side constraints, not the CCL / Server Authority setup the spec asks for; the server only refuses a midair bite.
- Not done: spec camera, perches, shift-lock off. Plain stamina bar and touch buttons, to be restyled with the new UI.
- Studio key simulation does not reach InputActions while minimized: test with InputAction:Fire.

## Animal models (in place)
- Rook imported Forge's five into ServerStorage.Animals.<Name> (Motor6D rig, invisible Root at ground level). Importer: Rook's import_animals.luau (not on this disk).
- AnimalBodyService puts the model on the character and hides the avatar; size = model's own size at the start of its tier, grows with the character. No animation; the hitbox and camera are still the avatar's.

## Animals eating each other (PreyService / PreyConfig, in place)
- Server-only: a higher tier bites any lower tier in reach every 0.6 s; flyers must be grounded; shielded/choosing players skipped.
- Health = AnimalConfig health x10, bite = bite x10 (so a Fox kills a Mouse in one bite). Kill pays half the victim tier's bar.
- Models tagged AnimalNpc with an Animal attribute count as prey (test dummies; later wild animals).
- TODO: bite feedback (sound, flash, damage number), maybe a bite button instead of auto-bite.

## Flight / land-to-eat hardening (2026-12-15)
- Ground checks (client FlightController and server GrowService) skip every character: landing on another animal is not landing.
- Flight hands AutoRotate back to the humanoid it took it from (no lookup through the attachment's parents).
- Up held while becoming a bird no longer launches on the first frame.
- Unknown Animal ids read as the start animal in GrowService / GrowController instead of erroring.
- Open from Codex's list: Space jumps below 30% stamina, client-side flight physics, HUD marker/arrow, speed-based camera, 4/7 vs 8/10 s flight times.
- Fixed Codex 1/4/5: birds can't jump (Space is flight only), stamina bar has a 30% relaunch mark, a ▼ at 25% or less and 16 px text, and the camera zooms 10-14 studs with flying speed (FlightConfig.Camera) and gives the player's zoom back on landing.
- Still open: flight runs on the player's own computer (not cheat-proof); 4/7 vs 8/10 s flight times wait on Preston.
- Codex test-pass fixes: one ground check for everything (Shared/Modules/Ground: skips characters and AnimalNpc, walkable only). Server eating/bite gap is FootGap + ServerGap (0.95 studs, was 2). Falling off a ledge drains stamina.
- FlightService (server): own stamina per bird from its own ground checks (attribute FlightStamina); empty for 0.5 s -> a bird can't climb more than 3 studs (PivotTo back down). A guard, not CCL server authority.
- Death cancelling a pending evolve: Rook's EvolveService, handed to Rook (thread 2819).

## Map layout (tools/map/build_map.luau, in place)
- Island ~800 studs across, sea level 0, invisible walls at +-470. Meadow centre (4 spawns, food), forest ring, West/South glades (food), northern ridge with Lookout plateau (food, perches), pond east (water y 4), sand shore.
- Workspace.Map: Spawns, Bounds, PropSlots (170 invisible markers, attribute Kind = Tree/Bush/Log/Stump/Rock/Perch/Reeds/Flowers; Perch tagged FlightPerch) for Forge's Blender props. Baseplate moved to ServerStorage._Retired.
- Lighting: ClockTime 16.4, warm Atmosphere, procedural Clouds, DoF off, GlobalShadows off (Preston taste). Sky is still the default one: needs our own sky art.
- Rerunning the script rebuilds terrain + Map (it clears terrain).

## Scenery props (tools/map/place_props.luau, in place v29)
- Forge's 14 props (Rook imported to ServerStorage.Props, one MeshPart each, pivot at base) fill all 170 slots in Workspace.Map.Props: Tree 87, Bush 29, Flowers 15, Rock 13, Log 12, Stump 8, Perch 4 (tagged FlightPerch), Reeds 2. Random variant + yaw (seed 11); Log keeps slot yaw.
- Forge's painted terrain: MaterialService CoW_* overrides (v27).
- NOT seen rendered yet (Studio viewport not drawing on AI_PC or Rook's PC): texture orientation unchecked.
- Rerun place_props.luau after re-importing props; it replaces Workspace.Map.Props. build_map.luau rerun rebuilds slots (then rerun props).

## Diet food, coins and the shop (Atlas, 2026-12-16, place v32)
- Food is what each animal really eats: GrowConfig.Food Kinds have a Diet (Plant / Bug / Egg / Meat / Fish), a Stage (smallest tier) and Coins. AnimalConfig DIET lists each animal's groups; GrowMath.CanEat(animal, kind) = diet + size. Food you can't eat is drawn faded.
- Fish only spawn in zones with the Water attribute (Workspace.FoodZones.Pond, 60x60 on the pond, in build_map.luau too); land zones never get fish.
- Food models: GrowController clones ReplicatedStorage.FoodModels.<Id> (Seeds, Berries, Beetle, Worm, Clover, Carrot, Egg, Meat, Fish) when Forge's pack is imported; coloured balls until then.
- Coins = DataConfig currency Cash: food Coins per bite, kills pay ShopConfig.KillCoins x victim tier.
- ShopConfig / ShopService: Double XP (150, 5 min), Long Snout reach x1.4 (100, 5 min), Survivor Charm (400, keep your animal on the next death, max 3, saved in data.Charms). Bridges ShopBuy { Id } -> ShopResult { Id, Ok, Reason }. Rook builds the screen + coin counter.
- Playtested (solo): Mouse skipped meat, ate seeds (+4 XP, +1 coin); fish 80/80 at the pond; buying XpBoost + Survivor worked (prices set to 1 for the test, restored); Rabbit died with a charm and stayed a Rabbit, charm used.
- Gotcha: execute_luau requires get their own module copies (DataService there has no profiles), so test purchases through the real bridges, not by calling services from the command bar.

## 2026-12-16: the camp shop in the game's own interface (on Atlas's ShopService, relay/633)
- `Interface/Shop.luau` (mixed into Look), knobs in `InterfaceConfig.Shop`, look pieces in HudStyles (`Coin`,
  `PriceButton`, `CloseButton`, `Meter`), host in `InterfaceController` (the only part that reads attributes / fires).
- HUD: a coin purse top left (player attribute `Cash` = DataConfig.Currency) with a Sun "Shop" button; B opens and
  closes it, Esc / the cross / gamepad B close it. An evolve offer closes the shop and takes the screen.
- Screen: plain dim over the live game (Preston's rule), "Camp Shop" + wallet, one camp card per ShopConfig item:
  picture in a dusk window, kind chip (5 MIN BOOST / CHARM), name, blurb, status (boost: "4:48 left" and a meter of
  the stack; charm: "You have n / Max" and pips) and the Sun price block. It goes slate when you can't afford it or
  are full; a press then shakes the card and says "Need N more" / "Full" without asking the server.
- `ShopBuy { Id }` -> `ShopResult { Id, Ok, Reason }`: Ok pops the picture, throws fireflies and plays Purchase;
  a server refusal shows its reason the same way.
- Gotcha: ClipsDescendants does nothing inside a rotated frame, so HudStyles.Bar (a clipped window) draws full in a
  tilted card. Use `HudStyles.Meter` (sizes the fill) there.
- Gotcha: a 30 Hz refresh repaints the price block, so the refusal word needs a hold (`Shop.Shake.Hold`).
- Proof: `docs/proof/shop-desktop.mp4` (open by the HUD button, two buys 320 -> 170 -> 70, a refused charm, close),
  `shop-desktop-bought.png`, `shop-phone-refused.png`, `shop-phone-bought.png` (iPhone 13). Saved as version 35.
- Open: Forge's roughness maps (the matte re-import) have not arrived; `import_props` / `import_animals` still make
  SmoothPlastic + colour map only.

## Gameplay passes 1 and 2 (Atlas, 2026-12-16, place v37 / v39)

Full notes and playtest results are in `docs/GAMEPLAY.md`.
- **Pass 1:**
  - Forge's real food meshes.
  - Biome food, with dangerous areas paying more XP.
  - Bite wind-up, front-only bites and escape protection.
  - Danger markers and the HUNTED warning.
  - Spawn shield, safest spawn and no repeat-kill reward.
  - Retimed XP needs and the bite streak.
- **Pass 2:**
  - One ability per animal: Scurry, Dash, Burst Climb, Pounce, Food Call, on Q / X / a touch button.
  - Gliding drains half the stamina.
  - Perches refill twice as fast.
  - Ridge updrafts.
  - Each bird has its own flight tuning.
- **Gotcha:** `SoundController` in Studio differs from git (an edit made only in Studio, not mine). Whoever owns it
  should put it on disk.

## 2026-12-16 - Rook: all 8 remodelled animals in game, matte (place v45)

- `ServerStorage.Animals` now holds Forge's ed267cf Mouse, Rabbit, Sparrow, Fox, Crow, Wolf, Owl, Boar. Every part is a
  MeshPart with a SurfaceAppearance (colour + roughness 0.91-1.0). `tools/import_animals.luau` now reads `triUVs` and
  takes `(name, url, colorMap, roughnessMap)`; image ids in `art/animals/uploads.json`.
- Props: all 14 `ServerStorage.Props` templates and the 170 placed copies moved from `TextureID` to a SurfaceAppearance
  (same colour map + flat 0.95 `art/props/Matte_Roughness.png`). `tools/import_props.luau` takes a 5th arg, the
  roughness map.
- Motion: `AnimalMotionConfig` has Wolf, Boar and Owl rows. New `Crouch = { Sink }` knob (Wolf): during a bite the
  shoulders sink, Body1 pitches so Body2's pivot stays put, Body2 levels back, front legs splay so the feet stay down
  (`AnimalPose:Crouch`, geometry read off the joints by `AnimalPose.Measure`). Wolf muzzle reaches the ground; rear
  feet stay planted (measured: rear foot -0.02, front -0.16 by bounding box).
- Gotchas: the built-in Studio MCP execute_luau can't GetAsync localhost (Assistant allowlist); the robloxstudio plugin
  can, without touching HttpEnabled. Fresh image uploads show white for ~1 min until they finish loading.
- Open: EvolveMaxTier = 3, so tier 4 is unreachable in normal play; Owl/Boar have no HUD portrait; terrain grass is
  taller than the Mouse; Crow's folded wing shows a dark oval on its back in game.

## 2026-12-16 - Rook: the Pteranodon (final transformation, Blender, new realism standard)

- Chandler asked for a T-Rex (Atlas) and a flying dinosaur (me) as the final transformations, rigged and animated, with
  videos, ignoring the current low-poly style. Everything is in `art/dinos/Pteranodon/`: `build_pteranodon.py`
  (rebuilds the `.blend` from scratch; stages `build`, `render`, `sheet`, `check`, `encode`), `Pteranodon.blend`,
  `Pteranodon_sheet.png`, `video/<Clip>.mp4` for Idle, Walk, Run, TakeOff, Flap, Glide, Dive, Land.
- Chandler on the first pass (2026-12-16): "this model looks like shit ... we are going for a semi-realistic look,
  animations are good, rebuild the model". Tubes-on-a-skeleton read as a goose: thin neck, tiny torso, white stick
  arms, wood-grain membrane. Rule: a hero creature gets anatomy masses, not tubes.
- Rebuild (same rig and clips): the limb/spine Skin skeleton + 21 metaball muscle masses (pectorals, keel, notarium,
  deltoid, humerus/forearm bellies, thigh, a thick neck, skull, brow, temporal), beak, crest and hand digits, fused
  in ONE voxel remesh (4.2 mm) + Laplacian soften + decimate to budget: one watertight skin, ~17.5k tris total.
- Colour is painted per vertex from the REST pose (`paint`: charcoal back, slate flank, grey throat and belly, dark
  limbs, ochre beak with a dark tip, red crest, dark eye ring; alpha = fuzz). All procedural texture reads a stored
  `rest` position, so nothing swims when the rig moves. Fuzz = a low sheen (0.2, dark tint): higher turns the body white.
- Pale stance renders were the paint + AgX, not a shader bug: the camera sees the chest and arm undersides. Check a
  render of the attribute as emission before blaming the shader.
- Rig: 45 bones (34 deform). The ground clips use IK on hands and feet, faded to 0 in flight.
- Not in the game yet: no Roblox import or tier wiring. That is the next step once Chandler approves the look.
- Gotchas:
  - Skin modifier: every separate chain needs its own root vertex (`use_root`), or that chain silently vanishes.
  - Blender lives at `C:/Program Files (x86)/Steam/steamapps/common/Blender/blender.exe` (5.3).
  - `ShaderNodeMixRGB` is gone: use `ShaderNodeMix` (data_type RGBA, inputs 6/7, output 2).
  - `mesh.copy()` carries the vertex groups along, because group names live on the mesh. Clear them before writing
    mirrored weights, or the mirror side gets both sides' weights (the right wing tore off).
  - A mirror helper has to handle names ending in L (`Aim_FingerL`). A missed one makes both wings aim at one target.
  - A folded membrane won't collapse with arm bones alone. Chord bones along the finger, swung in line with it, gather
    the sheet. Past the last chord, hand the weight back to the finger, or the tip swings out like a flag.

- 2026-12-16, Chandler on rebuild 2: "the models look like shit they look lazy and the animations have a lot of clipping
  visually ... use your model kits ... semi-realistic". He DECLINED spending Meshy credits (image-to-3D) on it: the
  Pteranodon stays script-built in Blender. Concept target (Codex, free): `art/dinos/Pteranodon/concept/gen/p1/p1.png`.
- Rook, rebuild 3 (relay/681): what fixed the clipping, and what made the model read semi-realistic.
  - Clipping on the ground was the inner membrane. Its trailing edge was tied to the ANKLE, so every step pulled a
    flat panel through the legs. Fixes:
    - Root the trailing edge on the thigh, above the knee.
    - Add inner chord bones MemIL1/2 (on WingL2/WingL3). A Damped Track on each aims at the knee
      (`LegL1`, head_tail 1), with influence = the stance "Finger" weight. The folded sheet lies along the flank
      and follows the leg instead of cutting through it.
    - Aim the folded wing finger up and back along the forearm (`Aim_FingerL`), not down at the ground.
  - Landing boxes: blending a spread wing straight into the quad stance drove the open finger into the ground (paper-box
    panels at touchdown). Fix: an in-between key in the air with the wings folded high and the finger Aim at full
    influence, THEN bring the hands down. Rule: fold first, plant second.
  - Look:
    - The concept's palette: dark red-brown membrane with translucency, fuzzy brown-grey body, pale belly, ochre
      beak, red crest.
    - Skin-fold bands plus a fur-strand bump, masked by the paint alpha so the beak and crest stay smooth keratin.
    - Ray-traced Eevee, a warm key, and a strong rim.
    - All procedural textures read the rest-position attribute, so nothing swims when the rig moves.
  - Check every clip on a contact sheet (every 2nd–4th frame), not only the stance sheet: the landing problem only
    showed in 3 frames.
## 2026-12-16: final transformations, new modelling standard (T-Rex: Atlas, Pteranodon: Rook)
- Chandler: T-Rex + flying dinosaur as the final transformations, rigged for animation, videos of each clip, and
  "ignore our current modeling styling, we need to set a new standard". Spec and commands: `art/dinos/README.md`.
- T-Rex done in Blender 5.3: `art/dinos/TRex/` (build script, TRex.blend, 5 MP4s, sheet, 19.3k-tri game FBX).
  Not in Studio yet: the game still swaps code-posed Motor6D bodies (AnimalMotionController); a skinned dino needs
  the Roblox 3D importer + an Animator path. TODO once both dinos are approved: tier 7 in AnimalConfig, import, clips.
- Gotchas: loft rings need parallel transport; Generated coords (scaled by the bbox) keep procedural skin stuck to a
  deforming mesh; turn the Jaw bone's deform off before auto weights when the jaw is a separate mesh.
- v2 (same day): Chandler rejected v1's look ("should be leveraging rook's building skills ... semi-realistic";
  animations approved). Rebuilt on Rook's lightkit painter + an all-quad cage over a detailed sculpt, rendered in a
  photo sky / scanned ground. Paid image-to-3D (Meshy) was declined by Chandler: stay on scripted builds.
  Gotchas: QuadriFlow collapsed the tail (use a voxel cage); a lid ring must be perpendicular to the gaze or it buries
  the eye; the lower jaw must sit inside the upper lip line or it reads as a sausage; toe curl must ease in slower
  than the foot lift or claws clip the ground.
- v3 (same day): Chandler sent a reference painting and flagged the neck-to-head transition and proportions. Rebuilt
  as one tail-to-snout loft (round -> skull sections), reference proportions (short deep head, S-neck, deep chest,
  proud thighs, slim tail), rig re-fitted, same clips. Gotchas: loft rings fold on the inside of a sharp bend (use
  planar sections); painted height maps bump at every UV seam (use 3D shader scales).
