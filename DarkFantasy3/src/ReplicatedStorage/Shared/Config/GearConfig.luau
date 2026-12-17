--[[
	GearConfig - the gear a player carries and wears (GearService on the server, GearController on the client,
	the catalogue built by Shared/Modules/GearItems).

	Items are Base x Tier: every base below comes in all four tiers, id "<Base>_<Tier>" (e.g. "IronHelm_Fine").
	A tier scales the base's stats by Mult (Health / Mana rounded to whole points, Damage to a whole percent) and
	its price by Value; a tier's Curse is added on top (Cursed gear is the strongest and costs you max health).
	Stats:
	  Health  flat max health
	  Mana    flat max mana (only counts for a class that has a mana pool)
	  Damage  share added to every hit you land (0.1 = +10 %)
	A weapon has a Class: it only counts (and only equips) while you play that class.

	Saved data (DataService, sent to the client in the snapshot):
	  Bag      = { [itemId] = count }        every item you own, equipped ones included
	  Equipped = { [slot] = itemId }         Head / Chest / Legs / Weapon
	Player attributes GearService keeps for CombatService (and the HUD): GearHealth, GearMana, GearDamage.
]]
local CombatConfig = require(script.Parent.CombatConfig)

local rgb = Color3.fromRGB

return {
	-- GearEquip C->S { Slot, ItemId? }   equip ItemId into Slot (nil = take the slot off)
	Bridges = { "GearEquip" },

	Slots = { "Head", "Chest", "Legs", "Weapon" }, -- display order too
	SlotNames = { Head = "Head", Chest = "Chest", Legs = "Legs", Weapon = "Weapon" },

	-- The player attributes the totals are mirrored to: CombatConfig.Gear (CombatService reads them).
	Attributes = CombatConfig.Gear,

	-- Worst to best. Weight = how often each tier drops is LootConfig's business; Value scales the shop price.
	Tiers = {
		{ Key = "Worn", Mult = 0.6, Value = 0.5, Color = rgb(150, 138, 120) },
		{ Key = "Common", Mult = 1, Value = 1, Color = rgb(214, 214, 220) },
		{ Key = "Fine", Mult = 1.6, Value = 2.5, Color = rgb(120, 176, 255) },
		{ Key = "Cursed", Mult = 2.4, Value = 6, Color = rgb(176, 76, 255), Curse = { Health = -15 } },
	},

	Bases = {
		IronHelm = { Name = "Iron Helm", Slot = "Head", Stats = { Health = 12 }, Price = 30 },
		WoolCowl = { Name = "Wool Cowl", Slot = "Head", Stats = { Health = 5, Mana = 10 }, Price = 30 },
		Hauberk = { Name = "Mail Hauberk", Slot = "Chest", Stats = { Health = 28 }, Price = 55 },
		Jerkin = { Name = "Studded Jerkin", Slot = "Chest", Stats = { Health = 16, Damage = 0.04 }, Price = 55 },
		Robe = { Name = "Slate Robe", Slot = "Chest", Stats = { Health = 10, Mana = 22 }, Price = 55 },
		Greaves = { Name = "Iron Greaves", Slot = "Legs", Stats = { Health = 14 }, Price = 35 },
		Breeches = { Name = "Leather Breeches", Slot = "Legs", Stats = { Health = 7, Mana = 6, Damage = 0.02 }, Price = 35 },
		Longsword = { Name = "Longsword", Slot = "Weapon", Class = "Ironbound", Stats = { Damage = 0.12 }, Price = 60 },
		Staff = { Name = "Void Staff", Slot = "Weapon", Class = "Wizard", Stats = { Damage = 0.1, Mana = 12 }, Price = 60 },
		Daggers = { Name = "Twin Daggers", Slot = "Weapon", Class = "Rogue", Stats = { Damage = 0.14 }, Price = 60 },
	},

	-- Shops (plan item 10) buy gear back for this share of its price.
	SellShare = 0.4,

	-- How the stats read in the gear window ("+12 Health  +8% Damage").
	StatText = { Health = "+%d Health", Mana = "+%d Mana", Damage = "+%d%% Damage" },
	CurseText = "%d Health",

	-- Gear window (GearController): the UiPack "Gear" menu (UiPackConfig.Menus), toggled by its TopbarPlus icon
	-- (TopbarConfig) or ToggleKey. Rows: equipped first, then by slot, then best tier first.
	Menu = "Gear",
	ToggleKey = Enum.KeyCode.G,
	Title = "Gear   %s Gold", -- %s = your gold
	RowTitle = "%s%s  -  %s", -- name, " x3" when you have more than one, slot
	EmptyText = "Nothing yet. Crypt enemies drop gear.",
	Button = {
		Equip = { Text = "Equip", Color = "Green" },
		Equipped = { Text = "Equipped", Color = "Gray" }, -- pressing it takes the item off
		WrongClass = { Text = "%s only", Color = "Gray" },
	},
	SlotIcons = { -- IconPicksConfig names
		Head = "GearHead", Chest = "GearChest", Legs = "GearLegs", Weapon = "GearWeapon",
	},
	WrongClassText = "Only a %s can use that.",
}
