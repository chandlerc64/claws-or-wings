--[[
	FavoriteStar — opt-in favourite star on a slot. A kind opts in with Favorite = { Bridge, KeyAttr, Attr } in
	InventoryKinds: the Tool's Attr (set by the game's service) says starred, KeyAttr identifies the item, and
	Bridge is fired with { Key, On } for the game to store. Grey = not starred, gold = starred (InventoryConfig.Star).
	Clicking the star or right-clicking the slot toggles. Server-side storage and "never sell starred" are the game's.
	  FavoriteStar.Attach(slot)  (slot = a ToolSlot; its connections are cleaned up with it)
]]
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Config = require(ReplicatedStorage.Shared.Config.InventoryConfig).Star
local Net = require(ReplicatedStorage.Shared.Modules.Net)
local Ui = require(ReplicatedStorage.Shared.Modules.Ui)

local FavoriteStar = {}

local function toggle(tool: Tool, favorite)
	Net.Get(favorite.Bridge):Fire({ Key = tool:GetAttribute(favorite.KeyAttr), On = tool:GetAttribute(favorite.Attr) ~= true })
end

function FavoriteStar.Attach(slot)
	local tool, frame, favorite = slot.Tool, slot.Frame, slot.Kind.Favorite
	local star = Instance.new("ImageButton")
	star.Name = "FavoriteStar"
	star.Image = Ui.IconId("Star")
	star.BackgroundTransparency = 1
	star.AnchorPoint = Vector2.new(0, 1) -- bottom-left: the top-left corner holds the slot number
	star.Position = UDim2.fromScale(0.03, 0.97)
	star.Size = UDim2.fromScale(Config.Size, Config.Size)
	star.SizeConstraint = Enum.SizeConstraint.RelativeXX
	star.ZIndex = frame.ZIndex + 5
	star.Parent = frame
	local function paint()
		local on = tool:GetAttribute(favorite.Attr) == true
		star.ImageColor3 = on and Config.On or Config.Off
		star.ImageTransparency = on and 0 or Config.OffFade
	end
	paint()
	table.insert(slot.Connections, tool:GetAttributeChangedSignal(favorite.Attr):Connect(paint))
	table.insert(slot.Connections, star.Activated:Connect(function()
		toggle(tool, favorite)
	end))
	table.insert(slot.Connections, frame.InputBegan:Connect(function(input)
		if input.UserInputType == Enum.UserInputType.MouseButton2 then
			toggle(tool, favorite)
		end
	end))
end

return FavoriteStar
