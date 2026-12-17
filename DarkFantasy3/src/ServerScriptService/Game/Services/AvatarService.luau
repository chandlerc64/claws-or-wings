--[[
	AvatarService - every player spawns on the default BLOCKY R15 body (AvatarConfig).

	The service owns character loading (Players.CharacterAutoLoads = false):
	  join     -> wait until the player's device has loaded (Player.Presence = Connected), read their avatar once,
	              rebuild it on a blank (blocky) HumanoidDescription keeping only AvatarConfig.Keep, load it
	  death    -> AvatarConfig.RespawnDelay later, load the same description again
	  AvatarService.Respawn(player) loads a fresh character now (round resets, teleports home, admin).
	  AvatarService.Blocky(userId)  the blocky description for any user id (NPC look-alikes, previews).
	  AvatarService.SetOutfit(player, name) switches the class outfit (AvatarConfig.Outfits) now and on every respawn.

	Outfits: every character spawns wearing AvatarConfig.DefaultOutfit. Each piece of ServerStorage[OutfitsFolder]
	[<Outfit>] is a rigid MeshPart for one blocky body part (attributes Part and Offset); it is cloned and welded to
	that part at Offset, so it moves exactly with the joint. The character's Outfit attribute names what it wears.
	AvatarService.ApplyUnderSuit(character, name) paints the body parts under the pieces (AvatarConfig.UnderSuit).

	Body parts and scales are never taken from the player, so every armour or clothing piece fitted to the blocky
	reference (art/avatar_fit/reference/r15_blocky_official.json) fits every character.
]]
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerStorage = game:GetService("ServerStorage")

local AvatarConfig = require(ReplicatedStorage.Shared.Config.AvatarConfig)

local COLOR_FIELDS = { "HeadColor", "TorsoColor", "LeftArmColor", "RightArmColor", "LeftLegColor", "RightLegColor" }
local CLOTHING_FIELDS = { "Shirt", "Pants", "GraphicTShirt" }
local ANIMATION_FIELDS = {
	"IdleAnimation",
	"WalkAnimation",
	"RunAnimation",
	"JumpAnimation",
	"FallAnimation",
	"ClimbAnimation",
	"SwimAnimation",
	"MoodAnimation",
}

local AvatarService = {}

local descriptions: { [Player]: HumanoidDescription } = {}
local outfits: { [Player]: string } = {}

-- Under-suit (AvatarConfig.UnderSuit): paint the body parts in the class colour and strip the classic clothing, so the
-- gaps between the rigid pieces show armour padding, not the player's skin or shirt. Safe to call again.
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

-- Take off the outfit the character wears (pieces tagged with ItemAttribute) and weld the named one on.
local function wearOutfit(character: Model, outfitName: string)
	character:WaitForChild("Humanoid")
	for _, child in character:GetChildren() do
		if child:GetAttribute(AvatarConfig.ItemAttribute) then
			child:Destroy()
		end
	end
	for _, source in ServerStorage[AvatarConfig.OutfitsFolder][outfitName]:GetChildren() do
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
	end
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

local function plainBody(): HumanoidDescription
	local blocky = Instance.new("HumanoidDescription")
	for field, value in AvatarConfig.Scales do
		blocky[field] = value
	end
	for _, field in COLOR_FIELDS do
		blocky[field] = AvatarConfig.FallbackSkin
	end
	return blocky
end

-- The player's own avatar on the blocky body: a fresh description (body parts 0 = blocky) with the kept fields copied.
function AvatarService.Blocky(userId: number): HumanoidDescription
	local blocky = plainBody()
	local ok, own = pcall(Players.GetHumanoidDescriptionFromUserIdAsync, Players, userId)
	if not ok then
		warn(`[AvatarService] avatar of {userId} unreadable, plain blocky body: {own}`)
		return blocky
	end
	local keep = AvatarConfig.Keep
	if keep.Colors then
		for _, field in COLOR_FIELDS do
			blocky[field] = own[field]
		end
	end
	if keep.Face then
		blocky.Face = own.Face
	end
	if keep.Clothing then
		for _, field in CLOTHING_FIELDS do
			blocky[field] = own[field]
		end
	end
	if keep.Accessories then
		blocky:SetAccessories(own:GetAccessories(true), true)
	end
	if keep.Animations then
		for _, field in ANIMATION_FIELDS do
			blocky[field] = own[field]
		end
	end
	own:Destroy()
	return blocky
end

function AvatarService.Respawn(player: Player)
	local description = descriptions[player]
	if not description or player.Parent ~= Players then
		return
	end
	player:LoadCharacterWithHumanoidDescriptionAsync(description)
	-- The description's clothing and colours can land after CharacterAdded ran wearOutfit: paint the suit again now
	-- that the character is fully loaded.
	local character, outfit = player.Character, outfits[player]
	if character and outfit then
		AvatarService.ApplyUnderSuit(character, outfit)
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
	outfits[player] = AvatarConfig.DefaultOutfit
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
	descriptions[player] = AvatarService.Blocky(player.UserId)
	AvatarService.Respawn(player)
end

function AvatarService.Start()
	Players.CharacterAutoLoads = false
	Players.PlayerAdded:Connect(onPlayerAdded)
	Players.PlayerRemoving:Connect(function(player)
		local description = descriptions[player]
		descriptions[player] = nil
		outfits[player] = nil
		if description then
			description:Destroy()
		end
	end)
	for _, player in Players:GetPlayers() do
		task.spawn(onPlayerAdded, player)
	end
end

return AvatarService
