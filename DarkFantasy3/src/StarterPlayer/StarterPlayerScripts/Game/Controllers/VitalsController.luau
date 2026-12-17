--[[
	VitalsController - the health / mana / stamina bars (VitalsConfig), bottom centre in HudConfig.Groups.Vitals. Every
	piece is a GameUI pack part: the progress Bar repainted in a pack palette, an icon from the icon pack, and the
	value in the pack's 3D stat text. A bar whose cap is 0 (no mana for an Ironbound) hides and its row re-centres.
	A drop leaves a pale chip of the lost share that slides down after VitalsConfig.Chip.Hold. Roblox's own health
	bar is turned off. Values refresh on the Scheduler's Gui tier (change-only writes).
]]
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local StarterGui = game:GetService("StarterGui")

local Config = require(ReplicatedStorage.Shared.Config.VitalsConfig)
local PackConfig = require(ReplicatedStorage.Shared.Config.UiPackConfig)
local IconPick = require(ReplicatedStorage.Shared.Modules.IconPick)
local Scheduler = require(ReplicatedStorage.Shared.Modules.Scheduler)
local Ui = require(ReplicatedStorage.Shared.Modules.Ui)
local UiPack = require(ReplicatedStorage.Shared.Modules.UiPack)
local HudController = require(script.Parent.HudController)

local VitalsController = {}

local player = Players.LocalPlayer

local Vital = {}
Vital.__index = Vital

function Vital.new(def, width: number, parent: Frame, order: number)
	local self = setmetatable({ Def = def, Share = 1, Token = 0, Drain = nil :: Tween? }, Vital)
	local frame = Ui.Make("Frame", { Name = def.Name, BackgroundTransparency = 1, Size = UDim2.fromScale(width, 1),
		LayoutOrder = order, Parent = parent })
	local bar = UiPack.Bar({ Name = "Bar", Size = UDim2.fromScale(1, 1), Parent = frame })
	local palette = PackConfig.Colors[def.Palette]
	bar.Progress:FindFirstChildOfClass("UIGradient").Color = ColorSequence.new(palette.Top, palette.Bottom)
	bar.Progress.ZIndex = 3
	local C = Config.Chip
	self.Chip = Ui.Make("Frame", { Name = "Chip", BorderSizePixel = 0, BackgroundColor3 = C.Color, BackgroundTransparency = C.Transparency,
		Size = UDim2.fromScale(1, 1), ZIndex = 2, Parent = bar })
	local icon = Ui.Make("ImageLabel", { Name = "Icon", BackgroundTransparency = 1, Image = IconPick.Image(def.Icon),
		AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0, 0.5), Size = UDim2.fromScale(Config.IconSize, Config.IconSize),
		SizeConstraint = Enum.SizeConstraint.RelativeYY, ScaleType = Enum.ScaleType.Fit, ZIndex = 6, Parent = frame })
	if def.Number then
		local text = UiPack.Get("StatText")
		text.Name, text.AnchorPoint, text.Position = "Value", Vector2.new(0.5, 0.5), UDim2.fromScale(0.5, 0.5)
		text.Size, text.ZIndex = UDim2.fromScale(0.9, Config.TextShare), 5
		text.TextXAlignment = Enum.TextXAlignment.Center
		text.Color.TextXAlignment = Enum.TextXAlignment.Center
		UiPack.TextGradient(text, Config.Text.Gradient)
		text.TextColor3 = Config.Text.Ink
		for _, stroke in { text:FindFirstChild("Outer"), text.Color:FindFirstChild("Outer") } do
			(stroke :: UIStroke).Color = Config.Text.Ink
		end
		text.Parent = bar
		self.Text = text
	end
	self.Frame, self.Bar = frame, bar
	return self
end

-- (value, max) of this vital on the character, or nil without one.
function Vital:Read(character: Model?): (number?, number?)
	if not character then
		return nil, nil
	end
	if self.Def.Value == "Health" then
		local humanoid = character:FindFirstChildOfClass("Humanoid")
		return if humanoid then humanoid.Health else nil, if humanoid then humanoid.MaxHealth else nil
	end
	return character:GetAttribute(self.Def.Value), character:GetAttribute("Max" .. self.Def.Value)
end

function Vital:Set(value: number, max: number)
	local share = math.clamp(value / max, 0, 1)
	UiPack.SetBar(self.Bar, share)
	if self.Text then
		UiPack.Text(self.Text, string.format(Config.Number, math.ceil(value), max))
	end
	if share < self.Share then -- a drop: the chip holds where it is, then slides down to the fill
		self.Token += 1
		local token = self.Token
		if self.Drain then
			self.Drain:Cancel()
			self.Drain = nil
		end
		task.delay(Config.Chip.Hold, function()
			if token == self.Token then
				self.Drain = Ui.Tween(self.Chip, Config.Chip.Time, { Size = UDim2.fromScale(self.Share, 1) })
			end
		end)
	elseif share > self.Chip.Size.X.Scale then
		-- a rise past the chip (a heal, a refill): the chip sits under the fill. Regen ticking up while a chip is
		-- held or draining stays below it and leaves it alone, so the drain always plays out.
		self.Token += 1
		if self.Drain then
			self.Drain:Cancel()
			self.Drain = nil
		end
		self.Chip.Size = UDim2.fromScale(share, 1)
	end
	self.Share = share
end

function VitalsController.Start()
	StarterGui:SetCoreGuiEnabled(Enum.CoreGuiType.Health, false)
	local group = HudController.Group(Config.Group)
	local vitals = {}
	local y = 1
	for r, rowDef in Config.Rows do
		local row = Ui.Make("Frame", { Name = "Row" .. r, BackgroundTransparency = 1, AnchorPoint = Vector2.new(0.5, 1),
			Position = UDim2.fromScale(0.5, y), Size = UDim2.fromScale(1, rowDef.Height), Parent = group })
		Ui.Make("UIListLayout", { FillDirection = Enum.FillDirection.Horizontal, HorizontalAlignment = Enum.HorizontalAlignment.Center,
			VerticalAlignment = Enum.VerticalAlignment.Center, Padding = UDim.new(Config.BarGap, 0), SortOrder = Enum.SortOrder.LayoutOrder,
			Parent = row })
		y -= rowDef.Height + Config.Gap
		local width = (1 - (#rowDef.Bars - 1) * Config.BarGap) / #rowDef.Bars
		for i, def in rowDef.Bars do
			table.insert(vitals, Vital.new(def, width, row, i))
		end
	end

	Scheduler.Bind("Vitals", "Gui", function()
		local character = player.Character
		for _, vital in vitals do
			local value, max = vital:Read(character)
			local shown = value ~= nil and max ~= nil and max > 0
			if vital.Frame.Visible ~= shown then
				vital.Frame.Visible = shown
			end
			if shown then
				vital:Set(value :: number, max :: number)
			end
		end
	end)
end

return VitalsController
