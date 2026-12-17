--[[
	UiPack/Parts — constructors for the pack's reusable pieces (UiPackConfig.Templates). Each returns a fresh
	clone, placed with props ({ Parent, Size, Position, AnchorPoint, LayoutOrder, Name, ZIndex, Visible })
	BEFORE it is made clickable (so buttons inside list layouts get their hover slot).
	  Button(kind, text, fn?, props)        chunky 3D-text button (pack Rebirth / Skip; its faint rebirth emblem hidden)
	  PriceButton(kind, text, fn?, props)   price button (pack shop Buy); Robux(n) -> "<glyph>n"
	  SetText(button, text)                 the label of any pack button (its Price, else Text, else text)
	  Pill(kind, text, fn?, props) / SetPill(pill, kind, text)   the day-card CLAIM / CLAIMED / LOCKED pill
	  StatRow(image, textKind, props)       HUD icon + 3D gradient number (pack RebirthFrame)
	  Bar(props) / SetBar(bar, share)       dark progress bar with the orange fill (pack Rebirth requirements)
	  Card(kind, props)                     shop cards: "Offer" | "Starter" | "Wide" | "Half"
	  DayCard(big, props) / Cell(props) / Row(props)   day card, index cell, upgrade row (raw clones)
	  IconLeft(button, image, color?) -> icon   an icon on the left of a pack button's face, its text shifted right
	                                        (window side tabs: Sell Eggs / Pets, Index World / Limited; sort buttons)
]]
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Config = require(ReplicatedStorage.Shared.Config.UiPackConfig)
local Ui = require(ReplicatedStorage.Shared.Modules.Ui)
local Core = require(script.Parent.Core)

local Parts = {}

function Parts.Place(gui: any, props)
	for key, value in props or {} do
		if key ~= "Parent" then
			gui[key] = value
		end
	end
	gui.Parent = props and props.Parent
	return gui
end

function Parts.Robux(amount: number | string): string
	return Config.Robux .. tostring(amount)
end

function Parts.SetText(button: GuiObject, text: string)
	local face = Core.Face(button)
	local label = face:FindFirstChild("Price") or face:FindFirstChild("Text") or face:FindFirstChild("text")
	if label:FindFirstChild("Color") then
		Core.Text(label, text)
	else
		label.Text = text
	end
end

local function button(template: string, kind: string, text: string, fn, props)
	local gui = Parts.Place(Core.Get(template), props)
	if gui:IsA("TextButton") then
		gui.Text = "" -- the root's own default "Button" text showed through on phones (2026-10-13); labels live on its face
	end
	Core.Paint(gui, kind)
	Parts.SetText(gui, text)
	if fn then
		Core.Clickable(gui, fn)
	end
	return gui
end

-- the BigButton template is the pack's Rebirth button: its ImageBg is a big faint rebirth emblem that reads as a
-- stray rebirth icon on any other button (Ride a Monster playtest 2026-10-25), so it is hidden
function Parts.Button(kind: string, text: string, fn, props)
	local gui = button("BigButton", kind, text, fn, props)
	Core.Face(gui).ImageBg.Visible = false
	return gui
end

function Parts.PriceButton(kind: string, text: string, fn, props)
	return button("PriceButton", kind, text, fn, props)
end

function Parts.Pill(kind: string, text: string, fn, props)
	return button("Pill", kind, text, fn, props)
end

function Parts.SetPill(pill: GuiObject, kind: string, text: string)
	if pill:GetAttribute("Paint") ~= kind then
		Core.Paint(pill, kind)
	end
	Parts.SetText(pill, text)
end

function Parts.StatRow(image: string, textKind: string?, props)
	local row = Parts.Place(Core.Get("StatRow"), props)
	row.Icon.Image = image
	Core.TextGradient(row.Amount, textKind)
	return row
end

function Parts.Bar(props)
	return Parts.Place(Core.Get("Bar"), props)
end

function Parts.SetBar(bar: Frame, share: number)
	local size = UDim2.fromScale(math.clamp(share, 0, 1), 1)
	if bar.Progress.Size ~= size then -- change-only (per-frame callers)
		bar.Progress.Size = size
	end
end

function Parts.Card(kind: string, props)
	return Parts.Place(Core.Get("Card." .. kind), props)
end

function Parts.DayCard(big: boolean, props)
	return Parts.Place(Core.Get(if big then "BigDayCard" else "DayCard"), props)
end

function Parts.Cell(props)
	return Parts.Place(Core.Get("Cell"), props)
end

function Parts.Row(props)
	return Parts.Place(Core.Get("Row"), props)
end

function Parts.IconLeft(gui: GuiObject, image: string, color: Color3?): ImageLabel
	local face = Core.Face(gui)
	local label = face:FindFirstChild("Text") :: GuiObject
	label.AnchorPoint, label.Position, label.Size = Vector2.new(0.5, 0.5), UDim2.fromScale(0.62, 0.5), UDim2.fromScale(0.66, 0.62)
	local bg = face:FindFirstChild("ImageBg")
	if bg then
		bg.Visible = false
	end
	local icon = Ui.Make("ImageLabel", { Name = "Icon", Image = image, ImageColor3 = color or Color3.new(1, 1, 1), BackgroundTransparency = 1,
		ScaleType = Enum.ScaleType.Fit, Size = UDim2.fromScale(0.26, 0.82), Position = UDim2.fromScale(0.05, 0.5), AnchorPoint = Vector2.new(0, 0.5),
		ZIndex = 6, Parent = face })
	Ui.Make("UIAspectRatioConstraint", { AspectRatio = 1, Parent = icon })
	return icon
end

-- The Shop cards' own pack skin (Card.Wide: gradient face, tiled stud texture, white inner rim, ink outline) moved onto
-- any frame and painted with a pack palette, so a plain row / well matches the Shop (Preston 2026-11-03 on the Snail
-- Market: "no stud texture", never a flat dark panel). Market rows / drop wells, Upgrades rows.
function Parts.Skin(gui: GuiObject, kind: string)
	local donor = Core.Get("Card.Wide")
	for _, old in gui:GetChildren() do
		if old:IsA("UIStroke") or old:IsA("UIGradient") then
			old:Destroy()
		end
	end
	for _, name in { "UIGradient", "Textures", "Inner", "Outer" } do
		local piece = donor:FindFirstChild(name)
		if piece then
			piece.Parent = gui
		end
	end
	donor:Destroy()
	gui.BackgroundColor3, gui.BackgroundTransparency = Color3.new(1, 1, 1), 0
	if not gui:FindFirstChildOfClass("UICorner") then
		Ui.Make("UICorner", { CornerRadius = UDim.new(0.08, 0), Parent = gui })
	end
	Core.Paint(gui, kind)
end

return Parts
