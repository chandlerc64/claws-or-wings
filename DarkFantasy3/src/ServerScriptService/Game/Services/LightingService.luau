--[[
	LightingService - applies LightingConfig to Lighting and its post effects when the server starts, so the look
	lives in one file instead of hand-set properties. Creates any missing Atmosphere / Bloom / ColorCorrection / Sky.
	LightingService.Apply() can be re-run from the command bar while tuning (require it, call Apply).
]]
local Lighting = game:GetService("Lighting")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local LightingConfig = require(ReplicatedStorage.Shared.Config.LightingConfig)

local LightingService = {}

local function value(v)
	if type(v) == "table" and #v == 3 then
		return Color3.fromRGB(v[1], v[2], v[3])
	end
	return v
end

local function set(inst: Instance, props: { [string]: any })
	for key, v in props do
		if key ~= "Name" then
			local ok, err = pcall(function()
				(inst :: any)[key] = value(v)
			end)
			if not ok then
				warn(`[LightingService] {inst.Name}.{key}: {err}`)
			end
		end
	end
end

local function child(className: string, name: string?): Instance
	local inst = if name then Lighting:FindFirstChild(name) else Lighting:FindFirstChildOfClass(className)
	if inst and not inst:IsA(className) then
		inst = nil
	end
	inst = inst or Lighting:FindFirstChildOfClass(className)
	if not inst then
		inst = Instance.new(className)
		inst.Parent = Lighting
	end
	if name then
		inst.Name = name
	end
	return inst
end

function LightingService.Apply()
	local cfg = LightingConfig
	set(Lighting, cfg.Lighting)
	set(child("Atmosphere"), cfg.Atmosphere)
	set(child("BloomEffect"), cfg.Bloom)
	set(child("ColorCorrectionEffect", cfg.ColorCorrection.Name), cfg.ColorCorrection)
	set(child("Sky", cfg.Sky.Name), cfg.Sky)
end

function LightingService.Start()
	LightingService.Apply()
end

return LightingService
