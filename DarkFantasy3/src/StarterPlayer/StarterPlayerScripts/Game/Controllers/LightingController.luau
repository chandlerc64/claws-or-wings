--[[
	LightingController - the dungeon grade, on this client only (LightingConfig.Dungeons).

	The server's LightingService applies the village look to everyone. When the local player joins a dungeon run,
	DungeonService sets the player attribute DungeonKit (SunkenCrypt / DrownedOssuary); this tweens Lighting, the
	Atmosphere and the DF3_Grade ColorCorrection to that kit's values (keys not listed keep the village value).
	When the attribute clears (boss cleared and sent home, climb out, death out of the run, leaving) it tweens back
	to the village values from the same config, so there is one source of truth and nothing to snapshot.
	Event-driven: one attribute listener, no polling. When the change comes with a portal fade (joining a run, the
	boss-kill return), the grade is swapped while the screen is black (PortalConfig.FadeHold), not tweened in view.
]]
local Lighting = game:GetService("Lighting")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")

local LightingConfig = require(ReplicatedStorage.Shared.Config.LightingConfig)
local PortalConfig = require(ReplicatedStorage.Shared.Config.PortalConfig)
local ClientState = require(script.Parent.Parent.State.ClientState)

local LightingController = {}

local player = Players.LocalPlayer
local tweens: { Tween } = {}
local blackAt = -math.huge -- os.clock() when the latest portal fade reaches full black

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

local function apply(kit: string?, seconds: number?)
	for _, t in tweens do
		t:Cancel()
	end
	table.clear(tweens)
	local grade = if kit then LightingConfig.Dungeons[kit] else nil
	local info = TweenInfo.new(seconds or LightingConfig.DungeonTween, Enum.EasingStyle.Sine, Enum.EasingDirection.InOut)
	for _, entry in targets() do
		local inst, section = entry[1] :: Instance, entry[2] :: string
		local props = goals(LightingConfig[section], grade and grade[section])
		local tween = TweenService:Create(inst, info, props)
		table.insert(tweens, tween)
		tween:Play()
	end
end

-- The attribute and the portal's "Out" event can arrive in either order, so look a beat later: inside a fade, wait
-- for full black and swap within the black hold; otherwise tween in view as before.
local function changed()
	task.delay(0.1, function()
		local kit = player:GetAttribute("DungeonKit")
		local untilBlack = blackAt - os.clock()
		if untilBlack > -PortalConfig.FadeHold then
			task.delay(math.max(untilBlack, 0), function()
				if player:GetAttribute("DungeonKit") == kit then
					apply(kit, PortalConfig.FadeHold)
				end
			end)
		else
			apply(kit)
		end
	end)
end

function LightingController.Start()
	ClientState.On("PortalPhase", function(payload)
		if type(payload) == "table" and payload.Phase == "Out" then
			blackAt = os.clock() + PortalConfig.FadeOut
		end
	end)
	player:GetAttributeChangedSignal("DungeonKit"):Connect(changed)
	if player:GetAttribute("DungeonKit") then
		apply(player:GetAttribute("DungeonKit"))
	end
end

-- Command-bar tuning: require this module on the client and call Preview("SunkenCrypt") / Preview(nil).
LightingController.Preview = apply

return LightingController
