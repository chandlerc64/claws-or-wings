--[[
	AmbienceController - the background sound of where you are (AmbienceConfig, AudioConfig, Sfx).
	One AudioFader per bed; the active bed's loops play and its fader fades to 1, the others fade to 0 and stop.
	One-shots roll on the same Poll tick and play 3D at a random spot around the camera focus.
]]
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")

local Config = require(ReplicatedStorage.Shared.Config.AmbienceConfig)
local Scheduler = require(ReplicatedStorage.Shared.Modules.Scheduler)
local Sfx = require(ReplicatedStorage.Shared.Modules.Sfx)

local AmbienceController = {}

local player = Players.LocalPlayer

local Bed = {}
Bed.__index = Bed

function Bed.new(name: string, def)
	local self = setmetatable({}, Bed)
	self.Name = name
	self.Fader = Sfx.Fader("Ambience" .. name)
	self.Loops = {}
	for _, sound in def.Loops do
		table.insert(self.Loops, Sfx.Loop(sound, self.Fader))
	end
	self.Shots = {}
	for _, shot in def.OneShots do
		table.insert(self.Shots, { Def = shot, Next = 0 })
	end
	self.Token = 0
	return self
end

function Bed:Enter()
	self.Token += 1
	for _, loop in self.Loops do
		if not loop.IsPlaying then
			loop.TimePosition = math.random() * 20 -- start somewhere inside the take, not always at its first second
			loop:Play()
		end
	end
	local now = os.clock()
	for _, shot in self.Shots do
		shot.Next = now + shot.Def.Every[1] * math.random()
	end
	TweenService:Create(self.Fader, TweenInfo.new(Config.Fade), { Volume = 1 }):Play()
end

function Bed:Leave()
	self.Token += 1
	local token = self.Token
	TweenService:Create(self.Fader, TweenInfo.new(Config.Fade), { Volume = 0 }):Play()
	task.delay(Config.Fade, function()
		if token == self.Token then
			for _, loop in self.Loops do
				loop:Stop()
			end
		end
	end)
end

function Bed:Roll(focus: Vector3)
	local now = os.clock()
	for _, shot in self.Shots do
		if now >= shot.Next then
			local d = shot.Def
			shot.Next = now + d.Every[1] + math.random() * (d.Every[2] - d.Every[1])
			local angle = math.random() * math.pi * 2
			local distance = d.Distance[1] + math.random() * (d.Distance[2] - d.Distance[1])
			local height = Config.Height[1] + math.random() * (Config.Height[2] - Config.Height[1])
			Sfx.Play(d.Sound, focus + Vector3.new(math.cos(angle) * distance, height, math.sin(angle) * distance))
		end
	end
end

-- Zone models are static scenery: each box is measured once, the first time its model is there.
local boxes: { [string]: { CFrame | Vector3 } } = {}
local function boxOf(path: { string }): (CFrame?, Vector3?)
	local key = table.concat(path, ".")
	local box = boxes[key]
	if box then
		return box[1] :: CFrame, box[2] :: Vector3
	end
	local node: Instance? = workspace
	for _, name in path do
		node = node and node:FindFirstChild(name)
	end
	if not node then
		return nil, nil
	end
	-- world-axis box over every part (the zone may be a Model or a Folder)
	local lo, hi = Vector3.one * math.huge, -Vector3.one * math.huge
	for _, part in node:GetDescendants() do
		if part:IsA("BasePart") then
			local half = part.Size / 2
			local cf = part.CFrame
			local extent = Vector3.new(
				math.abs(cf.RightVector.X) * half.X + math.abs(cf.UpVector.X) * half.Y + math.abs(cf.LookVector.X) * half.Z,
				math.abs(cf.RightVector.Y) * half.X + math.abs(cf.UpVector.Y) * half.Y + math.abs(cf.LookVector.Y) * half.Z,
				math.abs(cf.RightVector.Z) * half.X + math.abs(cf.UpVector.Z) * half.Y + math.abs(cf.LookVector.Z) * half.Z
			)
			lo = lo:Min(cf.Position - extent)
			hi = hi:Max(cf.Position + extent)
		end
	end
	if lo.X > hi.X then
		return nil, nil
	end
	local cf, size = CFrame.new((lo + hi) / 2), hi - lo
	boxes[key] = { cf, size }
	return cf, size
end

local function inside(focus: Vector3, path: { string }): boolean
	local cf, size = boxOf(path)
	if not cf then
		return false
	end
	local p = cf:PointToObjectSpace(focus)
	local half = size / 2 + Vector3.one * Config.Margin
	return math.abs(p.X) <= half.X and math.abs(p.Y) <= half.Y and math.abs(p.Z) <= half.Z
end

local function zoneAt(focus: Vector3): string
	for _, zone in Config.Zones do
		if zone.Default or (zone.Attribute and player:GetAttribute(zone.Attribute)) or (zone.Box and inside(focus, zone.Box)) then
			return zone.Bed
		end
	end
	error("AmbienceConfig.Zones needs a Default zone")
end

function AmbienceController.Start()
	local beds = {}
	for name, def in Config.Beds do
		beds[name] = Bed.new(name, def)
	end
	local current: string? = nil
	Scheduler.Every("Ambience", Config.Poll, function()
		local focus = workspace.CurrentCamera.Focus.Position
		local name = zoneAt(focus)
		if name ~= current then
			if current then
				beds[current]:Leave()
			end
			current = name
			beds[name]:Enter()
		end
		beds[name]:Roll(focus)
	end)
end

return AmbienceController
