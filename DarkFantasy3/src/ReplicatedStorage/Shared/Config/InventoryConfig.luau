--[[
	InventoryConfig — the inventory (InventoryService / InventoryController): every item is a real Tool in the
	Backpack, shown in a Roblox-style hotbar (1-9: dark squares, number + picture only, white outline when held;
	empty slots only while the panel is open) and a small panel right on top of it, as wide as the hotbar, with
	tabs off its left edge, a title / count / search row and one card grid. Click a slot (or 1-9) to hold it;
	drag between the panel and the hotbar (the layout saves in data[DataKey]).
	WHAT the items are lives in the game's adapter, Shared/Modules/InventoryKinds (which Tools to adopt, their
	thumbnail model, card text, order). This file is only look + feel.
	GUI = StarterGui[GuiName], built in Edit mode by ServerStorage.DevTools.InventoryGui (re-run after editing
	Tabs / Look). The panel is the ClientState menu MenuName: its TopbarPlus icon (TopbarConfig) or ToggleKey.
	Sizes signed off on Steal Treasure (2026-09-30) and Steal a Monster Egg.
]]
local rgb = Color3.fromRGB

return {
	-- The Tool hotbar + panel is OFF in Dark Fantasy 3: items are gear data shown in the Gear window (GearController),
	-- weapons are welded by WeaponService, and no system hands out Tools. StarterGui[GuiName] was never built, so with
	-- this on InventoryController waited on it forever ("Infinite yield possible ... CustomInventory"). To bring the
	-- hotbar back: run ServerStorage.DevTools.InventoryGui.Build() in Edit mode, then set this to true.
	Enabled = false,
	GuiName = "CustomInventory", -- the ScreenGui in StarterGui
	MenuName = "Backpack", -- ClientState menu name (add a TopbarConfig icon with this Menu)
	DataKey = "Hotbar", -- saved layout: data[DataKey] = { ["1"] = "<Kind>:<id>", ... }
	Slots = 9,
	Keys = {
		Enum.KeyCode.One, Enum.KeyCode.Two, Enum.KeyCode.Three, Enum.KeyCode.Four, Enum.KeyCode.Five,
		Enum.KeyCode.Six, Enum.KeyCode.Seven, Enum.KeyCode.Eight, Enum.KeyCode.Nine,
	},
	ToggleKey = Enum.KeyCode.Backquote, -- opens / closes the panel, like Roblox's default

	ShowEmptySlots = false, -- empty hotbar slots only while the panel is open (Preston's call)
	DragStart = 8, -- pixels a press must move to become a drag (otherwise it's a tap: hold / put away)
	-- Quick store: dropping onto a panel card only swaps with it within this fraction of the card's size of its
	-- centre (each way); anywhere else on the panel the item is just stored. Hotbar targets swap anywhere.
	SwapCenter = 0.2,
	SpareCells = 20, -- blank cells always shown after the panel's cards (room to drop things in)
	DisabledFade = 0.6, -- a disabled Tool's picture fades by this much

	-- Player attributes. Held = the held Tool's LayoutKey (nil when empty-handed), for other systems.
	-- Lock (nil = off): while that player attribute is truthy, every Tool is put away and none can be held
	-- (e.g. "Carrying" while carrying something in both hands).
	HeldAttribute = "HeldItem",
	LockAttribute = nil,
	HideWhen = nil, -- a player attribute (e.g. "Racing"): the whole inventory gui hides while it is true
	AmountAttribute = "Amount", -- a Tool attribute: stack count, shown as "x3" when above 1

	-- Panel tabs, top to bottom. Kinds = which InventoryKinds names the tab lists (nil = all). Icon = image id.
	Tabs = {
		{ Name = "Items", Icon = "rbxassetid://98286148870880" }, -- backpack
	},
	CountText = "%s: %d", -- "Items: 15"

	-- Header buttons left of the search box (pack BigButtons): { Name, Text, Color (UiPackConfig palette), Fire = a
	-- bridge the game declares + handles, fired with {} }. e.g. { Name = "EquipBest", Text = "Equip Best", Color = "Green",
	-- Fire = "EquipBest" } (taste: Equip Best lives in the panel header).
	Buttons = {},
	ButtonSize = UDim2.fromScale(0.17, 0.075),

	-- Sizes as fractions of the screen height (slot 7.2% of the height = Roblox-default-ish, panel 38.6% tall,
	-- exactly hotbar-width, directly on top of it; slot-sized tabs off its left edge). MinCell keeps slots tappable.
	Layout = {
		SlotHeight = 0.072,
		PanelHeight = 0.386,
		Gap = 5, -- pixels between slots / above the hotbar / between tabs
		Bottom = 3, -- pixels from the hotbar to the bottom of the screen
		MinCell = 40,
		MaxWidth = 0.52, -- the hotbar / panel never take more of the screen's width (keeps the left HUD clear)
	},

	Card = { Columns = 6, Gap = 6 }, -- panel cards per row (square, shrink to fit)

	-- Hover tooltip (the Tool's ToolTip) over hotbar slots.
	Description = {
		Font = Enum.Font.BuilderSansBold,
		TextSize = 14,
		MaxWidth = 400,
		Padding = Vector2.new(10, 4),
		Gap = 4, -- pixels above the slot
		Lifetime = 15,
	},

	-- Slot / card pictures: a ViewportFrame of InventoryKinds' Model(tool), turned Yaw degrees (+90 when that shows
	-- the thin side), seen from Pitch degrees above (a kind may set its own Pitch), the camera pulled back until the
	-- model's corners just fit the view, x Margin (0.9 = fills 90% of the frame; Preston: viewports, not images).
	-- Light/Ambient/LightDirection are the ViewportFrame lighting (the TGD look, kept bright so dark models read).
	Thumb = {
		Yaw = 30, Pitch = 12, Fov = 30, Margin = 0.9,
		Ambient = rgb(215, 215, 225), Light = rgb(255, 250, 235), LightDirection = Vector3.new(-0.5, -1, 0.6),
		SideRatio = 0.85, -- a yaw that fits closer than this x the best one shows the thin side: turn it 90 degrees
	},

	-- Favourite star (Inventory/FavoriteStar): a kind opts in with Favorite = { Bridge, KeyAttr, Attr } (see
	-- InventoryKinds). Corner star on the slot/card; click or right-click toggles. Size is a fraction of the slot.
	Star = { Size = 0.26, On = rgb(255, 210, 40), Off = rgb(200, 200, 200), OffFade = 0.45 },

	ClickSound = "Click", -- SoundConfig key (Audio system) played when a slot is used or a tab pressed

	-- The look DevTools.InventoryGui builds (the plain Roblox-default style Preston chose over the pack).
	Look = {
		Font = Enum.Font.BuilderSansExtraBold,
		Slot = rgb(20, 20, 20), SlotAlpha = 0.35,
		Panel = rgb(0, 0, 0), PanelAlpha = 0.5,
		Title = rgb(190, 190, 190),
		DisplayOrder = 11,
	},

	-- SetHotbar C->S { Layout = { ["1"] = "<Kind>:<id>", ... } } after a drag.
	Bridges = { "SetHotbar" },
}
