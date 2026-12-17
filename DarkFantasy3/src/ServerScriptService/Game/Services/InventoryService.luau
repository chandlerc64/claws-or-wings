--[[
	InventoryService — the server half of the Inventory system (InventoryConfig, the game's InventoryKinds).
	The game makes its own Tools; this service ADOPTS every Tool that lands in a player's Backpack or hands and
	matches an InventoryKinds entry: attributes Kind, LayoutKey ("<Kind>:<id>") and position (hotbar slot,
	-1 = the panel), which InventoryController waits for before showing it.
	Layout: data[Config.DataKey] = { ["1"] = "<Kind>:<id>", ... }. A key keeps its slot across respawns and
	sessions; a NEW item takes the first free slot (items owned at load per Kinds' Owned stay in the panel); a
	kind's Slot pins it. Its slot frees once the item is gone (Kinds' Owns, or the Tool destroyed outside a respawn).
	SetHotbar { Layout } (client, after a drag) replaces the layout, keeping only keys of Tools you have, each once.
	Holding an item sets player attribute Config.HeldAttribute = its LayoutKey; Config.LockAttribute puts Tools away.
	  InventoryService.Key(kindName, id) -> "<Kind>:<id>"
	  InventoryService.ToolOf(player, layoutKey) -> Tool?

	Dark Fantasy 3's loot and gear (the bag, gold, equipment) live in GearService; these forward to it so other
	systems (the dungeon's boss rewards, shops) have one inventory API:
	  InventoryService.Give(player, itemId, qty?) -> bool    a GearItems id, e.g. "Longsword_Fine" (GearConfig Bases x Tiers)
	  InventoryService.Take(player, itemId, qty?) -> bool    never takes the last equipped copy
	  InventoryService.Count(player, itemId) -> number
	  InventoryService.AddGold(player, n) -> bool            whole gold; to charge a price use DataService.Spend(player, cost)
]]
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Config = require(ReplicatedStorage.Shared.Config.InventoryConfig)
local Kinds = require(ReplicatedStorage.Shared.Modules.InventoryKinds)
local Net = require(ReplicatedStorage.Shared.Modules.Net)
local DataService = require(script.Parent.DataService)
local GearService = require(script.Parent.GearService)

local InventoryService = {}

InventoryService.Give = GearService.Give
InventoryService.Take = GearService.Take
InventoryService.Count = GearService.Count
InventoryService.AddGold = GearService.AddGold

local known: { [Player]: { [string]: boolean } } = {} -- keys already placed once (not "new")
local byName = {}
for _, kind in Kinds do
	byName[kind.Name] = kind
end

function InventoryService.Key(kindName: string, id: string): string
	return kindName .. ":" .. id
end

local function layoutOf(data)
	return data[Config.DataKey]
end

-- false = gone for sure, true = still owned, nil = the kind can't tell (no Owns).
local function owns(data, key: string): boolean?
	local name, id = string.match(key, "^([^:]+):(.+)$")
	local kind = name and byName[name]
	if not kind then
		return false
	end
	return if kind.Owns then kind.Owns(data, id) == true else nil
end

local function toolsOf(player: Player): { Tool }
	local list = {}
	for _, holder in { player:FindFirstChildOfClass("Backpack") or false, player.Character or false } do
		for _, tool in if holder then holder:GetChildren() else {} do
			if tool:IsA("Tool") then
				table.insert(list, tool)
			end
		end
	end
	return list
end

function InventoryService.ToolOf(player: Player, key: string): Tool?
	for _, tool in toolsOf(player) do
		if tool:GetAttribute("LayoutKey") == key then
			return tool
		end
	end
	return nil
end

-- A saved / sent layout, cleaned: whole slots in range, known kinds still owned, each key once. With a
-- player, only keys of Tools that player has right now (a client's SetHotbar).
local function clean(player: Player?, data, layout)
	local result, used = {}, {}
	for slotKey, key in if typeof(layout) == "table" then layout else {} do
		local slot = tonumber(slotKey)
		local valid = typeof(key) == "string" and owns(data, key) ~= false
			and (player == nil or InventoryService.ToolOf(player, key) ~= nil)
		if valid and slot and slot % 1 == 0 and slot >= 1 and slot <= Config.Slots and not used[key] then
			used[key] = true
			result[tostring(slot)] = key
		end
	end
	return result
end

local function slotOf(data, key: string): number?
	for slot, saved in layoutOf(data) do
		if saved == key then
			return tonumber(slot)
		end
	end
	return nil
end

local function firstFree(data): number?
	for slot = 1, Config.Slots do
		if not layoutOf(data)[tostring(slot)] then
			return slot
		end
	end
	return nil
end

-- The saved slot for a key, claiming the first free one the first time it's seen; -1 = the panel.
local function claim(player: Player, data, key: string): number
	local slot = slotOf(data, key)
	if not slot and not known[player][key] then
		slot = firstFree(data)
		if slot then
			layoutOf(data)[tostring(slot)] = key
		end
	end
	known[player][key] = true
	return slot or -1
end

-- A pinned kind: the key leaves any other slot, and whatever held its slot moves to the first free one.
local function pin(player: Player, data, key: string, slot: number): number
	local layout = layoutOf(data)
	for saved, held in layout do
		if held == key then
			layout[saved] = nil
		end
	end
	local occupant = layout[tostring(slot)]
	layout[tostring(slot)] = key
	known[player][key] = true
	if occupant then
		local to = firstFree(data)
		if to then
			layout[tostring(to)] = occupant
		end
		local tool = InventoryService.ToolOf(player, occupant)
		if tool then
			tool:SetAttribute("position", to or -1)
		end
	end
	return slot
end

local function unequip(player: Player)
	local humanoid = player.Character and player.Character:FindFirstChildOfClass("Humanoid")
	if humanoid then
		humanoid:UnequipTools()
	end
end

local function locked(player: Player): boolean
	return Config.LockAttribute ~= nil and player:GetAttribute(Config.LockAttribute) ~= nil
		and player:GetAttribute(Config.LockAttribute) ~= false
end

local function onMoved(player: Player, tool: Tool, key: string)
	if player.Character and tool.Parent == player.Character then
		if locked(player) then
			task.defer(unequip, player)
			return
		end
		player:SetAttribute(Config.HeldAttribute, key)
	elseif player:GetAttribute(Config.HeldAttribute) == key then
		player:SetAttribute(Config.HeldAttribute, nil)
	end
end

-- A Tool is gone. Its slot stays through a respawn (its Backpack / character went too) or while the kind
-- says it's still owned; otherwise it frees, and the item counts as new if it ever comes back.
local function release(player: Player, holder: Instance?, key: string)
	local data = DataService.Get(player)
	if not (data and known[player]) or InventoryService.ToolOf(player, key) then
		return
	end
	local owned = owns(data, key)
	if owned or (owned == nil and holder ~= nil and holder.Parent == nil) then
		return
	end
	local slot = slotOf(data, key)
	if slot then
		layoutOf(data)[tostring(slot)] = nil
	end
	known[player][key] = nil
end

local function adopt(player: Player, tool: Instance)
	local data = DataService.Get(player)
	if not (tool:IsA("Tool") and data and known[player]) or tool:GetAttribute("LayoutKey") then
		return
	end
	for _, kind in Kinds do
		local id = kind.Match(tool)
		if id ~= nil then
			local key = InventoryService.Key(kind.Name, tostring(id))
			tool:SetAttribute("Kind", kind.Name)
			tool:SetAttribute("LayoutKey", key)
			tool:GetPropertyChangedSignal("Parent"):Connect(function()
				onMoved(player, tool, key)
			end)
			tool.Destroying:Connect(function()
				local holder = tool.Parent
				task.defer(release, player, holder, key)
			end)
			tool:SetAttribute("position", if kind.Slot then pin(player, data, key, kind.Slot) else claim(player, data, key))
			onMoved(player, tool, key)
			return
		end
	end
end

local function adoptAll(player: Player)
	for _, tool in toolsOf(player) do
		adopt(player, tool)
	end
end

local function watch(player: Player)
	if Config.LockAttribute then
		player:GetAttributeChangedSignal(Config.LockAttribute):Connect(function()
			if locked(player) then
				unequip(player)
			end
		end)
	end
	local function watchHolder(holder: Instance)
		holder.ChildAdded:Connect(function(tool)
			adopt(player, tool)
		end)
		adoptAll(player)
	end
	player.ChildAdded:Connect(function(child)
		if child:IsA("Backpack") then
			watchHolder(child)
		end
	end)
	local backpack = player:FindFirstChildOfClass("Backpack")
	if backpack then
		watchHolder(backpack)
	end
	player.CharacterAdded:Connect(function(character)
		player:SetAttribute(Config.HeldAttribute, nil)
		watchHolder(character)
	end)
	if player.Character then
		watchHolder(player.Character)
	end
end

function InventoryService.Start()
	Net.Get("SetHotbar"):Connect(function(player: Player, payload)
		local data = DataService.Get(player)
		if data and known[player] and typeof(payload) == "table" then
			data[Config.DataKey] = clean(player, data, payload.Layout)
		end
	end)
	DataService.OnPrepare(function(_, data)
		data[Config.DataKey] = data[Config.DataKey] or {}
	end)
	DataService.OnLoaded(function(player: Player, data)
		data[Config.DataKey] = clean(nil, data, data[Config.DataKey]) -- after every system's OnPrepare (Owns reads their fields)
		known[player] = {}
		for _, key in layoutOf(data) do
			known[player][key] = true
		end
		for _, kind in Kinds do
			for _, id in if kind.Owned then kind.Owned(data) else {} do
				known[player][InventoryService.Key(kind.Name, tostring(id))] = true -- last session's items keep their place
			end
		end
		adoptAll(player)
	end)
	for _, player in Players:GetPlayers() do
		watch(player)
	end
	Players.PlayerAdded:Connect(watch)
	Players.PlayerRemoving:Connect(function(player)
		known[player] = nil
	end)
end

return InventoryService
