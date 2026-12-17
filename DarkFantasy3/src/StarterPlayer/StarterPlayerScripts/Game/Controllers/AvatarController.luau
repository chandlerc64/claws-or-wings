--[[
	AvatarController - the client half of the avatar system (AvatarService, AvatarConfig).

	First person: Roblox's default camera hides the whole character when zoomed in. Right after the camera step this
	puts the arms and the outfit pieces riding on them (gauntlets, gloves, sleeves) back, so the player sees their own
	armoured hands - except the outfit pieces on AvatarConfig.FirstPersonHideOutfit (shoulder plates, upper-arm
	sleeves, torso, hood), which are forced hidden: they fill the screen from the eye. This only sets
	LocalTransparencyModifier, a client-side value, so other players still see the full armour. The default camera
	rewrites that value on every character part each frame, so it is set again after the camera step; the part lists
	are cached and rebuilt only when a character child is added or removed (respawn, outfit swap), not scanned per frame.
	Leaving first person (V toggle) resets the hidden pieces once.
]]
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local AvatarConfig = require(ReplicatedStorage.Shared.Config.AvatarConfig)

local AvatarController = {}

local player = Players.LocalPlayer

local drawn: { BasePart } = {} -- arm parts + their outfit pieces: put back in first person
local hidden: { BasePart } = {} -- outfit pieces on FirstPersonHideOutfit: kept invisible in first person
local connections: { RBXScriptConnection } = {}
local dirty = true
local hiddenApplied = false

-- Sort the character's direct children into the two lists.
local function rebuild(character: Model)
	table.clear(drawn)
	table.clear(hidden)
	for _, child in character:GetChildren() do
		if child:IsA("BasePart") then
			local isPiece = child:GetAttribute(AvatarConfig.ItemAttribute) ~= nil
			local onPart = if isPiece then child:GetAttribute("Part") else child.Name
			if isPiece and table.find(AvatarConfig.FirstPersonHideOutfit, onPart) then
				table.insert(hidden, child)
			elseif table.find(AvatarConfig.FirstPersonParts, onPart) then
				table.insert(drawn, child)
			end
		end
	end
	dirty = false
end

local function watch(character: Model)
	for _, connection in connections do
		connection:Disconnect()
	end
	table.clear(connections)
	local function markDirty()
		dirty = true
	end
	table.insert(connections, character.ChildAdded:Connect(markDirty))
	table.insert(connections, character.ChildRemoved:Connect(markDirty))
	hiddenApplied = false
	dirty = true
end

local function step()
	local character = player.Character
	local head = character and character:FindFirstChild("Head")
	if not head then
		return
	end
	if dirty then
		rebuild(character)
	end
	local camera = workspace.CurrentCamera
	-- LockFirstPerson counts as first person even when the camera drifts past FirstPersonDistance from the Head
	-- (it orbits camera.Focus, not the Head, so looking hard up/down or a scaled avatar can pass 0.6 and flash the
	-- shoulder plates). A Scriptable camera (cutscenes, staged shots) only counts by distance.
	local locked = player.CameraMode == Enum.CameraMode.LockFirstPerson and camera.CameraType ~= Enum.CameraType.Scriptable
	if not locked and (camera.CFrame.Position - head.Position).Magnitude > AvatarConfig.FirstPersonDistance then
		if hiddenApplied then
			hiddenApplied = false
			for _, part in hidden do
				part.LocalTransparencyModifier = 0
			end
		end
		return
	end
	for _, part in drawn do
		part.LocalTransparencyModifier = 0
	end
	for _, part in hidden do
		part.LocalTransparencyModifier = 1
	end
	hiddenApplied = true
end

function AvatarController.Start()
	player.CharacterAdded:Connect(watch)
	if player.Character then
		watch(player.Character)
	end
	-- after the default camera, whose TransparencyController hides the character in first person
	RunService:BindToRenderStep("AvatarFirstPerson", Enum.RenderPriority.Camera.Value + 1, step)
end

return AvatarController
