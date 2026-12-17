--[[
	ClassController - the class pick window (ClassConfig): the UiPack "Class" menu built with PackViews/UpgradesView, one
	row per class (its icon, name in the class colour, its stats and how it plays) with a Choose button, or a grey
	Current on the class you wear. Choosing fires ClassPick { Class }; the server saves it and re-dresses you, and the
	window repaints from the character's class attribute. It opens by itself on a first join (no saved class), and
	from its topbar icon (TopbarConfig) any time after.
]]
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Config = require(ReplicatedStorage.Shared.Config.ClassConfig)
local CombatConfig = require(ReplicatedStorage.Shared.Config.CombatConfig)
local IconPick = require(ReplicatedStorage.Shared.Modules.IconPick)
local Net = require(ReplicatedStorage.Shared.Modules.Net)
local UpgradesView = require(ReplicatedStorage.Shared.Modules.PackViews.UpgradesView)
local ClientState = require(script.Parent.Parent.State.ClientState)

local ClassController = {}

local player = Players.LocalPlayer
local view

local function current(): string?
	local character = player.Character
	return character and character:GetAttribute(CombatConfig.ClassAttribute)
end

local function statLine(stats): string
	local parts = {}
	for _, key in Config.StatOrder do
		if stats[key] > 0 then
			table.insert(parts, string.format(Config.Stats[key], stats[key]))
		end
	end
	return table.concat(parts, Config.StatGap)
end

local function render()
	local wearing = current()
	for _, def in Config.Classes do
		local stats = CombatConfig.Classes[def.Key]
		local button = if wearing == def.Key and ClientState.Data[Config.Field] then Config.Button.Current else Config.Button.Pick
		view:SetRow(def.Key, {
			Title = def.Key,
			Before = statLine(stats) .. "\n" .. def.Blurb,
			Button = button.Text,
			Color = button.Color,
		})
		view.Rows[def.Key].Row.Title.TextColor3 = stats.Color
	end
end

function ClassController.Start()
	local rows = {}
	for _, def in Config.Classes do
		table.insert(rows, { Key = def.Key, Title = def.Key, Icon = IconPick.Image(def.Icon), OnPress = function()
			Net.Get("ClassPick"):Fire({ Class = def.Key })
		end })
	end
	view = UpgradesView.new(Config.Menu, { Window = { OnClose = ClientState.CloseMenu }, Rows = rows })
	view.Window:SetTitle(Config.Title)
	ClientState.RegisterMenu(Config.Menu, function()
		render()
		view:Open()
	end, function()
		view:Close()
	end)

	local function repaint()
		if ClientState.MenuOpen() == Config.Menu then
			render()
		end
	end
	ClientState.On("Data", repaint)
	local function watch(character: Model)
		character:GetAttributeChangedSignal(CombatConfig.ClassAttribute):Connect(repaint)
		repaint()
	end
	player.CharacterAdded:Connect(watch)
	if player.Character then
		watch(player.Character)
	end

	-- First join: no class saved yet, so ask once the save has loaded.
	local function askFirst()
		if player:GetAttribute("Loaded") and not ClientState.Data[Config.Field] then
			task.delay(Config.AskFirst, function()
				if not ClientState.Data[Config.Field] and not ClientState.MenuOpen() then
					ClientState.OpenMenu(Config.Menu)
				end
			end)
			return true
		end
		return player:GetAttribute("Loaded") == true
	end
	if not askFirst() then
		local connection
		connection = player:GetAttributeChangedSignal("Loaded"):Connect(function()
			if askFirst() then
				connection:Disconnect()
			end
		end)
	end
end

return ClassController
