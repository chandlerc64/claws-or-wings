--[[
	WorldSignController — the floating signs of WorldSignConfig: one BillboardGui per sign in PlayerGui, adorned to
	its target, sized in studs by UiKit's WorldLabel (WorldLabelController keeps it world-sized), built from GameUI
	pack pieces (icon + the pack's 3D gradient title + a subtitle) and bobbing.
]]
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Config = require(ReplicatedStorage.Shared.Config.WorldSignConfig)
local UIConfig = require(ReplicatedStorage.Shared.Config.UIConfig)
local UiPackConfig = require(ReplicatedStorage.Shared.Config.UiPackConfig)
local IconPick = require(ReplicatedStorage.Shared.Modules.IconPick)
local Scheduler = require(ReplicatedStorage.Shared.Modules.Scheduler)
local UiPack = require(ReplicatedStorage.Shared.Modules.UiPack)
local WorldLabel = require(ReplicatedStorage.Shared.Modules.WorldLabel)

local WorldSignController = {}

local L = Config.Layout
local player = Players.LocalPlayer
local signs: { { Gui: BillboardGui, Lift: number, Phase: number } } = {}

local function find(path: string): Instance?
	local node: Instance? = workspace
	for name in path:gmatch("[^%.]+") do
		node = node and node:WaitForChild(name, 10)
	end
	return node
end

local function build(spec)
	local target = find(spec.Target)
	if not target then
		warn("[WorldSign] no target " .. spec.Target)
		return
	end
	local part = if target:IsA("Model") then target.PrimaryPart else target
	local box, size = part.CFrame, part.Size
	if target:IsA("Model") then -- (an if-expression would keep only GetBoundingBox's first value)
		box, size = target:GetBoundingBox()
	end
	local top = box.Position.Y + size.Y / 2 - part.Position.Y -- the target's top, relative to the adornee
	local gui = Instance.new("BillboardGui")
	gui.Name = "Sign_" .. spec.Title
	gui.Adornee = part
	gui.LightInfluence = 0
	gui.ResetOnSpawn = false
	gui.ZIndexBehavior = Enum.ZIndexBehavior.Sibling -- the pack's 3D labels stack their layers by sibling order
	WorldLabel.Apply(gui, UIConfig.WorldLabels[spec.Kind])
	local row = Instance.new("Frame") -- icon + title, centred
	row.BackgroundTransparency, row.Size = 1, UDim2.fromScale(1, L.Title)
	local list = Instance.new("UIListLayout")
	list.FillDirection, list.HorizontalAlignment = Enum.FillDirection.Horizontal, Enum.HorizontalAlignment.Center
	list.SortOrder = Enum.SortOrder.LayoutOrder -- (the default sorts by Name)
	list.VerticalAlignment, list.Padding = Enum.VerticalAlignment.Center, UDim.new(L.Gap, 0)
	list.Parent = row
	local icon = Instance.new("ImageLabel")
	icon.BackgroundTransparency, icon.Image, icon.ScaleType = 1, IconPick.Image(spec.Icon), Enum.ScaleType.Fit
	icon.Size = UDim2.fromScale(L.Icon, L.Icon)
	icon.SizeConstraint = Enum.SizeConstraint.RelativeYY
	icon.Parent = row
	local title = UiPack.Get("StatText")
	title.Size, title.AutomaticSize = UDim2.fromScale(0.75, 1), Enum.AutomaticSize.None
	title.LayoutOrder = 1
	UiPack.Text(title, spec.Title)
	UiPack.TextGradient(title, spec.Gradient)
	title.Parent = row
	row.Parent = gui
	local sub = Instance.new("TextLabel")
	sub.BackgroundTransparency, sub.Position, sub.Size = 1, UDim2.fromScale(0, 1 - L.Subtitle), UDim2.fromScale(1, L.Subtitle)
	sub.FontFace, sub.TextScaled, sub.Text, sub.TextColor3 = UiPackConfig.Font, true, spec.Subtitle, Config.SubtitleColor
	local stroke = Instance.new("UIStroke")
	stroke.Thickness, stroke.Color = Config.Stroke, Color3.fromRGB(25, 25, 25)
	stroke.Parent = sub
	sub.Parent = gui
	gui.Parent = player.PlayerGui
	table.insert(signs, { Gui = gui, Lift = top + spec.Lift, Phase = #signs })
end

function WorldSignController.Start()
	for _, spec in Config.Signs do
		task.spawn(build, spec)
	end
	Scheduler.Bind("WorldSigns", "Motion", function()
		local t = os.clock() * Config.Bob.Speed
		for _, s in signs do
			s.Gui.StudsOffsetWorldSpace = Vector3.new(0, s.Lift + math.sin(t + s.Phase) * Config.Bob.Height, 0)
		end
	end)
end

return WorldSignController
