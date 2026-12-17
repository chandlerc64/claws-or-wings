--[[
	ToolSlot — one Tool's square in the inventory GUI. On the hotbar it's Templates.HotbarSlot: just the key
	number and the picture (the name only if there's no picture). In the panel it's Templates.ItemCard: picture,
	Title and Sub, filled by the kind's Paint(tool, card) (InventoryKinds; default: the Tool's name), sorted by
	its Order(tool). A white outline marks the held Tool. Shows the ToolTip on hover, and removes itself from
	Slots when the Tool leaves you. Tool attributes Kind / LayoutKey / position come from InventoryService.
]]
local Debris = game:GetService("Debris")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TextService = game:GetService("TextService")

local Config = require(ReplicatedStorage.Shared.Config.InventoryConfig)
local FavoriteStar = require(script.Parent.FavoriteStar)
local Thumb = require(script.Parent.Thumb)

local ToolSlot = {}
ToolSlot.__index = ToolSlot

local player = Players.LocalPlayer

-- parent: "HotBar" (with a position 1..n) or "Inventory".
function ToolSlot.new(store, tool: Tool, parent: string, position: number?)
	local templates = store.Ui.Templates
	local frame = (position and templates.HotbarSlot or templates.ItemCard):Clone()
	local kind = store.Kinds[tool:GetAttribute("Kind")]
	local self = setmetatable({ Store = store, Tool = tool, Kind = kind, Frame = frame, Parent = parent, Position = position, Connections = {} }, ToolSlot)
	frame.Name = position and tostring(position) or tool.Name
	frame.LayoutOrder = if kind and kind.Order then kind.Order(tool) else 0
	frame.Visible = true
	if position then
		frame.Number.Text = tostring(position)
	else
		self:PaintCard()
	end
	frame.Parent = position and store.Ui.HotBar or store.Ui.Grid
	self:PaintAmount()
	self:PaintIcon()
	self:PaintState()
	local function on(signal, callback)
		table.insert(self.Connections, signal:Connect(callback))
	end
	on(tool:GetPropertyChangedSignal("Enabled"), function()
		self:PaintState()
	end)
	on(tool.AncestryChanged, function()
		self:OnMoved()
	end)
	on(tool:GetAttributeChangedSignal(Config.AmountAttribute), function()
		self:PaintAmount()
	end)
	if position then
		on(frame.MouseEnter, function()
			self:ShowDescription()
		end)
		on(frame.MouseLeave, function()
			self:HideDescription()
		end)
	end
	if kind and kind.Favorite then
		FavoriteStar.Attach(self)
	end
	return self
end

function ToolSlot:IsEquipped(): boolean
	return player.Character ~= nil and self.Tool.Parent == player.Character
end

-- Still yours: in your current Backpack or in your hand (not an old Backpack from before a respawn).
function ToolSlot:IsAlive(): boolean
	local parent = self.Tool.Parent
	return parent ~= nil and (parent == self.Store.Backpack or parent == player.Character)
end

-- Equip it, or put it away if it's already in hand.
function ToolSlot:Toggle()
	local humanoid = player.Character and player.Character:FindFirstChildOfClass("Humanoid")
	if not humanoid or humanoid.Health <= 0 or not self.Tool.Parent or self.Store.Locked then
		return
	end
	if self:IsEquipped() then
		humanoid:UnequipTools()
	elseif self.Tool.Enabled then
		humanoid:EquipTool(self.Tool)
	end
	self.Store.OnUse()
end

function ToolSlot:OnMoved()
	if self:IsAlive() then
		self:PaintState()
	else
		self.Store.Remove(self)
	end
end

-- The card's Title / Sub: the kind's Paint, else just the Tool's name.
function ToolSlot:PaintCard()
	local frame, tool = self.Frame, self.Tool
	frame.Title.Text = tool.Name
	frame.Sub.Text = ""
	if self.Kind and self.Kind.Paint then
		self.Kind.Paint(tool, frame)
	end
end

function ToolSlot:PaintState()
	local frame, enabled = self.Frame, self.Tool.Enabled
	frame.Outline.Enabled = enabled and self:IsEquipped()
	local thumb = frame:FindFirstChild("Thumb")
	if thumb then
		thumb.ImageTransparency = enabled and 0 or Config.DisabledFade
	end
	frame.Icon.ImageTransparency = enabled and 0 or Config.DisabledFade
end

function ToolSlot:PaintIcon()
	local frame, tool = self.Frame, self.Tool
	local old = frame:FindFirstChild("Thumb")
	if old then
		Thumb.Release(old)
	end
	local icon = frame.Icon
	local thumb = Thumb.Make(frame, tool, self.Kind, { Size = icon.Size, Position = icon.Position, AnchorPoint = icon.AnchorPoint, ZIndex = icon.ZIndex })
	local hasTexture = thumb == nil and tool.TextureId ~= ""
	icon.Visible = hasTexture
	icon.Image = hasTexture and tool.TextureId or ""
	if self.Position then
		frame.Title.Text = tool.Name
		frame.Title.Visible = not (thumb or hasTexture) -- images only, unless there's no image
	end
end

function ToolSlot:PaintAmount()
	local amount = self.Tool:GetAttribute(Config.AmountAttribute) or 1
	self.Frame.Amount.Text = amount > 1 and ("x" .. amount) or ""
end

-- The Tool's ToolTip in a little label just above the hotbar slot.
function ToolSlot:ShowDescription()
	local text = self.Tool.ToolTip
	if text == "" then
		return
	end
	self.Store.HideDescription()
	local D = Config.Description
	local gui, frame = self.Store.Ui.Gui, self.Frame
	local bounds = TextService:GetTextSize(text, D.TextSize, D.Font, Vector2.new(D.MaxWidth, 1000)) + D.Padding
	local label = Instance.new("TextLabel")
	label.Name = "descriptionFrame"
	label.AnchorPoint = Vector2.new(0.5, 1)
	label.Size = UDim2.fromOffset(bounds.X, bounds.Y)
	label.Position = UDim2.fromOffset(
		frame.AbsolutePosition.X - gui.AbsolutePosition.X + frame.AbsoluteSize.X / 2,
		frame.AbsolutePosition.Y - gui.AbsolutePosition.Y - D.Gap
	)
	label.Font = D.Font
	label.TextSize = D.TextSize
	label.TextColor3 = Color3.new(1, 1, 1)
	label.TextWrapped = true
	label.Text = text
	label.BackgroundColor3 = Color3.fromRGB(20, 20, 20)
	label.BackgroundTransparency = 0.2
	label.BorderSizePixel = 0
	label.ZIndex = 99
	local corner = Instance.new("UICorner")
	corner.CornerRadius = UDim.new(0.2, 0)
	corner.Parent = label
	label.Parent = gui
	Debris:AddItem(label, D.Lifetime)
	self.Description = label
end

function ToolSlot:HideDescription()
	if self.Description then
		self.Description:Destroy()
		self.Description = nil
	end
end

function ToolSlot:Destroy()
	for _, connection in self.Connections do
		connection:Disconnect()
	end
	self:HideDescription()
	local thumb = self.Frame:FindFirstChild("Thumb")
	if thumb then
		Thumb.Release(thumb) -- pooled for the next slot showing this item
	end
	self.Frame:Destroy()
end

return ToolSlot
