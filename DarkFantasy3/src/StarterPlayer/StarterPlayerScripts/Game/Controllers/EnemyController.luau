--[[
	EnemyController - client feedback for crypt enemies (EnemyConfig; EnemyService decides everything).
	EnemyEvent: arrows in flight and where they land, the wraith's lunge whoosh, and deaths (after the death animation
	the broken body fades out in a puff of grave dust). The wind-up telegraph and hit / hurt feedback come from CombatController.
]]
local Debris = game:GetService("Debris")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")

local Net = require(ReplicatedStorage.Shared.Modules.Net)
local Scheduler = require(ReplicatedStorage.Shared.Modules.Scheduler)
local SoundController = require(script.Parent.SoundController)

local EnemyController = {}

local effects = Instance.new("Folder")
effects.Name = "EnemyEffects"
local arrows: { [number]: { alive: boolean } } = {}

local ARROW_COLOR = Color3.fromRGB(170, 160, 140)
local DUST_COLOR = Color3.fromRGB(70, 60, 80)

local function holder(position: Vector3, life: number): Part
	local part = Instance.new("Part") -- taste-ok: blender-not-parts transient VFX holder (particles), invisible
	part.Anchored, part.CanCollide, part.CanQuery, part.CanTouch = true, false, false, false
	part.Transparency = 1
	part.Size = Vector3.one * 0.2
	part.Position = position
	part.Parent = effects
	Debris:AddItem(part, life)
	return part
end

local function dust(position: Vector3, count: number, color: Color3, size: number)
	local emitter = Instance.new("ParticleEmitter")
	emitter.Color = ColorSequence.new(color)
	emitter.Size = NumberSequence.new({ NumberSequenceKeypoint.new(0, size * 0.4), NumberSequenceKeypoint.new(1, size) })
	emitter.Transparency = NumberSequence.new({ NumberSequenceKeypoint.new(0, 0.3), NumberSequenceKeypoint.new(1, 1) })
	emitter.Lifetime = NumberRange.new(0.6, 1.2)
	emitter.Speed = NumberRange.new(1, 4)
	emitter.SpreadAngle = Vector2.new(180, 180)
	emitter.Acceleration = Vector3.new(0, 1.5, 0)
	emitter.Drag = 2
	emitter.Rate = 0
	emitter.Parent = holder(position, 2)
	emitter:Emit(count)
end

local function arrow(id: number, origin: Vector3, dir: Vector3, speed: number, range: number)
	local shaft = Instance.new("Part") -- taste-ok: blender-not-parts transient arrow streak until a modelled arrow exists
	shaft.Anchored, shaft.CanCollide, shaft.CanQuery, shaft.CanTouch, shaft.CastShadow = true, false, false, false, false
	shaft.Size = Vector3.new(0.12, 0.12, 2.4)
	shaft.Material = Enum.Material.Wood
	shaft.Color = ARROW_COLOR
	shaft.CFrame = CFrame.lookAt(origin, origin + dir)
	shaft.Parent = effects
	Debris:AddItem(shaft, range / speed + 1)
	local a0, a1 = Instance.new("Attachment"), Instance.new("Attachment")
	a0.Position, a1.Position = Vector3.new(0, 0.08, 1.1), Vector3.new(0, -0.08, 1.1)
	a0.Parent, a1.Parent = shaft, shaft
	local trail = Instance.new("Trail")
	trail.Attachment0, trail.Attachment1 = a0, a1
	trail.Color = ColorSequence.new(Color3.fromRGB(200, 195, 220))
	trail.Lifetime = 0.15
	trail.FaceCamera = true
	trail.Transparency = NumberSequence.new({ NumberSequenceKeypoint.new(0, 0.4), NumberSequenceKeypoint.new(1, 1) })
	trail.Parent = shaft
	local entry = { alive = true }
	arrows[id] = entry
	local travelled = 0
	local job
	job = Scheduler.Bind("EnemyArrow", "Frame", function(dt)
		if not entry.alive or travelled >= range then
			job:Stop()
			shaft:Destroy()
			return
		end
		travelled = math.min(travelled + speed * dt, range)
		local at = origin + dir * travelled
		shaft.CFrame = CFrame.lookAt(at, at + dir)
	end)
	SoundController.Play("Swing", nil, 1.8)
end

local function fadeOut(model: Model)
	for _, part in model:GetDescendants() do
		if part:IsA("BasePart") and part.Transparency < 1 then
			TweenService:Create(part, TweenInfo.new(1.6, Enum.EasingStyle.Quad, Enum.EasingDirection.In, 0, false, 0.8), { Transparency = 1 }):Play()
		elseif part:IsA("Light") then
			TweenService:Create(part, TweenInfo.new(0.6), { Brightness = 0 }):Play()
		end
	end
end

local function onEvent(payload)
	if type(payload) ~= "table" then
		return
	end
	local kind = payload.Kind
	if kind == "Arrow" then
		arrow(payload.Id, payload.Origin, payload.Dir, payload.Speed, payload.Range)
	elseif kind == "ArrowEnd" then
		local entry = arrows[payload.Id]
		if entry then
			entry.alive = false
			arrows[payload.Id] = nil
		end
		dust(payload.Position, 6, Color3.fromRGB(110, 100, 95), 0.8)
	elseif kind == "Lunge" then
		local target = payload.Target
		if target then
			SoundController.Play("Swing", target.PrimaryPart, 0.7)
		end
	elseif kind == "Death" then
		-- the server plays the death animation first (Delay s); the dust and the fade follow the collapse
		local target = payload.Target
		task.delay(tonumber(payload.Delay) or 0, function()
			local at = payload.Position
			local root = target and target.PrimaryPart
			if root then
				at = Vector3.new(root.Position.X, at.Y, root.Position.Z)
			end
			dust(at - Vector3.new(0, 2, 0), 24, DUST_COLOR, 2.2)
			if target and target.Parent then
				fadeOut(target)
			end
		end)
	end
end

function EnemyController.Start()
	Net.Get("EnemyEvent"):Connect(onEvent)
	effects.Parent = workspace
end

return EnemyController
