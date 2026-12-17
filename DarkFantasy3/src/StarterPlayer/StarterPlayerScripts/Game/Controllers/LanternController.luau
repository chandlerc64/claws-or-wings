--[[
	LanternController - warm flame flicker on lanterns and torches (LanternConfig). Client only.
	Each warm Light under the config Roots is a Flame: it keeps its authored Brightness as the base and, near the
	camera, flickers with its own noise seed plus a rare short dip. Lights added later (dungeon runs) join
	automatically; removed ones leave.
]]
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Config = require(ReplicatedStorage.Shared.Config.LanternConfig)
local Scheduler = require(ReplicatedStorage.Shared.Modules.Scheduler)

local LanternController = {}

local Flame = {}
Flame.__index = Flame

function Flame.new(light: Light)
	return setmetatable({
		Light = light,
		Base = light.Brightness,
		Seed = math.random() * 1000,
		Dip = 0, -- seconds left in the current dip
	}, Flame)
end

function Flame:Update(t: number, dt: number)
	if math.random() < Config.Dip.Chance * dt then
		self.Dip = Config.Dip.Time
	end
	local dip = 0
	if self.Dip > 0 then
		self.Dip -= dt
		dip = Config.Dip.Depth * math.sin(math.pi * math.max(self.Dip, 0) / Config.Dip.Time)
	end
	local noise = (math.noise(self.Seed, t * Config.Speed) + 1) / 2 -- 0..1
	self.Light.Brightness = self.Base * (1 - Config.Depth * noise - dip)
end

function Flame:Rest()
	self.Light.Brightness = self.Base
end

local flames: { [Light]: any } = {}
local near: { [Light]: boolean } = {} -- flickering now (inside Range)

local function isWarm(light: Light): boolean
	local c = light.Color
	local r, g, b = c.R * 255, c.G * 255, c.B * 255
	return r >= g and g >= b and r - b >= Config.WarmGap
end

local function skipped(light: Light): boolean
	local model = light:FindFirstAncestorWhichIsA("Model")
	while model do
		if model:GetAttribute(Config.Skip) ~= nil then
			return true
		end
		model = model:FindFirstAncestorWhichIsA("Model")
	end
	return false
end

local function add(item: Instance)
	if item:IsA("Light") and isWarm(item) and not flames[item] and not skipped(item) then
		flames[item] = Flame.new(item)
	end
end

local function remove(item: Instance)
	if item:IsA("Light") then
		flames[item] = nil
		near[item] = nil
	end
end

local function watch(root: Instance)
	for _, item in root:GetDescendants() do
		add(item)
	end
	root.DescendantAdded:Connect(add)
	root.DescendantRemoving:Connect(remove)
end

local function position(light: Light): Vector3?
	local parent = light.Parent
	if parent and parent:IsA("Attachment") then
		return parent.WorldPosition
	elseif parent and parent:IsA("BasePart") then
		return parent.Position
	end
	return nil
end

function LanternController.Start()
	for _, name in Config.Roots do
		task.spawn(function()
			watch(workspace:WaitForChild(name))
		end)
	end
	Scheduler.Bind("Lanterns", Config.Tier, function(dt)
		local t = os.clock()
		local eye = Scheduler.Eye()
		for light, flame in flames do
			local at = position(light)
			if at and (at - eye).Magnitude <= Config.Range then
				near[light] = true
				flame:Update(t, dt)
			elseif near[light] then
				near[light] = nil
				flame:Rest()
			end
		end
	end)
end

return LanternController
