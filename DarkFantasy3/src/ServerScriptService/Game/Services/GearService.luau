--[[
	GearService - the gear a player owns and wears (GearConfig, Shared/Modules/GearItems), saved through DataService:
	  data.Bag      = { [itemId] = count }   gear and potions (Shared/Modules/Items); equipped items stay in the bag
	  data.Equipped = { [slot] = itemId }
	Both are snapshot fields, so the client's gear window reads ClientState.Data.Bag / .Equipped.
	The equipped totals (GearItems.Totals for the character's class) are mirrored to player attributes GearHealth,
	GearMana and GearDamage; CombatService reads them. They are recomputed on equip, on a new character and when the
	character's class (CombatConfig.ClassAttribute) changes, so another class's weapon never counts.
	Equipping is stat-only for now: no tier models exist yet (the class outfits in ServerStorage.ClassOutfits are
	the class look, not per-item gear).

	API (other systems: loot, the dungeon's boss rewards, shops, Cmdr; InventoryService forwards Give / AddGold):
	  GearService.Give(player, itemId, qty?) -> bool      add to the bag (false: unknown item / save not loaded)
	  GearService.Take(player, itemId, qty?) -> bool      remove (shops selling); never takes the last equipped copy
	  GearService.Count(player, itemId) -> number
	  GearService.AddGold(player, n) -> bool              n may be negative only down to 0 (use DataService.Spend to buy)
	  GearService.Equip(player, slot, itemId?) -> (bool, reason?)   nil itemId = take the slot off
	  GearService.Changed:Connect(function(player) end)   the bag or equipment changed (UI hooks, quests)
]]
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Config = require(ReplicatedStorage.Shared.Config.GearConfig)
local CombatConfig = require(ReplicatedStorage.Shared.Config.CombatConfig)
local DataConfig = require(ReplicatedStorage.Shared.Config.DataConfig)
local GearItems = require(ReplicatedStorage.Shared.Modules.GearItems)
local Items = require(ReplicatedStorage.Shared.Modules.Items)
local Net = require(ReplicatedStorage.Shared.Modules.Net)
local CombatService = require(script.Parent.CombatService)
local DataService = require(script.Parent.DataService)
local NotifyService = require(script.Parent.NotifyService)

local GearService = {}

local changedEvent = Instance.new("BindableEvent")
GearService.Changed = changedEvent.Event

local isSlot = {}
for _, slot in Config.Slots do
	isSlot[slot] = true
end

local function classOf(player: Player): string
	return if player.Character then CombatService.ClassOf(player.Character) else CombatConfig.DefaultClass
end

local function equippedCount(data, itemId: string): number
	local n = 0
	for _, id in data.Equipped do
		if id == itemId then
			n += 1
		end
	end
	return n
end

-- Mirrors the equipped totals to the player attributes CombatService reads.
local function refresh(player: Player)
	local data = DataService.Get(player)
	if not data then
		return
	end
	local totals = GearItems.Totals(data.Equipped, classOf(player))
	for stat, attribute in Config.Attributes do
		if player:GetAttribute(attribute) ~= totals[stat] then
			player:SetAttribute(attribute, totals[stat])
		end
	end
end

local function changed(player: Player)
	DataService.Changed(player)
	refresh(player)
	changedEvent:Fire(player)
end

function GearService.Count(player: Player, itemId: string): number
	local data = DataService.Get(player)
	return data and data.Bag[itemId] or 0
end

function GearService.Give(player: Player, itemId: string, qty: number?): boolean
	local data = DataService.Get(player)
	local n = qty or 1
	if not data or not Items.Get(itemId) or n < 1 or n % 1 ~= 0 then
		return false
	end
	data.Bag[itemId] = (data.Bag[itemId] or 0) + n
	changed(player)
	return true
end

function GearService.Take(player: Player, itemId: string, qty: number?): boolean
	local data = DataService.Get(player)
	local n = qty or 1
	if not data or n < 1 or n % 1 ~= 0 then
		return false
	end
	local have = data.Bag[itemId] or 0
	if have - n < equippedCount(data, itemId) then
		return false
	end
	data.Bag[itemId] = if have - n > 0 then have - n else nil
	changed(player)
	return true
end

function GearService.AddGold(player: Player, n: number): boolean
	local data = DataService.Get(player)
	if not data or n % 1 ~= 0 or data[DataConfig.Currency] + n < 0 then
		return false
	end
	DataService.AddCash(player, n)
	DataService.Changed(player)
	return true
end

function GearService.Equip(player: Player, slot: string, itemId: string?): (boolean, string?)
	local data = DataService.Get(player)
	if not data or not isSlot[slot] then
		return false, "bad slot"
	end
	if itemId == nil then
		data.Equipped[slot] = nil
		changed(player)
		return true
	end
	local item = GearItems.Get(itemId)
	if not item or item.Slot ~= slot or (data.Bag[itemId] or 0) < 1 then
		return false, "not owned"
	end
	if not GearItems.Fits(item, classOf(player)) then
		return false, string.format(Config.WrongClassText, item.Class)
	end
	data.Equipped[slot] = itemId
	changed(player)
	return true
end

-- A save's own fields: defaults, and anything a config change retired dropped.
local function prepare(_player: Player, data)
	data.Bag = if type(data.Bag) == "table" then data.Bag else {}
	data.Equipped = if type(data.Equipped) == "table" then data.Equipped else {}
	for id, count in data.Bag do
		if not Items.Get(id) or type(count) ~= "number" or count < 1 then
			data.Bag[id] = nil
		end
	end
	for slot, id in data.Equipped do
		local item = GearItems.Get(id)
		if not isSlot[slot] or not item or item.Slot ~= slot or not data.Bag[id] then
			data.Equipped[slot] = nil
		end
	end
end

local function watchCharacter(player: Player, character: Model)
	refresh(player)
	character:GetAttributeChangedSignal(CombatConfig.ClassAttribute):Connect(function()
		refresh(player)
	end)
end

function GearService.Start()
	DataService.AddSnapshot("Bag")
	DataService.AddSnapshot("Equipped")
	DataService.OnPrepare(prepare)
	DataService.OnLoaded(refresh)

	Net.Get("GearEquip"):Connect(function(player: Player, payload)
		if type(payload) ~= "table" or type(payload.Slot) ~= "string" then
			return
		end
		local itemId = if type(payload.ItemId) == "string" then payload.ItemId else nil
		local ok, reason = GearService.Equip(player, payload.Slot, itemId)
		if not ok and reason and reason ~= "bad slot" and reason ~= "not owned" then
			NotifyService.Send(player, reason, "Warning")
		end
	end)

	local function watch(player: Player)
		player.CharacterAdded:Connect(function(character)
			watchCharacter(player, character)
		end)
		if player.Character then
			watchCharacter(player, player.Character)
		end
	end
	Players.PlayerAdded:Connect(watch)
	for _, player in Players:GetPlayers() do
		watch(player)
	end
end

return GearService
