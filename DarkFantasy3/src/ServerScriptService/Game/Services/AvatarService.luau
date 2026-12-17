--[[
	AvatarService - every character is ONE locked R15 model (AvatarConfig.Body / Scales / Skin).

	The service owns character loading (Players.CharacterAutoLoads = false):
	  join     -> wait until the player's device has loaded (Player.Presence = Connected), then load the locked body
	  death    -> AvatarConfig.RespawnDelay later, load it again
	  AvatarService.Respawn(player) loads a fresh character now (round resets, teleports home, admin).
	  AvatarService.Body()          a new HumanoidDescription of the locked body (players, shopkeepers, NPC look-alikes).
	  AvatarService.SetOutfit(player, class) switches the class (AvatarConfig.Outfits) now and on every respawn.

	Nothing of the player's own avatar is read: no body parts, scales, accessories, animation packs, colours, face or
	clothing. So every armour piece fitted to the locked body (art/armor/r15/reference/r15_model.json) fits every
	character.

	Class: the character's Outfit attribute (CombatConfig.ClassAttribute) names it; combat, weapons and gear follow it.
	Armour: each piece of ServerStorage[AvatarConfig.OutfitsFolder][<class>] is a rigid MeshPart with attributes Part and
	Offset; it is cloned and welded to that body part at Offset. No folder or no set = nothing worn (the pass-3 sets
	are parked in ServerStorage.DF3_ParkedPass3 until the rebuild). AvatarService.ApplyUnderSuit paints the body in the
	class colour (AvatarConfig.UnderSuit).
]]
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerStorage = game:GetService("ServerStorage")

local AvatarConfig = require(ReplicatedStorage.Shared.Config.AvatarConfig)

local COLOR_FIELDS = { "HeadColor", "TorsoColor", "LeftArmColor", "RightArmColor", "LeftLegColor", "RightLegColor" }

local AvatarService = {}

local outfits: { [Player]: string } = {}
local loaded: { [Player]: boolean } = {}

-- Under-suit (AvatarConfig.UnderSuit): paint the body parts in the class colour and strip any classic clothing, so no
-- bare body shows. Safe to call again.
function AvatarService.ApplyUnderSuit(character: Model, outfitName: string)
	local suit = AvatarConfig.UnderSuit
	local color = suit.Colors[outfitName]
	if not suit.Enabled or not color then
		return
	end
	for _, child in character:GetChildren() do
		for _, class in suit.RemoveClasses do
			if child:IsA(class) then
				child:Destroy()
				break
			end
		end
	end
	local bodyColors = character:FindFirstChildOfClass("BodyColors")
	if bodyColors then
		for _, property in suit.Parts do
			bodyColors[property] = color
		end
	end
	-- BodyColors repaints the parts itself; setting them directly as well covers a character without one.
	for partName in suit.Parts do
		local part = character:FindFirstChild(partName)
		if part and part:IsA("BasePart") then
			part.Color = color
		end
	end
end

-- The armour set for a class, or nil while none is built (folder or set missing, or empty).
local function armourSet(outfitName: string): Instance?
	local folder = ServerStorage:FindFirstChild(AvatarConfig.OutfitsFolder)
	local set = folder and folder:FindFirstChild(outfitName)
	if set and #set:GetChildren() > 0 then
		return set
	end
	return nil
end

-- Head + face + head accessories (hair, hats) of a body: what a helm hides.
local function headThings(character: Model): { BasePart | Decal }
	local head = character:FindFirstChild("Head")
	if not head then
		return {}
	end
	local things: { BasePart | Decal } = { head :: BasePart }
	for _, d in head:GetChildren() do
		if d:IsA("Decal") then
			table.insert(things, d)
		end
	end
	for _, accessory in character:GetChildren() do
		local handle = accessory:IsA("Accessory") and accessory:FindFirstChild("Handle")
		local attachment = handle and handle:FindFirstChildOfClass("Attachment")
		if attachment and head:FindFirstChild(attachment.Name) then
			table.insert(things, handle :: BasePart)
		end
	end
	return things
end

-- AvatarConfig.HideUnderArmour: while a set is worn, hide the body parts it replaces (its under-layer takes their
-- place) and, for "Head", the face and head accessories; show everything else that was hidden. Each hidden thing keeps
-- its own Transparency in HiddenAttribute, so showing restores exactly. Safe to call again (accessories that load late
-- are caught by the next call).
function AvatarService.HideBody(character: Model, outfitName: string)
	local rule = AvatarConfig.HideUnderArmour
	local worn = false
	for _, child in character:GetChildren() do
		if child:GetAttribute(AvatarConfig.ItemAttribute) then
			worn = true
			break
		end
	end
	local hide: { [Instance]: boolean } = {}
	if worn then
		for _, partName in rule.Parts[outfitName] do
			if partName == "Head" then
				for _, thing in headThings(character) do
					hide[thing] = true
				end
			else
				hide[character:WaitForChild(partName)] = true
			end
		end
	end
	for _, thing in character:GetDescendants() do
		if thing:IsA("BasePart") or thing:IsA("Decal") then
			local old = thing:GetAttribute(rule.HiddenAttribute)
			if hide[thing] and old == nil then
				thing:SetAttribute(rule.HiddenAttribute, thing.Transparency)
				thing.Transparency = 1
			elseif not hide[thing] and old ~= nil then
				thing.Transparency = old
				thing:SetAttribute(rule.HiddenAttribute, nil)
			end
		end
	end
end

-- Weld a class's armour pieces onto a body (player character or NPC). Pieces already worn (ItemAttribute) come off
-- first, then the body parts the new set replaces are hidden (HideBody). Returns how many were welded.
function AvatarService.Dress(character: Model, outfitName: string): number
	for _, child in character:GetChildren() do
		if child:GetAttribute(AvatarConfig.ItemAttribute) then
			child:Destroy()
		end
	end
	local set = armourSet(outfitName)
	if not set then
		AvatarService.HideBody(character, outfitName)
		return 0
	end
	local count = 0
	for _, source in set:GetChildren() do
		local part = character:WaitForChild(source:GetAttribute("Part")) :: BasePart
		local offset: CFrame = source:GetAttribute("Offset")
		local piece = source:Clone() :: BasePart
		piece.Anchored = false
		piece.Massless = true
		piece.CanCollide, piece.CanQuery, piece.CanTouch = false, false, false
		piece.CFrame = part.CFrame * offset
		piece:SetAttribute(AvatarConfig.ItemAttribute, source.Name)
		local weld = Instance.new("Weld")
		weld.Part0, weld.Part1, weld.C0 = part, piece, offset
		weld.Parent = piece
		piece.Parent = character
		count += 1
	end
	AvatarService.HideBody(character, outfitName)
	return count
end

-- Class attribute + armour (if any) + under-suit.
local function wearOutfit(character: Model, outfitName: string)
	character:WaitForChild("Humanoid")
	AvatarService.Dress(character, outfitName)
	AvatarService.ApplyUnderSuit(character, outfitName)
	character:SetAttribute(AvatarConfig.OutfitAttribute, outfitName)
end

function AvatarService.SetOutfit(player: Player, outfitName: string)
	assert(AvatarConfig.Outfits[outfitName], `[AvatarService] no outfit "{outfitName}" in AvatarConfig.Outfits`)
	outfits[player] = outfitName
	if player.Character then
		wearOutfit(player.Character, outfitName)
	end
end

-- The locked body as a new HumanoidDescription (the caller owns it). Nothing comes from any user's avatar.
function AvatarService.Body(): HumanoidDescription
	local description = Instance.new("HumanoidDescription")
	for field, value in AvatarConfig.Body do
		description[field] = value
	end
	for field, value in AvatarConfig.Scales do
		description[field] = value
	end
	for _, field in COLOR_FIELDS do
		description[field] = AvatarConfig.Skin
	end
	local accessories = {}
	for _, accessory in AvatarConfig.Accessories do
		table.insert(accessories, {
			AssetId = accessory.AssetId,
			AccessoryType = accessory.AccessoryType,
			IsLayered = false,
		})
	end
	description:SetAccessories(accessories, true)
	return description
end

function AvatarService.Respawn(player: Player)
	if not loaded[player] or player.Parent ~= Players then
		return
	end
	local description = AvatarService.Body()
	player:LoadCharacterWithHumanoidDescriptionAsync(description)
	description:Destroy()
	-- The description's colours can land after CharacterAdded ran wearOutfit: paint the suit again now that the
	-- character is fully loaded.
	local character, outfit = player.Character, outfits[player]
	if character and outfit then
		AvatarService.ApplyUnderSuit(character, outfit)
		AvatarService.HideBody(character, outfit) -- the hair accessory can land after CharacterAdded's Dress as well
	end
end

local warnedRig = false

local function watchDeath(player: Player, character: Model)
	local humanoid = character:WaitForChild("Humanoid") :: Humanoid
	-- StarterPlayer.GameSettingsAvatar is RobloxScript-only (game scripts error reading it), so the rig check
	-- looks at the character that actually loaded.
	if humanoid.RigType ~= AvatarConfig.RigType and not warnedRig then
		warnedRig = true
		warn(`[AvatarService] characters load as {humanoid.RigType.Name}: set Game Settings > Avatar to R15`)
	end
	humanoid.Died:Once(function()
		task.wait(AvatarConfig.RespawnDelay)
		if player.Character == character then
			AvatarService.Respawn(player)
		end
	end)
end

local function onPlayerAdded(player: Player)
	outfits[player] = AvatarConfig.DefaultClass
	player.CharacterAdded:Connect(function(character)
		watchDeath(player, character)
		wearOutfit(character, outfits[player])
	end)
	while player.Presence ~= Enum.PlayerPresence.Connected and player.Parent == Players do
		task.wait(0.1)
	end
	if player.Parent ~= Players then
		return
	end
	loaded[player] = true
	AvatarService.Respawn(player)
end

function AvatarService.Start()
	Players.CharacterAutoLoads = false
	Players.PlayerAdded:Connect(onPlayerAdded)
	Players.PlayerRemoving:Connect(function(player)
		loaded[player] = nil
		outfits[player] = nil
	end)
	for _, player in Players:GetPlayers() do
		task.spawn(onPlayerAdded, player)
	end
end

return AvatarService
