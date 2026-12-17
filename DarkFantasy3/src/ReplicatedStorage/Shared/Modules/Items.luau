--[[
	Items - the one lookup for anything that can sit in the Bag: gear (GearItems, from GearConfig) and potions
	(PotionConfig). Shared by server and client.
	  Items.Get(id) -> item?          gear: GearItems.Get's table (Kind = "Gear"); potion: { Id, Kind = "Potion",
	                                  Name, Price, Color, Heal, Mana, Icon, Key, Pad, Order }
	  Items.Potion(id) -> potion?     nil for gear and unknown ids
	  Items.Potions() -> { potion }   by Order
	  Items.Describe(item) -> text    "+12 Health  +8% Damage" / "+60 Health"
	  Items.SellPrice(item) -> number what a shop pays for one (GearConfig.SellShare of the price)
	  Items.Upgrade(item) -> (next, cost)?   the smith's next tier for a gear piece (up to ShopConfig.Upgrade.Top) and
	                                  its cost (Share of the next tier's price); nil when it can't be forged higher
]]
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local GearConfig = require(ReplicatedStorage.Shared.Config.GearConfig)
local PotionConfig = require(ReplicatedStorage.Shared.Config.PotionConfig)
local ShopConfig = require(ReplicatedStorage.Shared.Config.ShopConfig)
local GearItems = require(ReplicatedStorage.Shared.Modules.GearItems)

local Items = {}

local potions: { [string]: any } = {}
local potionList = {}
for id, def in PotionConfig.Potions do
	local potion = table.clone(def)
	potion.Id, potion.Kind = id, "Potion"
	potions[id] = potion
	table.insert(potionList, potion)
end
table.sort(potionList, function(a, b)
	return a.Order < b.Order
end)

function Items.Get(id: any)
	return GearItems.Get(id) or (if type(id) == "string" then potions[id] else nil)
end

function Items.Potion(id: any)
	return if type(id) == "string" then potions[id] else nil
end

function Items.Potions()
	return potionList
end

function Items.Describe(item): string
	if item.Kind == "Gear" then
		return GearItems.Describe(item)
	end
	local parts = {}
	for _, stat in { "Heal", "Mana" } do
		if item[stat] > 0 then
			table.insert(parts, string.format(PotionConfig.Text.Restore[stat], item[stat]))
		end
	end
	return table.concat(parts, "  ")
end

function Items.SellPrice(item): number
	return math.floor(item.Price * GearConfig.SellShare)
end

local top = 0
for i, tier in GearConfig.Tiers do
	if tier.Key == ShopConfig.Upgrade.Top then
		top = i
	end
end

function Items.Upgrade(item): (any, number)
	if item.Kind ~= "Gear" or item.TierIndex >= top then
		return nil, 0
	end
	local next = GearItems.Get(GearItems.Id(item.Base, GearConfig.Tiers[item.TierIndex + 1].Key))
	return next, math.floor(next.Price * ShopConfig.Upgrade.Share + 0.5)
end

return Items
