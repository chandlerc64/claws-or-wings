--[[
	UiPack/Window — a menu window cloned from the pack (UiPackConfig.Menus[name]): the pack window named
	by Source with its header repainted (Color), retitled (Title), its corner icon and faint header art
	swapped (Icon), the X wired, and optionally a tab column on the right (the pack Index's rarity column;
	TabHeight = a menu's own tab height, share of the column, default Windows.TabHeight). Lift = share of the screen
	height the window sits above centre.
	Every window lives in one shared ScreenGui "Windows". On short (phone) viewports it grows by Compact.
	  Window.new(name, { OnClose = fn, Parent = Instance? }) -> window
	  window.Frame (the root, centred), window.Panel (the dark body with Top), window.Top, window.Title,
	  window.Extra (the kept header button), window.Column (tab column Container, when Tabs)
	  window:SetTitle(text)   window:SetTabs({ { Key, Title, Color } }, onSelect)   window:Select(key)
	  window:Highlight(key)  (light a tab without onSelect)
	  window:TabBadge(key) -> badge   window:Open()   window:Close()   window.IsOpen
	  Every window's body is centred on screen; side tab columns hang off to the right (Window:Center, re-run on every size change).
]]
local GuiService = game:GetService("GuiService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Config = require(ReplicatedStorage.Shared.Config.UiPackConfig)
local Ui = require(ReplicatedStorage.Shared.Modules.Ui)
local Core = require(script.Parent.Core)

local Window = {}
Window.__index = Window

local W = Config.Windows
local EXTRAS = { "ClaimAll", "PremiumPass", "Restock" }
local screens = {}
local live = {}

local function screenFor(parent: Instance?): ScreenGui
	local key = parent or "Player"
	if not screens[key] then
		screens[key] = Core.Screen("Windows", W.Order, parent)
	end
	return screens[key]
end

local function title(top: Instance): TextLabel
	for _, child in top.Container:GetChildren() do
		if child:IsA("TextLabel") and child:FindFirstChild("Color") then
			return child
		end
	end
	error("[UiPack] header without a title")
end

-- Windows.Chrome (Dark Fantasy 3): the header becomes one 9-sliced iron strip under the title (the pack's gradient face,
-- stud tile, shine stripes, white rim, faint header art and lip hidden) and the X an iron plate image that swaps to its
-- Pressed art on hover / press. The title, the corner icon and Top's ink stroke stay.
local function chrome(top: Frame)
	local C = W.Chrome
	local face = top.Container
	local strip = Ui.Make("ImageLabel", { Name = "IronStrip", Image = C.Header, BackgroundTransparency = 1,
		Size = UDim2.fromScale(1, 1), ScaleType = Enum.ScaleType.Slice, SliceCenter = C.Slice,
		ZIndex = face.ZIndex - 1, Parent = top })
	local function slice()
		strip.SliceScale = math.max(top.AbsoluteSize.Y / C.Height, 0.01)
	end
	top:GetPropertyChangedSignal("AbsoluteSize"):Connect(slice)
	slice()
	top.BackgroundTransparency, face.BackgroundTransparency = 1, 1
	for _, name in { "Effect", "ImageBg" } do
		local piece = face:FindFirstChild(name)
		if piece then
			piece.Visible = false
		end
	end
	local textures = face:FindFirstChild("Textures")
	if textures then
		for _, tile in textures:GetChildren() do
			if tile:IsA("GuiObject") then
				tile.Visible = false
			end
		end
	end
	local rim = face:FindFirstChild("Inner")
	if rim and rim:IsA("UIStroke") then
		rim.Enabled = false
	end
	local close = top.Close
	close.Container.Visible, close.BackgroundTransparency = false, 1
	local outer = close:FindFirstChild("Outer")
	if outer and outer:IsA("UIStroke") then
		outer.Enabled = false
	end
	local plate = Ui.Make("ImageLabel", { Name = "Plate", Image = C.Close, BackgroundTransparency = 1,
		Size = UDim2.fromScale(1, 1), ScaleType = Enum.ScaleType.Fit, ZIndex = close.ZIndex, Parent = close })
	local hover, down = false, false
	local function show()
		plate.Image = if hover or down then C.Pressed else C.Close
	end
	close.MouseEnter:Connect(function() hover = true show() end)
	close.MouseLeave:Connect(function() hover, down = false, false show() end)
	close.MouseButton1Down:Connect(function() down = true show() end)
	close.MouseButton1Up:Connect(function() down = false show() end)
	close.Activated:Connect(function() hover, down = false, false show() end) -- touch: no MouseLeave after a tap
end

-- Puts a window without a tab column into a wrapper beside a clone of the pack Index's column.
local function wrap(frame: Frame): Frame
	local aspect = (frame:FindFirstChildOfClass("UIAspectRatioConstraint") :: UIAspectRatioConstraint).AspectRatio
	local wrapper = Ui.Make("Frame", { Name = frame.Name, Size = frame.Size, AnchorPoint = Vector2.new(0.5, 0.5),
		Position = UDim2.fromScale(0.5, 0.5), BackgroundTransparency = 1, Visible = false })
	Ui.Make("UIAspectRatioConstraint", { AspectRatio = aspect, Parent = wrapper })
	Core.Find("Main.Index.UIListLayout"):Clone().Parent = wrapper
	frame.Name, frame.Size, frame.LayoutOrder, frame.Visible, frame.Parent = "Main", UDim2.fromScale(1, 1), 1, true, wrapper
	local column = Core.Get("TabColumn")
	column.Size, column.LayoutOrder, column.Parent = UDim2.fromScale(W.TabWidth * 1.48 / aspect, 1), 2, wrapper
	return wrapper
end

function Window.new(name: string, opts)
	local def = Config.Menus[name] or error("[UiPack] no menu " .. name)
	local frame = Core.Get("Main." .. def.Source)
	frame.Name, frame.Visible = name, false
	frame.AnchorPoint, frame.Position = Vector2.new(0.5, 0.5), UDim2.fromScale(0.5, 0.5)
	if def.Size then
		frame.Size = def.Size
	end
	if def.Aspect then
		(frame:FindFirstChildOfClass("UIAspectRatioConstraint") :: UIAspectRatioConstraint).AspectRatio = def.Aspect
	end
	local panel = if frame:FindFirstChild("Top") then frame else frame.Main
	if panel.BackgroundTransparency < 1 then -- the Index's root is a bare layout frame: only real bodies are tinted
		panel.BackgroundColor3, panel.BackgroundTransparency = def.Body or W.Body.Color, W.Body.Transparency -- Menus.<X>.Body: a window's own body colour
	end
	local top = panel.Top
	local self = setmetatable({ Name = name, Panel = panel, Top = top, IsOpen = false, Tabs = {},
		TabHeight = def.TabHeight or W.TabHeight, Lift = def.Lift or 0 }, Window)
	Core.Paint(top, def.Color)
	self.Title = title(top)
	Core.Text(self.Title, def.Title)
	self.Icon = top:FindFirstChild("Icon") or top:FindFirstChild("ImageLabel") or top.Container:FindFirstChild("Icon") -- pack windows vary
	self.Icon.Image = def.Icon
	local art = top.Container:FindFirstChild("ImageBg")
	if art then
		art.Image, art.Visible = def.Icon, W.Chrome == nil -- the faint header art stays off under the iron strip
	end
	if W.Chrome then
		chrome(top)
	end
	for _, extra in EXTRAS do
		local button = top:FindFirstChild(extra)
		if button and extra ~= def.Extra then
			button:Destroy()
		end
	end
	self.Extra = def.Extra and top[def.Extra]
	Core.Clickable(top.Close, function()
		(opts.OnClose or function()
			self:Close()
		end)()
	end)
	if def.Tabs and not frame:FindFirstChild("Buttons") then
		frame = wrap(frame)
	end
	self.Frame = frame
	self.Column = if def.Tabs then frame.Buttons.Container else nil
	self.Base = frame.Size
	-- Menus.<X>.PhoneAspect: the window's aspect on short (phone) viewports, where width is the spare dimension (the
	-- 1.3 Shop was 330 px wide on an 844 x 390 phone with its odds unreadable, Race Your Snail 2026-11-04)
	self.Aspects = def.PhoneAspect and { Wide = def.PhoneAspect, Normal = def.Aspect }
	frame.Parent = screenFor(opts.Parent)
	frame:GetPropertyChangedSignal("AbsoluteSize"):Connect(function()
		self:Center()
	end)
	task.defer(self.Center, self)
	table.insert(live, self)
	return self
end

function Window:SetTitle(text: string)
	Core.Text(self.Title, text)
end

function Window:SetTabs(defs, onSelect)
	for _, child in self.Column:GetChildren() do
		if child:IsA("GuiObject") then
			child:Destroy()
		end
	end
	local height = math.min(self.TabHeight, (0.99 - (#defs - 1) * W.TabGap) / #defs) -- 0.99: a column filled to exactly 1 wraps its last tab (Ride a Monster)
	for i, def in defs do
		local tab = Core.Get("Tab")
		tab.Name, tab.LayoutOrder, tab.Size = def.Key, i, UDim2.fromScale(1, height)
		Core.Text(tab.Container.Text, def.Title)
		Core.Paint(tab, def.Color)
		tab.Parent = self.Column
		Core.Clickable(tab, function()
			self:Select(def.Key)
		end)
		self.Tabs[def.Key] = tab
	end
	self.OnSelect = onSelect
end

-- Lights one tab and dims the others, without calling onSelect (a scroll-follow highlight).
function Window:Highlight(key: string)
	self.Tab = key
	for k, tab in self.Tabs do
		Core.Dim(tab, k ~= key)
	end
end

function Window:Select(key: string)
	self:Highlight(key)
	self.OnSelect(key)
end

function Window:TabBadge(key: string)
	return Core.Badge(self.Tabs[key])
end

-- The on-screen box of the whole window: every visible piece (side tabs, header icon) but not scrolled contents.
local function bounds(frame: GuiObject): (Vector2, Vector2)
	local lo, hi = frame.AbsolutePosition, frame.AbsolutePosition + frame.AbsoluteSize
	for _, item in frame:GetDescendants() do
		if item:IsA("GuiObject") and item.Visible and not item:FindFirstAncestorWhichIsA("ScrollingFrame")
			and item.AbsoluteSize.X > 0 then
			lo = Vector2.new(math.min(lo.X, item.AbsolutePosition.X), math.min(lo.Y, item.AbsolutePosition.Y))
			local far = item.AbsolutePosition + item.AbsoluteSize
			hi = Vector2.new(math.max(hi.X, far.X), math.max(hi.Y, far.Y))
		end
	end
	return lo, hi
end

-- The px kept free at the bottom of a short (phone) screen for the bottom HUD (W.CompactBottom); 0 on taller screens.
local function bottomBand(screenY: number): number
	if workspace.CurrentCamera.ViewportSize.Y < W.CompactHeight then
		return screenY * (W.CompactBottom or 0)
	end
	return 0
end

-- Pack windows are sized in screen fractions: grow them on short (phone) screens, then shrink them until the WHOLE
-- window (side tabs, header icon included) fits inside W.FitMargin of the screen (Steal A Halloween Egg 2026-10-13:
-- the Index's tab column hung off the right edge on phones). Same look on every device.
function Window:Fit()
	local short = workspace.CurrentCamera.ViewportSize.Y < W.CompactHeight
	local k = if short then W.Compact else 1
	local frame = self.Frame
	if self.Aspects then
		(frame:FindFirstChildOfClass("UIAspectRatioConstraint") :: UIAspectRatioConstraint).AspectRatio =
			if short then self.Aspects.Wide else self.Aspects.Normal
	end
	frame.Size = UDim2.fromScale(self.Base.X.Scale * k, self.Base.Y.Scale * k)
	local screen = (frame:FindFirstAncestorWhichIsA("LayerCollector") :: any).AbsoluteSize
	local scale = math.max(Ui.BounceScale(frame).Scale, 0.01)
	local lo, hi = bounds(frame)
	local size = (hi - lo) / scale
	-- the window fits in the screen BELOW the Roblox top bar (GuiInset) and Center centres it there: a phone's 390 px
	-- screen put the close X under the topbar buttons (Race Your Snail 2026-11-04). On short screens it also stays
	-- above the bottom HUD band (W.CompactBottom, see bottomBand).
	local tall = screen.Y - GuiService:GetGuiInset().Y - bottomBand(screen.Y)
	local fit = math.min(1, screen.X * W.FitMargin / math.max(size.X, 1), tall * W.FitMargin / math.max(size.Y, 1))
	if fit < 1 then
		frame.Size = UDim2.fromScale(frame.Size.X.Scale * fit, frame.Size.Y.Scale * fit)
	end
end

-- The window BODY (the dark panel with its header) sits in the screen centre; a side tab column hangs off
-- to the right of it instead of pulling the body left.
function Window:Center()
	local frame = self.Frame
	local lo, hi = self.Panel.AbsolutePosition, self.Panel.AbsolutePosition + self.Panel.AbsoluteSize
	if frame.AbsoluteSize.X <= 0 then
		return
	end
	local scale = Ui.BounceScale(frame).Scale
	local delta = ((lo + hi) / 2 - (frame.AbsolutePosition + frame.AbsoluteSize / 2)) / math.max(scale, 0.01)
	local screenY = (frame:FindFirstAncestorWhichIsA("LayerCollector") :: any).AbsoluteSize.Y
	local below = (GuiService:GetGuiInset().Y - bottomBand(screenY)) / 2 -- centred between the top bar and the bottom HUD (Fit)
	frame.Position = UDim2.new(0.5, -math.round(delta.X), 0.5 - self.Lift, -math.round(delta.Y) + math.round(below))
end

-- Round 5 perf (Find the Rubber Duck 2026-10-31, measured): a TextScaled label re-fits its text whenever its absolute size changes,
-- so EVERY frame of the pop-in (the UIScale grows) re-fitted ~180 labels: +8 ms a frame for the whole 0.38 s on a PC.
-- Each label's fitted size is recorded once the window has settled (its laid-out TextBounds, the line count confirmed
-- with TextService - no extra layout work); on the next open a label with the same text and box is frozen at that size
-- for the pop (TextScaled off; the UIScale still scales it, so it looks the same) and fits itself again once it settles.
-- (A binary search with TextFits on open cost ~100 ms on a first open: never do layout work at open time.)
local TextService = game:GetService("TextService")
local fits: { [TextLabel]: { Text: string, Box: Vector2, Size: number } } = setmetatable({}, { __mode = "k" }) :: any

local function measure(frame: GuiObject)
	for _, d in frame:GetDescendants() do
		if (d:IsA("TextLabel") or d:IsA("TextButton")) and d.TextScaled and d.Font ~= Enum.Font.Unknown and d.AbsoluteSize.X > 0 then
			local label = d :: TextLabel
			local bounds = label.TextBounds.Y
			local width = if label.TextWrapped then label.AbsoluteSize.X else 1e5
			for lines = 1, 3 do
				local size = math.floor(bounds / (lines * label.LineHeight) + 0.5)
				if size >= 1 and math.abs(TextService:GetTextSize(label.ContentText, size, label.Font, Vector2.new(width, 1e5)).Y - bounds) <= 2 then
					fits[label] = { Text = label.Text, Box = label.AbsoluteSize, Size = size }
					break
				end
			end
		end
	end
end

local function freezeText(frame: GuiObject): { TextLabel }
	local frozen = {}
	for _, d in frame:GetDescendants() do
		local hit = fits[d :: TextLabel]
		if hit and (d :: TextLabel).TextScaled and hit.Text == (d :: TextLabel).Text and hit.Box == (d :: TextLabel).AbsoluteSize then
			local label = d :: TextLabel
			label.TextScaled = false
			label.TextSize = hit.Size
			table.insert(frozen, label)
		end
	end
	return frozen
end

function Window:Open()
	self.IsOpen = true
	self:Fit()
	local O = W.Open
	local scale = Ui.BounceScale(self.Frame)
	self.Frame.Visible = true
	scale.Scale = 1
	local frozen = freezeText(self.Frame)
	scale.Scale = O.From
	Ui.Tween(scale, O.Time, { Scale = 1 }, Enum.EasingStyle.Back).Completed:Once(function(state)
		for _, label in frozen do
			label.TextScaled = true
		end
		if state == Enum.PlaybackState.Completed and self.IsOpen then
			measure(self.Frame) -- settled at scale 1: record the sizes for the next open
		end
	end)
	local settle = self.Icon:GetAttribute("Rotation") or self.Icon.Rotation
	self.Icon:SetAttribute("Rotation", settle)
	self.Icon.Rotation = O.IconFrom
	Ui.Tween(self.Icon, O.IconTime, { Rotation = settle }, Enum.EasingStyle.Elastic)
	task.defer(function() -- once more after layout has caught up (tabs / aspect constraints resolve a frame later)
		if self.IsOpen then
			self:Fit()
			self:Center()
		end
	end)
end

function Window:Close()
	if not self.IsOpen then
		return
	end
	self.IsOpen = false
	local C = W.Close
	local scale = Ui.BounceScale(self.Frame)
	Ui.Tween(scale, C.Time, { Scale = C.To }, Enum.EasingStyle.Back, Enum.EasingDirection.In).Completed:Once(function()
		if not self.IsOpen then
			self.Frame.Visible = false
			scale.Scale = 1
		end
	end)
end

-- follow CurrentCamera: the startup camera is replaced after this module loads, and a hook on it never fired again
-- (a phone-size resize left every window at its desktop fit, Race Your Snail 2026-11-04; same fix as UiPack/Studs)
local hook
local function watch()
	if hook then
		hook:Disconnect()
	end
	hook = workspace.CurrentCamera:GetPropertyChangedSignal("ViewportSize"):Connect(function()
		for _, window in live do
			window:Fit()
		end
	end)
end
workspace:GetPropertyChangedSignal("CurrentCamera"):Connect(watch)
watch()

return Window
