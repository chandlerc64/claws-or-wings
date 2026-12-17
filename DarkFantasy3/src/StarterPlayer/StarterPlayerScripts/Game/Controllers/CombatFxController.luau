--[[
	CombatFxController - the sound and impact burst of every attack, spell and hit (CombatFxConfig, AudioConfig, VFXKit).
	It owns no bridge: CombatController passes it every CombatEvent payload (OnCombat) and your own predicted actions
	(Predict), EnemyController passes every EnemyEvent payload (OnEnemy). Your own actions play 2D, everyone else's 3D.
]]
local CollectionService = game:GetService("CollectionService")
local Debris = game:GetService("Debris")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Config = require(ReplicatedStorage.Shared.Config.CombatFxConfig)
local CombatConfig = require(ReplicatedStorage.Shared.Config.CombatConfig)
local Sfx = require(ReplicatedStorage.Shared.Modules.Sfx)
local VFXKit = require(ReplicatedStorage.Shared.Modules.VFXKit)

local CombatFxController = {}

local player = Players.LocalPlayer
local effects = Instance.new("Folder")
effects.Name = "CombatFx"

local function play(names: { string }, at: (Vector3 | Instance)?, pitch: number?)
	for _, name in names do
		Sfx.Play(name, at, pitch)
	end
end

-- The 3D spot for a character's sound (nil = 2D: it is you).
local function from(character: Model?): Instance?
	if character == nil or character == player.Character then
		return nil
	end
	return character:FindFirstChild("HumanoidRootPart") or character.PrimaryPart
end

-- An impact burst at position; dir (optional) aims the emitters' Top (their spray direction).
local function burst(name: string, position: Vector3, dir: Vector3?)
	if not Config.Blood then
		name = Config.NoBlood[name] or name -- the one place a burst is chosen: Blood = false swaps the red ones for sparks / dust
	end
	local holder = Instance.new("Part") -- taste-ok: blender-not-parts invisible holder for a one-shot particle burst
	holder.Anchored, holder.CanCollide, holder.CanQuery, holder.CanTouch, holder.CastShadow = true, false, false, false, false
	holder.Transparency = 1
	holder.Size = Vector3.one * 0.2
	if dir and dir.Magnitude > 0.01 then
		holder.CFrame = CFrame.lookAt(position, position + dir.Unit) * CFrame.Angles(-math.pi / 2, 0, 0)
	else
		holder.CFrame = CFrame.new(position)
	end
	for _, spec in Config.Effects[name] do
		VFXKit.Emitter(holder, spec)
	end
	holder.Parent = effects
	VFXKit.Fire(holder)
	Debris:AddItem(holder, Config.FxLife)
end

local function classOf(character: Model?): string
	local class = character and character:GetAttribute(CombatConfig.ClassAttribute)
	return if type(class) == "string" and Config.Classes[class] then class else CombatConfig.DefaultClass
end

local function targetKind(model: Model?)
	if model == nil then
		return nil
	end
	local kind = model:GetAttribute("EnemyType")
	if kind then
		return Config.Targets[kind]
	end
	if CollectionService:HasTag(model, CombatConfig.Dummy.Tag) then
		return Config.Targets.TrainingDummy
	end
	return nil
end

local function swing(character: Model?, class: string, combo: number?)
	local stats = CombatConfig.Classes[class].Attack
	local heavy = stats.Chain ~= nil and combo == #stats.Chain
	play(Config.Classes[class].Swing, from(character), if heavy then Config.HeavyPitch else nil)
end

-- Your own press, played the moment it happens (CombatController predicts it).
function CombatFxController.Predict(kind: string, data)
	if kind == "Swing" then
		swing(nil, data.Class, data.Combo)
	elseif kind == "Dodge" then
		play(Config.Dodge.Sounds)
	end
end

function CombatFxController.OnCombat(payload)
	local kind = payload.Kind
	local mine = player.Character
	if kind == "Swing" then
		if payload.Character ~= mine then
			swing(payload.Character, payload.Class, payload.Combo)
		end
	elseif kind == "Bolt" then
		if payload.Character ~= mine then
			play(Config.Classes.Wizard.Swing, from(payload.Character))
		end
	elseif kind == "BoltEnd" then
		play(Config.Bolt.Sounds, payload.Position)
		burst(Config.Bolt.Fx, payload.Position)
	elseif kind == "Nova" then
		play(Config.Nova.Sounds, from(payload.Character))
		burst(Config.Nova.Fx, payload.Position - Vector3.new(0, 2.4, 0))
	elseif kind == "Dodge" then
		if payload.Character ~= mine then
			play(Config.Dodge.Sounds, from(payload.Character))
		end
	elseif kind == "Hit" then
		local attacker = payload.Attacker and payload.Attacker.Character
		local class = Config.Classes[classOf(attacker)]
		local at = if payload.Attacker == player then nil else payload.Position
		local pitch = if payload.Crit then Config.CritPitch else nil
		play(class.Hit, at, pitch)
		local target = targetKind(payload.Target)
		if target then
			play(target.Hit, payload.Position, pitch)
			burst(target.HitFx, payload.Position)
		end
		local root = attacker and attacker:FindFirstChild("HumanoidRootPart") :: BasePart?
		burst(if payload.Crit then class.CritFx else class.HitFx, payload.Position, if root then payload.Position - root.Position else nil)
	elseif kind == "Hurt" then
		local at = if payload.Target == mine then nil else payload.Position
		if payload.Blocked then
			play(Config.Block.Sounds, at)
			burst(Config.Block.Fx, payload.Position + Vector3.new(0, 0.5, 0))
		elseif payload.Amount > 0 then
			play(Config.Hurt.Sounds, at)
			burst(Config.Hurt.Fx, payload.Position)
		end
	elseif kind == "Dodged" then
		play(Config.Dodged.Sounds, if payload.Target == mine then nil else payload.Position)
	elseif kind == "GuardBreak" then
		local position = payload.Target:GetPivot().Position
		play(Config.GuardBreak.Sounds, if payload.Target == mine then nil else position)
		burst(Config.GuardBreak.Fx, position)
	elseif kind == "Windup" then
		local target = targetKind(payload.Target)
		if target then
			local model = payload.Target
			play(target.Windup, model:GetPivot().Position)
			task.delay(payload.Time, function()
				if model.Parent then
					play(target.Strike, model:GetPivot().Position)
				end
			end)
		end
	end
end

function CombatFxController.OnEnemy(payload)
	local kind = payload.Kind
	if kind == "Arrow" then
		play(Config.Arrow.Loose, payload.Origin)
	elseif kind == "ArrowEnd" then
		play(Config.Arrow.Impact, payload.Position)
	elseif kind == "Lunge" then
		local target = targetKind(payload.Target)
		if target and target.Lunge then
			play(target.Lunge, payload.Target.PrimaryPart)
		end
	elseif kind == "Slam" then
		local target = targetKind(payload.Target)
		if target and target.Slam then
			play(target.Slam, payload.Position)
		end
		if target and target.SlamFx then
			burst(target.SlamFx, payload.Position, Vector3.yAxis)
		end
	elseif kind == "Death" then
		local target = targetKind(payload.Target)
		if target then
			task.delay((tonumber(payload.Delay) or 0) * Config.DeathAt, function()
				play(target.Death, payload.Position)
				if target.DeathFx then
					burst(target.DeathFx, payload.Position)
				end
			end)
		end
	end
end

function CombatFxController.Start()
	effects.Parent = workspace
	Sfx.Preload()
end

return CombatFxController
