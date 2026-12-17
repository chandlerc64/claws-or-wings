--[[
	CmdrController — the Cmdr admin console on the client (settings: CmdrConfig): opens with F2 for admins
	(and anyone in a Studio playtest); switched off for everyone else. Who is an admin is decided by
	CmdrService alone (UserId list + group role), published as the LocalPlayer's "CmdrAdmin" attribute.
	The server checks again before running anything (BeforeRun hook), so this is only about showing the console.
]]
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Config = require(ReplicatedStorage.Shared.Config.CmdrConfig)

local ADMIN_ATTRIBUTE = "CmdrAdmin"

local CmdrController = {}

function CmdrController.Start()
	local Cmdr = require(ReplicatedStorage:WaitForChild("CmdrClient"))
	local player = Players.LocalPlayer
	Cmdr:SetActivationKeys(Config.ActivationKeys)
	local function apply()
		Cmdr:SetEnabled(player:GetAttribute(ADMIN_ATTRIBUTE) == true)
	end
	player:GetAttributeChangedSignal(ADMIN_ATTRIBUTE):Connect(apply)
	apply()
end

return CmdrController
