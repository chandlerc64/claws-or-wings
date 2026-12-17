--[[
	MusicController — background music by mood (MusicConfig). Every Check seconds it picks the mood:
	SetOverride's mood if one is set (a boss fight, an area's own music), else the first Rule whose player
	attribute is truthy or equals the rule's Equals (e.g. "Chased" -> Chase), else Default. Moods crossfade;
	each mood's playlist rotates when a track ends. The playlist is the Sounds in SoundService.<Folder>.<Mood>
	when that folder has any (Studio-edited), else the mood's Tracks. The SettingKey setting (0..1) scales the "Music" SoundGroup.
	  MusicController.SetOverride(mood?)   nil hands control back to the rules
]]
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local SoundService = game:GetService("SoundService")

local Config = require(ReplicatedStorage.Shared.Config.MusicConfig)
local Scheduler = require(ReplicatedStorage.Shared.Modules.Scheduler)
local Ui = require(ReplicatedStorage.Shared.Modules.Ui)
local ClientState = require(script.Parent.Parent.State.ClientState)

local MusicController = {}

local player = Players.LocalPlayer
local group: SoundGroup
local current = { Mood = nil, Sound = nil }
local playlistIndex = {}
local override: string? = nil

local function tracksOf(mood: string): { string }
	local folder = SoundService:FindFirstChild(Config.Folder)
	local edited = folder and folder:FindFirstChild(mood)
	local ids = {}
	if edited then
		for _, sound in edited:GetChildren() do
			if sound:IsA("Sound") and sound.SoundId ~= "" then
				table.insert(ids, sound.SoundId)
			end
		end
	end
	return if #ids > 0 then ids else Config.Moods[mood].Tracks
end

local function nextTrack(mood: string): string
	local tracks = tracksOf(mood)
	playlistIndex[mood] = (playlistIndex[mood] or math.random(#tracks)) % #tracks + 1
	return tracks[playlistIndex[mood]]
end

local function fadeOut(sound: Sound)
	Ui.Tween(sound, Config.Fade, { Volume = 0 }).Completed:Connect(function()
		sound:Destroy()
	end)
end

local function play(mood: string)
	if current.Sound then
		fadeOut(current.Sound)
	end
	local def = Config.Moods[mood]
	local sound = Ui.Make("Sound", {
		Name = "Music_" .. mood, SoundId = nextTrack(mood), Volume = 0, Looped = #tracksOf(mood) == 1,
		SoundGroup = group, Parent = SoundService,
	})
	sound.Ended:Connect(function()
		if current.Sound == sound then
			current.Mood = nil -- the next check starts the next track of the playlist
		end
	end)
	sound:Play()
	Ui.Tween(sound, Config.Fade, { Volume = def.Volume })
	current.Mood, current.Sound = mood, sound
end

local function moodNow(): string
	if override then
		return override
	end
	for _, rule in Config.Rules do
		local value = player:GetAttribute(rule.Attribute)
		if (rule.Equals == nil and value) or (rule.Equals ~= nil and value == rule.Equals) then
			return rule.Mood
		end
	end
	return Config.Default
end

function MusicController.SetOverride(mood: string?)
	assert(mood == nil or Config.Moods[mood], "unknown mood")
	override = mood
end

function MusicController.Start()
	group = Ui.Make("SoundGroup", { Name = "Music", Volume = Config.Volume, Parent = SoundService })
	local function applySetting()
		group.Volume = Config.Volume * (ClientState.Settings[Config.SettingKey] or 1) -- 0..1 from the Settings window
	end
	ClientState.On("Settings", applySetting)
	applySetting()
	local function check()
		local mood = moodNow()
		if mood ~= current.Mood and Config.Moods[mood] then
			play(mood)
		end
	end
	check()
	Scheduler.Every("Music", Config.Check, check)
end

return MusicController
