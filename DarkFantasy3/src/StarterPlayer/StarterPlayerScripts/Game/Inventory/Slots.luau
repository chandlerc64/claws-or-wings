--[[
	Slots — the inventory's one source of truth on the client: the ToolSlot in each hotbar position
	(HotBar[1..n]) and every Tool stored in the panel (Inventory[tool]). Adds, removes and moves slots, binds
	the number keys, shows blank hotbar frames while the panel is open (drop targets), and filters the panel
	by the open tab (InventoryConfig.Tabs[].Kinds, nil = all) and the search box.
	InventoryController sets Ui and the hooks. Kinds = the game's InventoryKinds by Name.
]]
local ContextActionService = game:GetService("ContextActionService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Config = require(ReplicatedStorage.Shared.Config.InventoryConfig)
local InventoryKinds = require(ReplicatedStorage.Shared.Modules.InventoryKinds)
local SlotDrag = require(script.Parent.SlotDrag)
local ToolSlot = require(script.Parent.ToolSlot)

local Slots = {
	HotBar = {}, -- position -> ToolSlot
	Inventory = {}, -- Tool -> ToolSlot
	ByFrame = {}, -- slot button -> ToolSlot
	Ui = nil, -- { Gui, HotBar, Inventory, Grid, Search, Templates } (InventoryController)
	Backpack = nil, -- your current Backpack (a new one comes with every respawn)
	Open = false, -- inventory panel showing
	Tab = Config.Tabs[1].Name, -- which inventory tab is showing
	Locked = false, -- no equipping (InventoryConfig.LockAttribute)
	Kinds = {}, -- InventoryKinds entry by Name
	OnUse = function() end, -- a slot was used (equip / unequip)
	OnChanged = function() end, -- any slot added or removed
	OnRearranged = function() end, -- the player dragged something (save the layout)
}

local tabKinds = {}
for _, tab in Config.Tabs do
	tabKinds[tab.Name] = tab.Kinds or false
end
for _, kind in InventoryKinds do
	Slots.Kinds[kind.Name] = kind
end

local function actionName(position: number): string
	return "InventorySlot" .. position
end

local function firstFree(): number?
	for position = 1, Config.Slots do
		if not Slots.HotBar[position] then
			return position
		end
	end
	return nil
end

local function blankFrame(position: number)
	if Slots.Ui.HotBar:FindFirstChild(tostring(position)) then
		return
	end
	local frame = Slots.Ui.Templates.HotbarSlot:Clone()
	frame.Name = tostring(position)
	frame.Number.Text = tostring(position)
	frame.Visible = true
	frame.Parent = Slots.Ui.HotBar
end

function Slots.Find(tool: Tool)
	for _, slot in Slots.HotBar do
		if slot.Tool == tool then
			return slot
		end
	end
	return Slots.Inventory[tool]
end

-- Does this Tool's kind show on the open tab?
function Slots.InTab(tool: Tool): boolean
	local kinds = tabKinds[Slots.Tab]
	return not kinds or kinds[tool:GetAttribute("Kind")] == true
end

-- A Tool arrived in the Backpack / hand. Its "position" attribute (from the server) says where: a hotbar
-- position, or -1 for the panel. A Tool the server hasn't placed yet waits for it.
function Slots.New(tool: Instance)
	if not tool:IsA("Tool") or Slots.Find(tool) then
		return
	end
	local position = tool:GetAttribute("position")
	if position == nil then
		local wait
		wait = tool:GetAttributeChangedSignal("position"):Connect(function()
			wait:Disconnect()
			if tool.Parent == Slots.Backpack or (tool.Parent and tool.Parent:FindFirstChildOfClass("Humanoid")) then
				Slots.New(tool)
			end
		end)
	elseif position == -1 then
		Slots.Add(tool, "Inventory")
	else
		Slots.Add(tool, "HotBar", tonumber(position))
	end
end

function Slots.Add(tool: Tool, parent: string, position: number?)
	if parent == "HotBar" and (position == nil or Slots.HotBar[position] or position > Config.Slots) then
		position = firstFree()
	end
	if parent ~= "HotBar" or position == nil then
		parent, position = "Inventory", nil
	end
	local blank = position and Slots.Ui.HotBar:FindFirstChild(tostring(position))
	if blank then
		blank:Destroy()
	end
	local slot = ToolSlot.new(Slots, tool, parent, position)
	table.insert(slot.Connections, SlotDrag.Attach(slot, Slots))
	Slots.ByFrame[slot.Frame] = slot
	if position then
		Slots.HotBar[position] = slot
		ContextActionService:BindAction(actionName(position), function(_, state)
			if state == Enum.UserInputState.Begin then
				slot:Toggle()
			end
		end, false, Config.Keys[position])
	else
		Slots.Inventory[tool] = slot
		Slots.Search()
	end
	Slots.OnChanged()
	return slot
end

function Slots.Remove(slot)
	if Slots.ByFrame[slot.Frame] ~= slot then
		return
	end
	Slots.ByFrame[slot.Frame] = nil
	if slot.Position then
		Slots.HotBar[slot.Position] = nil
		ContextActionService:UnbindAction(actionName(slot.Position))
	else
		Slots.Inventory[slot.Tool] = nil
	end
	slot:Destroy()
	if slot.Position and (Slots.Open or Config.ShowEmptySlots) then
		blankFrame(slot.Position)
	end
	Slots.OnChanged()
end

-- Drop slots whose Tool is gone (a respawn swaps the Backpack), so their positions free up.
function Slots.Prune()
	local dead = {}
	for _, slot in Slots.ByFrame do
		if not slot:IsAlive() then
			table.insert(dead, slot)
		end
	end
	for _, slot in dead do
		Slots.Remove(slot)
	end
end

function Slots.Move(slot, parent: string, position: number?)
	Slots.Remove(slot)
	Slots.Add(slot.Tool, parent, position)
end

function Slots.Swap(a, b)
	Slots.Remove(a)
	Slots.Remove(b)
	Slots.Add(b.Tool, a.Parent, a.Position)
	Slots.Add(a.Tool, b.Parent, b.Position)
end

function Slots.ShowEmpty()
	for position = 1, Config.Slots do
		if not Slots.HotBar[position] then
			blankFrame(position)
		end
	end
end

function Slots.HideEmpty()
	for _, frame in Slots.Ui.HotBar:GetChildren() do
		if frame:IsA("GuiButton") and not Slots.ByFrame[frame] then
			frame:Destroy()
		end
	end
end

-- Empty cells after the cards (InventoryConfig.SpareCells), so there's always visible room to drop things
-- into. Bare card frames, sorted after every real card.
function Slots.AddSpares()
	for i = 1, Config.SpareCells do
		local cell = Slots.Ui.Templates.ItemCard:Clone()
		for _, child in cell:GetChildren() do
			if not child:IsA("UICorner") and not child:IsA("UIStroke") then
				child:Destroy()
			end
		end
		cell.Name = "Spare"
		cell.Active, cell.AutoButtonColor, cell.Image = false, false, ""
		cell.LayoutOrder = 2e9 + i
		cell.Visible = true
		cell.Parent = Slots.Ui.Grid
	end
end

-- The open tab's kinds that match the search box.
function Slots.Search()
	local query = string.lower(Slots.Ui.Search.Text)
	for tool, slot in Slots.Inventory do
		local found = query == "" or string.find(string.lower(tool.Name), query, 1, true) ~= nil
		slot.Frame.Visible = found and Slots.InTab(tool)
	end
end

function Slots.HideDescription()
	for _, child in Slots.Ui.Gui:GetChildren() do
		if child.Name == "descriptionFrame" then
			child:Destroy()
		end
	end
end

local function inside(gui: GuiObject, point: Vector2): boolean
	local p, s = gui.AbsolutePosition, gui.AbsoluteSize
	return point.X >= p.X and point.X <= p.X + s.X and point.Y >= p.Y and point.Y <= p.Y + s.Y
end

-- What's under a screen point: ("HotBar", position, slot?) / ("Inventory", nil, slot?) / nil.
function Slots.DropTarget(point: Vector2)
	for _, frame in Slots.Ui.HotBar:GetChildren() do
		if frame:IsA("GuiButton") and inside(frame, point) then
			return "HotBar", tonumber(frame.Name), Slots.ByFrame[frame]
		end
	end
	if not (Slots.Open and inside(Slots.Ui.Inventory, point)) then
		return nil
	end
	local grid = Slots.Ui.Grid
	if inside(grid, point) then
		for _, frame in grid:GetChildren() do
			if frame:IsA("GuiButton") and frame.Visible and inside(frame, point) then
				return "Inventory", nil, Slots.ByFrame[frame]
			end
		end
	end
	return "Inventory", nil, nil
end

-- Saved hotbar layout: { ["1"] = "<Kind>:<id>", ... } (each Tool's LayoutKey from InventoryService).
function Slots.Layout()
	local layout = {}
	for position, slot in Slots.HotBar do
		local key = slot.Tool:GetAttribute("LayoutKey")
		if key then
			layout[tostring(position)] = key
		end
	end
	return layout
end

return Slots
