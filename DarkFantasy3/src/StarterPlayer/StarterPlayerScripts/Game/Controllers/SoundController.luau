--[[
	SoundController — plays named effects from SoundConfig, 2D (SoundService) or 3D at a part / attachment:
	  SoundController.Play(name, at?, pitch?)
	and hooks every UiKit button click (Ui.OnClick) to the "Click" sound. Game-specific stings (pickups,
	splashes, gains) are wired by the controllers that own those moments, calling Play.
	The button audit (+1 Log Rolling): any GuiButton in PlayerGui that Ui.Feel never hooked (Studio-made, raw
	TextButtons) gets the press feel + Click too (SoundConfig.Buttons).
	The player's Sounds setting (SoundConfig.SettingKey, 0..1, the Settings window) scales these sounds and the world
	audio's master fader (Sfx.SetVolume: combat, footsteps, ambience).
]]
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local SoundService = game:GetService("SoundService")

local Config = require(ReplicatedStorage.Shared.Config.SoundConfig)
local Ui = require(ReplicatedStorage.Shared.Modules.Ui)
local Sfx = require(ReplicatedStorage.Shared.Modules.Sfx)
local ClientState = require(script.Parent.Parent.State.ClientState)

local SoundController = {}

local B = Config.Buttons
local volume = 1 -- the Sounds setting

function SoundController.Play(name: string, at: Instance?, pitch: number?)
	local entry = Config.Sounds[name]
	if not entry or entry.Id == "" then
		return
	end
	local sound = Instance.new("Sound")
	sound.SoundId = entry.Id
	sound.Volume = entry.Volume * Config.Volume * volume
	sound.PlaybackSpeed = pitch or entry.Pitch or 1
	sound.Parent = at or SoundService
	sound.Ended:Once(function()
		sound:Destroy()
	end)
	sound:Play()
	task.delay(Config.MaxLifetime, function()
		if sound.Parent then
			sound:Destroy()
		end
	end)
end

local function skipped(button: GuiButton): boolean
	local gui = button:FindFirstAncestorWhichIsA("LayerCollector")
	for _, prefix in B.Skip do
		if gui and string.sub(gui.Name, 1, #prefix) == prefix then
			return true
		end
	end
	return gui == nil
end

local function audit(button: Instance)
	-- deferred: the code that made the button calls Ui.Feel right after parenting it
	task.defer(function()
		if button:IsA("GuiButton") and button.Parent and not button:GetAttribute(B.FeelAttr) and not skipped(button) then
			Ui.Feel(button)
			button.Activated:Connect(function()
				SoundController.Play("Click")
			end)
		end
	end)
end

function SoundController.Start()
	local function applySetting()
		volume = ClientState.Settings[Config.SettingKey] or 1
		Sfx.SetVolume(volume)
	end
	ClientState.On("Settings", applySetting)
	applySetting()
	Ui.OnClick = function()
		SoundController.Play("Click")
	end
	local gui = Players.LocalPlayer:WaitForChild("PlayerGui")
	for _, button in gui:GetDescendants() do
		audit(button)
	end
	gui.DescendantAdded:Connect(audit)
end

return SoundController
