--[[
	SettingsMenu — the Settings window (SettingsConfig): the pack's Upgrades window shell (menu "Settings",
	PackViews/UpgradesView) with one pack row per setting: title on the border, icon, a short description and one
	button. A Choice steps to its next option (Camera: FIRST / THIRD), a Steps row to its next value and wraps (Music,
	Sounds: OFF / 25% ... 100%), a Toggle flips; each saves through ClientState.SetSetting and the owning controller
	applies it from the "Settings" event (CameraController, MusicController, SoundController). SkipTutorial shows only
	while the tutorial runs (the "Tutorial" attribute) and fires "SkipTutorial". The Settings topbar icon opens it.
	Kit Settings system, extended with Choice / Steps for Dark Fantasy 3.
]]
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Config = require(ReplicatedStorage.Shared.Config.SettingsConfig)
local Net = require(ReplicatedStorage.Shared.Modules.Net)
local UpgradesView = require(ReplicatedStorage.Shared.Modules.PackViews.UpgradesView)
local ClientState = require(script.Parent.Parent.State.ClientState)

local SettingsMenu = {}

local player = Players.LocalPlayer
local view = nil
local shown = {} -- key -> the button text last drawn (a change pops the row)

-- The saved value, or the row's Default before the first snapshot lands.
local function value(def): any
	local v = ClientState.Settings[def.Key]
	if v == nil then
		return def.Default
	end
	return v
end

-- The entry after `current` in a list, wrapping round.
local function after(list, current)
	local i = table.find(list, current) or 0
	return list[i % #list + 1]
end

local function press(def)
	if def.Kind == "Choice" then
		ClientState.SetSetting(def.Key, after(def.Options, value(def)))
	elseif def.Kind == "Steps" then
		ClientState.SetSetting(def.Key, after(def.Steps, value(def)))
	elseif def.Kind == "Toggle" then
		ClientState.SetSetting(def.Key, not value(def))
	elseif def.Kind == "SkipTutorial" then
		Net.Get("SkipTutorial"):Fire({})
	end
end

-- The button's text and palette for a setting's current state.
local function look(def): (string, string)
	local B, L = Config.Buttons, Config.Labels
	local v = value(def)
	if def.Kind == "Choice" then
		return def.Labels[v] or tostring(v), B.On
	elseif def.Kind == "Steps" then
		if v <= 0 then
			return L.Off, B.Off
		end
		return string.format(L.Percent, math.round(v * 100)), B.On
	elseif def.Kind == "Toggle" then
		local on = v == true
		if def.Inverted then
			on = not on
		end
		return on and "ON" or "OFF", on and B.On or B.Off
	end
	return L.Skip, B.Skip
end

local function refresh()
	for _, def in Config.Rows do
		local text, color = look(def)
		view:SetRow(def.Key, { Before = def.Desc or "", Button = text, Color = color })
		if shown[def.Key] and shown[def.Key] ~= text then
			view:Pop(def.Key)
		end
		shown[def.Key] = text
		if def.Kind == "SkipTutorial" then
			view:SetVisible(def.Key, player:GetAttribute("Tutorial") ~= nil)
		end
	end
	view:EvenText() -- every description at one size (the longest one's fit)
end

function SettingsMenu.Start()
	local rows = {}
	for _, def in Config.Rows do
		table.insert(rows, { Key = def.Key, Title = def.Title, Icon = def.Icon or "", OnPress = function()
			press(def)
		end })
	end
	view = UpgradesView.new(Config.Menu, { Window = { OnClose = ClientState.CloseMenu }, Rows = rows })
	ClientState.RegisterMenu(Config.Menu, function()
		refresh()
		view:Open()
	end, function()
		view:Close()
	end)
	ClientState.On("Settings", refresh)
	player:GetAttributeChangedSignal("Tutorial"):Connect(refresh)
	refresh()
end

return SettingsMenu
