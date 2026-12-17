--[[
	ShopController - the village shop windows (ShopConfig). One UiPack menu per shop (UiPackConfig.Menus[def.Menu]),
	built with PackViews/UpgradesView and the window's tab column, one tab per mode the shop has:
	  Buy      the shop's Stock: name in its colour, what it does, the price (green when you can pay, red when not)
	  Sell     everything in your bag (ClientState.Data.Bag) at Items.SellPrice; "Worn" (grey) on the last copy you wear
	  Upgrade  your gear the smith can forge higher (Items.Upgrade): now -> next tier, the forging price
	  Rest     one row: refill health and mana for the inn's price
	Talking to a keeper (ShopOpen { Shop }) opens its window on the first mode, and the keeper says its Greeting in a
	chat bubble. A button fires ShopAct { Shop, Action, ItemId? }; the server answers with a toast and the data snapshot,
	which repaints the rows. The title shows your gold. Walking beyond ShopConfig.Reach closes the window.
]]
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TextChatService = game:GetService("TextChatService")

local Config = require(ReplicatedStorage.Shared.Config.ShopConfig)
local GearConfig = require(ReplicatedStorage.Shared.Config.GearConfig)
local DataConfig = require(ReplicatedStorage.Shared.Config.DataConfig)
local IconPick = require(ReplicatedStorage.Shared.Modules.IconPick)
local Items = require(ReplicatedStorage.Shared.Modules.Items)
local Net = require(ReplicatedStorage.Shared.Modules.Net)
local NumberFormat = require(ReplicatedStorage.Shared.Modules.NumberFormat)
local UpgradesView = require(ReplicatedStorage.Shared.Modules.PackViews.UpgradesView)
local ClientState = require(script.Parent.Parent.State.ClientState)

local ShopController = {}

local player = Players.LocalPlayer

local Shop = {}
Shop.__index = Shop

local function gold(): number
	return player:GetAttribute(DataConfig.Currency) or 0
end

local function iconOf(item): string
	return IconPick.Image(if item.Kind == "Potion" then item.Icon else GearConfig.SlotIcons[item.Slot])
end

local function priceButton(price: number, color: string?)
	return string.format(Config.Price, NumberFormat.Commas(price)),
		color or (if gold() >= price then Config.Button.Afford else Config.Button.Short)
end

function Shop.new(key: string, def)
	local self = setmetatable({ Key = key, Def = def, Rows = {}, Mode = def.Modes[1] }, Shop)
	self.View = UpgradesView.new(def.Menu, { Window = { OnClose = ClientState.CloseMenu }, Rows = {} })

	local empty = Instance.new("TextLabel")
	empty.Name = "Empty"
	empty.BackgroundTransparency = 1
	empty.Size = UDim2.fromScale(1, 0.2)
	empty.Font = Enum.Font.GothamBold
	empty.TextScaled = true
	empty.TextColor3 = Color3.fromRGB(220, 220, 225)
	empty.TextStrokeTransparency = 0.4
	empty.Visible = false
	empty.Parent = self.View.List
	self.Empty = empty

	local tabs = {}
	for _, mode in def.Modes do
		table.insert(tabs, { Key = mode, Title = Config.Tabs[mode].Title, Color = Config.Tabs[mode].Color })
	end
	self.View.Window:SetTabs(tabs, function(mode)
		self.Mode = mode
		self:Render()
	end)

	ClientState.RegisterMenu(def.Menu, function()
		self.View.Window:Select(def.Modes[1])
		self:Retitle()
		self.View:Open()
	end, function()
		self.View:Close()
	end)
	return self
end

function Shop:Retitle()
	self.View.Window:SetTitle(string.format(Config.Title, self.Def.Name, NumberFormat.Commas(gold())))
end

function Shop:Act(action: string, itemId: string?)
	Net.Get("ShopAct"):Fire({ Shop = self.Key, Action = action, ItemId = itemId })
end

-- The rows of the current mode: { Key, Item?, Title, TitleColor?, Icon, Before, After?, Button, Color, Press }
function Shop:Lines()
	local bag = ClientState.Data.Bag or {}
	local equipped = ClientState.Data.Equipped or {}
	local lines = {}
	local function owned(item)
		local count = bag[item.Id] or 0
		return string.format(Config.RowTitle, item.Name, if count > 1 then " x" .. count else "")
	end

	if self.Mode == "Buy" then
		for _, id in self.Def.Stock do
			local item = Items.Get(id)
			local button, color = priceButton(item.Price)
			table.insert(lines, { Key = id, Item = item, Title = item.Name, Before = Items.Describe(item),
				Button = button, Color = color, Press = function() self:Act("Buy", id) end })
		end
	elseif self.Mode == "Sell" then
		for id, count in bag do
			local item = Items.Get(id)
			local worn = item.Kind == "Gear" and equipped[item.Slot] == id and count == 1
			local button, color = priceButton(Items.SellPrice(item), Config.Button.Sell)
			if worn then
				button, color = Config.Worn, Config.Button.Locked
			end
			table.insert(lines, { Key = id, Item = item, Title = owned(item), Before = Items.Describe(item),
				Button = button, Color = color, Press = function() self:Act("Sell", id) end })
		end
	elseif self.Mode == "Upgrade" then
		for id in bag do
			local item = Items.Get(id)
			local next, cost = Items.Upgrade(item)
			if next then
				local button, color = priceButton(cost)
				table.insert(lines, { Key = id, Item = item, Title = owned(item), Before = Items.Describe(item),
					After = Items.Describe(next), Button = button, Color = color,
					Press = function() self:Act("Upgrade", id) end })
			end
		end
	elseif self.Mode == "Rest" then
		local button, color = priceButton(self.Def.Rest.Price)
		table.insert(lines, { Key = "Rest", Title = Config.Rest.Title, Icon = IconPick.Image(Config.Rest.Icon),
			Before = Config.Rest.Text, Button = button, Color = color, Press = function() self:Act("Rest") end })
	end

	table.sort(lines, function(a, b)
		if not a.Item then
			return false
		end
		if a.Item.Kind ~= b.Item.Kind then
			return a.Item.Kind == "Potion"
		end
		if a.Item.Price ~= b.Item.Price then
			return a.Item.Price < b.Item.Price
		end
		return a.Item.Name < b.Item.Name
	end)
	return lines
end

function Shop:Render()
	local view = self.View
	local lines = self:Lines()
	local wanted = {}
	for _, line in lines do
		wanted[self.Mode .. "/" .. line.Key] = true
	end
	for key in self.Rows do
		if not wanted[key] then
			view:RemoveRow(key)
			self.Rows[key] = nil
		end
	end
	for order, line in lines do
		local key = self.Mode .. "/" .. line.Key
		if self.Rows[key] then
			view:SetOrder(key, order)
		else
			view:AddRow({ Key = key, Title = line.Title, Icon = line.Icon or iconOf(line.Item), OnPress = function()
				self.Rows[key]()
			end }, order)
		end
		self.Rows[key] = line.Press
		view:SetRow(key, { Title = line.Title, Before = line.Before, After = line.After, Button = line.Button,
			Color = line.Color })
		if line.Item then
			view.Rows[key].Row.Title.TextColor3 = line.Item.Color
		end
	end
	self.Empty.Text = Config.Empty[self.Mode] or ""
	self.Empty.Visible = #lines == 0
end

function Shop:Greet()
	local keeper = workspace:FindFirstChild(Config.Folder) and workspace[Config.Folder]:FindFirstChild(self.Key)
	if keeper then
		TextChatService:DisplayBubble(keeper.Head, self.Def.Greeting)
	end
end

function Shop:Far(): boolean
	local character = player.Character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	local keeper = workspace[Config.Folder]:FindFirstChild(self.Key)
	return not root or not keeper or (root.Position - keeper.PrimaryPart.Position).Magnitude > Config.Reach
end

function ShopController.Start()
	local shops: { [string]: any } = {} -- menu name -> Shop
	local byKey: { [string]: any } = {}
	for key, def in Config.Shops do
		local shop = Shop.new(key, def)
		shops[def.Menu] = shop
		byKey[key] = shop
	end

	Net.Get("ShopOpen"):Connect(function(payload)
		local shop = byKey[payload.Shop]
		ClientState.OpenMenu(shop.Def.Menu)
		shop:Greet()
	end)

	local function repaint()
		local shop = shops[ClientState.MenuOpen() or ""]
		if shop then
			shop:Render()
			shop:Retitle()
		end
	end
	ClientState.On("Data", repaint)
	player:GetAttributeChangedSignal(DataConfig.Currency):Connect(repaint)

	task.spawn(function()
		while true do
			task.wait(Config.Watch)
			local shop = shops[ClientState.MenuOpen() or ""]
			if shop and shop:Far() then
				ClientState.CloseMenu()
			end
		end
	end)
end

return ShopController
