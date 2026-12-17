--[[
	GearItems - the gear catalogue, built once from GearConfig (Bases x Tiers). Shared by server and client.
	  GearItems.Get(id) -> item?        { Kind = "Gear", Id, Base, Tier, TierIndex, Name, Slot, Class?, Stats, Price, Color }
	  GearItems.Id(base, tier) -> id    "<Base>_<Tier>"
	  GearItems.All() -> { item }       every item, by slot then base then tier
	  GearItems.Bases(slotFilter?) -> { baseKey }   armour or weapon bases (sorted)
	  GearItems.Describe(item) -> text  "+12 Health  +8% Damage  -15 Health"
	  GearItems.Totals(equipped, class) -> { Health, Mana, Damage }   a weapon of another class adds nothing
	  GearItems.Fits(item, class) -> bool
]]
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Config = require(ReplicatedStorage.Shared.Config.GearConfig)

local GearItems = {}

local items: { [string]: any } = {}
local all = {}
local STATS = { "Health", "Mana", "Damage" }

local function round(stat: string, value: number): number
	if stat == "Damage" then
		return math.floor(value * 100 + 0.5) / 100
	end
	return math.floor(value + 0.5)
end

function GearItems.Id(base: string, tier: string): string
	return base .. "_" .. tier
end

local slotOrder = {}
for i, slot in Config.Slots do
	slotOrder[slot] = i
end

local baseKeys = {}
for key in Config.Bases do
	table.insert(baseKeys, key)
end
table.sort(baseKeys, function(a, b)
	local sa, sb = slotOrder[Config.Bases[a].Slot], slotOrder[Config.Bases[b].Slot]
	if sa ~= sb then
		return sa < sb
	end
	return a < b
end)

for _, key in baseKeys do
	local base = Config.Bases[key]
	for index, tier in Config.Tiers do
		local stats = {}
		for _, stat in STATS do
			local value = (base.Stats[stat] or 0) * tier.Mult + ((tier.Curse or {})[stat] or 0)
			if value ~= 0 then
				stats[stat] = round(stat, value)
			end
		end
		local item = {
			Kind = "Gear", -- (Items: the bag lookup that also knows potions)
			Id = GearItems.Id(key, tier.Key),
			Base = key,
			Tier = tier.Key,
			TierIndex = index,
			Name = tier.Key .. " " .. base.Name,
			Slot = base.Slot,
			Class = base.Class,
			Stats = stats,
			Curse = tier.Curse,
			Price = math.floor(base.Price * tier.Value + 0.5),
			Color = tier.Color,
		}
		items[item.Id] = item
		table.insert(all, item)
	end
end

function GearItems.Get(id: any)
	return if type(id) == "string" then items[id] else nil
end

function GearItems.All()
	return all
end

-- Base keys, weapons (true), armour (false) or all (nil).
function GearItems.Bases(weapons: boolean?): { string }
	local list = {}
	for _, key in baseKeys do
		local isWeapon = Config.Bases[key].Slot == "Weapon"
		if weapons == nil or isWeapon == weapons then
			table.insert(list, key)
		end
	end
	return list
end

function GearItems.Fits(item, class: string): boolean
	return item.Class == nil or item.Class == class
end

-- The bonus and the curse read apart ("+29 Health  -15 Health"), though Stats holds their sum.
function GearItems.Describe(item): string
	local parts = {}
	local base = Config.Bases[item.Base]
	local mult = Config.Tiers[item.TierIndex].Mult
	for _, stat in STATS do
		local value = round(stat, (base.Stats[stat] or 0) * mult)
		if value > 0 then
			table.insert(parts, string.format(Config.StatText[stat], if stat == "Damage" then math.floor(value * 100 + 0.5) else value))
		end
	end
	if item.Curse and item.Curse.Health then
		table.insert(parts, string.format(Config.CurseText, item.Curse.Health))
	end
	return table.concat(parts, "  ")
end

function GearItems.Totals(equipped, class: string)
	local totals = { Health = 0, Mana = 0, Damage = 0 }
	for _, id in equipped or {} do
		local item = items[id]
		if item and GearItems.Fits(item, class) then
			for stat, value in item.Stats do
				totals[stat] += value
			end
		end
	end
	totals.Damage = round("Damage", totals.Damage)
	return totals
end

return GearItems
