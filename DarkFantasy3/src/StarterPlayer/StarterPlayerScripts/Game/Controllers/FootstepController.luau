--[[
	FootstepController - footsteps by floor material (FootstepConfig, AudioConfig, Sfx). Client only.
	Each player character near the camera banks the distance it walks on the ground and plays a step at its feet every
	Stride studs. Roblox's default footstep loop is silenced on every character.
]]
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Config = require(ReplicatedStorage.Shared.Config.FootstepConfig)
local Scheduler = require(ReplicatedStorage.Shared.Modules.Scheduler)
local Sfx = require(ReplicatedStorage.Shared.Modules.Sfx)

local FootstepController = {}

local walked: { [Model]: number } = {}

local function mute(sound: Instance)
	if sound.Name == Config.MuteDefault and sound:IsA("Sound") then
		sound.Volume = 0
		sound:GetPropertyChangedSignal("Volume"):Connect(function()
			if sound.Volume ~= 0 then
				sound.Volume = 0
			end
		end)
	end
end

local function track(character: Model)
	walked[character] = 0
	local root = character:WaitForChild("HumanoidRootPart")
	for _, child in root:GetChildren() do
		mute(child)
	end
	root.ChildAdded:Connect(mute)
	character.Destroying:Connect(function()
		walked[character] = nil
	end)
end

local function watch(player: Player)
	if player.Character then
		task.spawn(track, player.Character)
	end
	player.CharacterAdded:Connect(track)
	player.CharacterRemoving:Connect(function(character)
		walked[character] = nil
	end)
end

local function step(character: Model, dt: number, eye: Vector3)
	local humanoid = character:FindFirstChildOfClass("Humanoid")
	local root = character:FindFirstChild("HumanoidRootPart") :: BasePart?
	if not humanoid or not root or humanoid.Health <= 0 or humanoid.FloorMaterial == Enum.Material.Air then
		return
	end
	if (root.Position - eye).Magnitude > Config.Range then
		return
	end
	local v = root.AssemblyLinearVelocity
	local speed = Vector3.new(v.X, 0, v.Z).Magnitude
	if speed < Config.MinSpeed then
		walked[character] = 0
		return
	end
	local total = walked[character] + speed * dt
	if total >= Config.Stride then
		total -= Config.Stride
		local feet = root.Position - Vector3.new(0, root.Size.Y / 2 + humanoid.HipHeight, 0)
		Sfx.Play(Config.Materials[humanoid.FloorMaterial.Name] or Config.Default, feet)
	end
	walked[character] = total
end

function FootstepController.Start()
	for _, player in Players:GetPlayers() do
		watch(player)
	end
	Players.PlayerAdded:Connect(watch)
	Scheduler.Bind("Footsteps", "Audio", function(dt)
		local eye = Scheduler.Eye()
		for character in walked do
			step(character, dt, eye)
		end
	end)
end

return FootstepController
