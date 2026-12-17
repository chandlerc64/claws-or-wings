# UI pack (GameUI): a style + component library, NOT a layout

Every kit screen is built from the GameUI pack's real instances: cloned, recoloured and bound to live data,
never re-drawn in code. GameUI is the kit author's own UI pack, included in the kit with the author's
permission (see the kit LICENSE).

## The rule (read first)

The GameUI pack is a **style and component library**. It shows how windows, headers, buttons, cards, pills and
bars are BUILT: gradients, the studs texture, strokes, GothamSSm fonts and the two-layer 3D text. Copy **how it
is made**, then design the game's own layouts.

- It is **not a layout to fill.** Start from the game's feature list, decide the HUD elements and window
  sections, then build each from pack components. If the game has no feature for a pack slot, the slot does
  not appear.
- **Never repurpose a pack slot.** Retired on Fruit Farm for exactly that: the level bar used as rebirth
  progress, the +5/+10/+25 Levels buttons used as cash packs, the Friend Boost line, the VerifiedBoost /
  BottomRight multiplier strip, the top Shop / My Base / Upgrades nav bar, Season Pass and Stock Shop.
- **Build from the smallest piece.** `UiPack/Widgets` and `UiPack/Parts` clone ONE pack piece (a square
  button, a price button, a stat row, a well) and restyle it. Positions, sizes and anchors live in the game's
  config (`HudConfig`), never in the pack's frames. `HUD`, `Main.Pass` and `Main.StockShop` are never cloned
  whole.
- **Utility and inventory buttons go in the Roblox topbar** with TopbarPlus (Topbar system, default grey/white
  look), never as pack HUD squares.
- **Main HUD buttons are vertically centred on the left** (AnchorPoint (0, 0.5), Y 0.5), and **hidden while any
  window is open** (HudConfig.HideOnMenu).
- The bottom-left HUD shows **only the main currencies**, packed tight, at the pack's proportions (its CashFrame
  is about 0.06-0.08 of the screen height); "+$N" floats pop clear of the other stats; status chips go
  bottom-right.
- **Locked features keep their normal colour** (never grey) and explain the lock with a Notify toast, then
  toast again on unlock (HudConfig.Locks).
- **Windows:** keep the pack's shell and component style; contents fit the game's features. Every window's
  BODY is centred on screen (side tab columns hang off the right), and all windows share **one size family**
  (0.6 of the screen height like Shop / Index / Daily; no tiny odd-one-out windows).
- **Shop = one vertical scroll with section headers, no side nav** (Shop system, `ShopUiConfig.Sections`),
  consistent card sizes.
- **One ray layer per frame.** Art with spinning rays (`UiPack.Art`, `spec.Rays`) hides the pack's static rays
  in the same frame (`Art.Replace`). Without `Rays`, the pack's single static rays stay.
- **Preload, never pop in.** The Loading system preloads the pack's images and the game's meshes (its staged
  `LoadingConfig`); every view builds its viewports ahead of time (Shop / Rewards / offer popup at Start, an Index with
  `IndexView:Prebuild(PerFrame)`), so opening a window only toggles visibility. A tab / category change scrolls
  its list back to the top.

## The default kit HUD (Hud system, HudConfig)

```
[Daily Rewards]
[    Shop     ]                   (Settings: TopbarPlus icon, right)
12 gems
$786 [+]                          [chips]
```

ScreenGui `Hud` holds transparent groups sized as a share of screen HEIGHT (`SizeConstraint RelativeYY`):
`Left`, `Stats`, `Status` (+ any a game adds with `HudController.Group(name)`). Celebration targets
(`UiPackConfig.Targets`) and tutorial gates use those paths (`Hud.Stats.Cash`, `Hud.Left`, ...).

## HUD components (`UiPack/Widgets`)

Each is `Widget(spec, props)`. `spec` is the content and `props` is the placement (`Parent`, `Name`,
`Size`, `Position`, `AnchorPoint`, `LayoutOrder`). `spec.OnClick` makes it a button.

| Call | Pack piece cloned | Spec |
|---|---|---|
| `UiPack.Square` | `HUD.Left.Index` | `Color, Icon, Text` |
| `UiPack.Wide` | `HUD.Left.Daily` (badge removed) | `Color, Icon, Text` |
| `UiPack.Offer` | `HUD.Right.X2Money` | `Color, Text, Price` |
| `UiPack.Gift` | `HUD.Right.StarterPack` | `Icon, Text, Price, Rays` |
| `UiPack.Cash` | `HUD.BottomLeft.CashFrame` | `Gradient, OnPlus` |
| `UiPack.Chip` | `HUD.BottomRight.CashBoost` | `Icon, Text, Gradient` |
| `UiPack.ValuePill` | `Main.Rebirth.Main.Middle.Bar` (fill removed) + two 3D labels | `Icon`; returns `.Value` and `.Timer` |
| `UiPack.StatRow(image, gradient, props)` | `HUD.BottomLeft.RebirthFrame` | |
| `UiPack.SetLabel(widget, text)` | | Sets the 3D label of any widget |

## Where the pack lives

| Copy | What it is |
|---|---|
| `assets/ui/GameUI.json` | **Source of truth on disk.** Every instance with every non-default property, attribute and tag. `new.js` copies it into each game (UiPack system `assets/`). |
| `tools/ui_import.lua` | Loader: JSON -> instances (default `ReplicatedStorage.UiPack`). Round-trip verified: 2068 descendants, 0 property mismatches. **The game's first `tools/push.js` push runs it** when `ReplicatedStorage.UiPack` is missing (serve.js + sync.js must both run). |
| `tools/ui_export.lua` | Serialiser: Studio GUI tree -> JSON, POSTed to `tools/sync.js` `/assets/<path>`. Properties are listed by ReflectionService (serialised and writable); only non-defaults are written. |
| `ReplicatedStorage.UiPack` | Runtime template store (a ScreenGui holding `HUD` + `Main`). `Shared/Modules/UiPack` clones from it. |
| `StarterGui.GameUI` | Only in a place where the pack was authored or edited by hand. Keep it **disabled** so the placeholder HUD never shows in play. |

Run snippets: see the header of each tool. `sync.js` serves `GET|POST /assets/<path>` next to `/src`.
To change the pack: edit a copy in `StarterGui.GameUI`, run `ui_export` (writes `assets/ui/GameUI.json`), then
`ui_import` (rebuilds `ReplicatedStorage.UiPack`). Push never replaces an existing UiPack.

## Style tokens (sampled from the pack)

- **Fonts**
  - GothamSSm ExtraBold (`rbxasset://fonts/families/GothamSSm.json`) everywhere.
  - Close-button "X" uses `rbxassetid://12187370747` Heavy.
  - The Robux glyph is `U+E002`, prefixed to prices with no space (`UiPack.Robux(99)`).
- **3D text** ("TEXT3D")
  - The base TextLabel is dark (ink `25,25,25`, or a dark tint of the colour), with a ScaledSize `Outer` stroke at 0.06-0.08.
  - Its child TextLabel `Color` is white at Position y 0.45-0.47 (nudged up).
  - The top layer may carry a vertical UIGradient, e.g. green `255,255,0 -> 21,255,0`.
  - Set both layers with `UiPack.Text`.
- **Skinned button / face** (no UICorner on HUD buttons: square, Miter joins)
  - The button's own `BackgroundColor3` is the darker **lip**.
  - `Outer` UIStroke: Border, ScaledSize 0.03-0.05, dark tint.
  - `UIShadow` glow (BlurRadius 20 px, pastel of the colour).
  - Child `Container` (Size 1 x 0.93-0.955, anchored centre) is the face. It is white with a vertical UIGradient (Rotation 90) and contains:
    - `Inner` UIStroke: white, 0.33 transparency, 0.02-0.07 ScaledSize, BorderStrokePosition Inner. Price buttons add a white -> colour gradient.
    - `Textures/ImageLabel`: tiled studs `rbxassetid://70699239093270`, 0.33, with a gradient fade `NS 0.642 -> 0` and UICorner 0.1.
    - `Effect`: white 0.5 frame with diagonal stripe transparency (Rotation 41 on HUD, 21 on buttons). This is the shine.
    - `ImageBg`: the icon again at 0.49 transparency, huge and offset top-left.
- **Window body**
  - Black at BackgroundTransparency 0.5.
  - `Inner` stroke: white, 0.65, 0.005 ScaledSize.
  - `Outer` stroke: black, 0.008.
  - UIAspectRatioConstraint: 1.48 (Shop, Upgrades, Index) / 1.775 (Daily, Pass) / 1.597 (Rebirth).
- **Header `Top`**
  - Size 1 x 0.171, lip background, skinned `Container` (studs TileSize 0.07 x 0.65), Outer 0.045.
  - Left-aligned 3D title.
  - `Icon` overhangs the top-left corner (0.147 x 1.494 at -0.023, -0.29).
  - Red `Close`: pink gradient `255,114,199 -> 255,0,4`, lip `121,3,7`, inner rim with a white -> `255,139,141` gradient, UICorner 0.1, Heavy "X".
- **Wells** (cells, rows, odds frames): black at 0.5-0.75, `Outer` stroke 0.025-0.04 and a white `Inner` at 0.33.
- **Palettes** (`UiPackConfig.Colors`, Top -> Bottom gradient / Lip / Outer / Shadow)

  | Palette | Gradient | Lip | Outer | Shadow |
  |---|---|---|---|---|
  | Green | 255,255,0 -> 21,255,0 | 7,138,0 | 27,39,0 | 170,255,127 |
  | Red | 255,0,140 -> 255,0,4 | 138,0,0 | 39,0,6 | 255,85,127 |
  | Pink (close) | 255,114,199 -> 255,0,4 | 121,3,7 | | |
  | Orange | 255,234,0 -> 255,106,0 | 166,83,0 | 39,34,0 | |
  | Purple | 234,0,255 -> 106,0,255 | 99,0,138 | 21,0,39 | |
  | Blue | 144,235,253 -> 7,126,254 | 0,71,138 | 0,39,38 | |
  | Gray (claimed) | 190 -> 75 | 63,63,63 | | |
  | Silver (Common tab) | 253 -> 136 | | | |
  | Dark (Secret tab) | 138 -> 49 | | | |
  | Rainbow | 234,0,255 > 255,0,140 > 255,234,0 > 0,238,255 > 234,0,255, Rotation -160 | | | |

  Pieces with an ink (`25,25,25`) lip keep it when repainted: tabs, Rebirth buttons, X2 offers.
- **Rays** `rbxassetid://98508264222687` (sunburst, also the HUD Starter Pack background).
- Pack icons (glossy) are listed in `UiPackConfig.Icons`: shop basket, ticket, rebirth, book, calendar, upgrades, cash, clover, gift, crate, arrow, verified, lucky block, check, clock, backpack.

## Component catalogue (paths under `UiPack`)

| Template key | Path | What |
|---|---|---|
| `WideButton` | `HUD.Left.Daily` | Wide skinned button: 3D left label, ImageBg, `Notification` "!" badge |
| `SquareButton` | `HUD.Left.Index` | Icon square with a 3D name over its bottom edge |
| `Badge` | `HUD.Left.Daily.Notification` | Red pill bubble with "!" |
| `StatRow` | `HUD.BottomLeft.RebirthFrame` | Icon + 3D gradient number |
| `CashRow` | `HUD.BottomLeft.CashFrame` | Cash amount (green 3D) + small "+" square |
| `StatText` | `HUD.BottomLeft.RebirthFrame.Amount` | A bare pack 3D label |
| `Chip` | `HUD.BottomRight.CashBoost` | Icon + small 3D caption |
| `OfferButton` | `HUD.Right.X2Money` | Rainbow offer button with a green 3D price under it |
| `GiftButton` | `HUD.Right.StarterPack` | Rays ImageButton + gift, name, price |
| `Window` | `Main.Shop` | Window shell: Top + `Scrolling` (wrapping list + `_` spacer) |
| `TabColumn` / `Tab` | `Main.Index.Buttons(.Container.Common)` | Right-hand rarity tab column / one skinned tab |
| `Card.Offer` | `Main.Shop.Scrolling.ExclusiveOffer` | Rainbow crate card: art, `=`, 5 odds wells (Chance / Icon / ItemName), 2 price buttons (Price, OldPrice, Text caption) |
| `Card.Starter` | `...StarterPack` | Purple: art, `+`, 3 item wells (Amount / Icon / Time/Name), VALUE!, Buy with OldPrice |
| `Card.Wide` | `...ServerLuck` | Art, Title, `x1 -> x2` row, Desc, Buy |
| `Card.Half` | `...X2Money` | Half width: art, Title, Desc, Buy |
| `PriceButton` | `...X2Money.Button.Buy` | Green price button |
| `DayCard` / `BigDayCard` | `Main.Daily.Main.2` / `.7` | Skinned day card: Day, Icon, ItemName, `Claim` pill; card 7 is tall, with a rotated "OP" tag |
| `Pill` | `Main.Daily.Main.2.Claim` | CLAIM / CLAIMED / LOCKED pill |
| `Cell` | `Main.Index.Main.Scrolling.Item` | Index well: Icon (art on rays), 3D Name |
| (Index) | `Main.Index.Main.Percentage` | Hidden progress bar under the window |
| `Row` | `Main.Upgrades.Scrolling.Template` | Upgrade row: Title on the border, IconFrame, Middle (before / arrow / after), Buttons (Cash, R$) |
| `Bar` | `Main.Rebirth.Main.Middle.Bar` | Dark bar with an orange `Progress` fill |
| `BigButton` | `Main.Rebirth.Main.Bottom.Rebirth.Btn` | Chunky ink-lipped 3D-text button |
| (not used) | `HUD.Bottom.*`, `HUD.Top.*`, `HUD.BottomLeft.Boost`, `Main.Pass`, `Main.StockShop` | Level bar, level buttons, top nav bar, Friend Boost, season pass, stock rows. Never repurposed: a game builds its own HUD from the components above. |

## UiPack API (`Shared/Modules/UiPack`, config `UiPackConfig`)

- **Core**
  - `Get(name)`: clone by template key or raw path.
  - `Screen(name, order, parent?)`
  - `Hud()`: the empty ScreenGui "Hud" that the Hud system's groups go in.
  - `Text(label, text)` and `TextGradient(label, kind?)`
  - `Face(gui)` and `Paint(gui, palette)`
  - `Clickable(button, fn)`: sets Active, applies the kit feel and the click sound. Inside a UIListLayout it moves the button into a same-size slot so hover never reflows.
  - `Badge(gui)` and `Dim(gui, on)`
- **Widgets**: see the HUD components table above.
- **Parts**
  - `Button(kind, text, fn, props)` and `PriceButton(kind, text, fn, props)`
  - `Robux(n)` and `SetText(button, text)`
  - `Pill(kind, text, fn, props)` and `SetPill(pill, kind, text)`
  - `StatRow(image, textKind, props)`
  - `Bar(props)` and `SetBar(bar, share)`
  - `Card(kind, props)`, `DayCard(big, props)`, `Cell(props)`, `Row(props)`, `Place(gui, props)`
- **`UiPack.Window(menu, { OnClose, Parent })`** builds a shell from `UiPackConfig.Menus[menu]` (Source, Color, Title, Icon, Extra, Tabs).
  - It provides `.Frame`, `.Panel`, `.Top`, `.Extra` and `.Column`.
  - Methods: `SetTitle`, `SetTabs(defs, onSelect)`, `Select`, `Highlight` (light a tab without onSelect), `TabBadge`, `Open`, `Close`, `Center`.
  - The window BODY is centred on screen; a side tab column hangs off its right (`Center`, re-run on every size change).
  - Windows grow by `Compact` on viewports shorter than `CompactHeight`.
- **`UiPack.Art`**
  - `new` / `Replace(icon, spec, group)`: viewport model piles, a single model, or an image, on rays.
  - `SetActive(group, on)`: only open pages spin.
  - Art with `spec.Rays` hides the frame's static pack rays: ONE ray layer per frame.
  - `Silhouette`
- **`UiPack.Celebrate.Play(root, opts)`**: confetti plus icons flying into a HUD stat. Real-money buys ONLY.
- **`UiPack.ClaimBurst.Play(root, card, opts)`**: a FREE claim on its card: punch, glow + rays, shine, "+amount"
  pop, icons into the HUD stats. No confetti (`UiPackConfig.Claim`).

Window views (`Shared/Modules/PackViews/*`) contain no game logic, so the edit-mode previews can feed them fake data:

- `ShopView` + `ShopCards`
- `RewardsView`
- `RebirthView`
- `IndexView`
- `UpgradesView` (an upgrades list; Settings uses it too)

## Kit mapping

| Pack piece | Kit system | Code |
|---|---|---|
| HUD components (`Widgets`, `StatRow`) | Hud: the game's own lean HUD (left menu buttons, bottom-left currencies + cash, bottom-right chips) | HudController, HudStatsController, HudStatusController, HudConfig |
| (TopbarPlus, not the pack) | Settings / inventory toggles in the Roblox topbar | TopbarController, TopbarConfig |
| `Main.Shop` shell + cards | Shop: ONE vertical scroll, section headers, Starter / Offer / Wide / Half cards | ShopController, PackViews/ShopView + ShopCards, ShopUiConfig |
| `Main.Shop` shell + one card | One-time offer popup (menu `ShopOffer`) | ShopOfferController |
| `Main.Daily` | Rewards: Daily ladder + Playtime gifts on the same cards, CLAIM ALL | RewardsController, PackViews/RewardsView, RewardsUiConfig |
| `Main.Upgrades` | Settings rows (description, ON/OFF), opened from the TopbarPlus icon | SettingsMenu, PackViews/UpgradesView |
| `Main.Rebirth` / `Main.Index` / `Main.Upgrades` | Generic views for a game's own rebirth / collection index / upgrades | PackViews/RebirthView, IndexView, UpgradesView |
| `HUD` as a whole, `Main.Pass`, `Main.StockShop` | Never cloned as a layout | - |

Fonts in `UIConfig.Fonts`, `NotifyConfig` and world billboards use the pack's GothamSSm ExtraBold, so toasts,
tutorial markers and signs match. Tutorial gates point at the `Hud.<Group>` paths.

## Previews and verification

- `tools/ui_preview.lua` swaps a clone of `Shared` in while requiring, which avoids execute_luau's stale cache.
- `tools/ui_previews.lua` shows every window with fake states: `run(Http, "Rewards", { Tab = "Playtime" })`, then `run(Http, "Clear")`.

## Traps

- Pack buttons ship with `Active = false`: always go through `Clickable`.
- Never index a pack child called `Name` with a dot (`cell.Name` is the property). Use `FindFirstChild("Name")`.
- Pack HUD buttons share LayoutOrder, so a UIListLayout sorts them by name. Set LayoutOrder yourself.
- Shop rows are Frames with a UIAspectRatioConstraint (DominantAxis Width) and Size height 100000 px, so
  the WIDTH decides the height (FitWithinMaxSize). The canvas = UIListLayout.AbsoluteContentSize + room.
- A window's pop-in UIScale skews AbsolutePosition: place scrolls before `Window:Open()` and again once it
  settles (ShopView.Open).
- Never read a 3D label as `gui.Container.Name`: that is the Name property. Use `UiPack.SetLabel`.
- Strokes are ScaledSize fractions, not pixels.
