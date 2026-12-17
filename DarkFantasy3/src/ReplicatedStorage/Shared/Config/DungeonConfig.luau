--[[
	DungeonConfig - dungeon runs through the village DungeonGate (DungeonService on the server, DungeonController on
	the client). Plan item 5.

	Flow: a player walks into the gate's walk-in portal (PortalId GatePortal) -> they join a gathering group (their
	Roblox party, Player.PartyId, or the public group when not in a party) that waits GatherTime for anyone else in
	the same group to walk in (MaxPlayers at most) -> a fresh layout is generated from the Sunken Crypt's rooms, built
	in its own run area far below the map, and everyone lands together at the top of its descent -> enemies in every
	room (scaled to the group size) -> the boss in the Sanctum -> when it dies everyone gets the rewards, a results
	toast, and is sent back to the gate forecourt (ReturnPortal) after ReturnDelay. A party member who walks in while
	their party's run is still going joins it. A run ends (and its area is destroyed) when it is cleared and empty,
	or when nobody is left inside it (all died, left the game, or climbed out).

	Rooms: the source is the placed Sunken Crypt (Workspace[Source.Folder], crypt-local origin Source.Origin). Its
	geometry, colliders and lights are cut into 16-stud cells; each room below names the cells it owns (cell (i, j)
	= crypt-local x 16i..16i+16, z -16(j+1)..-16j, so +j is "north" = crypt -Z) and its ports in that orientation.
	DungeonService rotates rooms in quarter turns (E -> N -> W -> S) to join port to port on a grid.
	Directions: "E" (+i, +X), "N" (+j, -Z), "W", "S".

	Layout: Descent (entry) -> MainRooms random rooms (Straight / Moonwell / Tee; a Tee's spare port always gets a
	Shrine side chapel) -> the Sanctum (3x3 boss room). Seeded random walk on the grid, never overlapping; it retries
	with the next seed if it paints itself into a corner.
]]
return {
	Bridges = { "DungeonEvent" },

	-- DungeonController's big centred banners (NotifyController.Banner motion).
	BannerMotion = { PopFrom = 0.6, In = 0.35, Hold = 1.8, Out = 0.7, OutScale = 1.12 },

	-- The results window (UiPackConfig.Menus.Results, the pack's Daily window) after the boss dies: one pack day card per
	-- reward and per stat. Each card: Label (top), an IconPicksConfig icon, the value under it. Items take their slot
	-- icon (GearConfig.SlotIcons) / potion icon and their tier colour. The window closes itself as you climb out.
	Results = {
		Menu = "Results",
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

	GatePortal = "CryptGate", -- the DungeonGate's walk-in PortalTrigger (PortalService.SetRoute takes it over)
	ReturnPortal = "GateArrival", -- the forecourt pad players land on when the run is over
	Enabled = true, -- false = the gate goes back to the fixed Sunken Crypt (PortalConfig Target)

	GatherTime = 5, -- seconds a new group waits for the rest of its party at the gate
	MaxPlayers = 10,
	ReturnDelay = 8, -- seconds between the boss dying and everyone being sent back
	EmptyGrace = 4, -- seconds a run with nobody inside survives (a player mid-teleport is not "inside" yet)
	CheckEvery = 1, -- seconds between membership checks

	-- Run areas: slot k is built at Base + Spacing * k (far from the village and the fixed crypt, above
	-- Workspace.FallenPartsDestroyHeight = -500).
	Area = { Base = Vector3.new(1800, -320, -1800), Spacing = Vector3.new(700, 0, 0), Slots = 8, Bounds = 360 },

	MainRooms = { Min = 4, Max = 6 }, -- rooms between the descent and the sanctum (plus any side shrines)
	MaxRooms = 10, -- a layout with more rooms in total (descent + main + shrines + sanctum) is rejected and re-rolled
	SafeRooms = 2, -- the first N main rooms stay empty: archers further in still see down a straight corridor (48 studs)
	RoomHeight = 24, -- studs above the floor a room's leash box reaches (EnemyConfig.Leash): every enemy stays in its room
	Attempts = 40, -- layout retries before giving up

	Source = {
		Folder = "SunkenCrypt",
		Origin = Vector3.new(400, -200, 800),
		Cell = 16,
	},

	-- Room catalogue. Cells are source cells; the first cell is the anchor the room rotates about. Ports are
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
		Sanctum = {
			Cells = {
				{ 0, 6 }, { -1, 6 }, { 1, 6 },
				{ 0, 7 }, { -1, 7 }, { 1, 7 },
				{ 0, 8 }, { -1, 8 }, { 1, 8 },
			},
			Ports = { { 1, "S" } },
			Role = "Boss",
		},
	},

	-- Where players land (crypt-local, in the Descent's source frame): the stair foot, facing down the gallery
	-- (the fixed crypt's CryptArrival spot). Players are spread sideways by Spread studs so a party doesn't stack.
	Arrival = { Room = "Descent", At = Vector3.new(8, 1.2, 1.2), Look = Vector3.new(0, 0, -1), Spread = 2.5 },
	-- The "climb out" prompt at the stair top (leave the run early, back to the gate): the fixed crypt's CryptExit.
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
	EnemyHealthPerExtraPlayer = 0.25, -- +25% health per extra player on every enemy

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
}
