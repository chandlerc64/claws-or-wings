--[[
	GearController - the gear window (GearConfig): the UiPack "Gear" menu built with PackViews/UpgradesView, one row per
	item you own (ClientState.Data.Bag): the name in its tier colour with the count and slot, its stats in the middle
	and one button: Equip (green), Equipped (grey; press to take it off) or "<Class> only" for another class's weapon.
	Equipped rows come first, then by slot, best tier first. The title shows your gold (player attribute
	DataConfig.Currency). Opened from its TopbarPlus icon (TopbarConfig) or GearConfig.ToggleKey; a ClientState menu,
	so only one window is open at a time. Pressing a button fires GearEquip { Slot, ItemId? }; the server answers
	through the snapshot (Bag / Equipped), which repaints the rows.
]]
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Config = require(ReplicatedStorage.Shared.Config.GearConfig)
local CombatConfig = require(ReplicatedStorage.Shared.Config.CombatConfig)
local DataConfig = require(ReplicatedStorage.Shared.Config.DataConfig)
local GearItems = require(ReplicatedStorage.Shared.Modules.GearItems)
local IconPick = require(ReplicatedStorage.Shared.Modules.IconPick)
local Net = require(ReplicatedStorage.Shared.Modules.Net)
local NumberFormat = require(ReplicatedStorage.Shared.Modules.NumberFormat)
local UpgradesView = require(ReplicatedStorage.Shared.Modules.PackViews.UpgradesView)
local ClientState = require(script.Parent.Parent.State.ClientState)

local GearController = {}

local player = Players.LocalPlayer
local view
local rows: { [string]: boolean } = {}
local empty: TextLabel

local slotOrder = {}
for i, slot in Config.Slots do
	slotOrder[slot] = i
end

local function classOf(): string
	local character = player.Character
	local class = character and character:GetAttribute(CombatConfig.ClassAttribute)
	return if type(class) == "string" and CombatConfig.Classes[class] then class else CombatConfig.DefaultClass
end

local function press(itemId: string)
	local item = GearItems.Get(itemId)
	local equipped = ClientState.Data.Equipped or {}
	if equipped[item.Slot] == itemId then
		Net.Get("GearEquip"):Fire({ Slot = item.Slot })
	else
		Net.Get("GearEquip"):Fire({ Slot = item.Slot, ItemId = itemId })
	end
end

local function retitle()
	local gold = player:GetAttribute(DataConfig.Currency) or 0
	view.Window:SetTitle(string.format(Config.Title, NumberFormat.Commas(gold)))
end

local function render()
	local bag = ClientState.Data.Bag or {}
	local equipped = ClientState.Data.Equipped or {}
	local class = classOf()
	local list = {}
	for id in bag do
		local item = GearItems.Get(id)
		if item then
			table.insert(list, item)
		end
	end
	table.sort(list, function(a, b)
		local ea, eb = equipped[a.Slot] == a.Id, equipped[b.Slot] == b.Id
		if ea ~= eb then
			return ea
		end
		if a.Slot ~= b.Slot then
			return slotOrder[a.Slot] < slotOrder[b.Slot]
		end
		if a.TierIndex ~= b.TierIndex then
			return a.TierIndex > b.TierIndex
		end
		return a.Name < b.Name
	end)
	for id in rows do
		if not bag[id] then
			view:RemoveRow(id)
			rows[id] = nil
		end
	end
	for order, item in list do
		local id = item.Id
		if rows[id] then
			view:SetOrder(id, order)
		else
			view:AddRow({ Key = id, Title = item.Name, Icon = IconPick.Image(Config.SlotIcons[item.Slot]), OnPress = function()
				press(id)
			end }, order)
			rows[id] = true
		end
		local button = if equipped[item.Slot] == id then Config.Button.Equipped
			elseif GearItems.Fits(item, class) then Config.Button.Equip
			else Config.Button.WrongClass
		local count = bag[id]
		view:SetRow(id, {
			Title = string.format(Config.RowTitle, item.Name, if count > 1 then " x" .. count else "", Config.SlotNames[item.Slot]),
			Before = GearItems.Describe(item),
			Button = string.format(button.Text, item.Class or ""),
			Color = button.Color,
		})
		view.Rows[id].Row.Title.TextColor3 = item.Color
	end
	empty.Visible = #list == 0
end

function GearController.Start()
	view = UpgradesView.new(Config.Menu, { Window = { OnClose = ClientState.CloseMenu }, Rows = {} })
	empty = Instance.new("TextLabel")
	empty.Name = "Empty"
	empty.BackgroundTransparency = 1
	empty.Size = UDim2.fromScale(1, 0.2)
	empty.Font = Enum.Font.GothamBold
	empty.TextScaled = true
	empty.TextColor3 = Color3.fromRGB(220, 220, 225)
	empty.TextStrokeTransparency = 0.4
	empty.Text = Config.EmptyText
	empty.Parent = view.List

	ClientState.RegisterMenu(Config.Menu, function()
		render()
		retitle()
		view:Open()
	end, function()
		view:Close()
	end)
	ClientState.On("Data", function()
		if ClientState.MenuOpen() == Config.Menu then
			render()
		end
	end)
	player:GetAttributeChangedSignal(DataConfig.Currency):Connect(retitle)

	local context = Instance.new("InputContext")
	context.Name = "GearContext"
	local action = Instance.new("InputAction")
	action.Name = "ToggleGear"
	action.Type = Enum.InputActionType.Bool
	local binding = Instance.new("InputBinding")
	binding.KeyCode = Config.ToggleKey
	binding.Parent = action
	action.Parent = context
	action.Pressed:Connect(function()
		ClientState.ToggleMenu(Config.Menu)
	end)
	context.Parent = player:WaitForChild("PlayerScripts")
end

return GearController
