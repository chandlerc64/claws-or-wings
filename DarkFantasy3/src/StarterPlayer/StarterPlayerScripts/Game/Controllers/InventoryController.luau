--[[
	InventoryController — the inventory GUI (StarterGui[InventoryConfig.GuiName], built by DevTools.InventoryGui)
	in place of Roblox's own backpack: a hotbar (1-9, pictures only; empty slots only while the panel is open)
	and a small panel right on top of it with tabs (InventoryConfig.Tabs) off its left edge, a title, a count, a
	search box and one card grid (Game/Inventory: Slots, ToolSlot, SlotDrag, Thumb; items = the game's
	InventoryKinds). Drag between the panel and the hotbar; the layout saves via SetHotbar. The panel is the
	ClientState menu InventoryConfig.MenuName (its TopbarPlus icon in TopbarConfig, or ToggleKey), so opening
	it closes other menus. Nothing can be held while the player attribute InventoryConfig.LockAttribute is set.
	  InventoryController.Toggle()
	Off unless InventoryConfig.Enabled (the GUI must have been built into StarterGui first); the Roblox backpack is hidden either way.
]]
local ContextActionService = game:GetService("ContextActionService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local StarterGui = game:GetService("StarterGui")

local Config = require(ReplicatedStorage.Shared.Config.InventoryConfig)
local Net = require(ReplicatedStorage.Shared.Modules.Net)
local UiPack = require(ReplicatedStorage.Shared.Modules.UiPack)
local SoundController = require(script.Parent.SoundController)
local ClientState = require(script.Parent.Parent.State.ClientState)
local Slots = require(script.Parent.Parent.Inventory.Slots)

local InventoryController = {}

local player = Players.LocalPlayer
local ui
local backpackWatch: RBXScriptConnection? = nil
local characterWatch: RBXScriptConnection? = nil

-- Lay everything out from the screen height, capped by its width (Config.Layout): hotbar slots along the
-- bottom, the panel exactly as wide as the hotbar right on top of it, slot-sized tabs off its left edge,
-- and cards Config.Card.Columns to a row.
local function resize()
	local L = Config.Layout
	local screen = ui.Gui.AbsoluteSize
	local widest = math.floor((screen.X * L.MaxWidth - L.Gap * (Config.Slots - 1)) / Config.Slots)
	local cell = math.max(math.min(math.floor(screen.Y * L.SlotHeight), widest), L.MinCell)
	local width = Config.Slots * cell + (Config.Slots - 1) * L.Gap
	local height = math.floor(cell * L.PanelHeight / L.SlotHeight)
	ui.HotBar.Size = UDim2.fromOffset(width, cell)
	ui.HotBar.Grid.CellSize = UDim2.fromOffset(cell, cell)
	ui.HotBar.Grid.CellPadding = UDim2.fromOffset(L.Gap, L.Gap)
	ui.Inventory.Size = UDim2.fromOffset(width, height)
	ui.Inventory.Position = UDim2.new(0.5, 0, 1, -(L.Bottom + cell + L.Gap))
	ui.Tabs.Size = UDim2.fromOffset(cell, height)
	ui.Tabs.Position = UDim2.fromOffset(-(cell + L.Gap), 0)
	local gridWidth = width * ui.Grid.Size.X.Scale - ui.Grid.ScrollBarThickness
	local columns = Config.Card.Columns
	local card = math.max(math.floor((gridWidth - Config.Card.Gap * (columns - 1)) / columns), 1)
	ui.Grid.Grid.CellSize = UDim2.fromOffset(card, card)
end

-- "Items: 12": the Tools of the open tab's kinds (hotbar and panel).
local function refreshHeader()
	local count = 0
	for _, slot in Slots.ByFrame do
		count += Slots.InTab(slot.Tool) and 1 or 0
	end
	ui.Title.Text = Slots.Tab
	ui.Count.Text = Config.CountText:format(Slots.Tab, count)
end

local function setTab(name: string)
	Slots.Tab = name
	for _, tab in Config.Tabs do
		ui.Tabs[tab.Name].Outline.Enabled = tab.Name == name
	end
	ui.Grid.CanvasPosition = Vector2.zero
	Slots.Search()
	refreshHeader()
end

local function setOpen(open: boolean)
	Slots.Open = open
	ui.Inventory.Visible = open
	Slots.HideDescription()
	if open then
		Slots.ShowEmpty()
		setTab(Slots.Tab)
	elseif not Config.ShowEmptySlots then
		Slots.HideEmpty()
	end
end

function InventoryController.Toggle()
	ClientState.ToggleMenu(Config.MenuName)
end

local function watchBackpack(backpack: Instance)
	if not backpack:IsA("Backpack") then
		return
	end
	if backpackWatch then
		backpackWatch:Disconnect()
	end
	Slots.Backpack = backpack
	Slots.Prune()
	backpackWatch = backpack.ChildAdded:Connect(Slots.New)
	for _, tool in backpack:GetChildren() do
		Slots.New(tool)
	end
end

local function watchCharacter(character: Model)
	if characterWatch then
		characterWatch:Disconnect()
	end
	Slots.Prune()
	characterWatch = character.ChildAdded:Connect(Slots.New)
	for _, tool in character:GetChildren() do
		Slots.New(tool)
	end
end

-- Roblox's own backpack bar would also take the 1-9 keys.
local function hideCoreBackpack()
	for _ = 1, 10 do
		if pcall(StarterGui.SetCoreGuiEnabled, StarterGui, Enum.CoreGuiType.Backpack, false) then
			return
		end
		task.wait(0.5)
	end
end

local function bindLocked()
	local attribute = Config.LockAttribute
	if not attribute then
		return
	end
	local function update()
		Slots.Locked = player:GetAttribute(attribute) ~= nil and player:GetAttribute(attribute) ~= false
	end
	player:GetAttributeChangedSignal(attribute):Connect(update)
	update()
end

function InventoryController.Start()
	-- The Roblox backpack stays hidden either way: this game has no Tools, and its empty panel would open on `.
	task.spawn(hideCoreBackpack)
	if not Config.Enabled then
		return -- no hotbar GUI in this game (InventoryConfig.Enabled): nothing to build, bind or wait for
	end
	-- Config.HideWhen = a player attribute (set locally, e.g. "Racing"): the hotbar hides while it is true (the race
	-- HUD's CHEER button sat on top of the hotbar, Race Your Snail 2026-11-04)
	if Config.HideWhen then
		local function hide()
			local bar = player.PlayerGui:FindFirstChild(Config.GuiName)
			if bar then
				bar.Enabled = not player:GetAttribute(Config.HideWhen)
			end
		end
		player:GetAttributeChangedSignal(Config.HideWhen):Connect(hide)
	end
	local gui = player:WaitForChild("PlayerGui"):WaitForChild(Config.GuiName)
	local inventory = gui:WaitForChild("Inventory")
	local panel = inventory:WaitForChild("Panel")
	ui = {
		Gui = gui, HotBar = gui:WaitForChild("hotBar"), Inventory = inventory, Tabs = inventory:WaitForChild("Tabs"),
		Title = panel:WaitForChild("Title"), Count = panel:WaitForChild("Count"), Search = panel:WaitForChild("SearchBox"),
		Grid = panel:WaitForChild("ItemGrid"), Templates = gui:WaitForChild("Templates"),
	}
	Slots.Ui = ui
	Slots.AddSpares()
	Slots.OnChanged = function()
		if Slots.Open then
			refreshHeader()
		end
	end
	Slots.OnUse = function()
		SoundController.Play(Config.ClickSound)
	end
	Slots.OnRearranged = function()
		Net.Get("SetHotbar"):Fire({ Layout = Slots.Layout() })
	end
	for _, tab in Config.Tabs do
		local button = ui.Tabs:WaitForChild(tab.Name)
		local icon = button:FindFirstChild("Icon")
		if icon and tab.Icon then -- Config.Tabs[].Icon is the source of truth (the Studio-built tab kept its own image)
			icon.Image = tab.Icon
		end
		button.Activated:Connect(function()
			SoundController.Play(Config.ClickSound)
			setTab(tab.Name)
		end)
	end
	ClientState.RegisterMenu(Config.MenuName, function()
		setOpen(true)
	end, function()
		setOpen(false)
	end)
	ContextActionService:BindAction("ToggleBackpack", function(_, state)
		if state == Enum.UserInputState.Begin then
			InventoryController.Toggle()
		end
	end, false, Config.ToggleKey)
	ui.Search:GetPropertyChangedSignal("Text"):Connect(Slots.Search)
	-- header buttons (InventoryConfig.Buttons, e.g. Equip Best): pack buttons left of the search box, each fires a bridge
	for order, def in Config.Buttons or {} do
		UiPack.Button(def.Color, def.Text, function()
			Net.Get(def.Fire):Fire({})
		end, { Parent = panel, Name = def.Name, AnchorPoint = Vector2.new(1, 0), Size = Config.ButtonSize,
			Position = UDim2.fromScale(0.765 - (order - 1) * (Config.ButtonSize.X.Scale + 0.01), 0.025) })
	end
	bindLocked()
	gui:GetPropertyChangedSignal("AbsoluteSize"):Connect(resize)
	resize()
	setOpen(false)
	player.ChildAdded:Connect(watchBackpack)
	watchBackpack(player:WaitForChild("Backpack"))
	player.CharacterAdded:Connect(watchCharacter)
	if player.Character then
		watchCharacter(player.Character)
	end
end

return InventoryController
