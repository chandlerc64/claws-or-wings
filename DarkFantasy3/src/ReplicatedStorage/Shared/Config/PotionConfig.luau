--[[
	PotionConfig - drinkable potions (PotionService on the server, PotionController on the client).

	A potion is a bag item like gear: it lives in the saved Bag ({ [itemId] = count }) and comes and goes through
	InventoryService.Give / Take. The apothecary sells them (ShopConfig.Shops.Apothecary). Drinking one restores
	health and / or mana through CombatService.Restore; a potion that would restore nothing is not used up.
	Shared/Modules/Items is the one lookup for any bag item (gear or potion).
]]
local rgb = Color3.fromRGB

return {
	-- PotionUse C->S { ItemId }   drink one
	Bridges = { "PotionUse" },

	-- Item id = the key. Heal / Mana = points restored. Price = the apothecary's price (selling pays
	-- GearConfig.SellShare of it). Icon = an IconPicksConfig name. Key / Pad = the hotbar keys.
	Potions = {
		HealthDraught = {
			Name = "Health Draught", Heal = 60, Mana = 0, Price = 25, Color = rgb(255, 92, 104),
			Icon = "PotionHealth", Key = Enum.KeyCode.Z, Pad = Enum.KeyCode.DPadLeft, Order = 1,
		},
		ManaTincture = {
			Name = "Mana Tincture", Heal = 0, Mana = 60, Price = 25, Color = rgb(96, 160, 255),
			Icon = "PotionMana", Key = Enum.KeyCode.X, Pad = Enum.KeyCode.DPadRight, Order = 2,
		},
	},

	Cooldown = 1.5, -- seconds between two drinks (any potion)

	Text = {
		Restore = { Heal = "+%d Health", Mana = "+%d Mana" }, -- how a potion's effect reads in windows
		Full = "Already at full strength.",
		None = "You have no %s.",
	},

	-- Hotbar (PotionController): one pack Square per potion, bottom centre above the stamina / mana bars.
	-- Label = "<key>  x<count>". Pressing the square (touch) or the key drinks one.
	Hotbar = {
		Size = 64, -- px, each square
		Gap = 10, -- px between squares
		Lift = 78, -- px above the bottom edge (clear of the combat bars)
		Color = "Dark",
		EmptyAlpha = 0.55, -- transparency of a square you have none of
		Label = "%s  x%d",
		Sound = "Pickup", -- SoundConfig name played on a drink
		Answer = 2, -- seconds after a drink request in which a drop in the count counts as that drink (not a sale)
	},
}
