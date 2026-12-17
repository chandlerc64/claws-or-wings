--[[
	SettingsService — the saved settings (data.Settings, the SettingsConfig.Rows that hold a value: Choice, Steps,
	Toggle). It defaults them on load, sends them in the client snapshot (ClientState.Settings) and stores the
	client's changes from "SaveSettings" { [Key] = value }: only known keys, and only a value that row allows (one of
	a Choice's Options, one of a Steps row's Steps, a boolean for a Toggle). The keys in SettingsConfig.Attributes are
	mirrored to Player attributes. Kit Settings system, extended with Choice / Steps for Dark Fantasy 3.
	  SettingsService.Get(player, key) -> value
]]
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Config = require(ReplicatedStorage.Shared.Config.SettingsConfig)
local Net = require(ReplicatedStorage.Shared.Modules.Net)
local DataService = require(script.Parent.DataService)

local SettingsService = {}

local rows = {} -- key -> the row of every setting that saves a value
for _, row in Config.Rows do
	if row.Kind == "Choice" or row.Kind == "Steps" or row.Kind == "Toggle" then
		rows[row.Key] = row
	end
end

local function allowed(row, value): boolean
	if row.Kind == "Choice" then
		return table.find(row.Options, value) ~= nil
	elseif row.Kind == "Steps" then
		return table.find(row.Steps, value) ~= nil
	end
	return typeof(value) == "boolean"
end

local function mirror(player: Player, settings)
	for _, key in Config.Attributes do
		player:SetAttribute(key, settings[key])
	end
end

function SettingsService.Get(player: Player, key: string): any
	local data = DataService.Get(player)
	return data and data.Settings[key]
end

function SettingsService.Start()
	DataService.AddSnapshot("Settings")
	DataService.OnPrepare(function(player, data)
		data.Settings = data.Settings or {}
		for key, row in rows do
			if not allowed(row, data.Settings[key]) then
				data.Settings[key] = row.Default
			end
		end
		mirror(player, data.Settings)
	end)
	Net.Get("SaveSettings"):Connect(function(player, payload)
		local data = DataService.Get(player)
		if not data or typeof(payload) ~= "table" then
			return
		end
		for key, value in payload do
			local row = rows[key]
			if row and allowed(row, value) then
				data.Settings[key] = value
			end
		end
		mirror(player, data.Settings)
	end)
end

return SettingsService
