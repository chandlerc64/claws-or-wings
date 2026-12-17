--[[
	PackViews/UpgradesView — a list window of the pack's upgrade rows (Main.Upgrades.Scrolling.Template): the
	title sits on the row's top border, an icon on the left, "before -> after" in the middle and one price
	button on the right (the pack's cash button; its second Robux button is removed). Used for upgrade lists
	(menu "Upgrades") and Settings (menu "Settings": the middle shows a description, no arrow).
	  UpgradesView.new(menu, { Window = { OnClose, Parent? }, Rows = { { Key, Title, Icon, OnPress, OnSecond? } } }) -> view
	  UpgradesView.new(nil, { List = frame, RowSize = UDim2?, Rows = ... })   the same rows in any frame (no window:
	    the upgrade signs' SurfaceGuis); RowSize overrides the pack row's size
	  view:SetRow(key, { Title?, Before, After?, Button, Color, Second?, SecondColor? })   After nil = one wide middle
	    text, no arrow. OnSecond rows get a second button (a clone of the first) stacked under it, shown while Second is set.
	  view:AddRow(def, order)  view:RemoveRow(key)  view:SetOrder(key, order)   rows that change at runtime
	  view:Pop(key)  view:SetVisible(key, on)  view:Open()  view:Close()
	  Row def.Art = a UiPack.Art spec: a 3D model (viewport) replaces the row's icon; it spins while the view is open.
	  view:SetStrip(key, { { Art, Text, Color } })   the middle becomes a strip of small 3D models with a caption each
	    (an egg's pets + their odds); built once per row (later calls only re-set the captions).
]]
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TextService = game:GetService("TextService")

local Ui = require(ReplicatedStorage.Shared.Modules.Ui)
local UiPack = require(ReplicatedStorage.Shared.Modules.UiPack)

local UpgradesView = {}
UpgradesView.__index = UpgradesView

local FONT = Enum.Font.FredokaOne
local STRIP = { ArtSize = 0.72, TextSize = 0.3, Stroke = 2 } -- shares of the strip height; stroke px

local BUTTON = UDim2.fromScale(1, 0.55) -- the row's single button (bigger than the pack's two stacked ones)
local PAIR = UDim2.fromScale(1, 0.42) -- each of two stacked buttons
local EVEN_MAX = 100 -- EvenText's search ceiling: TextScaled's own largest size

-- The middle's value frames, left to right (pack names vary: "1" / "Frame" / "2"), and its arrow.
local function middle(row: Frame): (Frame, Frame, Frame)
	local frames = {}
	for _, child in row.Middle:GetChildren() do
		if child:IsA("Frame") and child.Name ~= "-" then
			table.insert(frames, child)
		end
	end
	table.sort(frames, function(a, b)
		return a.LayoutOrder < b.LayoutOrder
	end)
	return frames[1], row.Middle["-"], frames[2]
end

function UpgradesView.new(menu: string, spec)
	local self = setmetatable({ Rows = {}, RowSize = spec.RowSize }, UpgradesView)
	local list = spec.List
	if not list then
		local window = UiPack.Window(menu, spec.Window)
		self.Window = window
		list = window.Panel.Scrolling
		for _, child in list:GetChildren() do
			if child:IsA("GuiObject") and child.Name ~= "_" then
				child:Destroy()
			end
		end
	end
	self.List = list
	for order, def in spec.Rows do
		self:AddRow(def, order)
	end
	return self
end

-- Adds one row (def = { Key, Title, Icon, OnPress }) at LayoutOrder `order` (lists that change at runtime).
function UpgradesView:AddRow(def, order: number)
	local row = UiPack.Row({ Parent = self.List, Name = def.Key, LayoutOrder = order })
	if self.RowSize then
		row.Size = self.RowSize
	end
	row.Buttons["R$"]:Destroy()
	local button = row.Buttons.Cash
	button.Size = BUTTON
	local second = nil
	if def.OnSecond then
		second = button:Clone()
		second.Name = "Second"
		second.LayoutOrder = button.LayoutOrder + 1
		second.Visible = false
		second.Parent = row.Buttons
		UiPack.Clickable(second, def.OnSecond)
	end
	UiPack.Clickable(button, def.OnPress)
	row.IconFrame.Icon.Image = def.Icon or ""
	if def.Art then
		UiPack.Art.Replace(row.IconFrame.Icon, def.Art, self) -- spins only while this view is open (Art.SetActive)
	end
	row.Title.Text = def.Title
	local before, arrow, after = middle(row)
	self.Rows[def.Key] = { Row = row, Button = button, Second = second, Before = before, Arrow = arrow, After = after, Width = before.Size }
end

function UpgradesView:RemoveRow(key: string)
	self.Rows[key].Row:Destroy()
	self.Rows[key] = nil
end

function UpgradesView:SetOrder(key: string, order: number)
	self.Rows[key].Row.LayoutOrder = order
end

function UpgradesView:SetRow(key: string, data)
	local r = self.Rows[key]
	if data.Title then
		r.Row.Title.Text = data.Title
	end
	local single = data.After == nil
	if not r.Strip then -- a strip row's middle is its strip (SetStrip)
		r.Arrow.Visible, r.After.Visible = not single, not single
		r.Before.Size = if single then UDim2.fromScale(1, r.Width.Y.Scale) else r.Width
		UiPack.Text(r.Before.Main.Container.Amount, data.Before)
		if not single then
			UiPack.Text(r.After.Main.Container.Amount, data.After)
		end
	end
	UiPack.SetText(r.Button, data.Button)
	if r.Button:GetAttribute("Paint") ~= data.Color then
		UiPack.Paint(r.Button, data.Color)
	end
	if r.Second then
		r.Second.Visible = data.Second ~= nil
		r.Button.Size = if data.Second then PAIR else BUTTON
		r.Second.Size = PAIR
		if data.Second then
			UiPack.SetText(r.Second, data.Second)
			if r.Second:GetAttribute("Paint") ~= data.SecondColor then
				UiPack.Paint(r.Second, data.SecondColor)
			end
		end
	end
end

function UpgradesView:SetStrip(key: string, items)
	local r = self.Rows[key]
	if not r.Strip then
		r.Before.Visible, r.Arrow.Visible, r.After.Visible = false, false, false
		local strip = Instance.new("Frame")
		strip.Name = "Strip"
		strip.BackgroundTransparency = 1
		strip.Size = UDim2.fromScale(1, 1)
		local layout = Instance.new("UIListLayout")
		layout.FillDirection = Enum.FillDirection.Horizontal
		layout.HorizontalAlignment = Enum.HorizontalAlignment.Center
		layout.VerticalAlignment = Enum.VerticalAlignment.Center
		layout.SortOrder = Enum.SortOrder.LayoutOrder
		layout.Parent = strip
		r.Strip, r.Captions = strip, {}
		for i, item in items do
			local cell = Instance.new("Frame")
			cell.BackgroundTransparency = 1
			cell.LayoutOrder = i
			cell.Size = UDim2.fromScale(1 / #items, 1)
			cell.Parent = strip
			UiPack.Art.new(cell, item.Art, { Size = UDim2.fromScale(1, STRIP.ArtSize), Position = UDim2.fromScale(0.5, 0),
				AnchorPoint = Vector2.new(0.5, 0), Group = self })
			local caption = Instance.new("TextLabel")
			caption.BackgroundTransparency = 1
			caption.Position, caption.Size = UDim2.fromScale(0, 1 - STRIP.TextSize), UDim2.fromScale(1, STRIP.TextSize)
			caption.Font, caption.TextScaled = FONT, true
			local stroke = Instance.new("UIStroke")
			stroke.Thickness = STRIP.Stroke
			stroke.Parent = caption
			caption.Parent = cell
			r.Captions[i] = caption
		end
		strip.Parent = r.Row.Middle
	end
	for i, item in items do
		r.Captions[i].Text = item.Text
		r.Captions[i].TextColor3 = item.Color
	end
end

function UpgradesView:Pop(key: string)
	Ui.Pop(self.Rows[key].Row, 0.9)
end

function UpgradesView:SetVisible(key: string, on: boolean)
	self.Rows[key].Row.Visible = on
end

-- The box a label lays out in at UIScale 1: the window pops in through a UIScale and AbsoluteSize includes it.
local function layoutBox(label: GuiObject): Vector2
	local size, node = label.AbsoluteSize, label.Parent
	while node do
		local scale = node:FindFirstChildOfClass("UIScale")
		if scale then
			if scale.Scale <= 0 then
				return Vector2.zero
			end
			size /= scale.Scale
		end
		node = node.Parent
	end
	return size
end

-- The size TextScaled picks for this text in this box (the largest that fits, wrapped), found with TextService.
local function scaledSize(label: TextLabel, box: Vector2): number
	local params = Instance.new("GetTextBoundsParams")
	params.Text, params.Font, params.Width = label.ContentText, label.FontFace, box.X
	local lo, hi = 1, EVEN_MAX
	while lo < hi do
		local size = math.ceil((lo + hi) / 2)
		params.Size = size
		local bounds = TextService:GetTextBoundsAsync(params)
		if bounds.X <= box.X and bounds.Y <= box.Y then
			lo = size
		else
			hi = size - 1
		end
	end
	return lo
end

-- Every single-text row's middle at ONE size: the size the hardest-to-fit visible text gets, applied to all as a
-- UITextSizeConstraint cap (TextScaled alone sizes each label to its own text, so a short line reads huge beside a
-- long one: DF3 Settings, run 872). Re-fits when the box changes (resize, rotate) or a text / visible row changes;
-- call it after SetRow / SetVisible.
function UpgradesView:EvenText()
	local labels = {}
	for _, r in self.Rows do
		if r.Row.Visible and not r.Strip and not r.After.Visible then
			table.insert(labels, r.Before.Main.Container.Amount)
		end
	end
	if #labels == 0 then
		return
	end
	if not self.EvenWatch then -- one watcher: the first label's box (all rows share the template's box)
		self.EvenWatch = labels[1]:GetPropertyChangedSignal("AbsoluteSize"):Connect(function()
			self:EvenText()
		end)
	end
	local box = layoutBox(labels[1])
	if box.X < 1 or box.Y < 1 then
		return
	end
	local texts = {}
	for _, label in labels do
		table.insert(texts, label.ContentText)
	end
	local key = ("%d,%d|%s"):format(math.round(box.X), math.round(box.Y), table.concat(texts, "|"))
	if key == self.EvenKey then
		return
	end
	self.EvenKey = key
	task.spawn(function() -- GetTextBoundsAsync yields
		local size = EVEN_MAX
		for _, label in labels do
			size = math.min(size, scaledSize(label, box))
		end
		if self.EvenKey ~= key then
			return -- a newer fit started while this one measured
		end
		for _, label in labels do
			for _, target in { label, label:FindFirstChild("Color") } do
				local cap = target:FindFirstChildOfClass("UITextSizeConstraint") or Instance.new("UITextSizeConstraint")
				cap.MaxTextSize = size
				cap.Parent = target
			end
		end
	end)
end

function UpgradesView:Open()
	self.Window:Open()
	self.List.CanvasPosition = Vector2.zero
	UiPack.Art.SetActive(self, true)
end

function UpgradesView:Close()
	self.Window:Close()
	UiPack.Art.SetActive(self, false)
end

return UpgradesView
