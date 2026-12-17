# Attention

Makes a HUD button demand to be pressed. A look mixes any of: spinning sunburst **Rays** behind the button, an icon
**Wiggle**, a scale **Pulse**, the pack's red "!" **Badge** and a breathing outline **Ring**. Harvested from
+1 Log Rolling (the Starter Pack and Rebirth buttons).

| Path | What |
|---|---|
| `ReplicatedStorage/Shared/Config/AttentionConfig.luau` | `Looks` (`Offer`, `Ready`) |
| `ReplicatedStorage/Shared/Modules/Attention.luau` | the class (client only) |

## API (client)

Hud buttons take one from config: `Attention = { Look = "Ready", When = "RebirthReady" }` in a HudConfig button def
(on while the attribute is true; always on without `When`), and `HudController.Attention(name):Set(on)` drives it.
Any other button:

```lua
local Attention = require(ReplicatedStorage.Shared.Modules.Attention)
local rebirth = Attention.new(hud.Rebirth, "Ready")   -- a Looks key or a spec table
rebirth:Set(canRebirth)                              -- idempotent; starts off
```

## Knobs (AttentionConfig.Looks)

- `Offer` (always-on offers): Rays (one layer: two counter-turning layers read as static, 2026-10-18), Wiggle every
  2.6 s.
- `Ready` (something is affordable / claimable now): two ray layers, faster Wiggle, Pulse 1.12x every 0.5 s, Badge,
  Ring (bright outline; the rays alone don't read over a packed grid of colourful buttons; px x0.5 on phones).
- Each piece: `Rays { Image, Color, Transparency, Size (x button height), Period, HideOwn, Layers }`,
  `Wiggle { Every, Angle, Time }`, `Pulse { Scale, Period }`, `Badge`, `Ring { Color, Thickness, Pad, Radius,
  Period, Dim, Touch }`. Add new looks here.

## Studio expectations

The button must be centre-anchored (AnchorPoint 0.5, 0.5) and sized in Scale, since the rays are a sibling placed at
its Position. Wiggle turns a descendant named `Icon`. `HideOwn` hides the button's own Image (for buttons with still
rays baked in). The rays image id was uploaded for +1 Log Rolling: re-upload it to the game's group if it shows blank.

## How to test

Play solo, then in the client command bar run
`require(game.ReplicatedStorage.Shared.Modules.Attention).new(<a centred HUD button>, "Ready"):Set(true)`: rays spin
behind it, it pulses, the icon wiggles, the "!" badge and the yellow ring show. Hide the button: the rays hide with it.
