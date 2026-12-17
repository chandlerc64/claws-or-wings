--[[
	ShopService - the village traders (ShopConfig): builds a keeper NPC per shop with a "Talk" prompt, and makes
	every trade the client asks for on ShopAct { Shop, Action, ItemId? }, checked against the config and the
	player's distance to the keeper.
	  Buy      an item from the shop's Stock, for its price
	  Sell     anything in your bag for Items.SellPrice (never the last copy of something you wear)
	  Upgrade  (smith) a gear piece one tier up to ShopConfig.Upgrade.Top, for Share of the next tier's price; the
	           new piece takes the old one's slot when you were wearing your only copy
	  Rest     (inn) full health and mana for the inn's price; free of charge refused when you are already full
	Gold and items move only through InventoryService (AddGold / Give / Take), so everything lands in the profile.
	Results reach the player as a NotifyService toast; the window repaints from the data snapshot.

	Keepers: blocky R15 bodies (AvatarConfig scales) in Workspace[ShopConfig.Folder], root anchored on the floor
	under Stand, facing Face, wearing a ServerStorage.ClassOutfits set when Look.Outfit names one. They loop the
	idle and wave at a player who walks up (ShopConfig.Greet).
]]
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerStorage = game:GetService("ServerStorage")

local Config = require(ReplicatedStorage.Shared.Config.ShopConfig)
local TutorialConfig = require(ReplicatedStorage.Shared.Config.TutorialConfig)
local AvatarConfig = require(ReplicatedStorage.Shared.Config.AvatarConfig)
local DataConfig = require(ReplicatedStorage.Shared.Config.DataConfig)
local Emphasis = require(ReplicatedStorage.Shared.Modules.Emphasis)
local Items = require(ReplicatedStorage.Shared.Modules.Items)
local Net = require(ReplicatedStorage.Shared.Modules.Net)
local AvatarService = require(script.Parent.AvatarService)
local CombatService = require(script.Parent.CombatService)
local DataService = require(script.Parent.DataService)
local GearService = require(script.Parent.GearService)
local InventoryService = require(script.Parent.InventoryService)
local NotifyService = require(script.Parent.NotifyService)
local TutorialService = require(script.Parent.TutorialService)

local ShopService = {}

local keepers: { [string]: Model } = {} -- shop key -> keeper model
local stocks: { [string]: { [string]: boolean } } = {}
local modes: { [string]: { [string]: boolean } } = {}
local function toast(player: Player, text: string, kind: string)
	NotifyService.Send(player, text, kind)
end

local function gold(player: Player): number
	local data = DataService.Get(player)
	return data and data[DataConfig.Currency] or 0
end

-- Pays n gold; false (and a toast) when the player can't.
local function pay(player: Player, n: number): boolean
	if gold(player) < n or not InventoryService.AddGold(player, -n) then
		toast(player, Config.Toast.Poor, "Error")
		return false
	end
	return true
end

local function wornSlot(player: Player, itemId: string): string?
	local data = DataService.Get(player)
	for slot, id in data.Equipped do
		if id == itemId then
			return slot
		end
	end
	return nil
end

local actions = {}

function actions.Buy(player: Player, shop: string, itemId: string)
	local item = Items.Get(itemId)
	if not item or not stocks[shop][itemId] or not pay(player, item.Price) then
		return
	end
	InventoryService.Give(player, itemId, 1)
	toast(player, string.format(Config.Toast.Bought, Emphasis.Em(item.Name), item.Price), "Success")
end

function actions.Sell(player: Player, _shop: string, itemId: string)
	local item = Items.Get(itemId)
	if not item or InventoryService.Count(player, itemId) < 1 then
		return
	end
	if not InventoryService.Take(player, itemId, 1) then
		toast(player, Config.Toast.Wearing, "Error")
		return
	end
	local price = Items.SellPrice(item)
	InventoryService.AddGold(player, price)
	toast(player, string.format(Config.Toast.Sold, Emphasis.Em(item.Name), price), "Success")
end

function actions.Upgrade(player: Player, _shop: string, itemId: string)
	local item = Items.Get(itemId)
	if not item then
		return
	end
	local next, cost = Items.Upgrade(item)
	if not next or InventoryService.Count(player, itemId) < 1 or not pay(player, cost) then
		return
	end
	InventoryService.Give(player, next.Id, 1)
	local slot = wornSlot(player, itemId)
	if slot and InventoryService.Count(player, itemId) == 1 then
		GearService.Equip(player, slot, next.Id)
	end
	InventoryService.Take(player, itemId, 1)
	toast(player, string.format(Config.Toast.Upgraded, Emphasis.Em(next.Name)), "Success")
end

function actions.Rest(player: Player, shop: string)
	local character = player.Character
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	if not humanoid or humanoid.Health <= 0 then
		return
	end
	local fullHealth = humanoid.Health >= humanoid.MaxHealth
	local fullMana = (character:GetAttribute("Mana") or 0) >= (character:GetAttribute("MaxMana") or 0)
	if fullHealth and fullMana then
		toast(player, Config.Toast.RestedFull, "Info")
		return
	end
	if not pay(player, Config.Shops[shop].Rest.Price) then
		return
	end
	CombatService.Restore(player, math.huge, math.huge)
	toast(player, Config.Toast.Rested, "Success")
end

local function near(player: Player, shop: string): boolean
	local character = player.Character
	local root = character and character:FindFirstChild("HumanoidRootPart")
	local keeper = keepers[shop]
	return root ~= nil and (root.Position - keeper.PrimaryPart.Position).Magnitude <= Config.Reach
end

local function onAct(player: Player, payload)
	if type(payload) ~= "table" or type(payload.Shop) ~= "string" or type(payload.Action) ~= "string" then
		return
	end
	local shop, action = payload.Shop, payload.Action
	if not keepers[shop] or not modes[shop][action] then
		return
	end
	if not near(player, shop) then
		toast(player, Config.Toast.Far, "Error")
		return
	end
	actions[action](player, shop, if type(payload.ItemId) == "string" then payload.ItemId else "")
end

-- Keepers ----------------------------------------------------------------------------------------------------

local function body(look): HumanoidDescription
	local description = Instance.new("HumanoidDescription")
	for field, value in AvatarConfig.Scales do
		description[field] = value
	end
	for _, field in { "HeadColor", "TorsoColor", "LeftArmColor", "RightArmColor", "LeftLegColor", "RightLegColor" } do
		description[field] = look.Skin
	end
	return description
end

-- The ClassOutfits pieces carry their body part (attribute Part) and the weld offset (attribute Offset).
local function dress(model: Model, set: string)
	for _, source in ServerStorage.ClassOutfits[set]:GetChildren() do
		local piece = source:Clone()
		local part = model[piece:GetAttribute("Part")]
		piece.Anchored = false
		piece.CFrame = part.CFrame * piece:GetAttribute("Offset")
		local weld = Instance.new("Weld")
		weld.Part0, weld.Part1, weld.C0 = part, piece, piece:GetAttribute("Offset")
		weld.Parent = piece
		piece.Parent = model
	end
	AvatarService.ApplyUnderSuit(model, set)
end

local function play(animator: Animator, id: string, looped: boolean): AnimationTrack
	local animation = Instance.new("Animation")
	animation.AnimationId = id
	local track = animator:LoadAnimation(animation)
	track.Looped = looped
	return track
end

local function build(key: string, def, folder: Folder): Model
	local model = Players:CreateHumanoidModelFromDescription(body(def.Look), AvatarConfig.RigType)
	model.Name = key
	local humanoid = model:FindFirstChildOfClass("Humanoid") :: Humanoid
	humanoid.DisplayName = def.Name
	humanoid.DisplayDistanceType = Enum.HumanoidDisplayDistanceType.Subject
	humanoid.NameDisplayDistance = Config.Greet.Radius * 2
	humanoid.HealthDisplayType = Enum.HumanoidHealthDisplayType.AlwaysOff
	local root = model.PrimaryPart :: BasePart
	root.Anchored = true
	if def.Look.Outfit then
		dress(model, def.Look.Outfit)
	end

	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Exclude
	params.FilterDescendantsInstances = { folder }
	params.RespectCanCollide = true -- the buildings' visual meshes are non-colliding but queryable by their box: land on the floor collider
	local hit = workspace:Raycast(def.Stand + Vector3.yAxis * Config.Drop.Above, -Vector3.yAxis * Config.Drop.Depth, params)
	local floor = if hit then hit.Position else def.Stand
	local height = humanoid.HipHeight + root.Size.Y / 2
	model:PivotTo(CFrame.lookAlong(floor + Vector3.yAxis * height, def.Face))

	local prompt = Instance.new("ProximityPrompt")
	prompt.ActionText = Config.Prompt.Action
	prompt.ObjectText = def.Name
	prompt.KeyboardKeyCode = Config.Prompt.Key
	prompt.MaxActivationDistance = Config.Prompt.MaxDistance
	prompt.RequiresLineOfSight = false
	prompt.Parent = root
	prompt.Triggered:Connect(function(player: Player)
		Net.Get("ShopOpen"):Fire(player, { Shop = key })
		if table.find(TutorialConfig.Shops, key) then
			TutorialService.Advance(player, "Shop")
		end
	end)

	model.Parent = folder
	local animator = humanoid:FindFirstChildOfClass("Animator") :: Animator
	play(animator, Config.Animations.Idle, true):Play()
	return model
end

-- Waves at a player who walks up, once per Greet.Again seconds per player and keeper.
local function greetLoop()
	local waves: { [string]: AnimationTrack } = {}
	for key, model in keepers do
		local animator = model:FindFirstChildOfClass("Humanoid"):FindFirstChildOfClass("Animator")
		waves[key] = play(animator, Config.Animations.Wave, false)
	end
	local last: { [Player]: { [string]: number } } = {}
	Players.PlayerRemoving:Connect(function(player)
		last[player] = nil
	end)
	while true do
		task.wait(Config.Greet.Check)
		local now = os.clock()
		for _, player in Players:GetPlayers() do
			local character = player.Character
			local root = character and character:FindFirstChild("HumanoidRootPart")
			if root then
				last[player] = last[player] or {}
				for key, model in keepers do
					local close = (root.Position - model.PrimaryPart.Position).Magnitude <= Config.Greet.Radius
					if close and now - (last[player][key] or -math.huge) >= Config.Greet.Again then
						last[player][key] = now
						waves[key]:Play()
					end
				end
			end
		end
	end
end

function ShopService.Start()
	local folder = Instance.new("Folder")
	folder.Name = Config.Folder
	folder.Parent = workspace
	for key, def in Config.Shops do
		stocks[key], modes[key] = {}, {}
		for _, id in def.Stock or {} do
			stocks[key][id] = Items.Get(id) ~= nil or error(`[ShopService] {key} stocks unknown item {id}`)
		end
		for _, mode in def.Modes do
			modes[key][mode] = true
		end
		keepers[key] = build(key, def, folder)
	end
	Net.Get("ShopAct"):Connect(onAct)
	task.spawn(greetLoop)
end

return ShopService
