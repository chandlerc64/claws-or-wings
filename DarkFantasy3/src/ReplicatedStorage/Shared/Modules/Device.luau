--[[
	Device — the one place the client decides what it is running on (client only; harvested from +1 Log Rolling's
	2026-10-19 mobile scan, where every px-sized effect needed a phone multiplier):
	  Device.TouchOnly() -> boolean                 a touch screen with no keyboard (phones / tablets)
	  Device.Kind() -> "PC" | "Mobile" | "Console"   (analytics, mobile-only sizes)
	Systems keep their own phone multiplier in their config (e.g. GainFlyConfig.Touch) and pick it with TouchOnly.
]]
local GuiService = game:GetService("GuiService")
local UserInputService = game:GetService("UserInputService")

local Device = {}

function Device.TouchOnly(): boolean
	return UserInputService.TouchEnabled and not UserInputService.KeyboardEnabled
end

function Device.Kind(): string
	return if GuiService:IsTenFootInterface() then "Console" elseif Device.TouchOnly() then "Mobile" else "PC"
end

return Device
