--[[
	HudController — lays out the game's own HUD (HudConfig) in ScreenGui "Hud" from GameUI pack components
	(UiPack/Widgets) and wires every HudConfig.Buttons group (Left, and any Right / Offers / Top a game adds):
	  Menu buttons toggle their ClientState menu (Tab = its context); Buy buttons prompt a ShopMath item
	  (Shop system); Fire buttons fire a bridge with {}; Price fills an Offer / Gift button's Robux price
	  (HudConfig.PriceText); HideWhen hides it while a player attribute is true, ShowWhen shows it only while one
	  is set; Badge shows a ClientState event's count on the red "!" bubble (e.g. Rewards' "RewardsReady");
	  Label = a ClientState event whose text retitles the button; Owned turns an owned pass's offer into an
	  ON / OFF toggle; Lock keeps the normal colour and toasts why it is locked, then toasts once when it unlocks;
	  Needs builds the button only when that optional system's controller is installed (a Pack group such as
  Left lays out only the installed buttons: rows close up, squares pack from the left); Attention = { Look, When? }
	  makes it demand a press (Attention module), on while player attribute When is true (always, with no When).
	While any menu window is open the HudConfig.HideOnMenu groups slide off their edge. On touch devices the
	HudConfig.Touch groups grow by Touch.Scale (following PreferredInput as it changes); a group with MaxWidth
	never takes more than that share of the screen width (squarish screens).
	  HudController.Group(name)  -> the HudConfig.Groups frame (made on first call; the stats / status
	                                controllers and game controllers fill theirs)
	  HudController.Button(name) -> a built button by its def Name (builds the HUD on first use: the loader
	                                starts controllers in any order; nil for a Needs button whose system is absent)
	  HudController.Attention(name) -> that button's Attention (its def names a look): :Set(on)
	Settings / inventory toggles are TopbarPlus icons (Topbar), never HUD squares.
]]
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local UserInputService = game:GetService("UserInputService")

local Attention = require(ReplicatedStorage.Shared.Modules.Attention)
local Config = require(ReplicatedStorage.Shared.Config.HudConfig)
local Menus = require(ReplicatedStorage.Shared.Config.UiPackConfig).Menus
local Ui = require(ReplicatedStorage.Shared.Modules.Ui)
local UiPack = require(ReplicatedStorage.Shared.Modules.UiPack)
local ClientState = require(script.Parent.Parent.State.ClientState)
local NotifyController = require(script.Parent.NotifyController)

local HudController = {}

local player = Players.LocalPlayer
local groups = {}
local packed = {} -- Pack group name -> { [def] = Box } for its installed buttons
local buttons = {}
local attentions = {}
local built = false
local buildButtons -- every HudConfig.Buttons group, once (defined below; Start or the first Button call)

function HudController.Button(name: string): GuiObject
	buildButtons()
	return buttons[name]
end

function HudController.Attention(name: string)
	buildButtons()
	return attentions[name] or error(("[Hud] button %s has no Attention look in HudConfig"):format(name))
end

-- RelativeYY: the X scale is a share of the screen HEIGHT; MaxWidth caps it at a share of the screen WIDTH.
local function capWidth(frame: Frame, size: UDim2, maxWidth: number)
	local camera = workspace.CurrentCamera
	local function fit()
		local view = camera.ViewportSize
		frame.Size = UDim2.fromScale(math.min(size.X.Scale, maxWidth * view.X / math.max(view.Y, 1)), size.Y.Scale)
	end
	camera:GetPropertyChangedSignal("ViewportSize"):Connect(fit)
	fit()
end

-- Thumbs need bigger buttons than a mouse: a UIScale that follows the device's preferred input.
local function touchScale(frame: Frame)
	local scale = Ui.Make("UIScale", { Parent = frame })
	local function fit()
		scale.Scale = if UserInputService.PreferredInput == Enum.PreferredInput.Touch then Config.Touch.Scale else 1
	end
	UserInputService:GetPropertyChangedSignal("PreferredInput"):Connect(fit)
	fit()
end

local function installed(def): boolean
	return def.Needs == nil or script.Parent:FindFirstChild(def.Needs) ~= nil -- an optional system's controller
end

-- A Pack group places only its installed buttons: a Square joins the previous Square row until it holds
-- Pack.Squares, anything else takes a row of its own. Returns each def's Box (a share of the shrunk group)
-- and the content height as a share of the full group (1 with every row present), so empty rows collapse.
local function pack(P, defs)
	local rows = {}
	for _, def in defs do
		if installed(def) then
			local last = rows[#rows]
			local square = def.Widget == "Square"
			if square and last and last.Square and #last.Defs < P.Squares then
				table.insert(last.Defs, def)
			else
				table.insert(rows, { Square = square, Defs = { def } })
			end
		end
	end
	local height = #rows * P.Row + math.max(#rows - 1, 0) * P.Gap
	local gap = if P.Squares > 1 then (1 - P.Squares * P.Square) / (P.Squares - 1) else 0
	local boxes = {}
	for i, row in rows do
		local y, h = (i - 1) * (P.Row + P.Gap) / height, P.Row / height
		for j, def in row.Defs do
			local x, w = if row.Square then (j - 1) * (P.Square + gap) else 0, if row.Square then P.Square else 1
			boxes[def] = { Position = UDim2.fromScale(x, y), Size = UDim2.fromScale(w, h) }
		end
	end
	return boxes, height
end

function HudController.Group(name: string): Frame
	if not groups[name] then
		local G = Config.Groups[name]
		local size = G.Size
		if G.Pack then
			local boxes, height = pack(G.Pack, Config.Buttons[name])
			packed[name] = boxes
			size = UDim2.fromScale(G.Size.X.Scale, G.Size.Y.Scale * height) -- shrinks about its anchor: stays centred
		end
		local frame = Ui.Make("Frame", { Name = name, Size = size, Position = G.Position, AnchorPoint = G.Anchor,
			SizeConstraint = Enum.SizeConstraint.RelativeYY, BackgroundTransparency = 1, Parent = UiPack.Hud() })
		groups[name] = frame
		if G.MaxWidth then
			capWidth(frame, size, G.MaxWidth)
		end
		if table.find(Config.Touch.Groups, name) then
			touchScale(frame)
		end
	end
	return groups[name]
end

local function unlocked(lock): boolean
	return (player:GetAttribute(lock.Attribute) or 0) >= lock.Min
end

-- A module from an optional system (Shop): a clear error if a button uses it without that system installed.
local function optional(parent: Instance, name: string, field: string): ModuleScript
	return parent:FindFirstChild(name) or error(("HudConfig %s buttons need the Shop system (%s missing)"):format(field, name))
end

local function act(def)
	local lock = def.Lock and Config.Locks[def.Lock]
	if lock and not unlocked(lock) then
		NotifyController.Toast(lock.Locked:format(lock.Min), "Error")
	elseif def.Fire then
		require(ReplicatedStorage.Shared.Modules.Net).Get(def.Fire):Fire({}) -- a game action its server handles
	elseif def.Owned and player:GetAttribute(def.Owned.Attribute) == true then
		ClientState.Emit(def.Owned.Event) -- an owned pass: the button is its ON / OFF switch
	elseif def.Buy then
		require(optional(script.Parent, "ShopController", "Buy")).Buy(def.Buy)
	elseif ClientState.MenuOpen() == def.Menu then
		ClientState.CloseMenu()
	else
		ClientState.OpenMenu(def.Menu, def.Tab)
	end
end

local function price(key: string): string
	local ShopMath = require(optional(ReplicatedStorage.Shared.Modules, "ShopMath", "Price"))
	return Config.PriceText:format(UiPack.Robux(ShopMath.Items[key].Def.Price))
end

local function badge(button: GuiObject, event: string)
	local bubble = UiPack.Badge(button)
	ClientState.On(event, function(count: number)
		bubble.Visible = count > 0
		bubble["!"].Text = tostring(count)
	end)
end

-- HideWhen: hidden while that attribute is true. ShowWhen: shown only while that attribute is truthy (set, not false).
-- A button may carry both (Raise and Race a Snail's RACE: hidden while racing, shown once you own a snail; the old
-- one-attribute version watched only HideWhen and treated it as a ShowWhen, and showed a ShowWhen attribute = false).
local function visibleWhen(button: GuiObject, def)
	local function refresh()
		local show = def.ShowWhen == nil or (player:GetAttribute(def.ShowWhen) or false) ~= false
		local hide = def.HideWhen ~= nil and player:GetAttribute(def.HideWhen) == true
		button.Visible = show and not hide
	end
	for _, attribute in { def.HideWhen, def.ShowWhen } do
		player:GetAttributeChangedSignal(attribute):Connect(refresh)
	end
	refresh()
end

-- Reaching a lock's Min toasts its Unlocked text once (not on the first value after the save loads).
local function watchUnlock(lock)
	local was = if player:GetAttribute(lock.Attribute) == nil then nil else unlocked(lock)
	player:GetAttributeChangedSignal(lock.Attribute):Connect(function()
		local now = unlocked(lock)
		if now and was == false then
			NotifyController.Toast(lock.Unlocked, "Success")
		end
		was = now
	end)
end

-- An owned pass turns its offer button into an ON / OFF toggle: the price line hides, ON paints it green.
-- The server mirrors the pass (Attribute) and the toggle (Attribute .. "On"); clicking emits Owned.Event.
local function owned(button: GuiObject, def, color: string)
	local O = def.Owned
	local function refresh()
		if player:GetAttribute(O.Attribute) == true then
			local on = player:GetAttribute(O.Attribute .. "On") == true
			UiPack.SetLabel(button, if on then O.On else O.Off)
			button.Price.Visible = false
			UiPack.Paint(button, if on then "Green" else color)
		end
	end
	player:GetAttributeChangedSignal(O.Attribute):Connect(refresh)
	player:GetAttributeChangedSignal(O.Attribute .. "On"):Connect(refresh)
	refresh()
end

-- A Menu button looks like the window it opens (one source of truth: UiPackConfig.Menus[menu] Color / Icon / Title):
-- omitted fields come from the window; given ones that differ warn (a "Pets" button opening a gift-icon window).
local function look(def)
	local menu = def.Menu and Menus[def.Menu]
	if not menu then
		return def.Text, def.Color, def.Icon
	end
	for _, field in { "Color", "Icon" } do
		if def[field] and def[field] ~= menu[field] and not def.Tab then -- a tab shortcut (Passes) may look like its tab
			warn(("[Hud] button %s %s differs from its window's (UiPackConfig.Menus.%s.%s): make them match"):format(
				def.Name, field, def.Menu, field))
		end
	end
	return def.Text or menu.Title, def.Color or menu.Color, def.Icon or menu.Icon
end

-- Attention's rays are a sibling placed at the button's Position: centre-anchor it on its Box.
local function centred(props)
	local p, s = props.Position, props.Size
	props.AnchorPoint = Vector2.new(0.5, 0.5)
	props.Position = UDim2.new(p.X.Scale + s.X.Scale / 2, p.X.Offset + s.X.Offset / 2, p.Y.Scale + s.Y.Scale / 2, p.Y.Offset + s.Y.Offset / 2)
end

local function attention(button: GuiObject, def)
	local A = def.Attention
	local a = Attention.new(button, A.Look)
	attentions[def.Name] = a
	if A.When then
		player:GetAttributeChangedSignal(A.When):Connect(function()
			a:Set(player:GetAttribute(A.When) == true)
		end)
	end
	a:Set(A.When == nil or player:GetAttribute(A.When) == true)
end

local function build(name: string, defs)
	local group = HudController.Group(name)
	for order, def in defs do
		if not installed(def) then
			continue -- that optional system isn't in this game
		end
		local props = table.clone(if packed[name] then packed[name][def] else def.Box)
		props.Parent, props.Name, props.LayoutOrder = group, def.Name, order
		if def.Attention then
			centred(props)
		end
		local text, color, icon = look(def)
		local spec = { Text = text, Color = color, Icon = icon, Price = def.Price and price(def.Price),
			IconScale = if def.Widget == "Offer" then Config.OfferIconScale else nil, OnClick = function()
			act(def)
		end }
		local button = UiPack[def.Widget](spec, props)
		buttons[def.Name] = button
		if def.Owned then
			owned(button, def, color)
		end
		if def.Badge then
			badge(button, def.Badge)
		end
		if def.Label then
			ClientState.On(def.Label, function(label: string)
				UiPack.SetLabel(button, label)
			end)
		end
		if def.HideWhen or def.ShowWhen then
			visibleWhen(button, def)
		end
		if def.Lock then
			watchUnlock(Config.Locks[def.Lock])
		end
		if def.Attention then
			attention(button, def)
		end
	end
end

-- Windows never sit over the HUD buttons: slide the groups off their edge while a menu is open.
local function onMenu(open: string?)
	local H = Config.HideOnMenu
	for name, direction in H.Groups do
		local G = Config.Groups[name]
		local away = UDim2.new(G.Position.X.Scale + direction * 0.5, G.Position.X.Offset, G.Position.Y.Scale, G.Position.Y.Offset)
		Ui.Tween(HudController.Group(name), H.Time, { Position = if open then away else G.Position }, Enum.EasingStyle.Quad)
	end
end

function buildButtons()
	if not built then
		built = true
		for name, defs in Config.Buttons do
			build(name, defs)
		end
	end
end

function HudController.Start()
	buildButtons()
	ClientState.On("Menu", onMenu)
end

return HudController
