--[[
	LightingController - the dungeon grade, on this client only (LightingConfig.Dungeons).

	The server's LightingService applies the village look to everyone. When the local player joins a dungeon run,
	DungeonService sets the player attribute DungeonKit (SunkenCrypt / DrownedOssuary); this tweens Lighting, the
	Atmosphere and the DF3_Grade ColorCorrection to that kit's values (keys not listed keep the village value).
	When the attribute clears (boss cleared and sent home, climb out, death out of the run, leaving) it tweens back
	to the village values from the same config, so there is one source of truth and nothing to snapshot.
	Event-driven: one attribute listener, no polling.
]]
local Lighting = game:GetService("Lighting")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")

local LightingConfig = require(ReplicatedStorage.Shared.Config.LightingConfig)

local LightingController = {}

local player = Players.LocalPlayer
local tweens: { Tween } = {}

local function value(v: any): any
	if type(v) == "table" and #v == 3 then
		return Color3.fromRGB(v[1], v[2], v[3])
	end
	return v
end

-- Only properties TweenService can animate (numbers and colours); Name / Sky / booleans are never graded.
local function goals(village: { [string]: any }, over: { [string]: any }?): { [string]: any }
	local out = {}
	for key, v in village do
		local target = if over and over[key] ~= nil then over[key] else v
		target = value(target)
		if type(target) == "number" or typeof(target) == "Color3" then
			out[key] = target
		end
	end
	return out
end

local function targets(): { { any } }
	local list = {}
	local atmosphere = Lighting:FindFirstChildOfClass("Atmosphere")
	local grade = Lighting:FindFirstChild(LightingConfig.ColorCorrection.Name)
	table.insert(list, { Lighting, "Lighting" })
	if atmosphere then
		table.insert(list, { atmosphere, "Atmosphere" })
	end
	if grade and grade:IsA("ColorCorrectionEffect") then
		table.insert(list, { grade, "ColorCorrection" })
	end
	return list
end

local function apply(kit: string?)
	for _, t in tweens do
		t:Cancel()
	end
	table.clear(tweens)
	local grade = if kit then LightingConfig.Dungeons[kit] else nil
	local info = TweenInfo.new(LightingConfig.DungeonTween, Enum.EasingStyle.Sine, Enum.EasingDirection.InOut)
	for _, entry in targets() do
		local inst, section = entry[1] :: Instance, entry[2] :: string
		local props = goals(LightingConfig[section], grade and grade[section])
		local tween = TweenService:Create(inst, info, props)
		table.insert(tweens, tween)
		tween:Play()
	end
end

function LightingController.Start()
	player:GetAttributeChangedSignal("DungeonKit"):Connect(function()
		apply(player:GetAttribute("DungeonKit"))
	end)
	if player:GetAttribute("DungeonKit") then
		apply(player:GetAttribute("DungeonKit"))
	end
end

-- Command-bar tuning: require this module on the client and call Preview("SunkenCrypt") / Preview(nil).
LightingController.Preview = apply

return LightingController
