--[[
	Sfx - the client's world audio on the Audio API (AudioConfig). Client only.

	The graph, built once on first require:
	  SoundService.Sfx: AudioDeviceOutput <- Master (AudioFader, AudioConfig.Volume)
	  2D:  AudioPlayer -> Wire -> Master (or a zone fader from Sfx.Fader)
	  3D:  AudioPlayer -> Wire -> AudioEmitter (at a part / attachment) ... AudioListener on the camera -> Master
	  The listener and every emitter share AudioInteractionGroup AudioConfig.Group, so a voice-chat listener never
	  hears them twice.

	  Sfx.Play(name, at?, pitch?)  one-shot. at = nil (2D), a Vector3 or a BasePart / Attachment (follows it).
	                               pitch multiplies the sound's random Pitch. Capped per AudioConfig Cap / Caps.
	  Sfx.Fader(name)              a named AudioFader wired into Master (ambience zones crossfade on these)
	  Sfx.Loop(name, fader)        an ambience bed AudioPlayer, looping, wired into the fader (not playing yet)
	  Sfx.Preload()                loads every take so the first hit is not late
	  Sfx.SetVolume(scale)         the player's Sounds setting (0..1): Master = AudioConfig.Volume x scale
]]
local SoundService = game:GetService("SoundService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Config = require(ReplicatedStorage.Shared.Config.AudioConfig)

local Sfx = {}

local root = Instance.new("Folder")
root.Name = "Sfx"
root.Parent = SoundService

local output = Instance.new("AudioDeviceOutput")
output.Parent = root

local master = Instance.new("AudioFader")
master.Name = "Master"
master.Volume = Config.Volume
master.Parent = root

local function wire(source: Instance, target: Instance, parent: Instance)
	local w = Instance.new("Wire")
	w.SourceInstance, w.TargetInstance = source, target
	w.Parent = parent
end
wire(master, output, root)

local listener = Instance.new("AudioListener")
listener.AudioInteractionGroup = Config.Group
listener.Parent = workspace.CurrentCamera
wire(listener, master, root)
workspace:GetPropertyChangedSignal("CurrentCamera"):Connect(function()
	listener.Parent = workspace.CurrentCamera
end)

local oneShots = Instance.new("Folder")
oneShots.Name = "OneShots"
oneShots.Parent = root

local recent: { [string]: { number } } = {} -- play times per sound inside its cap window
local lastTake: { [string]: number } = {}
local curves: { [string]: { [number]: number } } = {}

local function asset(id: number): string
	return "rbxassetid://" .. id
end

local function spec(name: string)
	local s = Config.Sounds[name]
	assert(s, "AudioConfig has no sound " .. name)
	return s
end

-- Full volume inside Near, a quadratic fall to silence at Far.
local function curve(name: string, s)
	local c = curves[name]
	if c then
		return c
	end
	local near, far = s.Near or Config.Near, s.Far or Config.Far
	c = { [0] = 1, [near] = 1 }
	for i = 1, 8 do
		local d = near + (far - near) * i / 8
		c[d] = (1 - i / 8) ^ 2
	end
	curves[name] = c
	return c
end

local function allowed(name: string, s): boolean
	local cap = s.Cap or Config.Caps
	local now = os.clock()
	local list = recent[name] or {}
	local kept = {}
	for _, t in list do
		if now - t < cap[2] then
			table.insert(kept, t)
		end
	end
	if #kept >= cap[1] then
		recent[name] = kept
		return false
	end
	table.insert(kept, now)
	recent[name] = kept
	return true
end

local function pickTake(name: string, s)
	local n = #s.Takes
	local i = math.random(n)
	if n > 1 and i == lastTake[name] then
		i = i % n + 1
	end
	lastTake[name] = i
	return s.Takes[i]
end

local function hearDistance(at: Vector3): number
	return (workspace.CurrentCamera.CFrame.Position - at).Magnitude
end

function Sfx.Play(name: string, at: (Vector3 | Instance)?, pitch: number?)
	local s = spec(name)
	local position: Vector3? = nil
	if typeof(at) == "Vector3" then
		position = at
	elseif at then
		position = if at:IsA("Attachment") then at.WorldPosition else (at :: BasePart).Position
	end
	if position and hearDistance(position) > (s.Far or Config.Far) then
		return
	end
	if not allowed(name, s) then
		return
	end
	local take = pickTake(name, s)
	local player = Instance.new("AudioPlayer")
	player.Asset = asset(take[1])
	player.Volume = s.Volume * (take[2] or 1)
	player.PlaybackSpeed = (s.Pitch[1] + math.random() * (s.Pitch[2] - s.Pitch[1])) * (pitch or 1)
	if take[3] then
		player.PlaybackRegion = NumberRange.new(take[3], take[4] or 9999)
	end
	local host: Instance = oneShots
	if position then
		local emitter = Instance.new("AudioEmitter")
		emitter.AudioInteractionGroup = Config.Group
		emitter:SetDistanceAttenuation(curve(name, s))
		if typeof(at) == "Vector3" then
			local spot = Instance.new("Attachment")
			spot.WorldPosition = position
			spot.Parent = workspace.Terrain
			host = spot
			emitter.Parent = spot
		else
			emitter.Parent = at :: Instance
			host = emitter
		end
		player.Parent = host
		wire(player, emitter, player)
	else
		player.Parent = oneShots
		wire(player, master, player)
	end
	local function clean()
		if host ~= oneShots then
			host:Destroy()
		end
		player:Destroy()
	end
	player.Ended:Once(clean)
	task.delay(Config.MaxLife, function()
		if player.Parent then
			clean()
		end
	end)
	player:Play()
end

function Sfx.Fader(name: string): AudioFader
	local fader = Instance.new("AudioFader")
	fader.Name = name
	fader.Volume = 0
	fader.Parent = root
	wire(fader, master, fader)
	return fader
end

function Sfx.Loop(name: string, fader: AudioFader): AudioPlayer
	local s = spec(name)
	assert(s.Loop, name .. " is not a Loop sound")
	local player = Instance.new("AudioPlayer")
	player.Name = name
	player.Asset = asset(s.Takes[1][1])
	player.Volume = s.Volume
	player.Looping = true
	player.Parent = fader
	wire(player, fader, player)
	return player
end

function Sfx.SetVolume(scale: number)
	master.Volume = Config.Volume * scale
end

function Sfx.Preload()
	local cache = Instance.new("Folder")
	cache.Name = "Preload"
	cache.Parent = root
	local seen = {}
	for _, s in Config.Sounds do
		for _, take in s.Takes do
			if not seen[take[1]] then
				seen[take[1]] = true
				local player = Instance.new("AudioPlayer")
				player.Asset = asset(take[1])
				player.Parent = cache
			end
		end
	end
end

return Sfx
