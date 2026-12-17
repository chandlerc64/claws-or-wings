--[[
	LootConfig - what crypt enemies drop (LootService on the server, LootController on the client).

	Every kill EnemyService reports (EnemyService.Died) rolls that enemy type's table on the server: a gold pile
	(Gold = { min, max }) and, with GearChance, one piece of gear whose tier is drawn from Tiers (weights). A gear
	roll is the killer's own class weapon WeaponShare of the time, otherwise a random armour base (GearConfig.Bases).
	The drops land on the floor around the corpse. Walking within Pickup.Radius takes one: only the killer for the
	first Pickup.OwnerOnly seconds (so a party can't snipe your drop), then anyone; it vanishes after Pickup.Despawn.
	The picker gets LootPicked { Kind = "Gold" | "Item", Amount, ItemId?, Position } (sound, toast, HUD float).
]]
local rgb = Color3.fromRGB

return {
	Bridges = { "LootPicked" },

	Drops = {
		CryptGhoul = { Gold = { 10, 18 }, GearChance = 0.4, Tiers = { Worn = 45, Common = 38, Fine = 14, Cursed = 3 } },
		BoneArcher = { Gold = { 6, 12 }, GearChance = 0.3, Tiers = { Worn = 45, Common = 38, Fine = 14, Cursed = 3 } },
		CryptWraith = { Gold = { 7, 14 }, GearChance = 0.35, Tiers = { Worn = 35, Common = 38, Fine = 19, Cursed = 8 } },
		-- Drowned Ossuary: a step up (more gold, better tiers)
		DrownedThrall = { Gold = { 16, 26 }, GearChance = 0.45, Tiers = { Worn = 25, Common = 40, Fine = 25, Cursed = 10 } },
		DrownedArcher = { Gold = { 10, 18 }, GearChance = 0.35, Tiers = { Worn = 25, Common = 40, Fine = 25, Cursed = 10 } },
		OssuaryCrawler = { Gold = { 11, 20 }, GearChance = 0.4, Tiers = { Worn = 20, Common = 38, Fine = 28, Cursed = 14 } },
	},
	WeaponShare = 0.3,

	Pickup = {
		Radius = 6, -- studs from the HumanoidRootPart
		OwnerOnly = 15, -- seconds only the killer can take it
		Despawn = 60, -- seconds on the floor
		Scatter = 2.5, -- studs between the corpse and each drop
		Check = 0.15, -- seconds between pickup checks
		Ray = 12, -- studs down from the corpse to find the floor
	},

	Folder = "LootDrops", -- Workspace folder the drops live in
	Tag = "LootDrop", -- CollectionService tag (LootController bobs them)

	-- How a drop looks: a clone of its Blender model (ServerStorage[Templates], built by art/loot/build_loot.py and
	-- imported as Models whose PrimaryPart is the first mesh named below), each mesh painted from Parts (Tier = the
	-- item's tier colour), a small light and, on gear, its name. The client bobs and turns the PrimaryPart.
	Templates = "DF3_Loot",
	Look = {
		Gold = {
			Template = "GoldPile",
			Parts = { Coins = { Color = rgb(232, 176, 58), Material = Enum.Material.Metal } },
			Light = { Color = rgb(255, 196, 92), Range = 7, Brightness = 1.4 },
		},
		Item = {
			Template = "Satchel",
			Parts = {
				Body = { Color = rgb(96, 64, 44), Material = Enum.Material.Leather },
				Flap = { Color = rgb(78, 52, 36), Material = Enum.Material.Leather },
				Handle = { Color = rgb(78, 52, 36), Material = Enum.Material.Leather },
				Band = { Tier = true, Material = Enum.Material.Fabric }, -- the strap shows the tier
				Buckle = { Color = rgb(120, 118, 112), Material = Enum.Material.Metal },
			},
			Light = { Range = 9, Brightness = 1.6 }, -- tier colour
			Label = { Size = UDim2.fromScale(7, 1.1), Lift = 2.2, MaxDistance = 45, TextSize = 18 },
		},
		Lift = 0.5, -- studs between the floor and the model's bottom
		Bob = { Height = 0.35, Time = 1.3, Turn = 160 }, -- client: up/down studs, seconds per half-cycle, degrees turned
	},

	Feel = {
		GoldSound = "Pickup", -- SoundConfig; the HUD's Gold row floats the "+N"
		ItemKind = "Success", -- NotifyController toast kind (its sound) for a gear pickup
		PickedText = "Picked up %s", -- %s = the item name in its tier colour
	},
}
