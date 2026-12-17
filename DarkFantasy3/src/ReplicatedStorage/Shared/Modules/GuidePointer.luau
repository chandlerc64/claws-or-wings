--[[
	GuidePointer — the guiding arrow from the avatar to a target (look: GuidePointerConfig; client only). A path of
	scrolling chevrons over a pulsing glow floats Hover studs over the ground from just ahead of the avatar's feet to
	the floor under the target, a spinning ring with sparkles lies on that spot, and a bouncing marker sits over it.
	  local pointer = GuidePointer.new(name)
	  pointer:Update(target?, text?, icon?)   a part to point at (marker text, Marker.Icons key), nil hides it. Call it
	                                          at any rate: the pointer draws itself every frame (its own Scheduler job).
	                                          Everything hides while the avatar stands on the target.
	One pointer per guide (tutorial, "go to the egg", "go to the portal"): each owns its parts and its job.
]]
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Config = require(ReplicatedStorage.Shared.Config.GuidePointerConfig)
local Device = require(script.Parent.Device)
local Scheduler = require(script.Parent.Scheduler)
local Ui = require(script.Parent.Ui)
local VFXKit = require(script.Parent.VFXKit)

local GuidePointer = {}
GuidePointer.__index = GuidePointer

local player = Players.LocalPlayer

local function host(name: string, parent: Instance): Part
	return Ui.Make("Part", { Name = name, Anchored = true, CanCollide = false, CanQuery = false, CanTouch = false,
		Transparency = 1, Size = Vector3.one, Parent = parent })
end

function GuidePointer.new(name: string)
	local A, M = Config.Arrow, Config.Marker
	local self = setmetatable({ Name = name, On = false }, GuidePointer)
	self.Point = host(name .. "Point", workspace)
	self.From = VFXKit.Attachment(self.Point, nil, "From") -- moved to the avatar's feet every frame (world space)
	self.End = VFXKit.Attachment(self.Point, nil, "End")
	local G = A.Glow
	self.Glow = VFXKit.Beam(self.From, self.End, { Name = "Glow", Tex = G.Tex, Width = { G.Width, G.Width }, FaceCamera = A.FaceCamera,
		Segments = 1, Color = G.Colors, Fade = G.Fade, LE = 1, Bright = G.Bright, Z = 0 })
	self.Beam = VFXKit.Beam(self.From, self.End, { Name = "Chevrons", Tex = A.Texture, Mode = "Wrap", Length = A.Spacing, Speed = A.Speed,
		Width = { A.Width, A.Width }, FaceCamera = A.FaceCamera, Segments = 1, Color = A.Colors, Fade = A.Fade, LE = A.LightEmission,
		Bright = A.Bright, Z = 1 })
	local R = A.Ring
	self.Spot = host(name .. "Spot", self.Point)
	self.Rings = { VFXKit.Ring(self.Spot, CFrame.new(), R.Radius, { Tex = R.Tex, Width = { R.Width, R.Width }, Color = R.Color,
		Bright = R.Bright, Fade = R.Fade }) }
	local fx = VFXKit.Attachment(self.Spot, Vector3.new(0, 0.3, 0), "Fx")
	self.Fx = {}
	for _, recipe in A.Fx do
		for _, e in VFXKit.Recipe(fx, recipe[1], recipe[2]) do
			table.insert(self.Fx, e)
		end
	end
	local size = M.Size * (if Device.TouchOnly() then M.Touch else 1)
	self.Marker = Ui.Make("BillboardGui", { Name = name .. "Marker", ResetOnSpawn = false, Size = UDim2.fromOffset(size.X, size.Y),
		AlwaysOnTop = true, Enabled = false, Parent = player:WaitForChild("PlayerGui") })
	self.Icon = Ui.Make("ImageLabel", { Size = UDim2.fromScale(1, 0.5), Position = UDim2.fromScale(0, 0.5), BackgroundTransparency = 1,
		ScaleType = Enum.ScaleType.Fit, Image = M.Icons.Down, ImageColor3 = M.Color, Parent = self.Marker }) -- tinted like the HERE text
	self.Text = Ui.Label({ Size = UDim2.fromScale(1, 0.45), Text = M.Text, Title = true, MaxSize = math.round(48 * size.Y / M.Size.Y),
		TextColor3 = M.Color, Parent = self.Marker })
	self:Show(false)
	return self
end

function GuidePointer:Show(on: boolean)
	self.On = on
	self.Marker.Enabled = on
	for _, list in { { self.Beam, self.Glow }, self.Rings, self.Fx } do
		for _, fx in list do
			fx.Enabled = on
			fx:SetAttribute("Culled", nil) -- PerformanceController's mark: it must not switch a hidden pointer back on
		end
	end
end

local function standingOn(part: BasePart, root: BasePart): boolean
	local at = part.CFrame:PointToObjectSpace(root.Position)
	return math.abs(at.X) <= part.Size.X / 2 and math.abs(at.Z) <= part.Size.Z / 2
end

-- The floor under the target (the target itself when it is solid): where the path ends and the ring lies. Found once per target.
local function floorUnder(target: BasePart): Vector3
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Exclude
	params.FilterDescendantsInstances = { player.Character :: Instance }
	local top = target.Position + Vector3.new(0, target.Size.Y / 2 + 0.5, 0)
	local hit = workspace:Raycast(top, Vector3.new(0, -Config.Arrow.FloorRay, 0), params)
	return if hit then hit.Position else target.Position - Vector3.new(0, target.Size.Y / 2, 0)
end

-- A flat beam's ribbon spans its attachments' SecondaryAxis (the Y column): put the path's sideways direction there.
local function lay(a: Attachment, at: Vector3, along: Vector3)
	local side = along:Cross(Vector3.yAxis).Unit
	a.WorldCFrame = CFrame.fromMatrix(at, along, side)
end

function GuidePointer:Draw()
	local target = self.Target
	local root = player.Character and player.Character:FindFirstChild("HumanoidRootPart") :: BasePart?
	local humanoid = player.Character and player.Character:FindFirstChildOfClass("Humanoid")
	local on = target ~= nil and target.Parent ~= nil and root ~= nil and humanoid ~= nil and not standingOn(target, root)
	if on ~= self.On then
		self:Show(on)
	end
	if not on then
		return
	end
	local A, M = Config.Arrow, Config.Marker
	if self.Text.Text ~= self.Label then
		self.Text.Text = self.Label
	end
	local image = M.Icons[self.IconKey]
	if self.Icon.Image ~= image then
		self.Icon.Image = image
	end
	if self.FloorOf ~= target then
		self.FloorOf, self.Floor = target, floorUnder(target)
	end
	local lift = Vector3.new(0, A.Hover, 0)
	local feet = root.Position - Vector3.new(0, humanoid.HipHeight + root.Size.Y / 2, 0)
	local flat = Vector3.new(self.Floor.X - feet.X, 0, self.Floor.Z - feet.Z)
	if flat.Magnitude < 0.5 then
		return
	end
	local dir = flat.Unit
	-- the path starts a few studs ahead of the avatar (toward the target), so the avatar never hides it, and stops at the ring
	local from = feet + dir * math.min(A.Lead, flat.Magnitude) + lift
	local to = self.Floor - dir * math.min(A.Ring.Radius, flat.Magnitude) + lift
	-- the host part rides the path: distance-based effect culling judges a beam by its part's position (LR 2026-10-18:
	-- parked at the origin, far from the lobby, the culler switched the beams off every second)
	self.Point.CFrame = CFrame.new(from)
	lay(self.From, from, dir)
	lay(self.End, to, dir)
	local now = os.clock()
	local G = A.Glow
	local width = G.Width * (1 + math.sin(now * G.PulseSpeed) * G.Pulse)
	self.Glow.Width0, self.Glow.Width1 = width, width
	self.Spot.CFrame = CFrame.new(self.Floor + Vector3.new(0, A.Ring.Hover, 0)) * CFrame.Angles(0, now * A.Ring.Spin, 0)
	if self.Marker.Adornee ~= target then
		self.Marker.Adornee = target
	end
	self.Marker.StudsOffsetWorldSpace = Vector3.new(0, target.Size.Y / 2 + M.Lift + math.abs(math.sin(now * M.BounceSpeed)) * M.Bounce, 0)
end

function GuidePointer:Update(target: BasePart?, text: string?, icon: string?)
	self.Target, self.Label, self.IconKey = target, text or Config.Marker.Text, icon or "Down"
	self.Job = self.Job or Scheduler.Bind("GuidePointer_" .. self.Name, "Frame", function()
		self:Draw()
	end)
end

return GuidePointer
