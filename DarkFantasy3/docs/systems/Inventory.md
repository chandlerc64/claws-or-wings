# Inventory

A Tool-based inventory in place of Roblox's own backpack, harvested from Steal Treasure, Steal a Halloween Egg
(SAHE, the latest: Preston's rule is every game uses this inventory) and Throw Gems for Dragons (exact-fit thumbnails,
favourite star, click sound). It **ships by default** (a core kit system). It keeps the default
Roblox feel players already know:

- **Hotbar** 1-9 along the bottom: plain dark squares with the key number and a viewport picture (the name
  only when there's no picture), a white outline on the held Tool, the ToolTip on hover. Empty slots show
  ONLY while the panel is open (Preston's call).
- **Panel** right on top of the hotbar, exactly as wide: tabs hanging off its left edge, a title, an
  "Items: 15" count, a search box and one card grid (picture, Title, Sub) that always ends with 20 blank
  "spare" cells as drop room.
- Tap a slot (or press 1-9) to hold / put away. Drag between the hotbar and the panel: onto a hotbar slot
  swaps or moves; onto the panel stores (quick store), and only a drop within 20% of a card's centre swaps
  with that card. The hotbar layout saves in the player's data.
- The panel is a ClientState menu (`Backpack`), toggled by its TopbarPlus icon and the backtick key.

Every item is a real **Tool** the game makes itself. The inventory never builds Tools: it **adopts** each Tool
that lands in the Backpack or the hands and matches one of the game's kinds (`InventoryKinds`).

## Files

| Path | What |
|---|---|
| `ReplicatedStorage/Shared/Config/InventoryConfig.luau` | look and feel: slots, keys, tabs, layout fractions, thumb camera, attributes, `DataKey` |
| `ReplicatedStorage/Shared/Modules/InventoryKinds.luau` | **the game's adapter**: which Tools are which kind, pictures, card text, order (ships one catch-all) |
| `ServerScriptService/Game/Services/InventoryService.luau` | adopts Tools (Kind / LayoutKey / position), saved layout, held / lock attributes |
| `StarterPlayer/StarterPlayerScripts/Game/Controllers/InventoryController.luau` | the GUI: layout from the screen height, tabs, search, menu, number keys |
| `StarterPlayer/StarterPlayerScripts/Game/Inventory/Slots.luau` | client source of truth: hotbar positions + panel Tools, drop targets, spares |
| `StarterPlayer/StarterPlayerScripts/Game/Inventory/ToolSlot.luau` | one Tool's slot / card |
| `StarterPlayer/StarterPlayerScripts/Game/Inventory/SlotDrag.luau` | tap vs drag, ghost, quick store, centred swap |
| `StarterPlayer/StarterPlayerScripts/Game/Inventory/FavoriteStar.luau` | the opt-in favourite star on a slot (kinds with `Favorite`) |
| `StarterPlayer/StarterPlayerScripts/Game/Inventory/Thumb.luau` | pooled pictures: the kind's Icon image, else a ViewportFrame of its Model |
| `ServerStorage/DevTools/InventoryGui.luau` | edit-time builder of `StarterGui.CustomInventory` |

## Install

It is a core system: `new.js` puts it (and its Data / UiKit / Audio / Topbar dependencies) in every new game, and the
Topbar default icons already include the Backpack icon. Older games: `node <kit>/new.js <Game> --add Inventory --dest
<game dir>` or `update.js` (it copies new core systems).

1. Write the game's kinds in `Shared/Modules/InventoryKinds.luau` (below) and its tabs in `InventoryConfig.Tabs`.
2. Push, then build the GUI once in Studio **Edit** mode (execute_luau or the command bar), and again whenever
   you change `Tabs` or `Look`:
   `return require(game.ServerStorage.DevTools.InventoryGui:Clone()).Build()`
3. Playtest: the Roblox backpack is hidden, your Tools show in the hotbar, backtick opens the panel.

## Mapping a game's items to Tools (the adapter contract)

The game's own service makes a real Tool per item (an egg, a snail, a gem stack, a bat) and parents it in the
player's Backpack. The game then writes ONE kind per item type in `InventoryKinds`:

- `Match(tool)` returns the item's id (uid) when the Tool is that type. Put a catch-all `Tool` kind last.
- `Owns(data, id)` / `Owned(data)` read the saved data so a deleted item frees its slot and only NEW items fill
  the hotbar. `Slot = n` pins starter gear.
- `Icon` / `Model` / `ThumbKey` give the picture, `Paint` the card text (rarity, price), `Order` the panel sort.
- Favourites: `Favorite = { Bridge, KeyAttr, Attr }` adds a star. The click fires the game's own `Bridge` with
  `{ Key = tool:GetAttribute(KeyAttr), On = bool }`; the game's service stores it and sets `Attr` on the Tool.
  The inventory never stores favourites or blocks selling; that rule is the game's.
- Config hooks: `HeldAttribute` (player attribute = held Tool, e.g. for a held-pet / held-egg model),
  `LockAttribute` (e.g. `Carrying`), `AmountAttribute` (stack count), `ClickSound`, `Star`.

## API

### InventoryKinds (the game's adapter, shared)

An array; the first kind whose `Match` returns an id wins. Only `Name` and `Match` are required.

| Field | Side | What |
|---|---|---|
| `Name` | both | the Tool's `Kind` attribute, layout-key prefix, what `Tabs[].Kinds` lists |
| `Match(tool) -> id?` | server | is this Tool this kind? `id` is unique per player within the kind (uid, name) |
| `Slot = n` | server | pinned hotbar slot (starter gear); the occupant moves to the first free slot |
| `Owns(data, id) -> bool` | server | still owned? A saved slot whose item is gone frees (on load, and when its Tool is destroyed) |
| `Owned(data) -> { id }` | server | owned at load: those without a saved slot stay in the panel (only NEW items fill the hotbar) |
| `Icon(tool) -> string?` | client | an image id for the picture; far cheaper than a live viewport (nil = use Model) |
| `Model(tool) -> Model?` | client | a fresh model for the picture (nil = `Tool.TextureId`, else the name) |
| `ThumbKey(tool) -> string` | client | picture pool key (default `"<Kind>:<Tool.Name>"`) |
| `Pitch` | client | thumbnail camera pitch override |
| `Favorite = { Bridge, KeyAttr, Attr }` | client | opt-in favourite star (see mapping section) |
| `Paint(tool, card)` | client | fill the panel card's `Title` / `Sub` TextLabels (default Title = Tool.Name) |
| `Order(tool) -> number` | client | panel sort, lower first (LayoutOrder) |

Without `Owns`, a slot frees when its Tool is destroyed outside a respawn (its Backpack / character still
parented). Give `Owns` whenever the game can destroy and later re-make the same item's Tool.

### Server

- `InventoryService.Key(kindName, id) -> "<Kind>:<id>"`
- `InventoryService.ToolOf(player, layoutKey) -> Tool?`
- Tool attributes set on adoption: `Kind`, `LayoutKey`, `position` (hotbar slot, -1 = panel; the client waits
  for it before showing a Tool). Player attribute `InventoryConfig.HeldAttribute` (default `HeldItem`) = the
  held Tool's LayoutKey.

### Client

- `InventoryController.Toggle()`; `ClientState.OpenMenu("Backpack")` / `CloseMenu()` work too.

## Config knobs (InventoryConfig)

`GuiName`, `MenuName`, `DataKey` (default `Hotbar`), `Slots`, `Keys`, `ToggleKey`, `ShowEmptySlots`, `DragStart`,
`SwapCenter`, `SpareCells`, `DisabledFade`, `HeldAttribute`, `LockAttribute` (a player attribute that puts
every Tool away while truthy, e.g. `"Carrying"`; nil = off), `AmountAttribute` (Tool stack count, "x3"),
`ClickSound` (SoundConfig key on slot use / tab press), `Star` (favourite star size and colours), `Tabs` (`{ Name, Icon, Kinds = { Name = true } | nil }`), `CountText`, `Buttons` (header pack buttons left of the search box:
`{ Name, Text, Color, Fire = bridge }`, e.g. Equip Best) + `ButtonSize`, `Layout` (fractions of screen height:
slot 7.2%, panel 38.6%, `MaxWidth` 52% of the width, `MinCell` 40 px), `Card`, `Description`, `Thumb` (exact-fit camera: Yaw, Pitch, Fov, Margin, Ambient, Light, SideRatio), `Look`.

## Bridges

- `SetHotbar` (C->S, declared in InventoryConfig): `{ Layout = { ["1"] = "<Kind>:<id>", ... } }` after a drag.
  The server keeps only whole in-range slots of keys the player has a Tool for, each once.

## Saved fields

`data[InventoryConfig.DataKey]` (default `Hotbar`) = `{ ["<slot>"] = "<Kind>:<id>" }`, defaulted in `OnPrepare`
and cleaned in `OnLoaded` (after every system's defaults, since `Owns` reads them). No Template edit needed.

## Studio requirements

`StarterGui.CustomInventory` from `DevTools.InventoryGui` (above). The look is the plain Roblox-default style
Preston picked for the inventory (not GameUI pack art); everything else stays pack-built.

## Testing

- Give yourself Tools (any Tool in the Backpack is adopted by the catch-all kind), open with backtick, drag
  one to the panel, respawn: it stays in the panel; a new Tool takes the first free hotbar slot.
- Studio's synthetic number keys (1-9) are REFUSED by VirtualInput: test equips by clicking slots.
- MCP mouse coordinates = the GUI's `AbsolutePosition` (IgnoreGuiInset is off); drag with real mouse
  down / move / up, not one click.
- Studio playtests write the real DataStore: clean test layouts out afterwards.

## Traps

- **Never name a child of a GuiButton `Selected`** (or any other property name): the bool property shadows it
  and `frame.Selected.Enabled` errors with "attempt to index boolean". The equipped stroke is `Outline`.
- The panel shows ~3 rows at a time and scrolls; it has no cap (Preston once thought it capped at 20).
- A Tool no kind matches never shows (it never gets `position`). Keep a catch-all kind last if other systems
  hand out Tools.
- A respawn makes a NEW Backpack: the client prunes slots of Tools from the old one (`Slots.Prune`), and the
  server keeps those keys' slots because the old holder is gone.
- Tools / connections made inside a temporary probe Script die with the probe: verify behaviour after a
  respawn, not in the probe's own thread.
- The Roblox backpack CoreGui is disabled by the controller (retried: SetCoreGuiEnabled can fail early).
- Opening the panel is a ClientState menu, so it closes other menus (and the Hud slides its buttons away).
