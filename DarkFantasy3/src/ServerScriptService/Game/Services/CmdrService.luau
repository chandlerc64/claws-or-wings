--[[
	CmdrService — the Cmdr admin console on the server (settings: CmdrConfig): registers Cmdr's built-ins,
	the game's types (Game.CmdrTypes, if the folder exists) BEFORE its commands (Game.Commands), and a
	BeforeRun hook so only admins (or anyone in a Studio playtest) can run anything.
	Admin = in Config.Admins (UserId) OR holding one of Config.GroupRoles in Config.GroupId. The group role
	is looked up once on join; the result is published as the player's "CmdrAdmin" attribute for CmdrController.
	  CmdrService.IsAdmin(player) -> bool
]]
local GroupService = game:GetService("GroupService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local ServerStorage = game:GetService("ServerStorage")

local Cmdr = require(ServerStorage.ServerPackages.Cmdr)
local Config = require(ReplicatedStorage.Shared.Config.CmdrConfig)

local ADMIN_ATTRIBUTE = "CmdrAdmin"

local CmdrService = {}

local function hasGroupRole(userId: number): boolean
	local ok, groups = pcall(GroupService.GetGroupsAsync, GroupService, userId)
	if not ok then
		warn("[CmdrService] group lookup failed for", userId, groups)
		return false
	end
	for _, group in groups do
		if group.Id == Config.GroupId then
			return table.find(Config.GroupRoles, group.Role) ~= nil
		end
	end
	return false
end

local function resolveAdmin(player: Player)
	local admin = (Config.StudioOpen and RunService:IsStudio())
		or table.find(Config.Admins, player.UserId) ~= nil
		or hasGroupRole(player.UserId)
	player:SetAttribute(ADMIN_ATTRIBUTE, admin)
end

function CmdrService.IsAdmin(player: Player): boolean
	return player:GetAttribute(ADMIN_ATTRIBUTE) == true
end

function CmdrService.Start()
	local root = script.Parent.Parent
	if Config.DefaultCommands then
		Cmdr:RegisterDefaultCommands()
	end
	local types = root:FindFirstChild("CmdrTypes")
	if types then
		Cmdr:RegisterTypesIn(types)
	end
	Cmdr:RegisterCommandsIn(root.Commands)
	Cmdr.Registry:RegisterHook("BeforeRun", function(context)
		if not CmdrService.IsAdmin(context.Executor) then
			return Config.Denied
		end
		return nil
	end)
	Players.PlayerAdded:Connect(resolveAdmin)
	for _, player in Players:GetPlayers() do
		task.spawn(resolveAdmin, player)
	end
end

return CmdrService
