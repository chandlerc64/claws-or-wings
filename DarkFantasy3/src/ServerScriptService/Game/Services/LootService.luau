--[[
	LootService - crypt drops (LootConfig). On every EnemyService.Died it rolls that type's table on the server: a
	gold pile and maybe one piece of gear (GearItems), dropped on the floor around the corpse in
	Workspace[LootConfig.Folder]. The drops are the Blender models in ServerStorage[LootConfig.Templates] (GoldPile,
	Satchel: art/loot/build_loot.py), coloured from LootConfig.Look. A drop is taken by walking within Pickup.Radius: only the killer for
	Pickup.OwnerOnly seconds, then anyone; it despawns after Pickup.Despawn. Gold goes through GearService.AddGold,
	gear through GearService.Give, and the picker gets LootPicked { Kind, Amount, ItemId?, Position }.
	  LootService.Roll(typeName, class) -> { Gold, ItemId? }     the roll alone (tests, previews)
	  LootService.Drop(position, roll, owner?)                    put a roll on the floor (a boss chest, a test)
]]
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local ServerStorage = game:GetService("ServerStorage")
local Workspace = game:GetService("Workspace")

local Config = require(ReplicatedStorage.Shared.Config.LootConfig)
local CombatConfig = require(ReplicatedStorage.Shared.Config.CombatConfig)
local GearConfig = require(ReplicatedStorage.Shared.Config.GearConfig)
local GearItems = require(ReplicatedStorage.Shared.Modules.GearItems)
local Net = require(ReplicatedStorage.Shared.Modules.Net)
local CombatService = require(script.Parent.CombatService)
local EnemyService = require(script.Parent.EnemyService)
local GearService = require(script.Parent.GearService)

local LootService = {}

type Drop = {
	model: Model,
	root: BasePart, -- the anchored PrimaryPart (the client bobs it)
	kind: string, -- "Gold" | "Item"
	amount: number,
	itemId: string?,
	owner: Player?,
	born: number,
}

local drops: { Drop } = {}
local folder: Folder
local templates: Folder -- ServerStorage[Config.Templates]: the Blender drops (art/loot)
local random = Random.new()
local P = Config.Pickup

local function pickTier(weights): string
	local total = 0
	for _, tier in GearConfig.Tiers do
		total += weights[tier.Key] or 0
	end
	local roll = random:NextNumber() * total
	for _, tier in GearConfig.Tiers do
		roll -= weights[tier.Key] or 0
		if roll <= 0 then
			return tier.Key
		end
	end
	return GearConfig.Tiers[1].Key
end

local function weaponFor(class: string): string?
	for _, key in GearItems.Bases(true) do
		if GearConfig.Bases[key].Class == class then
			return key
		end
	end
	return nil
end

function LootService.Roll(typeName: string, class: string)
	local def = Config.Drops[typeName]
	if not def then
		return { Gold = 0 }
	end
	local roll = { Gold = random:NextInteger(def.Gold[1], def.Gold[2]) }
	if random:NextNumber() < def.GearChance then
		local weapon = weaponFor(class)
		local base
		if weapon and random:NextNumber() < Config.WeaponShare then
			base = weapon
		else
			local armour = GearItems.Bases(false)
			base = armour[random:NextInteger(1, #armour)]
		end
		roll.ItemId = GearItems.Id(base, pickTier(def.Tiers))
	end
	return roll
end

local function floorAt(position: Vector3): Vector3
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Exclude
	local ignore = { folder }
	for _, player in Players:GetPlayers() do
		if player.Character then
			table.insert(ignore, player.Character)
		end
	end
	params.FilterDescendantsInstances = ignore
	local hit = Workspace:Raycast(position + Vector3.new(0, 2, 0), Vector3.new(0, -P.Ray, 0), params)
	return if hit then hit.Position else position
end

-- A drop's model: a clone of its Blender template (ServerStorage[Config.Templates][look.Template]), every mesh
-- coloured from Config.Look (the satchel's Band in the item's tier colour), welded to the anchored PrimaryPart
-- (the part the client bobs), with a small light and, on gear, the item's name over it.
local function makeModel(kind: string, item): Model
	local look = Config.Look[kind]
	local model = templates[look.Template]:Clone()
	model.Name = if item then item.Id else kind
	local root = model.PrimaryPart :: BasePart
	for _, part in model:GetDescendants() do
		if part:IsA("BasePart") then
			local paint = look.Parts[part.Name]
			part.Color = if paint.Tier then item.Color else paint.Color
			part.Material = paint.Material
			part.CanCollide, part.CanQuery, part.CanTouch = false, false, false
			part.Anchored = part == root
			if part ~= root then
				part.Massless = true
				local weld = Instance.new("WeldConstraint")
				weld.Part0, weld.Part1 = root, part
				weld.Parent = part
			end
		end
	end
	local light = Instance.new("PointLight")
	light.Range, light.Brightness, light.Shadows = look.Light.Range, look.Light.Brightness, false
	light.Color = if item then item.Color else look.Light.Color
	light.Parent = root
	if item then
		local L = look.Label
		local gui = Instance.new("BillboardGui")
		gui.Name = "Label"
		gui.Size, gui.StudsOffset, gui.MaxDistance = L.Size, Vector3.new(0, L.Lift, 0), L.MaxDistance
		gui.LightInfluence = 0
		gui.ZIndexBehavior = Enum.ZIndexBehavior.Sibling
		local text = Instance.new("TextLabel")
		text.BackgroundTransparency = 1
		text.Size = UDim2.fromScale(1, 1)
		text.Font = Enum.Font.GothamBold
		text.TextSize = L.TextSize
		text.TextColor3 = item.Color
		text.TextStrokeTransparency = 0.35
		text.Text = item.Name
		text.Parent = gui
		gui.Parent = root
	end
	root:AddTag(Config.Tag)
	return model
end

local function place(position: Vector3, kind: string, amount: number, itemId: string?, owner: Player?, angle: number)
	local item = itemId and GearItems.Get(itemId)
	local model = makeModel(kind, item)
	local offset = Vector3.new(math.cos(angle), 0, math.sin(angle)) * P.Scatter
	local ground = floorAt(position + offset)
	local size = model:GetExtentsSize()
	model:PivotTo(CFrame.new(ground + Vector3.new(0, size.Y / 2 + Config.Look.Lift, 0)) * CFrame.Angles(0, angle, 0))
	model:SetAttribute("Owner", if owner then owner.UserId else 0)
	model.Parent = folder
	table.insert(drops, { model = model, root = model.PrimaryPart :: BasePart, kind = kind, amount = amount,
		itemId = itemId, owner = owner, born = time() })
end

function LootService.Drop(position: Vector3, roll, owner: Player?)
	local angle = random:NextNumber() * math.pi * 2
	if roll.Gold and roll.Gold > 0 then
		place(position, "Gold", roll.Gold, nil, owner, angle)
	end
	if roll.ItemId then
		place(position, "Item", 1, roll.ItemId, owner, angle + math.pi * 0.8)
	end
end

local function give(player: Player, drop: Drop): boolean
	if drop.kind == "Gold" then
		return GearService.AddGold(player, drop.amount)
	end
	return GearService.Give(player, drop.itemId :: string, drop.amount)
end

local function check()
	local now = time()
	for i = #drops, 1, -1 do
		local drop = drops[i]
		local taken = false
		if drop.model.Parent and now - drop.born < P.Despawn then
			local open = drop.owner == nil or drop.owner.Parent == nil or now - drop.born >= P.OwnerOnly
			for _, player in if open then Players:GetPlayers() else { drop.owner } do
				local character = player.Character
				local root = character and character:FindFirstChild("HumanoidRootPart") :: BasePart?
				local humanoid = character and character:FindFirstChildOfClass("Humanoid")
				if root and humanoid and humanoid.Health > 0
					and (root.Position - drop.root.Position).Magnitude <= P.Radius and give(player, drop) then
					Net.Get("LootPicked"):Fire(player, {
						Kind = drop.kind,
						Amount = drop.amount,
						ItemId = drop.itemId,
						Position = drop.root.Position,
					})
					taken = true
					break
				end
			end
		else
			taken = true -- despawned
		end
		if taken then
			drop.model:Destroy()
			table.remove(drops, i)
		end
	end
end

function LootService.Start()
	templates = ServerStorage:WaitForChild(Config.Templates) :: Folder
	folder = Instance.new("Folder")
	folder.Name = Config.Folder
	folder.Parent = Workspace

	EnemyService.Died:Connect(function(_model, typeName: string, killer: Player?, position: Vector3)
		local character = killer and killer.Character
		local class = if character then CombatService.ClassOf(character) else CombatConfig.DefaultClass
		LootService.Drop(position, LootService.Roll(typeName, class), killer)
	end)

	local acc = 0
	RunService.Heartbeat:Connect(function(dt)
		acc += dt
		if acc >= P.Check then
			acc = 0
			check()
		end
	end)
end

return LootService
