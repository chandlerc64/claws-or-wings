--[[
	WeaponService - every character holds its class weapon (WeaponConfig): the Ironbound a longsword, the Wizard a
	staff, the Rogue a dagger in each hand.

	The weapon is a clone of the MeshPart in ServerStorage[WeaponConfig.Folder], welded to the hand on the server (so
	every player sees it), inside a Model named WeaponConfig.ModelName on the character. It is re-welded when the
	class changes (the character's CombatConfig.ClassAttribute, e.g. the `outfit` Cmdr command). Cosmetic only: hits
	are still CombatService's hit boxes, and the weapon never collides, is never hit and has no mass.
	The character's "Weapon" attribute names the main-hand mesh (WeaponController plays the hold pose from it).
]]
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerStorage = game:GetService("ServerStorage")

local CombatConfig = require(ReplicatedStorage.Shared.Config.CombatConfig)
local Config = require(ReplicatedStorage.Shared.Config.WeaponConfig)

local WeaponService = {}

local function classOf(character: Model): string
	local class = character:GetAttribute(CombatConfig.ClassAttribute)
	return if type(class) == "string" and Config.ByClass[class] then class else CombatConfig.DefaultClass
end

function WeaponService.Equip(character: Model)
	local old = character:FindFirstChild(Config.ModelName)
	if old then
		old:Destroy()
	end
	local folder = ServerStorage:FindFirstChild(Config.Folder)
	local class = classOf(character)
	local holder = Instance.new("Model")
	holder.Name = Config.ModelName
	for _, item in Config.ByClass[class] do
		local template = folder and folder:FindFirstChild(item.Mesh)
		local hand = character:FindFirstChild(item.Hand)
		if not template or not hand then
			warn(`[WeaponService] {class}: missing {if template then item.Hand else Config.Folder .. "." .. item.Mesh}`)
			continue
		end
		local part = template:Clone() :: BasePart
		part.Name = item.Mesh .. "_" .. item.Hand
		part.Anchored = false
		part.CanCollide = false
		part.CanQuery = false
		part.CanTouch = false
		part.Massless = true
		local weld = Instance.new("Weld")
		weld.Part0 = hand :: BasePart
		weld.Part1 = part
		weld.C0 = item.C0 or Config.HandC0
		weld.C1 = CFrame.new(Config.Grip[item.Mesh] or Vector3.zero) * Config.HalfTurn
		weld.Parent = part
		part.CFrame = (hand :: BasePart).CFrame * weld.C0 * weld.C1:Inverse()
		part.Parent = holder
	end
	holder.Parent = character
	character:SetAttribute("Weapon", Config.ByClass[class][1].Mesh)
end

local function onCharacter(character: Model)
	-- the body parts exist once the HumanoidDescription is applied; wait for every one a weapon is welded to
	for _, items in Config.ByClass do
		for _, item in items do
			if not character:WaitForChild(item.Hand, 10) then
				return
			end
		end
	end
	WeaponService.Equip(character)
	local current = classOf(character)
	character:GetAttributeChangedSignal(CombatConfig.ClassAttribute):Connect(function()
		if classOf(character) ~= current and character.Parent then
			current = classOf(character)
			WeaponService.Equip(character)
		end
	end)
end

function WeaponService.Start()
	local function watch(player: Player)
		player.CharacterAdded:Connect(onCharacter)
		if player.Character then
			task.spawn(onCharacter, player.Character)
		end
	end
	Players.PlayerAdded:Connect(watch)
	for _, player in Players:GetPlayers() do
		watch(player)
	end
end

return WeaponService
