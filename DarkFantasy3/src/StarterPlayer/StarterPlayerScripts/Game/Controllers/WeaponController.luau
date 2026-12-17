--[[
	WeaponController - the client half of WeaponService (WeaponConfig).

	Hold pose: while the local character has a weapon (its "Weapon" attribute), play the hold animation
	(WeaponConfig.HoldAnimation, Roblox's R15 toolnone: right arm raised forward) so the weapon stands in front of you.
	First person: Roblox's default camera hides every part of the character when zoomed in; right after the camera
	step this draws the welded weapon parts again, so the player sees the blade / staff / daggers they hold.
]]
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local Config = require(ReplicatedStorage.Shared.Config.WeaponConfig)

local WeaponController = {}

local player = Players.LocalPlayer
local holdTrack: AnimationTrack? = nil

local function updateHold(character: Model)
	local humanoid = character:FindFirstChildOfClass("Humanoid")
	local animator = humanoid and humanoid:FindFirstChildOfClass("Animator")
	local holding = character:GetAttribute("Weapon") ~= nil
	if holding and animator and not holdTrack then
		local animation = Instance.new("Animation")
		animation.AnimationId = "rbxassetid://" .. Config.HoldAnimation
		local track = animator:LoadAnimation(animation)
		track.Priority = Config.HoldPriority
		track.Looped = true
		holdTrack = track
		-- Roblox's Animate script stops and destroys every playing track when it starts (after the character
		-- spawns, often after this ran): if the pose is stopped by anyone else, load it again.
		track.Stopped:Connect(function()
			if holdTrack == track then
				holdTrack = nil
				task.delay(0.1, function()
					if character.Parent and player.Character == character then
						updateHold(character)
					end
				end)
			end
		end)
		track:Play(0.2)
	elseif not holding and holdTrack then
		local track = holdTrack
		holdTrack = nil
		track:Stop(0.2)
	end
end

local function onCharacter(character: Model)
	holdTrack = nil
	local humanoid = character:WaitForChild("Humanoid", 10) :: Humanoid?
	if not humanoid then
		return
	end
	humanoid:WaitForChild("Animator", 10)
	character:GetAttributeChangedSignal("Weapon"):Connect(function()
		updateHold(character)
	end)
	updateHold(character)
end

local function step()
	local character = player.Character
	local head = character and character:FindFirstChild("Head")
	local holder = character and character:FindFirstChild(Config.ModelName)
	if not head or not holder then
		return
	end
	if (workspace.CurrentCamera.CFrame.Position - (head :: BasePart).Position).Magnitude > Config.FirstPersonDistance then
		return
	end
	for _, part in holder:GetChildren() do
		if part:IsA("BasePart") then
			part.LocalTransparencyModifier = 0
		end
	end
end

function WeaponController.Start()
	player.CharacterAdded:Connect(onCharacter)
	if player.Character then
		task.spawn(onCharacter, player.Character)
	end
	-- after the default camera, whose TransparencyController hides the character in first person
	RunService:BindToRenderStep("WeaponFirstPerson", Enum.RenderPriority.Camera.Value + 2, step)
end

return WeaponController
