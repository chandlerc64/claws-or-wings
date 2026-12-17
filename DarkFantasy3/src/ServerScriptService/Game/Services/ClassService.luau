--[[
	ClassService - saves each player's class pick (ClassConfig) and dresses them in it. On load a saved class is worn
	through AvatarService.SetOutfit (which sets the character attribute combat, weapons and gear follow); without one
	the player wears AvatarConfig.DefaultOutfit until they pick. ClassPick { Class } is refused inside a dungeon run.
]]
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Config = require(ReplicatedStorage.Shared.Config.ClassConfig)
local AvatarConfig = require(ReplicatedStorage.Shared.Config.AvatarConfig)
local CombatConfig = require(ReplicatedStorage.Shared.Config.CombatConfig)
local Emphasis = require(ReplicatedStorage.Shared.Modules.Emphasis)
local Net = require(ReplicatedStorage.Shared.Modules.Net)
local AvatarService = require(script.Parent.AvatarService)
local DataService = require(script.Parent.DataService)
local NotifyService = require(script.Parent.NotifyService)
local TutorialService = require(script.Parent.TutorialService)

local ClassService = {}

local function valid(class: any): boolean
	return type(class) == "string" and CombatConfig.Classes[class] ~= nil and AvatarConfig.Outfits[class] ~= nil
end

local function onPick(player: Player, payload)
	local class = type(payload) == "table" and payload.Class
	local data = DataService.Get(player)
	if not data or not valid(class) then
		return
	end
	if player:GetAttribute("DungeonRun") then
		NotifyService.Send(player, Config.Toast.InRun, "Error")
		return
	end
	if data[Config.Field] == class then
		return
	end
	data[Config.Field] = class
	DataService.Changed(player)
	AvatarService.SetOutfit(player, class)
	NotifyService.Send(player, string.format(Config.Toast.Picked, Emphasis.Em(class)), "Success")
	TutorialService.Advance(player, "Class")
end

function ClassService.Start()
	DataService.AddSnapshot(Config.Field)
	DataService.OnLoaded(function(player: Player, data)
		if valid(data[Config.Field]) then
			AvatarService.SetOutfit(player, data[Config.Field])
		else
			data[Config.Field] = nil -- a class removed from the game: ask again
		end
	end)
	Net.Get("ClassPick"):Connect(onPick)
end

return ClassService
