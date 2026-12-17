--[[
	PotionController - the potion hotbar (PotionConfig.Hotbar): one pack Square per potion, bottom centre above the
	stamina / mana bars, showing its key and how many you carry (ClientState.Data.Bag); dimmed at zero.
	Drinking = the potion's key / gamepad button, or tapping its square (Input Action System, the square is the
	touch binding). It fires PotionUse { ItemId }; the server decides, and a drop in the count plays the drink sound.
]]
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local UserInputService = game:GetService("UserInputService")

local Config = require(ReplicatedStorage.Shared.Config.PotionConfig)
local IconPick = require(ReplicatedStorage.Shared.Modules.IconPick)
local Items = require(ReplicatedStorage.Shared.Modules.Items)
local Net = require(ReplicatedStorage.Shared.Modules.Net)
local UiPack = require(ReplicatedStorage.Shared.Modules.UiPack)
local ClientState = require(script.Parent.Parent.State.ClientState)
local SoundController = require(script.Parent.SoundController)

local PotionController = {}

local player = Players.LocalPlayer
local squares: { [string]: GuiObject } = {} -- the pack square per potion (dimmed at zero)
local counts: { [string]: number } = {}
local asked = -math.huge -- os.clock() of the last drink request (a count drop right after it = a drink, not a sale)

local function keyName(potion): string
	return UserInputService:GetStringForKeyCode(potion.Key)
end

local function render()
	local bag = ClientState.Data.Bag or {}
	for _, potion in Items.Potions() do
		local count = bag[potion.Id] or 0
		if counts[potion.Id] and count < counts[potion.Id] and os.clock() - asked < Config.Hotbar.Answer then
			SoundController.Play(Config.Hotbar.Sound)
		end
		counts[potion.Id] = count
		UiPack.SetLabel(squares[potion.Id], string.format(Config.Hotbar.Label, keyName(potion), count))
		UiPack.Dim(squares[potion.Id], count == 0)
	end
end

function PotionController.Start()
	local hotbar = Config.Hotbar
	local screen = UiPack.Screen("Potions", 5)
	local potions = Items.Potions()
	local holder = Instance.new("Frame")
	holder.Name = "PotionBar"
	holder.BackgroundTransparency = 1
	holder.AnchorPoint = Vector2.new(0.5, 1)
	holder.Position = UDim2.new(0.5, 0, 1, -hotbar.Lift)
	holder.Size = UDim2.fromOffset(#potions * (hotbar.Size + hotbar.Gap), hotbar.Size)
	holder.Parent = screen
	local list = Instance.new("UIListLayout")
	list.FillDirection = Enum.FillDirection.Horizontal
	list.HorizontalAlignment = Enum.HorizontalAlignment.Center
	list.Padding = UDim.new(0, hotbar.Gap)
	list.SortOrder = Enum.SortOrder.LayoutOrder
	list.Parent = holder

	local context = Instance.new("InputContext")
	context.Name = "PotionContext"
	for _, potion in potions do
		local square = UiPack.Square({ Color = hotbar.Color, Icon = IconPick.Image(potion.Icon), Text = "" }, {
			Name = potion.Id, Size = UDim2.fromOffset(hotbar.Size, hotbar.Size), LayoutOrder = potion.Order, Parent = holder,
		})
		square.Active = true
		squares[potion.Id] = square

		local action = Instance.new("InputAction")
		action.Name = "Drink" .. potion.Id
		action.Type = Enum.InputActionType.Bool
		for name, spec in { Key = { KeyCode = potion.Key }, Pad = { KeyCode = potion.Pad }, Touch = { UIButton = square } } do
			local binding = Instance.new("InputBinding")
			binding.Name = name
			for property, value in spec do
				binding[property] = value
			end
			binding.Parent = action
		end
		action.Parent = context
		action.Pressed:Connect(function()
			if (counts[potion.Id] or 0) > 0 then
				asked = os.clock()
				Net.Get("PotionUse"):Fire({ ItemId = potion.Id })
			end
		end)
	end
	context.Parent = player:WaitForChild("PlayerScripts")

	render()
	ClientState.On("Data", render)
end

return PotionController
