--[[
	AmbienceConfig - the world's background sound by zone (AmbienceController, client only).
	Every Poll seconds the controller picks the first Zone that matches the camera focus and crossfades its Bed in
	over Fade seconds (the others out). A zone matches when the LocalPlayer has the Attribute set (a dungeon run), or the
	focus is inside the bounding box of the Workspace model at Box (a path of names, + Margin studs), or it is Default.
	A bed = looping layers (AudioConfig Loop sounds, 2D) + one-shots played 3D at a random spot around you every
	Every = { min, max } seconds, Distance = { min, max } studs away (an owl off in the trees, a drip down the hall).
]]
return {
	Poll = 0.5, -- seconds between zone checks and one-shot rolls
	Fade = 2.5, -- crossfade seconds between beds
	Margin = 2, -- studs added round a Box zone
	Height = { -4, 10 }, -- random height of a one-shot spot relative to the focus

	Zones = { -- first match wins
		{ Bed = "Crypt", Attribute = "DungeonRun" }, -- DungeonService sets it while you are in a run
		{ Bed = "Crypt", Box = { "SunkenCrypt" } }, -- the placed crypt below the gate
		{ Bed = "Tavern", Box = { "Town", "GildedRaven" } },
		{ Bed = "Village", Default = true },
	},

	Beds = {
		Village = {
			Loops = { "VillageCrickets", "VillageWind" },
			OneShots = {
				{ Sound = "Owl", Every = { 18, 40 }, Distance = { 50, 120 } },
				{ Sound = "Raven", Every = { 14, 30 }, Distance = { 30, 90 } },
				{ Sound = "Wolves", Every = { 60, 120 }, Distance = { 180, 240 } },
				{ Sound = "WindGust", Every = { 20, 45 }, Distance = { 30, 80 } },
			},
		},
		Tavern = {
			Loops = { "TavernWalla", "TavernFire" },
			OneShots = {},
		},
		Crypt = {
			Loops = { "CryptRumble", "CryptChoir" },
			OneShots = {
				{ Sound = "Drip", Every = { 2, 6 }, Distance = { 8, 40 } },
				{ Sound = "Chains", Every = { 25, 50 }, Distance = { 20, 60 } },
			},
		},
	},
}
