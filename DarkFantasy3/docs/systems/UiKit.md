# UiKit (core)

The UI kit every screen is built from, in the Studs UI Pack look (code reskin), harvested from Steal
Treasure. `Ui.X` is the whole kit: `Ui` falls through to `UiSkin` -> `UiMotion` -> `UiCore`.

## Files

| File | What |
|---|---|
| `Shared/Modules/UiCore` | `Make(class, props)` (Parent set last), `Screen(name, order)`, `Fit(container)`, `Tween`, `BounceScale`, `Rest`, `Pop`, `Lighten/Darken` |
| `Shared/Modules/Ui` | `Label`, `Icon/IconId`, `Feel(button, target?)` (marks the `Feel` attribute; Audio's button audit skips marked buttons), `Button` + `SetText`, `Panel`, `Cell`, `Window`, `StatText` + `SetStatText`, `Stat`, `IconButton`, `Badge`, `List`, `Aspect`, `Grid`; `Ui.OnClick` hook |
| `Shared/Modules/UiSkin` | `Skin(gui, colour, corner, shine)` -> Face, `SetColor`, `SetOutline`, `Corner`, `Stroke`, `Rim`, `Gradient`, `Sunburst` |
| `Shared/Modules/UiMotion` | `Open`, `Close` (per-gui token), `Stagger(container, {Delay, Tilt})`, `Sway`, `Pulse` |
| `Shared/Modules/RarityText` | `Apply(label, rarityName)`: rarity gradient, tagged `RarityShimmer` when it shimmers; disables a pack label's own gradient |
| `Shared/Modules/RevealLabel` | `Make(anchor, lines)`: multi-line reveal billboard (`{Text, Rarity?, Color?, Paint?, Height?}`) |
| `Shared/Modules/WorldLabel` | `Apply(billboard, UIConfig.WorldLabels.X)`: world-sized billboard (tag `WorldLabel`) |
| `Controllers/WorldLabelController` | sizes every `WorldLabel` billboard in px each frame: `studs * vpH / (2 tan(fov/2)) / max(dist, Near)`; tag-signal set, skips labels behind the camera, writes Size only when it moves a pixel |
| `Controllers/RarityShimmerController` | slides every `RarityShimmer` gradient |
| `Controllers/SurfaceTextController` | gives every SurfaceGui text a ScaledSize stroke (`UIConfig.SurfaceText.Stroke`) |
| `Controllers/StudTilesController` | keeps a pack's tiled studs square on a hand-made ScreenGui (off unless `UIConfig.StudTiles.Gui` is set) |
| `Shared/Config/UIConfig` | every knob below |

`Emphasis` (rich-text word colours) ships with **Notify**; `NumberFormat` ships with **Data**.

## Usage

```lua
local Ui = require(ReplicatedStorage.Shared.Modules.Ui)
local screen = Ui.Screen("Shop", 5)
local window, body = Ui.Window(screen, "SHOP", function() Ui.Close(window) end, Ui.WindowSizes.Large, "Blue", "CoinStack")
Ui.Button({ Size = UDim2.fromOffset(220, 70), Text = "BUY", Color = "Green", Parent = body, ZIndex = 3 }, onBuy)
Ui.Open(window)
Ui.Stagger(grid, { Delay = 0.15, Tilt = 8 })
```

## Config knobs (UIConfig)

- `Design` 1280x720, `MinScale` 0.62, `MaxScale` 1.6: the Fit scale is `clamp(min(vpX/1280, vpY/720))`.
- `Fonts.Title/Body` (GothamSSm ExtraBold, the UI pack font), `Colors`, `Skins` `{Top, Bottom, Lip}` (pack gradients; any other Color3 derives Lighten .45 / Darken .45).
- Surface: `Texture` 70699239093270 tile 46 @0.33, `Sunburst` 98508264222687 (12 s/turn), `Corner` 8, `Stroke` 3, `Rim` 3 @0.4, `Lip` 5, `TextStroke*`, `WellTransparency` .28, `CellTransparency` .72.
- `Icons`: the pack's "Outline 256" uploads (the kit author's account). Add game icons here.
- `Window` (TitleHeight 88, CenterX .57, CenterY .56, IconSize 118, `Sizes`), `Tween`, `ButtonFeel` (Hover 1.08 / Press 0.92), `Motion` timings.
- `Rarities` `{Color, Gradient, Shimmer}` + `RarityShimmer.Speed`; `RevealLabel` (Size 10x3.4 studs, Lift 1.4, Lines .55/.5/.4).
- `WorldLabels` kinds (Size studs, Near), `SurfaceText.Stroke` .08, `StudTiles {Gui, Folder}`.

## Studio-side expectations

- Nothing required: every surface is built in code. Icons / textures are the kit author's uploads; a game on
  another account needs its own.
- If the game uses the purchased pack's OWN instances (clone `StarterGui.GUI` frames instead), set
  `UIConfig.StudTiles.Gui = "GUI"`, wire pack buttons through `Ui.Feel` and set `Active = true` (pack buttons
  ship `Active = false` so `Activated` never fires).

## Traps

- **Never put a responsive UIScale on a full-screen root**: `Fit` each anchored container about its own AnchorPoint.
- **One UIScale per gui**: bounce/pop a fitted container through its Fit (`BounceScale` returns it).
- **Pass Button ZIndex >= the panel Face's ZIndex** or it renders behind.
- Recolour skinned guis only via `Ui.SetColor` / `Ui.SetOutline` (they carry several UIStrokes).
- `UIListLayout` defaults to Name order: always use `Ui.List` (forces LayoutOrder).
- Inside a UIListLayout, `Stagger` wraps cells in a "StaggerSlot" frame (list reflow flicker); grids don't need it.
- Never AutomaticSize a ticking label (TextBounds collapses and flickers); fixed TextScaled boxes.
- Fixed-px BillboardGuis "grow when far": use `WorldLabel` (UITextSizeConstraint / DistanceLowerLimit don't cap them).
- `IconPick.Image`: a pick's `Fallback` may name another pick (chained), else a `UIConfig.Icons` key.
- `RarityText.Apply` is idempotent - safe in refresh loops (no animation reset).
