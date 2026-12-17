--[[
	AvatarController - the client half of the avatar system (AvatarService, AvatarConfig).

	First person: Roblox's default camera hides the whole character when zoomed in. Right after the camera step this
	puts the arms and the outfit pieces riding on them (gauntlets, gloves, sleeves) back, so the player sees their own
	armoured hands. Everything else stays hidden as before.
]]
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local AvatarConfig = require(ReplicatedStorage.Shared.Config.AvatarConfig)

local AvatarController = {}

local player = Players.LocalPlayer

-- The parts to keep drawn in first person: the arm body parts + the outfit pieces welded to them.
local function firstPersonParts(character: Model): { BasePart }
	local parts = {}
	for _, child in character:GetChildren() do
		if child:IsA("BasePart") then
			local onPart = if child:GetAttribute(AvatarConfig.ItemAttribute) then child:GetAttribute("Part") else child.Name
			if table.find(AvatarConfig.FirstPersonParts, onPart) then
				table.insert(parts, child)
			end
		end
	end
	return parts
end

local function step()
	local character = player.Character
	local head = character and character:FindFirstChild("Head")
	if not head then
		return
	end
	local camera = workspace.CurrentCamera
	if (camera.CFrame.Position - head.Position).Magnitude > AvatarConfig.FirstPersonDistance then
		return
	end
	for _, part in firstPersonParts(character) do
		part.LocalTransparencyModifier = 0
	end
end

function AvatarController.Start()
	-- after the default camera, whose TransparencyController hides the character in first person
	RunService:BindToRenderStep("AvatarFirstPerson", Enum.RenderPriority.Camera.Value + 1, step)
end

return AvatarController
