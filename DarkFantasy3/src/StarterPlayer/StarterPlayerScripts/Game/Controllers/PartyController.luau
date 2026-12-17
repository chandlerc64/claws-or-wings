--[[
	PartyController - the party panel (PartyConfig), left edge in HudConfig.Groups.Party: while you are in a dungeon run
	with others, one row per other member (class icon, name in the pack's 3D text, a pack health bar). Members are the
	players whose DungeonRun attribute matches yours. A fallen member's bar empties and turns grey. Refreshed on a
	Scheduler.Every job (change-only writes).
]]
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Config = require(ReplicatedStorage.Shared.Config.PartyConfig)
local CombatConfig = require(ReplicatedStorage.Shared.Config.CombatConfig)
local PackConfig = require(ReplicatedStorage.Shared.Config.UiPackConfig)
local IconPick = require(ReplicatedStorage.Shared.Modules.IconPick)
local Scheduler = require(ReplicatedStorage.Shared.Modules.Scheduler)
local Ui = require(ReplicatedStorage.Shared.Modules.Ui)
local UiPack = require(ReplicatedStorage.Shared.Modules.UiPack)
local HudController = require(script.Parent.HudController)

local PartyController = {}

local player = Players.LocalPlayer

local Row = {}
Row.__index = Row

local function paint(bar: Frame, palette: string)
	local p = PackConfig.Colors[palette]
	bar.Progress:FindFirstChildOfClass("UIGradient").Color = ColorSequence.new(p.Top, p.Bottom)
end

function Row.new(parent: Frame, order: number)
	local self = setmetatable({}, Row)
	local frame = Ui.Make("Frame", { Name = "Member" .. order, BackgroundTransparency = 1, LayoutOrder = order, Visible = false,
		Size = UDim2.fromScale(1, Config.RowHeight), Parent = parent })
	self.Icon = Ui.Make("ImageLabel", { Name = "Class", BackgroundTransparency = 1, Size = UDim2.fromScale(1, 1),
		SizeConstraint = Enum.SizeConstraint.RelativeYY, ScaleType = Enum.ScaleType.Fit, Parent = frame })
	local name = UiPack.Get("StatText")
	name.Name, name.AnchorPoint, name.ZIndex = "PlayerName", Vector2.zero, 5
	name.Position, name.Size = UDim2.fromScale(0.16, 0), UDim2.fromScale(0.84, Config.NameShare)
	name.Parent = frame
	self.Name = name
	self.Bar = UiPack.Bar({ Name = "Health", Position = UDim2.fromScale(0.16, Config.NameShare + 0.06),
		Size = UDim2.fromScale(0.84, 1 - Config.NameShare - 0.12), Parent = frame })
	self.Frame, self.Palette = frame, ""
	return self
end

function Row:Show(member: Player?)
	self.Frame.Visible = member ~= nil
	if not member then
		return
	end
	local character = member.Character
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	local alive = humanoid ~= nil and humanoid.Health > 0
	UiPack.Text(self.Name, member.DisplayName)
	local class = character and character:GetAttribute(CombatConfig.ClassAttribute)
	local icon = IconPick.Image(Config.ClassIcons[class] or Config.Header.Icon)
	if self.Icon.Image ~= icon then
		self.Icon.Image = icon
	end
	local palette = if alive then Config.Health else Config.Fallen
	if self.Palette ~= palette then
		self.Palette = palette
		paint(self.Bar, palette)
	end
	UiPack.SetBar(self.Bar, if alive then humanoid.Health / humanoid.MaxHealth else 0)
end

function PartyController.Start()
	local group = HudController.Group(Config.Group)
	group.Visible = false
	Ui.Make("UIListLayout", { Padding = UDim.new(Config.RowGap, 0), SortOrder = Enum.SortOrder.LayoutOrder, Parent = group })
	local header = Ui.Make("Frame", { Name = "Header", BackgroundTransparency = 1, LayoutOrder = 0,
		Size = UDim2.fromScale(1, Config.Header.Height), Parent = group })
	Ui.Make("ImageLabel", { Name = "Icon", BackgroundTransparency = 1, Image = IconPick.Image(Config.Header.Icon),
		Size = UDim2.fromScale(1, 1), SizeConstraint = Enum.SizeConstraint.RelativeYY, ScaleType = Enum.ScaleType.Fit, Parent = header })
	local title = UiPack.Get("StatText")
	title.Name, title.AnchorPoint, title.Position, title.Size = "Title", Vector2.zero, UDim2.fromScale(0.16, 0), UDim2.fromScale(0.84, 1)
	title.Parent = header
	UiPack.Text(title, Config.Header.Text)

	local rows = {}
	for i = 1, Config.Max do
		rows[i] = Row.new(group, i)
	end

	Scheduler.Every("Party", Config.Refresh, function()
		local run = player:GetAttribute(Config.RunAttribute)
		local members = {}
		if run then
			for _, other in Players:GetPlayers() do
				if (other ~= player or Config.ShowSelf) and other:GetAttribute(Config.RunAttribute) == run then
					table.insert(members, other)
				end
			end
			table.sort(members, function(a, b)
				return a.UserId < b.UserId
			end)
		end
		local shown = #members > 0
		if group.Visible ~= shown then
			group.Visible = shown
		end
		for i, row in rows do
			row:Show(members[i])
		end
	end)
end

return PartyController
