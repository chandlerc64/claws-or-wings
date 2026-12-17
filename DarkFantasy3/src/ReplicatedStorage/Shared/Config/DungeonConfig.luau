--[[
	DungeonConfig - dungeon runs through the village DungeonGate (DungeonService on the server, DungeonController on
	the client). Plan items 5 and 9.

	Kits: every dungeon is a kit (Kits below): a placed source (Forge's room kit, imported into Workspace[Source.Folder])
	plus its rooms, arrival, enemies, boss and rewards. The kit's Entry says how players get in:
	  - Sunken Crypt: the gate's walk-in portal (PortalId CryptGate, at the stair foot).
	  - Drowned Ossuary: a "Descend deeper" prompt at the gate's top landing, open once the player has cleared the
	    Sunken Crypt (saved: data[Progress.Field][kit] = clears). A party enters if anyone in it has the unlock.
	A kit table may override any top-level setting (MainRooms, MaxRooms, SafeRooms, ...): DungeonService reads a kit
	through a fallback to this table.

	Flow: a player enters a kit -> they join a gathering group (their Roblox party, Player.PartyId, or the public group
	when not in a party; one group per kit) that waits GatherTime for anyone else in the same group to walk in
	(MaxPlayers at most) -> a fresh layout is generated from the kit's rooms, built in its own run area far below the
	map, and everyone lands together at the foot of its descent -> enemies in every room (scaled to the group size) ->
	the boss in the Sanctum -> when it dies everyone gets the rewards and the results window, and is sent back to the
	gate forecourt (ReturnPortal) after ReturnDelay. A party member who enters while their party's run of that kit is
	still going joins it. A run ends (and its area is destroyed) when nobody is left inside it.

	Rooms: a kit's source is cut into 16-stud cells; each room names the cells it owns (cell (i, j) = source-local
	x 16i..16i+16, z -16(j+1)..-16j, so +j is "north" = -Z) and its ports in that orientation. DungeonService rotates
	rooms in quarter turns (E -> N -> W -> S) to join port to port on a grid. Directions: "E" (+i, +X), "N" (+j, -Z),
	"W", "S".

	Layout: Descent (entry) -> MainRooms random rooms (the kit's rooms with a Weight; every spare port of a main room
	gets a Role = "Side" room: a shrine / tomb) -> the Sanctum (Role = "Boss", 3x3). Seeded random walk on the grid,
	never overlapping; it retries with the next seed if it paints itself into a corner.
]]
local CRYPT_SANCTUM = {
	{ 0, 6 }, { -1, 6 }, { 1, 6 },
	{ 0, 7 }, { -1, 7 }, { 1, 7 },
	{ 0, 8 }, { -1, 8 }, { 1, 8 },
}

return {
	Bridges = { "DungeonEvent" },

	-- DungeonController's big centred banners (NotifyController.Banner motion).
	BannerMotion = { PopFrom = 0.6, In = 0.35, Hold = 1.8, Out = 0.7, OutScale = 1.12 },

	-- The results window (UiPackConfig.Menus.Results, the pack's Daily window) after the boss dies: one pack day card per
	-- reward and per stat. Each card: Label (top), an IconPicksConfig icon, the value under it. Items take their slot
	-- icon (GearConfig.SlotIcons) / potion icon and their tier colour. The window closes itself as you climb out.
	-- Title is the fallback: each kit sends its own (Kits[k].ClearedTitle).
	Results = {
		Menu = "Results",
		CloseBeforeReturn = 0.4, -- seconds before the return portal the window closes (it opens after the banner; run 884 2-player check: closing at ReturnIn - 3 left it up only 2.3 s)
		Title = "CRYPT CLEARED",
		Cards = {
			Gold = { Label = "GOLD", Icon = "CoinStack", Value = "+%s" },
			Item = { Label = "LOOT", Value = "%s" }, -- %s = the item name (x N when more than one)
			Kills = { Label = "SLAIN", Icon = "Skull", Value = "%d" },
			Time = { Label = "TIME", Icon = "Timer", Value = "%d:%02d" },
		},
		CardSize = UDim2.fromScale(0.23, 0.46), -- one card, a share of the window body (4 per row, 2 rows)
		-- Inside a card (the pack day card's claim pill is hidden): the icon in the middle, the value under it where the pill was.
		Icon = { Size = UDim2.fromScale(0.9, 0.5), Position = UDim2.fromScale(0.5, 0.5) },
		Value = { Size = UDim2.fromScale(0.9, 0.17), Position = UDim2.fromScale(0.5, 0.79) },
	},

	ReturnPortal = "GateArrival", -- the forecourt pad players land on when the run is over
	Enabled = true, -- false = the gate goes back to the fixed Sunken Crypt (PortalConfig Target)
	Gate = { "Town", "DungeonGate" }, -- Workspace path of the gate model; kit Entry.Pad positions are gate-local

	-- Saved progress: data[Field] = { [kitName] = times cleared } (unlocks the next kit). Initialised on load.
	Progress = { Field = "Dungeons" },

	GatherTime = 5, -- seconds a new group waits for the rest of its party at the gate
	MaxPlayers = 10,
	ReturnDelay = 10, -- seconds between the boss dying and everyone being sent back (banner ~2.9 s, then ~6.7 s of Results)
	EmptyGrace = 4, -- seconds a run with nobody inside survives (a player mid-teleport is not "inside" yet)
	CheckEvery = 1, -- seconds between membership checks

	-- Run areas: slot k is built at Base + Spacing * k (far from the village and the fixed crypt, above
	-- Workspace.FallenPartsDestroyHeight = -500). Shared by every kit.
	Area = { Base = Vector3.new(1800, -320, -1800), Spacing = Vector3.new(700, 0, 0), Slots = 8, Bounds = 360 },

	MainRooms = { Min = 4, Max = 6 }, -- rooms between the descent and the sanctum (plus any side rooms)
	MaxRooms = 10, -- a layout with more rooms in total (descent + main + sides + sanctum) is rejected and re-rolled
	SafeRooms = 2, -- the first N main rooms stay empty: archers further in still see down a straight corridor (48 studs)
	RoomHeight = 24, -- studs above the floor a room's leash box reaches (EnemyConfig.Leash): every enemy stays in its room
	Attempts = 40, -- layout retries before giving up
	EnemyHealthPerExtraPlayer = 0.25, -- +25% health per extra player on every enemy

	DefaultKit = "SunkenCrypt",
	Order = { "SunkenCrypt", "DrownedOssuary" }, -- easiest first

	Kits = {
		SunkenCrypt = {
			Name = "The Sunken Crypt", -- the arrival banner
			ClearedTitle = "CRYPT CLEARED",
			Lost = "The crypt claims you", -- toast when you die in a run
			Entry = { Portal = "CryptGate" }, -- the DungeonGate's walk-in PortalTrigger (PortalService.SetRoute takes it over)

			Source = { Folder = "SunkenCrypt", Origin = Vector3.new(400, -200, 800), Cell = 16 },

			-- Cells are source cells; the first cell is the anchor the room rotates about. Ports are
			-- { cell index, direction }. Variants = more source copies of the same shape (different wall dressing).
			Rooms = {
				Descent = { Cells = { { 0, -1 } }, Ports = { { 1, "N" } }, Role = "Entry" },
				Straight = {
					Cells = { { 0, 0 } },
					Variants = { { { 0, 3 } }, { { 0, 5 } } },
					Ports = { { 1, "S" }, { 1, "N" } },
					Weight = 4,
				},
				Moonwell = { Cells = { { 0, 1 } }, Variants = { { { 0, 4 } } }, Ports = { { 1, "S" }, { 1, "N" } }, Weight = 3 },
				Tee = { Cells = { { 0, 2 } }, Ports = { { 1, "S" }, { 1, "N" }, { 1, "E" } }, Weight = 3 },
				Shrine = { Cells = { { 1, 2 } }, Ports = { { 1, "W" } }, Role = "Side" },
				Sanctum = { Cells = CRYPT_SANCTUM, Ports = { { 1, "S" } }, Role = "Boss" },
			},

			-- Where players land (source-local, in the Descent's source frame): the stair foot, facing down the gallery.
			-- Players are spread sideways by Spread studs so a party doesn't stack.
			Arrival = { Room = "Descent", At = Vector3.new(8, 1.2, 1.2), Look = Vector3.new(0, 0, -1), Spread = 2.5 },
			-- The "climb out" prompt at the stair top (leave the run early, back to the gate).
			ClimbOut = { Room = "Descent", At = Vector3.new(8, 12.1, 13), Size = Vector3.new(4, 0.2, 4), Prompt = "Climb out", Object = "Sunken Crypt" },

			-- Enemies per room (room-local offsets from the anchor cell's centre at floor level, before rotation).
			-- Count scales with the group: Count + floor((players - 1) * PerExtraPlayer).
			Spawns = {
				Straight = { Count = 1, PerExtraPlayer = 0.5, Pool = { "CryptGhoul", "BoneArcher", "CryptWraith" }, Spread = 4 },
				Moonwell = { Count = 2, PerExtraPlayer = 0.5, Pool = { "CryptWraith", "CryptGhoul", "BoneArcher" }, Spread = 4 },
				Tee = { Count = 1, PerExtraPlayer = 0.34, Pool = { "BoneArcher", "CryptGhoul" }, Spread = 3 },
				Shrine = { Count = 1, PerExtraPlayer = 0.34, Pool = { "CryptWraith", "BoneArcher" }, Spread = 2 },
				Sanctum = { Count = 2, PerExtraPlayer = 0.5, Pool = { "CryptWraith", "BoneArcher" }, Spread = 12, At = Vector3.new(0, 0, -12) },
			},

			Boss = {
				Type = "CryptGhoulBrute", -- EnemyConfig type
				At = Vector3.new(0, 0, -20), -- Sanctum anchor-local: the middle of the 3x3 room, in front of the tomb
				HealthPerExtraPlayer = 0.6,
				Title = "The Sexton of the Sunken Crypt",
			},

			-- Rewards to every player inside the run when the boss dies.
			Rewards = {
				Gold = 120,
				GoldPerRoom = 10,
				-- Items go through InventoryService.Give(player, itemId, qty). An entry is a fixed GearItems Id, or a Tier:
				-- a random piece of that tier that fits the player's class (their weapon or any armour).
				Items = { { Tier = "Fine", Qty = 1 } },
			},
			UnlockToast = "Drowned Ossuary unlocked", -- first clear only (descend from the gate arch)
		},

		-- Forge's second kit (forge/town-photoreal 2f2b366, art/dungeon/drowned): the flooded charnel vaults one level
		-- under the crypt. Same cell contract as the crypt (the proof source repeats its nine placements cell for cell),
		-- plus a Cross, a Turn and two Tombs on a proof branch east of the Tee.
		DrownedOssuary = {
			Name = "The Drowned Ossuary",
			ClearedTitle = "OSSUARY CLEARED",
			Lost = "The black water takes you",
			-- A prompt on the south jamb of the arch at the gate's top landing (gate-local: DungeonGate:GetPivot()). Locked until the player (or anyone in their party) has cleared Unlock.
			Entry = {
				Portal = "OssuaryGate",
				Unlock = "SunkenCrypt",
				Pad = { At = Vector3.new(15.6, 2.14, -22.5), Size = Vector3.new(0.6, 4, 3) }, -- world (-147.5, 9.5, 115.6)
				Prompt = "Descend deeper",
				Object = "Drowned Ossuary",
				Locked = "Clear the Sunken Crypt first",
			},

			Source = { Folder = "DrownedOssuary", Origin = Vector3.new(400, -300, 800), Cell = 16 },

			MainRooms = { Min = 5, Max = 7 },
			MaxRooms = 12,

			Rooms = {
				Descent = { Cells = { { 0, -1 } }, Ports = { { 1, "N" } }, Role = "Entry" },
				Straight = {
					Cells = { { 0, 0 } },
					Variants = { { { 0, 3 } }, { { 0, 5 } } },
					Ports = { { 1, "S" }, { 1, "N" } },
					Weight = 4,
				},
				Moonwell = { Cells = { { 0, 1 } }, Variants = { { { 0, 4 } } }, Ports = { { 1, "S" }, { 1, "N" } }, Weight = 3 },
				Tee = { Cells = { { 0, 2 } }, Ports = { { 1, "S" }, { 1, "N" }, { 1, "E" } }, Weight = 2 },
				Turn = { Cells = { { 5, 2 } }, Ports = { { 1, "W" }, { 1, "S" } }, Weight = 2 }, -- placed q=2: E,N -> W,S
				Cross = { Cells = { { 4, 2 } }, Ports = { { 1, "S" }, { 1, "N" }, { 1, "E" }, { 1, "W" } }, Weight = 1 },
				Shrine = { Cells = { { 1, 2 } }, Ports = { { 1, "W" } }, Role = "Side" },
				Tomb = { Cells = { { 4, 3 } }, Ports = { { 1, "S" } }, Role = "Side" }, -- the (5,1) tomb faces N: not a variant
				Sanctum = { Cells = CRYPT_SANCTUM, Ports = { { 1, "S" } }, Role = "Boss" },
			},

			Arrival = { Room = "Descent", At = Vector3.new(8, 1.2, 1.2), Look = Vector3.new(0, 0, -1), Spread = 2.5 },
			ClimbOut = { Room = "Descent", At = Vector3.new(8, 12.1, 13), Size = Vector3.new(4, 0.2, 4), Prompt = "Climb out", Object = "Drowned Ossuary" },

			Spawns = {
				Straight = { Count = 1, PerExtraPlayer = 0.5, Pool = { "DrownedThrall", "DrownedArcher", "OssuaryCrawler" }, Spread = 4 },
				Moonwell = { Count = 2, PerExtraPlayer = 0.5, Pool = { "OssuaryCrawler", "DrownedThrall", "DrownedArcher" }, Spread = 4 },
				Tee = { Count = 2, PerExtraPlayer = 0.34, Pool = { "DrownedArcher", "DrownedThrall" }, Spread = 3 },
				Turn = { Count = 1, PerExtraPlayer = 0.5, Pool = { "DrownedThrall", "OssuaryCrawler" }, Spread = 3 },
				Cross = { Count = 2, PerExtraPlayer = 0.5, Pool = { "DrownedThrall", "DrownedArcher", "OssuaryCrawler" }, Spread = 4 },
				Shrine = { Count = 1, PerExtraPlayer = 0.34, Pool = { "OssuaryCrawler", "DrownedArcher" }, Spread = 2 },
				Tomb = { Count = 1, PerExtraPlayer = 0.34, Pool = { "DrownedThrall", "OssuaryCrawler" }, Spread = 2 },
				Sanctum = { Count = 3, PerExtraPlayer = 0.5, Pool = { "OssuaryCrawler", "DrownedArcher", "DrownedThrall" }, Spread = 12, At = Vector3.new(0, 0, -12) },
			},

			Boss = {
				Type = "Bellwarden",
				At = Vector3.new(0, 0, -20), -- the middle of the arena's fight floor, in front of the fallen bell
				HealthPerExtraPlayer = 0.6,
				Title = "The Bellwarden of the Drowned Ossuary",
			},

			Rewards = {
				Gold = 240,
				GoldPerRoom = 15,
				Items = { { Tier = "Cursed", Qty = 1 } }, -- a step up from the crypt's Fine piece
			},
		},
	},
}
