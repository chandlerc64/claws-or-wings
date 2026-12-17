--[[
	UiPack/Widgets — the pack's HUD-sized COMPONENTS. Each clones the smallest pack piece that has the look
	(UiPackConfig.Templates) and restyles it; WHERE it goes is the caller's (HudConfig holds the game's own
	layout). The pack HUD itself is never cloned as a layout.
	Every constructor is Widget(spec, props): spec = content, props = placement (Parent, Name, Size, Position,
	AnchorPoint, LayoutOrder, ...). spec.OnClick makes it a button (UiPack.Clickable).
	  Square({ Color, Icon, Text })            icon square with its 3D name over the bottom edge
	  Wide({ Color, Icon?, Text })             wide skinned button, 3D label, faint icon art behind it
	  Offer({ Color, Text, Price, Icon?, IconScale? }) rainbow offer button with a 3D price under it (IconScale shrinks its art about its centre)
	  Gift({ Icon, Text, Price, Rays? })       the sunburst offer (rays + art, name over, price under)
	  Cash({ Gradient? , OnPlus, PlusIcon? })  big 3D cash number + the small "+" square (PlusIcon: an icon in place of the "+")
	  Chip({ Icon, Text?, Gradient? })         icon with a small 3D caption over its bottom (timers, events)
	  ValuePill({ Icon })                      dark well: icon, 3D value, 3D timer  (-> pill.Value, pill.Timer)
	  SetLabel(widget, text)                   the 3D label of any widget above
	  SetIcon(widget, image)                   swap the icon art of a Square / Wide / Offer
	(StatRow, Badge, Paint, Text live in Parts / Core.)
]]
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Config = require(ReplicatedStorage.Shared.Config.UiPackConfig)
local Ui = require(ReplicatedStorage.Shared.Modules.Ui)
local Core = require(script.Parent.Core)
local Parts = require(script.Parent.Parts)

local Widgets = {}

local function make(template: string, spec, props): any
	local gui = Parts.Place(Core.Get(template), props)
	if spec.Color then
		Core.Paint(gui, spec.Color)
	end
	if spec.OnClick then
		Core.Clickable(gui, spec.OnClick)
	else
		gui.Active = false
	end
	return gui
end

local function label(gui: Instance): TextLabel
	local container = gui:FindFirstChild("Container")
	return gui:FindFirstChild("Name") or (container and container:FindFirstChild("Name")) or gui:FindFirstChild("Amount")
end

function Widgets.SetLabel(gui: Instance, text: string)
	Core.Text(label(gui), text)
end

local function icon(gui: Instance, image: string?)
	local face = gui:FindFirstChild("Container") or gui
	for _, name in { "Icon", "ImageBg" } do
		local art = face:FindFirstChild(name)
		if art and image then
			art.Image, art.Visible = image, true -- (ImageBg is hidden by UiPack.Get: UiPackConfig.Leftovers)
		end
	end
end

function Widgets.SetIcon(gui: Instance, image: string)
	icon(gui, image)
end

function Widgets.Square(spec, props)
	local gui = make("SquareButton", spec, props)
	icon(gui, spec.Icon)
	Widgets.SetLabel(gui, spec.Text)
	return gui
end

function Widgets.Wide(spec, props)
	local gui = make("WideButton", spec, props)
	gui.Notification:Destroy()
	icon(gui, spec.Icon)
	Widgets.SetLabel(gui, spec.Text)
	-- UiPackConfig.WideIcon: the icon as a crisp square on the left with the label beside it (Grow a Garden / Steal An
	-- Egg rows); the pack's own look is a huge faded background art that never reads at HUD size
	local W = Config.WideIcon
	if W and spec.Icon then
		local face = gui:FindFirstChild("Container") or gui
		local art, name = face.ImageBg, face:FindFirstChild("Name") -- (face.Name is the frame's own name string)
		art.SizeConstraint, art.AnchorPoint = Enum.SizeConstraint.RelativeYY, Vector2.new(0, 0.5)
		art.Size, art.Position, art.ImageTransparency = UDim2.fromScale(W.Size, W.Size), UDim2.fromScale(W.X, 0.5), 0
		name.AnchorPoint, name.Position = Vector2.new(0, 0.5), UDim2.fromScale(W.Text, 0.5)
		name.Size = UDim2.new(W.Width, 0, name.Size.Y.Scale, name.Size.Y.Offset)
	end
	return gui
end

function Widgets.Offer(spec, props)
	local gui = make("OfferButton", spec, props)
	icon(gui, spec.Icon) -- nil keeps the template's own art (the money stack)
	local art = gui.Container.ImageBg
	if spec.IconScale then
		local size = art.Size
		local centre = art.Position + UDim2.new(size.X.Scale / 2, size.X.Offset / 2, size.Y.Scale / 2, size.Y.Offset / 2)
		art.Size = UDim2.new(size.X.Scale * spec.IconScale, size.X.Offset * spec.IconScale, size.Y.Scale * spec.IconScale, size.Y.Offset * spec.IconScale)
		art.Position = centre - UDim2.new(art.Size.X.Scale / 2, art.Size.X.Offset / 2, art.Size.Y.Scale / 2, art.Size.Y.Offset / 2)
	end
	Widgets.SetLabel(gui, spec.Text)
	Core.Text(gui.Price, spec.Price)
	return gui
end

function Widgets.Gift(spec, props)
	local gui = make("GiftButton", spec, props)
	gui.Icon.Image = spec.Icon
	if spec.Rays then
		gui.ImageColor3 = spec.Rays
	end
	Widgets.SetLabel(gui, spec.Text)
	Core.Text(gui.Price, spec.Price)
	return gui
end

function Widgets.Cash(spec, props)
	local gui = Parts.Place(Core.Get("CashRow"), props)
	Core.TextGradient(gui.Amount, spec.Gradient or "Green")
	local plus = gui.Shop
	plus.SizeConstraint, plus.Size = Enum.SizeConstraint.RelativeYY, UDim2.fromScale(0.8, 0.8) -- square, row-height
	if spec.OnPlus then
		Core.Clickable(plus, spec.OnPlus) -- in the row's list layout: wrapped in a same-named slot frame
		if spec.PlusIcon then
			local face = plus.Container
			face.Text.Visible = false
			Ui.Make("ImageLabel", { Parent = face, Name = "Icon", Image = spec.PlusIcon, BackgroundTransparency = 1,
				AnchorPoint = Vector2.new(0.5, 0.5), Position = UDim2.fromScale(0.5, 0.5), Size = UDim2.fromScale(0.86, 0.86),
				ScaleType = Enum.ScaleType.Fit, ZIndex = face.Text.ZIndex })
		end
	else
		plus:Destroy() -- no "+": a plain cash row
	end
	return gui
end

function Widgets.Chip(spec, props)
	local gui = make("Chip", spec, props)
	gui.Icon.Image = spec.Icon
	Core.Text(gui.Amount, spec.Text or "")
	if spec.Gradient then
		Core.TextGradient(gui.Amount, spec.Gradient)
	end
	return gui
end

-- A pack well (the Rebirth requirements bar, fill removed) carrying an icon, a value and a timer.
function Widgets.ValuePill(spec, props)
	local gui = Parts.Place(Core.Get("Bar"), props)
	gui.Progress:Destroy()
	Ui.Make("ImageLabel", { Name = "Icon", Image = spec.Icon, BackgroundTransparency = 1, Size = UDim2.fromScale(0.2, 1.3),
		Position = UDim2.fromScale(0.02, 0.5), AnchorPoint = Vector2.new(0, 0.5), ScaleType = Enum.ScaleType.Fit, ZIndex = 3, Parent = gui })
	for name, box in { Value = { 0.24, 0.42, 0.95 }, Timer = { 0.68, 0.3, 0.7 } } do
		local text = Core.Get("StatText")
		text.Name, text.Size, text.Position, text.AnchorPoint = name, UDim2.fromScale(box[2], box[3]), UDim2.fromScale(box[1], 0.5), Vector2.new(0, 0.5)
		text.Parent = gui
	end
	return gui
end

return Widgets
