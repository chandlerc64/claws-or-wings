# DF3 window chrome: iron header strip + iron close button

These replace the GameUI pack's bright silver stud-pattern header and hot-pink close X on every menu window built
from `Main.Upgrades`: Settings, Gear, Class, Smith, Apothecary and Inn. Regenerate the art and the preview with
`python make_window_art.py preview`.

| File | Size | Use |
|---|---|---|
| `header_iron.png` | 1024 × 118 | Header strip in blackened iron: forged grain, a worn top edge, a dark lip, and two rivets at each end. No baked text. |
| `close_iron.png` | 256 × 256 | Close button: an iron plate with a bone X (232,222,200) and a near-black outline (20,16,20), matching `settings_icons/`. |
| `close_iron_pressed.png` | 256 × 256 | Hover and pressed: a touch darker, with the face pressed down onto the lip. |
| `preview_settings_before_after.png` | | The Settings window before and after, painted into the in-game shots (`docs/shots/hud_run885`) on PC and on an 844 × 390 phone. |

## Why these sizes

The pack has no image for either piece, so the art matches the frames' pixel shapes. Measured in `assets/ui/GameUI.json`:
- **`Top`** is 1 × 0.1707 of a window whose `UIAspectRatioConstraint` is 1.48, so its aspect is **8.67**. The strip is
  1024 × 118, also 8.67. On PC the header is drawn about 1076 × 124 px (`ingame_pc_02_settings`), so the strip is close
  to 1:1 there. On a 390 px-tall phone it is about 326 × 38 px.
- The face (`Top.Container`) is 0.914 of `Top`, and the bottom 8.6 % is the darker lip. The strip keeps that split: its
  bottom 10 px is the lip.
- **`Close`** is 0.0802 × 0.689 of `Top`, which is square: about 86 px on PC and 26 px on the phone. The art is 256 × 256,
  the same canvas as the Settings icons.
- **9-slice**, for windows that aren't 1.48:
  - `SliceCenter = Rect.new(40, 14, 984, 104)`, which keeps the rivet caps, the worn top edge and the lip at their size.
  - `SliceScale = Top.AbsoluteSize.Y / 118`.
  - The iron grain repeats along x, so the stretched centre doesn't smear.
  - On the 1.48 windows, `ScaleType.Stretch` is pixel-exact.

## What to change (paths are relative to the window's `Top`, i.e. `window.Top` in `UiPack/Window.luau`)

Header strip (after `Core.Paint(top, def.Color)` in `Window.new`):
- **Add** an `ImageLabel` named `IronStrip` under `Top`:
  - `Image` = the header_iron id, `Size = UDim2.fromScale(1, 1)`, `BackgroundTransparency = 1`
  - `ScaleType = Stretch`, or `Slice` with the values above
  - `ZIndex` one below `Top.Container`, so the title stays on top
- `Top.Container.BackgroundTransparency = 1`. This hides the palette gradient face. The `Text` title inside stays.
- `Top.Container.Textures.ImageLabel.Visible = false`: the stud tile `rbxassetid://89333738374139` (Tile, TileSize 0.07 × 0.65).
- `Top.Container.Effect.Visible = false`: the white diagonal shine stripes.
- `Top.Container.Inner.Enabled = false`: the white inner rim (UIStroke).
- `Top.Container.ImageBg.Visible = false`: the huge faint icon behind the title. Note that `Window.new` currently sets `art.Visible = true`.
- **Optional:**
  - `Top.BackgroundTransparency = 1`. The strip has its own lip, and `Top`'s background is the palette Lip.
  - `UiPackConfig.Menus.<X>.Color = "Iron"`, so `Top.Outer` (the ink stroke, kept) gets the Iron outline.

Close button (`Top.Close`, a TextButton wired by `Core.Clickable`, which only adds `Ui.Feel` and `Activated`):
- `Top.Close.Container.Visible = false`. This hides the pink gradient face, its `Inner` rim and the `X` TextLabel.
- `Top.Close.BackgroundTransparency = 1`. Its background is the lip colour (121,3,7).
- `Top.Close.Outer.Enabled = false`. The art carries its own ink outline.
- **Add** an `ImageLabel` named `Plate` under `Top.Close`: `Size = UDim2.fromScale(1, 1)`, `BackgroundTransparency = 1`,
  `ScaleType = Fit`, `Image` = close_iron.
- Swap `Plate.Image` to close_iron_pressed on `MouseEnter` / `MouseButton1Down` and back on `MouseLeave` / `MouseButton1Up`.

Untouched: the title (`Top.Container.Text`, the live white 3D label), the corner `Icon` and the window body. The corner
icon is still the kit's pale-blue gear on Settings; that's a separate art item if it should change.
