--[[
	The Drowned Ossuary as a second DungeonService kit (plan item 9). Paste as a second entry beside the Sunken
	Crypt's Source/Rooms (however Atlas keys kits: e.g. DungeonConfig.Kits.DrownedOssuary = <this table>).

	Rooms, ports and cells are the crypt's own, cell for cell: the drowned proof source repeats the crypt's nine
	placements (Descent {0,-1}, Straight {0,0}/{0,3}/{0,5}, Moonwell {0,1}/{0,4}, Tee {0,2}, Shrine {1,2}, Sanctum
	{-1..1, 6..8}), so only Source changes. Arrival, ClimbOut, Spawns.At and Boss.At also carry over unchanged:
	the stair foot, the stair top and the fight floor sit at the same crypt-local points (checked in README).
	Extra rooms the source also holds (proof branch, not in the crypt): Cross {4,2}, Tomb {4,3} (port S),
	Turn {5,2} (ports W, S as placed; E, N before its q=2 turn), Tomb {5,1} (port N as placed).
]]
return {
	Source = {
		Folder = "DrownedOssuary", -- Workspace folder holding the imported glb/source models (Geometry/Colliders/Lights)
		Origin = Vector3.new(400, -300, 800), -- 100 studs under the crypt source: the two envelopes never overlap
		Cell = 16,
	},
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
		-- optional, new in this kit (the crypt source has no Cross/Turn/Tomb cells):
		-- Cross = { Cells = { { 4, 2 } }, Ports = { { 1, "S" }, { 1, "N" }, { 1, "E" }, { 1, "W" } }, Weight = 1 },
		-- Turn = { Cells = { { 5, 2 } }, Ports = { { 1, "W" }, { 1, "S" } }, Weight = 2 },
		-- Tomb = { Cells = { { 4, 3 } }, Ports = { { 1, "S" } }, Role = "Side" },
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
	Arrival = { Room = "Descent", At = Vector3.new(8, 1.2, 1.2), Look = Vector3.new(0, 0, -1), Spread = 2.5 },
	ClimbOut = { Room = "Descent", At = Vector3.new(8, 12.1, 13), Size = Vector3.new(4, 0.2, 4), Prompt = "Climb out", Object = "Drowned Ossuary" },
	Boss = { At = Vector3.new(0, 0, -20), Title = "The Bellwarden of the Drowned Ossuary" },
}
