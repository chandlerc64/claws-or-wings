# Topbar

Utility and inventory buttons as **TopbarPlus** icons in Roblox's top bar. Each icon toggles a ClientState menu
and stays in sync with it. Harvested from Fruit Farm (and Steal Treasure's Items / Settings icons).

**Standing rule:** utility and inventory buttons (Settings, inventory toggles, ...) ALWAYS go in TopbarPlus,
never as HUD squares, and keep TopbarPlus's **default grey/white look** (never recoloured). Main game menus
(Shop, Rewards, ...) are HUD buttons (Hud system).

## Files

- `ReplicatedStorage/Shared/Config/TopbarConfig.luau`: `Module` (path under ReplicatedStorage), `Wait`, and
  `Icons` (each `{ Menu, Label, Image, Right? }`; default: Settings on the right).
- `StarterPlayer/StarterPlayerScripts/Game/Controllers/TopbarController.luau`

## TopbarPlus

v3.4.0, vendored in the kit packages at `ReplicatedStorage.Packages.Icon` (merged into every game, pushed with
`tools/push.js`; `packages/VERSIONS.md`). Licence: MPL-2.0 with a credit clause: keep `Icon/Attribute.luau`
unchanged (or credit TopbarPlus in the experience description). If the module is missing the controller warns
once and does nothing.

## API

None. Add an icon in the config and register the menu with `ClientState.RegisterMenu(name, open, close)` in its
controller. Settings and Shop already register theirs.
The Inventory system registers `Backpack`: add
`{ Menu = "Backpack", Label = "Inventory", Image = "rbxassetid://98286148870880", Right = true }`.

## Bridges

None.

## Traps

- Keep the icon and the menu in sync both ways. A menu closed by its own X, or by opening another
  menu, must deselect its icon, or the next click on that icon does nothing. The `"Menu"` listener
  handles this.
- MCP mouse clicks on TopbarPlus icons need the instance path, not coordinates.
- Hide the topbar icons during the tutorial with Tutorial `Gates` if needed. Steal Treasure gated
  `TopbarStandard`, `TopbarCentered` and their `Clipped` variants until "Done".
