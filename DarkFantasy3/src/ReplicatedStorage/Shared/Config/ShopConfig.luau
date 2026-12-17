--[[
	ShopConfig - the village traders (ShopService on the server, ShopController on the client): the smith buys,
	sells and upgrades gear, the apothecary sells potions, the innkeeper lets you rest. Everything is paid in Gold
	and moves through InventoryService.AddGold / Give / Take (GearService underneath), so it is saved in the profile.

	Each trader is a keeper NPC (a blocky R15 like the players) standing at Stand, facing Face, with a "Talk"
	ProximityPrompt. Talking opens that shop's window (a UiPack menu, UiPackConfig.Menus[Menu]) on the mode tabs
	listed in Modes, and the keeper says its Greeting in a chat bubble. Trades are refused beyond Reach.

	Stand positions are world coordinates in the Dark Fantasy 3 place, taken from Forge's building scripts
	(art/town/build_village.py, build_tavern.py on forge/town-photoreal) and the placements Atlas imported:
	  Smithy     origin (-92, 6.62, 42), yaw -90: behind the anvil (Blender 19, 9.3), between it and the forge
	  Apothecary origin (-48, 7.11, 128), yaw 0:  behind the counter (Blender 18, 6), in front of the jar shelves
	  Tavern     origin (8, 7, 152), yaw 0:       behind the bar counter (Blender 29, 9.5), before the back bar
	The keeper is dropped onto the floor below Stand (a ray from Stand + Drop.Above), so Y only has to be close.
]]
local rgb = Color3.fromRGB

local IDLE = "rbxassetid://507766666" -- Roblox's default R15 idle
local WAVE = "rbxassetid://507770239" -- Roblox's default R15 wave emote

return {
	-- ShopOpen S->C { Shop }                                       you talked to that keeper: open its window
	-- ShopAct  C->S { Shop, Action = "Buy" | "Sell" | "Upgrade" | "Rest", ItemId? }
	Bridges = { "ShopOpen", "ShopAct" },

	Folder = "ShopKeepers", -- Workspace folder the keepers are built in
	Reach = 16, -- studs from the keeper's root a player may trade from (server check; the window closes beyond it)
	Watch = 0.5, -- seconds between the client's "walked away" checks while a shop window is open
	Prompt = { Action = "Talk", MaxDistance = 10, Key = Enum.KeyCode.E },
	Drop = { Above = 6, Depth = 20 }, -- floor ray: starts Above studs over Stand, Depth long

	-- Keeper motion: the idle loops; the keeper waves at a player who comes within Greet.Radius (once per
	-- Greet.Again seconds per player).
	Animations = { Idle = IDLE, Wave = WAVE },
	Greet = { Radius = 14, Again = 40, Check = 0.5 },

	-- The smith upgrades one tier at a time up to Top (Cursed gear can't be forged); it costs Share of the next
	-- tier's price.
	Upgrade = { Top = "Fine", Share = 0.6 },

	Shops = {
		Smith = {
			Menu = "Smith",
			Name = "Brann the Smith",
			Greeting = "Steel for the crypt? Buy, sell, or let me hammer yours finer.",
			Modes = { "Buy", "Sell", "Upgrade" },
			-- Common pieces of every base; the class weapons too (each only works for its class)
			Stock = {
				"IronHelm_Common", "WoolCowl_Common", "Hauberk_Common", "Jerkin_Common", "Robe_Common",
				"Greaves_Common", "Breeches_Common", "Longsword_Common", "Staff_Common", "Daggers_Common",
			},
			Stand = Vector3.new(-82.7, 6.62, 61),
			Face = Vector3.new(1, 0, 0), -- toward the forge arch (east, the square)
			Look = { Skin = rgb(196, 140, 104), Outfit = "Ironbound" }, -- Outfit = a ServerStorage.ClassOutfits set
		},
		Apothecary = {
			Menu = "Apothecary",
			Name = "Mother Wren",
			Greeting = "Draughts for the wounded, tinctures for the drained.",
			Modes = { "Buy", "Sell" },
			Stock = { "HealthDraught", "ManaTincture" },
			Stand = Vector3.new(-30, 7.11, 122),
			Face = Vector3.new(0, 0, -1), -- over the counter to the door (north, the square)
			Look = { Skin = rgb(226, 190, 160), Outfit = "Wizard" },
		},
		Inn = {
			Menu = "Inn",
			Name = "Old Gideon",
			Greeting = "A bed and a hot meal, friend. You look like you need both.",
			Modes = { "Rest" },
			Stand = Vector3.new(37, 7, 142.5),
			Face = Vector3.new(0, 0, -1), -- across the bar to the hall
			-- (Skin only drew a bare default body with the classic face under the tavern's warm light - release
			-- playtest run 828.) The Rogue set: leather, cloak and hood, with its under-suit.
			Look = { Skin = rgb(210, 160, 120), Outfit = "Rogue" },
			Rest = { Price = 10 }, -- refills health and mana
		},
	},

	-- Window text (ShopController). Tabs are the mode names; the title shows your gold.
	Title = "%s   %s Gold", -- shop name, your gold
	Tabs = {
		Buy = { Title = "Buy", Color = "Green" },
		Sell = { Title = "Sell", Color = "Orange" },
		Upgrade = { Title = "Upgrade", Color = "Blue" },
		Rest = { Title = "Rest", Color = "Purple" },
	},
	RowTitle = "%s%s", -- item name, " x3" when you own more than one
	Price = "%s Gold",
	Button = {
		Afford = "Green", -- a price you can pay
		Short = "Red", -- a price you can't
		Sell = "Orange",
		Locked = "Gray", -- the last copy of something you wear (take it off first)
	},
	Rest = { Title = "A warm bed", Text = "Refill your health and mana", Icon = "InnRest" },
	Empty = { Sell = "Nothing to sell.", Upgrade = "Nothing the smith can improve." },
	Worn = "Worn", -- the Sell button on the last copy of an equipped item

	-- Toasts (ShopService -> NotifyService). Emphasis is added in code.
	Toast = {
		Bought = "Bought %s for %s Gold",
		Sold = "Sold %s for %s Gold",
		Upgraded = "Forged into %s",
		Rested = "You wake rested.",
		Poor = "Not enough gold.",
		Wearing = "Unequip it first.",
		RestedFull = "Already rested.",
		Far = "Come closer to trade.",
	},
}
