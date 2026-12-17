--[[
	AvatarController - the client half of the avatar system (AvatarService, AvatarConfig).

	First person: Roblox's default camera hides the whole character when zoomed in. Right after the camera step this
	puts the arms and the outfit's FirstPerson items (gauntlets, gloves) back, so the player sees their own armoured
	hands. Everything else stays hidden as before.
]]
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local AvatarConfig = require(ReplicatedStorage.Shared.Config.AvatarConfig)

local AvatarController = {}

local player = Players.LocalPlayer

-- The parts to keep drawn in first person: arm body parts + the Handles of the worn outfit's FirstPerson items.
local function firstPersonParts(character: Model): { BasePart }
	local parts = {}
	for _, name in AvatarConfig.FirstPersonParts do
		table.insert(parts, character:FindFirstChild(name))
	end
	local outfit = AvatarConfig.Outfits[character:GetAttribute(AvatarConfig.OutfitAttribute)]
	if outfit then
		for _, accessory in character:GetChildren() do
			if accessory:IsA("Accessory") and table.find(outfit.FirstPerson, accessory:GetAttribute(AvatarConfig.ItemAttribute)) then
				table.insert(parts, accessory:FindFirstChild("Handle"))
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
