# UiPack (core)

Every screen in a kit game is built from the **GameUI pack**: real pack instances cloned from
`ReplicatedStorage.UiPack`, recoloured and bound to data, never redrawn in code. GameUI is the kit author's own
UI pack, shipped with the kit by permission. Harvested from Fruit Farm. Full catalogue, style tokens and traps:
`docs/UI_PACK.md` (copied into every game).

**The pack is a style + component library, not a layout:** design each game's own HUD and windows from its
components (only the features the game has; never repurpose a pack slot). Standing rules: `docs/UI_PACK.md`
"The rule".

## Files

| Path | What |
|---|---|
| `assets/ui/GameUI.json` | the pack on disk (copied to the game's `assets/ui/`) |
| `Shared/Config/UiPackConfig.luau` | Root, Leftovers (template art every clone blanks), Templates (pack paths by role), Colors (palettes), Text gradients, Icons, Windows, Art, Preload, Celebrate, Claim (ClaimBurst), Menus (window shells, one size family), Targets (HUD fly targets: `Hud.<Group>.<Name>`), Badge, Dim, Pulse |
| `Shared/Modules/UiPack/init.luau` | `UiPack.*` = Core + Parts + Widgets, `UiPack.Window(menu, opts)`, `UiPack.Art`, `UiPack.Celebrate`, `UiPack.ClaimBurst` |
| `Shared/Modules/UiPack/{Core,Parts,Widgets,Window,Art,Celebrate,ClaimBurst}.luau` | the API (headers list every function). Widgets = HUD components: `Square`, `Wide`, `Offer`, `Gift`, `Cash`, `Chip`, `ValuePill`, `SetLabel`. Window centres the body (tab column hangs off the right). Art with Rays hides the frame's static rays (one ray layer) |
| `Controllers/WorldSignController.luau` + `Shared/Config/WorldSignConfig.luau` | floating signs over world spots (shop / sell / upgrade stands): UiKit WorldLabel sizing + the pack's 3D gradient title, icon, subtitle, bob. Add a `Signs` row, nothing else |
| `Shared/Modules/PackViews/{RebirthView,IndexView,UpgradesView}.luau` | generic windows for a game's own rebirth / collection index / upgrade rows. UpgradesView rows can carry 3D art (`Art` = an Art spec), a second button (`OnSecond`, e.g. SELL), a strip of mini models (`SetStrip`: an egg's pets + odds), and render into any frame (`new(nil, { List = frame })`: SurfaceGui signs). IndexView: `Prebuild(UiPackConfig.Preload.PerFrame)` its viewports once the save has loaded; a tab change scrolls to the top; `OnCell` re-lays-out each fresh cell, `OnTab` fires on every band change. RebirthView: `Icon` (the value tiles' art), `Tile` (a palette + spinning sunbeams, `RebirthTile`), no `OnSkip` = no skip button |
| `docs/UI_PACK.md` | component catalogue, style tokens, kit mapping, traps |

The kit tools that go with it (in every game's `tools/`): `ui_import.lua`, `ui_export.lua`, `ui_preview.lua`,
`ui_previews.lua`, and `sync.js`'s `/assets` route.

## Install

Automatic: the game's first `node tools/push.js` + push snippet builds `ReplicatedStorage.UiPack` from
`assets/ui/GameUI.json` (both `serve.js` and `sync.js` must be running). Manual re-import: the snippet in the
`tools/ui_import.lua` header.

## Using it

```lua
local UiPack = require(ReplicatedStorage.Shared.Modules.UiPack)
local window = UiPack.Window("Upgrades", { OnClose = ClientState.CloseMenu }) -- shell from UiPackConfig.Menus
local buy = UiPack.PriceButton("Green", UiPack.Robux(99), function() ... end, { Parent = window.Panel })
UiPack.Paint(buy, "Purple")
```

Add a window: its OWN `UiPackConfig.Menus` entry (Source = the pack window to clone, Color, Title, Icon, Tabs?) -
colour, icon and title chosen for THIS window and matching the button that opens it (HUD Menu buttons inherit them;
never reuse another window's entry) - and a PackView module with no game logic (so `tools/ui_previews.lua` can feed it fake data).

## Celebrate (real money) vs ClaimBurst (free)

Standing rule (Preston): **confetti ONLY on real-money buys**; a free claim gets heavy layered feedback instead.

- `UiPack.Celebrate.Play(root, { From?, Images, Target?, OnArrive?, Confetti?, Flash?, Tune? })`: sunburst flash,
  confetti, icons bursting out and arcing into a HUD stat. `Flash = false` skips the sunburst; `Tune` overrides any
  `UiPackConfig.Celebrate` number for one play. Knobs: `Celebrate` (`Flyers`, `FlyerSize`, `Spread`, `SpreadTime`,
  `Hold`, `Stagger`, `FlyTime`, `Arc` = { min, max } px the path bows up, `BurstSize`, `BurstTime`, the confetti
  numbers, `Touch`). `Celebrate.Centre(root, gui)` = the gui's centre in root's space.
- `UiPack.ClaimBurst.Play(root, card, { Color, Label?, Fly = { { Image, Target? } }?, OnArrive = fn(target, n)? })`:
  the free-claim moment on the claimed card: a punch (up, dip, elastic home on its UIScale), a glow + two
  counter-rotating ray layers in `Color` behind the card, a shine sweep over its face, `Label` (the card's amount
  line) copied as a rising "+amount" pop, and the reward icons arcing into each `Target` (Celebrate with `Claim.Fly`,
  no flash, no confetti). `OnArrive(target, n)` runs per landed icon, n = 1, 2... per target (raise a tick's pitch
  per n; release a held HUD stat on n == 1). Non-interactive, gone by ~1.4 s. Knobs: `UiPackConfig.Claim` (`Punch`,
  `Glow`, `Rays`, `Shine`, `Amount`, `Fly`, `Z`; Ride a Monster's tuned numbers) and `Icons.Glow`.

## Traps

- A card inside a wrapping UIListLayout / UIGridLayout (the pack's day grid): a Size squash reflows its neighbours
  and art parented into the grid joins the layout. ClaimBurst squashes on the UIScale only and puts its glow beside
  the layout frame, one ZIndex under it.
- Overlapping bursts on one card (CLAIM ALL): ClaimBurst keeps the card's home ZIndex and restores it only when the
  last burst ends, so a lifted ZIndex never becomes the new "home".
- Never leave `Confetti` on for something free: Rewards uses ClaimBurst, Chest and Offline pass `Confetti = false`.

## Polish carried over from shipped games

- `UiPack.Get` blanks every pack button's default "Button" text once and hides `Leftovers` art (`ImageBg`) in each
  clone: stray faint rebirth / clover emblems read as bugs. Code that wants the faint art sets Image + Visible.
- `Text` / `TextGradient` only write when the value changes (safe to call every frame).
- `Window:Fit` grows windows on short screens (`Compact` 1.1), then shrinks them until the whole window, side tabs
  and header icon included, fits `FitMargin` (0.9) of the screen; refits a frame after opening. Menus take
  `TabHeight` and `Lift`.
- `Celebrate` halves confetti / flyers on touch-only screens and lets the burst shrink to 0.5 (`Celebrate.Touch`).
- `Art` frames models closer (`Art.Fit` 1.04, `Art.Depth` 0.4: pets read tiny at 1.25 / 1); `Art.Replace` makes a
  card's faint `ImageBg` follow the new image, or hides it under a model.

## Previews

`tools/ui_previews.lua` in edit mode: `run(Http, "Shop" | "Rewards" | "Rebirth" | "Upgrades" | "Settings" |
"ShopOffer" | "Clear", opts)`, then `screen_capture`.
