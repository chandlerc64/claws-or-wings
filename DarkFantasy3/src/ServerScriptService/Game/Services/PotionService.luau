--[[
	PotionService - drinking potions (PotionConfig). The client asks on PotionUse { ItemId }; the server checks the
	potion is in the bag, the cooldown and that it would restore something (CombatService.Restore), then takes one
	from the bag (InventoryService.Take). A full player keeps the potion and gets a toast.
	  PotionService.Drink(player, itemId) -> bool   the same, for other systems (none yet)
]]
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Config = require(ReplicatedStorage.Shared.Config.PotionConfig)
local Emphasis = require(ReplicatedStorage.Shared.Modules.Emphasis)
local Items = require(ReplicatedStorage.Shared.Modules.Items)
local Net = require(ReplicatedStorage.Shared.Modules.Net)
local CombatService = require(script.Parent.CombatService)
local InventoryService = require(script.Parent.InventoryService)
local NotifyService = require(script.Parent.NotifyService)

local PotionService = {}

local ready: { [Player]: number } = {} -- os.clock() when the next drink is allowed

function PotionService.Drink(player: Player, itemId: string): boolean
	local potion = Items.Potion(itemId)
	if not potion or os.clock() < (ready[player] or 0) then
		return false
	end
	if InventoryService.Count(player, itemId) < 1 then
		NotifyService.Send(player, string.format(Config.Text.None, Emphasis.Em(potion.Name)), "Error")
		return false
	end
	local character = player.Character
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	if not humanoid or humanoid.Health <= 0 then
		return false
	end
	local missingHealth = humanoid.MaxHealth - humanoid.Health
	local missingMana = (character:GetAttribute("MaxMana") or 0) - (character:GetAttribute("Mana") or 0)
	if math.min(potion.Heal, missingHealth) <= 0 and math.min(potion.Mana, missingMana) <= 0 then
		NotifyService.Send(player, Config.Text.Full, "Info")
		return false
	end
	ready[player] = os.clock() + Config.Cooldown
	InventoryService.Take(player, itemId, 1)
	CombatService.Restore(player, potion.Heal, potion.Mana)
	return true
end

function PotionService.Start()
	Net.Get("PotionUse"):Connect(function(player: Player, payload)
		if type(payload) == "table" and type(payload.ItemId) == "string" then
			PotionService.Drink(player, payload.ItemId)
		end
	end)
	Players.PlayerRemoving:Connect(function(player)
		ready[player] = nil
	end)
end

return PotionService
