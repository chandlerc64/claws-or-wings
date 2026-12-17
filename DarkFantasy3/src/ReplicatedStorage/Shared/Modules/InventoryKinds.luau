--[[
	InventoryKinds — THE GAME'S ADAPTER for the Inventory system: what kinds of items it holds. Edit this file
	per game (the kit ships one catch-all kind). Required by InventoryService (server) and the client inventory,
	so it may require shared game modules (configs, model builders) but nothing server- or client-only.
	The game makes its own Tools and puts them in the Backpack; the inventory ADOPTS every Tool whose kind
	matches (first match in list order), stamps it Kind / LayoutKey ("<Name>:<id>") and gives it its saved slot.
	A Tool no kind matches is left alone and never shows, so keep a catch-all last if other systems hand out Tools.

	Per kind (only Name and Match are required):
	  Name                     the Tool's Kind attribute, layout-key prefix and what InventoryConfig.Tabs[].Kinds lists
	  Match(tool) -> id?       server: is this Tool this kind? id = unique per player within the kind (a uid, a name)
	  Slot = n                 server: pinned hotbar slot (starter gear); whatever sat there moves to a free slot
	  Owns(data, id) -> bool   server: still owned? A saved slot whose item is gone is freed (on load, and when its
	                           Tool is destroyed). Without it a slot frees when the Tool is destroyed outside a respawn.
	  Owned(data) -> { id }    server: items owned at load; one without a saved slot stays in the panel rather than
	                           taking a hotbar slot (only NEW items fill the hotbar)
	  Icon(tool) -> string?    client: an image id for the slot / card picture (cheaper than Model; nil = use Model)
	  Model(tool) -> Model?    client: a fresh model for the slot / card picture (nil = Tool.TextureId or the name)
	  ThumbKey(tool) -> string client: pictures are pooled per key (default "<Kind>:<Tool.Name>")
	  Pitch = degrees          client: thumbnail camera pitch (default InventoryConfig.Thumb.Pitch)
	  Paint(tool, card)        client: fill a panel card (card.Title / card.Sub TextLabels); default Title = Tool.Name
	  Order(tool) -> number    client: panel sort (LayoutOrder, lower first; default 0)
	  Favorite = { Bridge, KeyAttr, Attr }
	                           client: opt in to the favourite star on this kind's slots. Attr = Tool attribute the
	                           game's service sets true when starred; KeyAttr = Tool attribute naming the item;
	                           Bridge = bridge fired with { Key, On } when the player toggles (game stores it)
]]
return {
	{
		Name = "Tool", -- catch-all: any other Tool, one slot per Tool name
		Match = function(tool: Tool)
			return tool.Name
		end,
	},
}
