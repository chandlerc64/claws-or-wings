--[[
	HudStatsController — the bottom-left stats of the HUD (HudConfig.Stats / Cash): pack components in
	HudController.Group("Stats"), all from player attributes the server mirrors. Only the game's MAIN currencies,
	packed tight (standing rule):
	  Stats  rows of UiPack.StatRow (icon + 3D gradient number counting to each new value), named so celebrations /
	         gates find Hud.Stats.<Name>. Money = shown as cash; Float = every gain floats a "+$N" right of the row;
	         Plus = a small "+" on the icon opening a menu section; Max = "value / max". With HudConfig.StatIcon
	         each icon is a square as tall as its number's rendered text x StatIcon, so icon and number grow and
	         shrink together on every screen (a long number shrinks its text to fit, and its icon with it).
	  Cash   (optional) the big 3D number (UiPack.Cash) counting to each new value, every gain floating a "+$N"
	         right of it; its "+" opens HudConfig.Cash.Menu on its Tab (no Menu = no "+"). A game whose
	         currencies are all stat rows sets Cash = nil (or uses a Money row).
	The first value after the save loads snaps (no count-up, no float).
	  HudStatsController.Hold(attribute, maxSeconds)  freeze a stat's shown number (e.g. while reward icons fly
	                                                  into it); the hold expires on its own after maxSeconds
	  HudStatsController.Release(attribute, time?)    count it up to the real value over time (default Count)
	A claim's reward icons fly INTO a stat, so the stat waits for them without the claiming system requiring this
	controller: ClientState "StatHold"(name) holds the stat whose row is called `name` (a Stats Name, or "Cash"; the
	gui a fly target resolves to) for at most HudConfig.Hold s (a rejected claim never lands), and
	"StatRelease"(name) (the first icon landing) counts it up, so the count-up + float start as the icons arrive.
]]
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Config = require(ReplicatedStorage.Shared.Config.HudConfig)
local NumberFormat = require(ReplicatedStorage.Shared.Modules.NumberFormat)
local Ui = require(ReplicatedStorage.Shared.Modules.Ui)
local UiPack = require(ReplicatedStorage.Shared.Modules.UiPack)
local ClientState = require(script.Parent.Parent.State.ClientState)
local HudController = require(script.Parent.HudController)

local HudStatsController = {}

local player = Players.LocalPlayer
local holds: { [string]: number } = {} -- attribute -> hold token: the stat keeps its old number until Release
local applies: { [string]: (number?) -> () } = {}
local byName: { [string]: string } = {} -- stat row Name -> its attribute (ClientState "StatHold" / "StatRelease")

local function fade(gui: Instance, time: number)
	for _, item in gui:GetDescendants() do
		if item:IsA("TextLabel") then
			Ui.Tween(item, time, { TextTransparency = 1 }, Enum.EasingStyle.Quad, Enum.EasingDirection.In)
		elseif item:IsA("ImageLabel") then -- an icon a game attaches to the float (a currency glyph)
			Ui.Tween(item, time, { ImageTransparency = 1 }, Enum.EasingStyle.Quad, Enum.EasingDirection.In)
		elseif item:IsA("UIStroke") then
			Ui.Tween(item, time, { Transparency = 1 }, Enum.EasingStyle.Quad, Enum.EasingDirection.In)
		end
	end
end

-- "+$400" (a copy of the row's label) pops just RIGHT of the row, clear of the stats above it, rises and fades.
local function float(hud: ScreenGui, row: GuiObject, anchor: TextLabel, text: string)
	local F = Config.Float
	local holder = Ui.Make("Frame", { Name = "Float", BackgroundTransparency = 1, AnchorPoint = Vector2.new(0, 0.5), ZIndex = 50,
		Size = UDim2.fromOffset(anchor.AbsoluteSize.X, anchor.AbsoluteSize.Y), Rotation = math.random(-F.Tilt, F.Tilt) })
	local copy = anchor:Clone()
	copy.Size, copy.Position, copy.AnchorPoint, copy.Parent = UDim2.fromScale(1, 1), UDim2.new(), Vector2.zero, holder
	UiPack.Text(copy, text)
	local at = row.AbsolutePosition - hud.AbsolutePosition
	holder.Position = UDim2.fromOffset(at.X + row.AbsoluteSize.X + F.Gap + math.random() * anchor.AbsoluteSize.X * F.Jitter,
		at.Y + row.AbsoluteSize.Y / 2)
	holder.Parent = hud
	Ui.Pop(holder, 0.5)
	Ui.Tween(holder, F.Time, { Position = holder.Position - UDim2.fromScale(0, F.Rise) })
	fade(holder, F.Time)
	task.delay(F.Time, holder.Destroy, holder)
end

-- A pack 3D label that counts to each new value of a player attribute; onGain(amount) on every rise.
local function counter(label: TextLabel, attribute: string, format: (number) -> string, onGain: ((number) -> ())?)
	local shown = Instance.new("NumberValue")
	shown.Value = player:GetAttribute(attribute) or 0
	local last = shown.Value
	-- Before the save loads the attribute is nil: its first value is a snap, not a gain to count up and float.
	local seeded = player:GetAttribute(attribute) ~= nil
	shown.Changed:Connect(function(value)
		UiPack.Text(label, format(math.floor(value + 0.5)))
	end)
	UiPack.Text(label, format(shown.Value))
	local function apply(time: number?)
		local real = player:GetAttribute(attribute) or 0
		if not seeded then
			seeded, last, shown.Value = true, real, real
			return
		end
		if onGain and real > last then
			onGain(real - last)
		end
		last = real
		Ui.Tween(shown, time or Config.Count, { Value = real })
	end
	applies[attribute] = apply
	player:GetAttributeChangedSignal(attribute):Connect(function()
		if not holds[attribute] then
			apply()
		end
	end)
end

-- The small "+" on a stat's icon (a pack price button squared off, bottom-right of the icon).
local function plus(row: GuiObject, def)
	local P = def.Plus
	local button = UiPack.PriceButton(P.Color, "+", function()
		ClientState.OpenMenu(P.Menu, P.Tab)
	end, { Parent = row.Icon, Name = "Plus", Size = UDim2.fromScale(P.Size, P.Size), Position = UDim2.fromScale(1, 1),
		AnchorPoint = Vector2.new(0.75, 0.75), ZIndex = 30 })
	Ui.Make("UIAspectRatioConstraint", { AspectRatio = 1, Parent = button })
end

-- The icon follows its number's rendered height (TextScaled text shrinks on small screens and for long numbers).
local function fitIcon(row: GuiObject)
	local amount, icon = row.Amount, row.Icon
	local function fit()
		local side = math.floor(amount.TextBounds.Y * Config.StatIcon + 0.5)
		icon.Size = UDim2.fromOffset(side, side)
	end
	amount:GetPropertyChangedSignal("TextBounds"):Connect(fit)
	fit()
end

-- HideWhen (a stat row or Cash): hidden while that player attribute is truthy (e.g. run-only currencies in a lobby).
local function hideWhen(gui: GuiObject, attribute: string?)
	if not attribute then
		return
	end
	local function apply()
		gui.Visible = not player:GetAttribute(attribute)
	end
	player:GetAttributeChangedSignal(attribute):Connect(apply)
	apply()
end

local function stats(group: Frame)
	for order, def in Config.Stats do
		local props = table.clone(def.Box)
		props.Parent, props.Name, props.LayoutOrder = group, def.Name, order
		local row = UiPack.StatRow(def.Icon, def.Text, props)
		byName[def.Name] = def.Attribute
		if Config.StatIcon then
			fitIcon(row)
		end
		local fmt = def.Format
		local function format(n: number): string
			local text = if def.Money then NumberFormat.Money(n) else NumberFormat.Abbreviate(n)
			if def.Max then -- "value / max" (e.g. a backpack): Max = the attribute holding the cap
				text ..= " / " .. NumberFormat.Abbreviate(player:GetAttribute(def.Max) or 0)
			end
			return if fmt then fmt:format(text) else text
		end
		counter(row.Amount, def.Attribute, format, def.Float and function(gain)
			float(UiPack.Hud(), row, row.Amount, "+" .. (if def.Money then NumberFormat.Money(gain) else NumberFormat.Abbreviate(gain)))
		end or nil)
		if def.Max then -- the cap changes on its own (an upgrade): redraw with the current value
			player:GetAttributeChangedSignal(def.Max):Connect(function()
				UiPack.Text(row.Amount, format(player:GetAttribute(def.Attribute) or 0))
			end)
		end
		if def.Plus then
			plus(row, def)
		end
		hideWhen(row, def.HideWhen)
	end
end

function HudStatsController.Release(attribute: string, time: number?)
	if holds[attribute] then
		holds[attribute] = nil
		if applies[attribute] then -- a Hold may come before Start built the row (controllers start in any order)
			applies[attribute](time)
		end
	end
end

function HudStatsController.Hold(attribute: string, maxSeconds: number)
	local token = (holds[attribute] or 0) + 1
	holds[attribute] = token
	task.delay(maxSeconds, function() -- a stat can never stay frozen
		if holds[attribute] == token then
			HudStatsController.Release(attribute)
		end
	end)
end

function HudStatsController.Start()
	ClientState.On("StatHold", function(name: string)
		if byName[name] then
			HudStatsController.Hold(byName[name], Config.Hold)
		end
	end)
	ClientState.On("StatRelease", function(name: string)
		if byName[name] then
			HudStatsController.Release(byName[name])
		end
	end)
	local group = HudController.Group("Stats")
	stats(group)
	local C = Config.Cash
	if not C then
		return -- this game's currencies are all stat rows (HudConfig.Stats)
	end
	local props = table.clone(C.Box)
	props.Parent, props.Name = group, "Cash"
	byName.Cash = C.Attribute
	local cash = UiPack.Cash({ OnPlus = C.Menu and function()
		ClientState.OpenMenu(C.Menu, C.Tab)
	end }, props)
	counter(cash.Amount, C.Attribute, NumberFormat.Money, function(gain)
		float(UiPack.Hud(), cash, cash.Amount, "+" .. NumberFormat.Money(gain))
	end)
	hideWhen(cash, C.HideWhen)
end

return HudStatsController
