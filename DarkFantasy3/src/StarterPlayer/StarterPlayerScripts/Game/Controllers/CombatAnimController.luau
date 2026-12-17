--[[
	CombatAnimController - plays the class attack animations on your own character (CombatAnimConfig).

	CombatController calls Attack(class, combo) and Ability(class) when it predicts a press (the same moment the swing
	sound plays). The clip is timed so its Hit lands after the move's CombatConfig Windup, the server's damage tick:
	speed = Hit / Windup. Walking plays the waist-up version, so the legs keep walking. The Ironbound guard (Hold) is
	driven by the server's Blocking attribute: raised when it turns on, held on its last frame, lowered when it ends.
	Tracks play on the character's own Animator, so other players see them too (Roblox replicates them).
]]
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local CombatConfig = require(ReplicatedStorage.Shared.Config.CombatConfig)
local Config = require(ReplicatedStorage.Shared.Config.CombatAnimConfig)

local CombatAnimController = {}

local player = Players.LocalPlayer
local tracks: { [number | string]: AnimationTrack } = {} -- by animation id, for the current character
local current: AnimationTrack? = nil
local held: AnimationTrack? = nil
local warned: { [string]: boolean } = {}

local function animator(): Animator?
	local character = player.Character
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	return humanoid and humanoid:FindFirstChildOfClass("Animator")
end

local function moving(): boolean
	local character = player.Character
	local root = character and character:FindFirstChild("HumanoidRootPart") :: BasePart?
	if not root then
		return false
	end
	local v = root.AssemblyLinearVelocity
	return Vector3.new(v.X, 0, v.Z).Magnitude > Config.Moving
end

-- The track for a clip (its Upper version while walking); nil while the clip is not uploaded.
local function trackFor(name: string, upper: boolean): AnimationTrack?
	local clip = Config.Clips[name]
	local id = if upper and clip.Upper then clip.Upper else clip.Id
	if id == 0 then
		if not warned[name] then
			warned[name] = true
			warn(`[CombatAnim] {name}{if upper then " (Upper)" else ""} has no uploaded animation id (CombatAnimConfig)`)
		end
		return nil
	end
	local found = tracks[id]
	if found then
		return found
	end
	local target = animator()
	if not target then
		return nil
	end
	local animation = Instance.new("Animation")
	animation.AnimationId = if type(id) == "string" then id else `rbxassetid://{id}`
	local track = target:LoadAnimation(animation)
	track.Priority = Config.Priority
	track.Looped = false
	tracks[id] = track
	return track
end

local function play(name: string, windup: number?): AnimationTrack?
	local clip = Config.Clips[name]
	local track = trackFor(name, moving())
	if not track then
		return nil
	end
	if current and current ~= track and current.IsPlaying then
		current:Stop(Config.FadeIn)
	end
	local speed = if clip.Hit and windup
		then math.clamp(clip.Hit / windup, Config.SpeedRange[1], Config.SpeedRange[2])
		else clip.Speed
	track:Play(Config.FadeIn, 1, speed)
	track.TimePosition = 0
	current = track
	return track
end

function CombatAnimController.Attack(class: string, combo: number?)
	local clips = Config.Classes[class].Attack
	play(clips[((combo or 1) - 1) % #clips + 1], CombatConfig.Classes[class].Attack.Windup)
end

function CombatAnimController.Ability(class: string)
	local name = Config.Classes[class].Ability
	if name then
		play(name, CombatConfig.Classes[class].Ability.Windup)
	end
end

-- The guard: raise on Blocking, freeze on the last frame, lower when it ends.
local function onHold(character: Model)
	local class = character:GetAttribute(CombatConfig.ClassAttribute)
	local name = Config.Classes[class] and Config.Classes[class].Hold
	if character:GetAttribute(Config.HoldAttribute) and name then
		local track = play(name, nil)
		held = track
		if track then
			task.spawn(function()
				while held == track and track.IsPlaying and (track.Length == 0 or track.TimePosition < track.Length - 0.05) do
					task.wait()
				end
				if held == track and track.IsPlaying then
					track:AdjustSpeed(0)
				end
			end)
		end
	elseif held then
		held:Stop(Config.FadeOut)
		held = nil
	end
end

local function onCharacter(character: Model)
	table.clear(tracks)
	current, held = nil, nil
	character:GetAttributeChangedSignal(Config.HoldAttribute):Connect(function()
		onHold(character)
	end)
end

function CombatAnimController.Start()
	player.CharacterAdded:Connect(onCharacter)
	if player.Character then
		onCharacter(player.Character)
	end
end

return CombatAnimController
