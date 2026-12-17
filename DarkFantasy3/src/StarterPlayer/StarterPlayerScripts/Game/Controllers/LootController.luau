--[[
	LootController - the client half of crypt loot (LootConfig, LootService):
	  every drop (CollectionService tag LootConfig.Tag) bobs and turns locally (a client-side tween, never
	  replicated), and LootPicked { Kind, Amount, ItemId?, Position } plays the pickup: gold = the coin sound (the
	  HUD's Gold row floats the "+N"), gear = a toast with the item name in its tier colour.
]]
local CollectionService = game:GetService("CollectionService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")

local Config = require(ReplicatedStorage.Shared.Config.LootConfig)
local Emphasis = require(ReplicatedStorage.Shared.Modules.Emphasis)
local GearItems = require(ReplicatedStorage.Shared.Modules.GearItems)
local Net = require(ReplicatedStorage.Shared.Modules.Net)
local NotifyController = require(script.Parent.NotifyController)
local SoundController = require(script.Parent.SoundController)

local LootController = {}

local B = Config.Look.Bob

local function bob(part: Instance)
	if not part:IsA("BasePart") then
		return
	end
	local start = part.CFrame
	local goal = (start + Vector3.new(0, B.Height, 0)) * CFrame.Angles(0, math.rad(B.Turn), 0)
	local info = TweenInfo.new(B.Time, Enum.EasingStyle.Sine, Enum.EasingDirection.InOut, -1, true)
	TweenService:Create(part, info, { CFrame = goal }):Play()
end

local function onPicked(payload)
	if payload.Kind == "Gold" then
		SoundController.Play(Config.Feel.GoldSound)
		return
	end
	local item = GearItems.Get(payload.ItemId)
	if item then
		NotifyController.Toast(string.format(Config.Feel.PickedText, Emphasis.Paint(item.Name, item.Color)), Config.Feel.ItemKind)
	end
end

function LootController.Start()
	Net.Get("LootPicked"):Connect(onPicked)
	CollectionService:GetInstanceAddedSignal(Config.Tag):Connect(bob)
	for _, part in CollectionService:GetTagged(Config.Tag) do
		bob(part)
	end
end

return LootController
