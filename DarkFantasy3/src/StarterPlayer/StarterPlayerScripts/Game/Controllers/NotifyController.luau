--[[
	NotifyController — every notification, in one look (NotifyConfig): big white bold rich text with a
	scaled black stroke, no background, stacked from the top of the screen, newest on top, each growing in
	and shrinking away. Never build a one-off banner or toast panel: call this.
	  NotifyController.Toast(text, kind?, sticky?, header?) -> toast   kind picks the sound (and Em colour)
	      sticky = stays until Dismiss (e.g. the tutorial's current task), pinned at the top of the stack;
	      header = a big title over it ("TUTORIAL:"). The message label is toast.Text (update it live).
	  NotifyController.Dismiss(toast)
	  NotifyController.Banner(text, motion)   the big centred one (a bigger label, NotifyConfig.Banner);
	      motion = { PopFrom, In, Hold, Out, OutScale }: pops in, holds, grows out while fading
	  NotifyController.Em(word, kind)   rich-text emphasis (Shared.Modules.Emphasis)
	The server's "Notify" { Text, Kind } and server-wide "Announcement" { Text } bridges become toasts too.
	With the Loading system, a toast made while the join screen is up waits (hidden, silent, its timer not started)
	for LoadingController.WhenDone, so join-time toasts (offline cash, daily streak) are seen, not timed out unseen.
	While a window is open sticky toasts hide (never over its title) and, on phones, the stack drops under the
	window's header (NotifyConfig.MenuTop). While a game's objective line shows (ClientState "Objective"), the stack
	starts under it (NotifyConfig.ObjectiveGap).
]]
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local StarterGui = game:GetService("StarterGui")

local N = require(ReplicatedStorage.Shared.Config.NotifyConfig)
local UiPackConfig = require(ReplicatedStorage.Shared.Config.UiPackConfig)
local Emphasis = require(ReplicatedStorage.Shared.Modules.Emphasis)
local Net = require(ReplicatedStorage.Shared.Modules.Net)
local ClientState = require(script.Parent.Parent.State.ClientState)
local Ui = require(ReplicatedStorage.Shared.Modules.Ui)
local SoundController = require(script.Parent.SoundController)
local loading = script.Parent:FindFirstChild("LoadingController") -- optional: the Loading system
local LoadingController = loading and require(loading)

local NotifyController = {}

NotifyController.Em = Emphasis.Em

local template: TextLabel
local scale = 1 -- template size -> design px
local stack: Frame
local count = 0
local banner: TextLabel, bannerScale: UIScale
local showing = 0 -- bumps per banner so an older banner's timer can't hide a newer one

-- The hand-designed template if NotifyConfig.Template names one, else the same look built in code.
local function makeTemplate(): TextLabel
	if N.Template then
		local node: Instance = StarterGui
		for _, name in N.Template do
			node = node:WaitForChild(name)
		end
		scale = N.TemplateScale
		return node :: TextLabel
	end
	local L = N.Label
	local label = Ui.Make("TextLabel", {
		Name = "Template", Size = UDim2.fromOffset(L.Size.X, L.Size.Y), BackgroundTransparency = 1, TextScaled = true,
		RichText = true, FontFace = L.Font, TextColor3 = L.Color, Visible = false,
	})
	Ui.Make("UIStroke", { Thickness = L.Stroke, StrokeSizingMode = Enum.StrokeSizingMode.ScaledSize, Parent = label })
	return label
end

-- Shrink it away (and close its slot so the ones below slide up), then remove it.
local function dismiss(toast: Frame)
	if toast:GetAttribute("Leaving") then
		return
	end
	toast:SetAttribute("Leaving", true)
	Ui.Tween(toast:FindFirstChild("Grow"), N.Shrink, { Scale = 0 }, Enum.EasingStyle.Back, Enum.EasingDirection.In)
	Ui.Tween(toast, N.Shrink, { Size = UDim2.fromOffset(toast.Size.X.Offset, 0) }).Completed:Wait()
	toast:Destroy()
end

local function label(text: string, size: UDim2, color: Color3?): TextLabel
	local copy = template:Clone()
	copy.Text, copy.RichText, copy.Visible, copy.Size = text, true, true, size
	copy.TextColor3 = color or copy.TextColor3
	return copy
end

-- Keeps at most N.Max timed toasts: the oldest beyond that shrink away.
local function trim()
	local live = {}
	for _, child in stack:GetChildren() do
		if child:IsA("Frame") and not child:GetAttribute("Leaving") and not child:GetAttribute("Sticky") then
			table.insert(live, child)
		end
	end
	table.sort(live, function(a, b)
		return a.LayoutOrder > b.LayoutOrder -- oldest first
	end)
	for i = 1, #live - N.Max do
		task.spawn(dismiss, live[i])
	end
end

-- Grow in with the kind's sound; a non-sticky toast times out after Duration.
local function show(toast: Frame, grow: UIScale, kind: string?, sticky: boolean?)
	Ui.Tween(grow, N.Grow, { Scale = 1 }, Enum.EasingStyle.Back)
	SoundController.Play(N.Sounds[kind or "Info"] or N.Sounds.Info)
	trim()
	if not sticky then
		task.delay(N.Duration, function()
			if toast.Parent then
				dismiss(toast)
			end
		end)
	end
end

function NotifyController.Toast(text: string, kind: string?, sticky: boolean?, header: string?)
	if not stack then
		return nil
	end
	count += 1
	local width, height = template.Size.X.Offset * scale, template.Size.Y.Offset * scale
	local H = N.Header
	local top = header and height * H.Height or 0
	-- A slot in the list holds the labels, so they scale about the centre while the slot keeps its place.
	local toast = Ui.Make("Frame", { Name = "Toast", Size = UDim2.fromOffset(width, height + top), BackgroundTransparency = 1,
		LayoutOrder = sticky and -1e6 or -count, Parent = stack })
	if header then
		local title = label(header, UDim2.fromScale(H.Width, top / (height + top)), H.Color)
		title.Name, title.Position, title.AnchorPoint = "Header", UDim2.fromScale(0.5, 0), Vector2.new(0.5, 0)
		title.Parent = toast
	end
	local body = label(text, UDim2.fromScale(1, height / (height + top)))
	body.Name, body.Position, body.AnchorPoint = "Text", UDim2.fromScale(0.5, 1), Vector2.new(0.5, 1)
	body.Parent = toast
	local grow = Ui.Make("UIScale", { Name = "Grow", Scale = 0, Parent = toast })
	if sticky then
		toast:SetAttribute("Sticky", true) -- never timed out, never pushed off by newer toasts
	end
	if LoadingController and LoadingController.Active() then
		toast.Visible = false -- the join screen is up: show it once it lifts
		LoadingController.WhenDone(function()
			if toast.Parent then
				toast.Visible = not sticky or ClientState.MenuOpen() == nil -- sticky ones stay hidden under an open window
				show(toast, grow, kind, sticky)
			end
		end)
	else
		show(toast, grow, kind, sticky)
	end
	return toast
end

function NotifyController.Dismiss(toast: Frame?)
	if toast and toast.Parent then
		task.spawn(dismiss, toast)
	end
end

-- Every transparency the banner fades out (its text and any stroke / shadow), back to the template's value.
local function fades(): { [Instance]: number }
	local out = { [banner] = template.TextTransparency }
	for _, item in banner:GetChildren() do
		if item:IsA("UIStroke") or item.ClassName == "UIShadow" then
			out[item] = (template:FindFirstChild(item.Name) :: any).Transparency
		end
	end
	return out
end

function NotifyController.Banner(text: string, motion)
	showing += 1
	local token = showing
	local rest = fades()
	for item, value in rest do
		(item :: any)[if item == banner then "TextTransparency" else "Transparency"] = value
	end
	banner.Text = text
	bannerScale.Scale = motion.PopFrom
	banner.Visible = true
	Ui.Tween(bannerScale, motion.In, { Scale = 1 }, Enum.EasingStyle.Back)
	task.delay(motion.In + motion.Hold, function()
		if token ~= showing then
			return
		end
		Ui.Tween(bannerScale, motion.Out, { Scale = motion.OutScale })
		for item in rest do
			Ui.Tween(item, motion.Out, { [if item == banner then "TextTransparency" else "Transparency"] = 1 })
		end
		task.wait(motion.Out)
		if token == showing then
			banner.Visible = false
		end
	end)
end

local function buildBanner()
	local B = N.Banner
	local screen = Ui.Screen("NotifyBanner", B.DisplayOrder)
	local holder = Ui.Make("Frame", { Name = "BannerHolder", Size = UDim2.fromOffset(B.Size.X, B.Size.Y), AnchorPoint = Vector2.new(0.5, 0.5),
		Position = UDim2.fromScale(0.5, B.Y), BackgroundTransparency = 1, Parent = screen })
	Ui.Fit(holder)
	banner = label("", UDim2.fromScale(1, 1))
	banner.Name, banner.AnchorPoint, banner.Position, banner.Visible = "Banner", Vector2.new(0.5, 0.5), UDim2.fromScale(0.5, 0.5), false
	banner.Parent = holder
	bannerScale = Ui.Make("UIScale", { Name = "Pop", Parent = banner })
end

-- The stack's top edge in design px (the holder is Fit-scaled, so offsets scale with it).
local function place(top: number, time: number?)
	local goal = { Position = UDim2.fromOffset(0, top), Size = UDim2.new(1, 0, 1, -top) }
	if time then
		Ui.Tween(stack, time, goal)
	else
		stack.Position, stack.Size = goal.Position, goal.Size
	end
end

function NotifyController.Start()
	Net.Get("Notify"):Connect(function(payload)
		NotifyController.Toast(payload.Text, payload.Kind)
	end)
	Net.Get("Announcement"):Connect(function(payload)
		NotifyController.Toast(payload.Text, payload.Kind or "Announcement")
	end)
	template = makeTemplate()
	local screen = Ui.Screen("Notify", N.DisplayOrder)
	-- Top-anchored holder in design pixels (Fit scales it to the device).
	local holder = Ui.Make("Frame", { Size = UDim2.fromOffset(N.Holder.X, N.Holder.Y), Position = UDim2.fromScale(0.5, 0),
		AnchorPoint = Vector2.new(0.5, 0), BackgroundTransparency = 1, Parent = screen })
	Ui.Fit(holder)
	stack = Ui.Make("Frame", { BackgroundTransparency = 1, Parent = holder })
	place(N.Top)
	Ui.List(stack, { Padding = UDim.new(0, N.Gap), HorizontalAlignment = Enum.HorizontalAlignment.Center })
	buildBanner()
	local objective: GuiObject? = nil -- a game's top objective line (ClientState "Objective"); toasts stack under it
	local function restack(time: number?)
		local menu = ClientState.MenuOpen()
		local compact = workspace.CurrentCamera.ViewportSize.Y < UiPackConfig.Windows.CompactHeight
		local top = if menu and compact then N.MenuTop else N.Top
		if objective and objective.Visible and holder.AbsoluteSize.Y > 0 then
			local scale = holder.AbsoluteSize.Y / N.Holder.Y -- design px -> screen px (Fit)
			local bottom = objective.AbsolutePosition.Y + objective.AbsoluteSize.Y - holder.AbsolutePosition.Y
			top = math.max(top, bottom / scale + N.ObjectiveGap)
		end
		place(top, time)
	end
	ClientState.On("Objective", function(frame: GuiObject?)
		objective = frame
		restack(N.MenuMove)
	end)
	ClientState.On("Menu", function(menu)
		-- MenuHide: sticky toasts (tutorial steps) hide while a menu window is open, so they never cover its title
		for _, toast in stack:GetChildren() do
			if toast:GetAttribute("Sticky") then
				toast.Visible = menu == nil
			end
		end
		restack(N.MenuMove)
	end)
end

return NotifyController
